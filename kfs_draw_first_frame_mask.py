import argparse
from pathlib import Path

import cv2
import numpy as np


def parse_args():
    parser = argparse.ArgumentParser(description="Draw the first-frame object mask for a FoundationPose RGB-D dataset.")
    parser.add_argument("--dataset-dir", type=Path, default=Path("my_d455_dataset"), help="Dataset root containing rgb/, depth/, masks/, and cam_K.txt.")
    parser.add_argument("--frame-id", default="000000", help="Frame id to annotate, without extension. Default: 000000.")
    parser.add_argument("--image-file", type=Path, default=None, help="Optional RGB image path override.")
    parser.add_argument("--mask-out", type=Path, default=None, help="Optional output mask path override.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite an existing mask file.")
    return parser.parse_args()


def resolve_paths(args):
    dataset_dir = args.dataset_dir.expanduser().resolve()
    image_path = args.image_file.expanduser().resolve() if args.image_file else dataset_dir / "rgb" / f"{args.frame_id}.png"
    depth_path = dataset_dir / "depth" / f"{args.frame_id}.png"
    cam_k_path = dataset_dir / "cam_K.txt"
    mask_path = args.mask_out.expanduser().resolve() if args.mask_out else dataset_dir / "masks" / f"{args.frame_id}.png"
    return dataset_dir, image_path, depth_path, cam_k_path, mask_path


def validate_inputs(image_path, depth_path, cam_k_path, mask_path, overwrite):
    if not image_path.exists():
        raise FileNotFoundError(f"找不到第一帧 RGB 图片: {image_path}")
    if not depth_path.exists():
        raise FileNotFoundError(f"找不到第一帧深度图: {depth_path}")
    if not cam_k_path.exists():
        raise FileNotFoundError(f"找不到相机内参 cam_K.txt: {cam_k_path}")
    if mask_path.exists() and not overwrite:
        raise FileExistsError(f"Mask 已存在: {mask_path}\n如需重画，请加 --overwrite。")
    mask_path.parent.mkdir(parents=True, exist_ok=True)


def draw_help(img, point_count):
    overlay = img.copy()
    help_lines = [
        "Left click: add point | Right click/u: undo | r: reset",
        "Enter: save mask | q/Esc: quit without saving",
        f"Points: {point_count}",
    ]
    y = 24
    for line in help_lines:
        cv2.putText(overlay, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(overlay, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        y += 24
    return overlay


def render_window(window_name, image, points):
    display = image.copy()
    if points:
        pts_array = np.array(points, dtype=np.int32)
        cv2.polylines(display, [pts_array], isClosed=False, color=(0, 255, 0), thickness=2)
        for idx, pt in enumerate(points, start=1):
            cv2.circle(display, pt, 4, (0, 0, 255), -1)
            cv2.putText(display, str(idx), (pt[0] + 5, pt[1] - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
    display = draw_help(display, len(points))
    cv2.imshow(window_name, display)


def draw_mask(image, mask_path):
    points = []
    window_name = "Draw first-frame mask"

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            points.append((x, y))
            print(f"➕ 添加点 {len(points)}: ({x}, {y})")
            render_window(window_name, image, points)
        elif event == cv2.EVENT_RBUTTONDOWN:
            if points:
                removed = points.pop()
                print(f"↩️  撤销点: {removed}")
                render_window(window_name, image, points)

    print("\n🎯 第一帧 Mask 标注")
    print("   左键：添加轮廓点")
    print("   右键或 u：撤销上一个点")
    print("   r：清空重画")
    print("   Enter：保存 mask")
    print("   q 或 Esc：退出不保存")

    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, on_mouse)
    render_window(window_name, image, points)

    while True:
        key = cv2.waitKey(20) & 0xFF
        if key in (13, 10):
            if len(points) < 3:
                print("⚠️  至少需要 3 个点才能生成多边形 mask，请继续点选。")
                continue
            mask = np.zeros(image.shape[:2], dtype=np.uint8)
            cv2.fillPoly(mask, [np.array(points, dtype=np.int32)], 255)
            cv2.imwrite(str(mask_path), mask)
            print(f"🎉 Mask 已保存: {mask_path}")
            cv2.destroyAllWindows()
            return True
        if key in (ord("q"), 27):
            print("已退出，未保存 mask。")
            cv2.destroyAllWindows()
            return False
        if key == ord("u"):
            if points:
                removed = points.pop()
                print(f"↩️  撤销点: {removed}")
                render_window(window_name, image, points)
        if key == ord("r"):
            points.clear()
            print("🔄 已清空所有点，请重新勾勒轮廓。")
            render_window(window_name, image, points)


def main():
    args = parse_args()
    dataset_dir, image_path, depth_path, cam_k_path, mask_path = resolve_paths(args)
    validate_inputs(image_path, depth_path, cam_k_path, mask_path, args.overwrite)

    image = cv2.imread(str(image_path))
    if image is None:
        raise RuntimeError(f"OpenCV 无法读取图片: {image_path}")

    print(f"数据集目录: {dataset_dir}")
    print(f"RGB 图片: {image_path}")
    print(f"Depth 图片: {depth_path}")
    print(f"输出 Mask: {mask_path}")

    saved = draw_mask(image, mask_path)
    if not saved:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
