import argparse
import glob
import shutil
from pathlib import Path



def parse_args():
    parser = argparse.ArgumentParser(description="Generate YOLO-seg labels from FoundationPose pose files and a mesh.")
    parser.add_argument("--mesh-file", type=Path, default=Path("kfs_model.obj"), help="3D mesh file path.")
    parser.add_argument("--dataset-dir", type=Path, default=None, help="Dataset root. Used to infer cam_K.txt and rgb/.")
    parser.add_argument("--cam-k", type=Path, default=None, help="Camera intrinsics file. Defaults to <dataset-dir>/cam_K.txt.")
    parser.add_argument("--pose-dir", type=Path, default=Path("debug/ob_in_cam"), help="Directory containing FoundationPose pose .txt files.")
    parser.add_argument("--image-dir", type=Path, default=None, help="Source RGB image directory. Defaults to <dataset-dir>/rgb.")
    parser.add_argument("--output-dir", type=Path, default=Path("segmentation_dataset_delivery"), help="YOLO-seg output directory.")
    parser.add_argument("--class-id", type=int, default=8, help="YOLO class id to write into labels.")
    parser.add_argument("--vis-every", type=int, default=50, help="Write one visual check image every N frames. Use 0 to disable.")
    parser.add_argument("--clean-output", action="store_true", help="Delete generated images/, labels/, and vis_check/ before writing.")
    return parser.parse_args()


def project_points(points_3d, K):
    projected = points_3d @ K.T
    projected = projected[:, :2] / projected[:, 2, None]
    return projected


def resolve_paths(args):
    mesh_file = args.mesh_file.expanduser().resolve()
    dataset_dir = args.dataset_dir.expanduser().resolve() if args.dataset_dir else None
    cam_k = args.cam_k.expanduser().resolve() if args.cam_k else None
    image_dir = args.image_dir.expanduser().resolve() if args.image_dir else None

    if dataset_dir:
        cam_k = cam_k or dataset_dir / "cam_K.txt"
        image_dir = image_dir or dataset_dir / "rgb"

    if cam_k is None:
        raise ValueError("请提供 --cam-k，或通过 --dataset-dir 自动推断 cam_K.txt。")
    if image_dir is None:
        raise ValueError("请提供 --image-dir，或通过 --dataset-dir 自动推断 rgb/。")

    pose_dir = args.pose_dir.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    return mesh_file, cam_k, pose_dir, image_dir, output_dir


def clean_output(output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in ("images", "labels", "vis_check"):
        target = output_dir / name
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()


def find_source_image(image_dir, file_id):
    for ext in (".png", ".jpg", ".jpeg"):
        candidate = image_dir / f"{file_id}{ext}"
        if candidate.exists():
            return candidate
    return None


def copy_image_preserve_extension(src_img, images_dir):
    dst_img = images_dir / src_img.name
    shutil.copy2(src_img, dst_img)
    return dst_img


def main():
    args = parse_args()

    import cv2
    import numpy as np
    import trimesh
    mesh_file, cam_k, pose_dir, image_dir, output_dir = resolve_paths(args)

    if not mesh_file.exists():
        raise FileNotFoundError(f"找不到 Mesh 文件: {mesh_file}")
    if not cam_k.exists():
        raise FileNotFoundError(f"找不到相机内参文件: {cam_k}")
    if not pose_dir.exists():
        raise FileNotFoundError(f"找不到姿态目录: {pose_dir}")
    if not image_dir.exists():
        raise FileNotFoundError(f"找不到 RGB 图片目录: {image_dir}")

    if args.clean_output:
        clean_output(output_dir)

    images_out = output_dir / "images"
    labels_out = output_dir / "labels"
    vis_out = output_dir / "vis_check"
    images_out.mkdir(parents=True, exist_ok=True)
    labels_out.mkdir(parents=True, exist_ok=True)
    if args.vis_every > 0:
        vis_out.mkdir(parents=True, exist_ok=True)

    print(f"Loading mesh from {mesh_file}...")
    mesh = trimesh.load(str(mesh_file))
    vertices = mesh.vertices

    K = np.loadtxt(cam_k).reshape(3, 3)

    pose_files = sorted(glob.glob(str(pose_dir / "*.txt")))
    total_files = len(pose_files)
    if total_files == 0:
        raise RuntimeError(f"姿态目录为空: {pose_dir}\n请先运行 FoundationPose 追踪生成 ob_in_cam/*.txt。")

    print(f"Start processing {total_files} frames for YOLO-seg...")
    print(f"Images: {image_dir}")
    print(f"Labels: {labels_out}")

    generated = 0
    skipped = 0

    for i, p_file in enumerate(pose_files):
        p_path = Path(p_file)
        file_id = p_path.stem
        src_img = find_source_image(image_dir, file_id)
        if src_img is None:
            print(f"Warning: 找不到 {file_id} 对应的 RGB 图片，跳过。")
            skipped += 1
            continue

        vis_img = cv2.imread(str(src_img))
        if vis_img is None:
            print(f"Warning: OpenCV 无法读取图片 {src_img}，跳过。")
            skipped += 1
            continue
        h_img, w_img = vis_img.shape[:2]

        pose = np.loadtxt(p_path).reshape(4, 4)
        ones = np.ones((vertices.shape[0], 1))
        vertices_homo = np.hstack((vertices, ones))
        vertices_cam = vertices_homo @ pose.T
        vertices_cam = vertices_cam[:, :3]

        valid_idx = vertices_cam[:, 2] > 0.01
        valid_vertices_cam = vertices_cam[valid_idx]

        if len(valid_vertices_cam) < 4:
            print(f"Warning: Object behind camera in {file_id}, skipping.")
            skipped += 1
            continue

        points_2d = project_points(valid_vertices_cam, K)
        points_2d = np.round(points_2d).astype(np.int32)
        hull = cv2.convexHull(points_2d)

        mask = np.zeros((h_img, w_img), dtype=np.uint8)
        cv2.fillPoly(mask, [hull], 255)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            print(f"Warning: No contour found for {file_id}")
            skipped += 1
            continue

        max_contour = max(contours, key=cv2.contourArea)
        epsilon = 0.005 * cv2.arcLength(max_contour, True)
        approx_contour = cv2.approxPolyDP(max_contour, epsilon, True)
        polygon_points = approx_contour.reshape(-1, 2)

        normalized_points = []
        for point in polygon_points:
            x, y = point
            x = max(0, min(w_img - 1, int(x)))
            y = max(0, min(h_img - 1, int(y)))
            normalized_points.append(f"{x / w_img:.6f}")
            normalized_points.append(f"{y / h_img:.6f}")

        label_path = labels_out / f"{file_id}.txt"
        with label_path.open("w", encoding="utf-8") as f:
            poly_str = " ".join(normalized_points)
            f.write(f"{args.class_id} {poly_str}\n")

        copy_image_preserve_extension(src_img, images_out)

        if args.vis_every > 0 and i % args.vis_every == 0:
            cv2.drawContours(vis_img, [approx_contour], -1, (0, 255, 0), 2)
            cv2.imwrite(str(vis_out / f"{file_id}_seg.jpg"), vis_img)

        generated += 1
        if i % 100 == 0:
            print(f"Processed {i}/{total_files}...")

    print("\n🎉 YOLO-seg 标签生成完成！")
    print(f"生成 labels: {generated}")
    print(f"跳过帧数: {skipped}")
    print(f"输出目录: {output_dir}")
    print(f"图片目录: {images_out}")
    print(f"标签目录: {labels_out}")
    if args.vis_every > 0:
        print(f"检查图目录: {vis_out}")


if __name__ == "__main__":
    main()
