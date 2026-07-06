import argparse
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


def parse_args():
    parser = argparse.ArgumentParser(description="Record aligned RealSense RGB-D frames for FoundationPose/KFS auto-annotation.")
    parser.add_argument("--dataset-dir", type=Path, default=PROJECT_ROOT / "datasets" / "my_d455_dataset", help="Output dataset directory.")
    parser.add_argument("--width", type=int, default=640, help="Color/depth stream width.")
    parser.add_argument("--height", type=int, default=480, help="Color/depth stream height.")
    parser.add_argument("--fps", type=int, default=30, help="Color/depth stream FPS.")
    parser.add_argument("--overwrite", action="store_true", help="Clear existing rgb/depth/masks data before recording.")
    parser.add_argument("--resume", action="store_true", help="Append frames to an existing dataset.")
    parser.add_argument("--start-index", type=int, default=None, help="Manual starting frame index. Defaults to 0, or next frame when --resume is used.")
    return parser.parse_args()


def list_frame_indices(rgb_dir):
    indices = []
    for image_path in rgb_dir.glob("*.png"):
        try:
            indices.append(int(image_path.stem))
        except ValueError:
            continue
    return sorted(indices)


def prepare_dataset_dirs(dataset_dir, overwrite=False, resume=False):
    rgb_dir = dataset_dir / "rgb"
    depth_dir = dataset_dir / "depth"
    masks_dir = dataset_dir / "masks"
    mesh_dir = dataset_dir / "mesh"

    existing_rgb = list(rgb_dir.glob("*.png")) if rgb_dir.exists() else []
    existing_depth = list(depth_dir.glob("*.png")) if depth_dir.exists() else []
    if (existing_rgb or existing_depth) and not overwrite and not resume:
        raise RuntimeError(
            "检测到已有录制数据。为避免误覆盖，请使用 --resume 追加录制，"
            "或使用 --overwrite 清空 rgb/depth/masks 后重新录制。"
        )

    if overwrite:
        for target in (rgb_dir, depth_dir, masks_dir):
            if target.exists():
                shutil.rmtree(target)

    for target in (rgb_dir, depth_dir, masks_dir, mesh_dir):
        target.mkdir(parents=True, exist_ok=True)

    return rgb_dir, depth_dir, masks_dir, mesh_dir


def choose_start_index(rgb_dir, start_index=None, resume=False):
    if start_index is not None:
        return start_index
    if not resume:
        return 0
    indices = list_frame_indices(rgb_dir)
    return indices[-1] + 1 if indices else 0


def write_camera_intrinsics(dataset_dir, intrinsics):
    cam_k_path = dataset_dir / "cam_K.txt"
    with cam_k_path.open("w", encoding="utf-8") as f:
        f.write(f"{intrinsics.fx} 0.0 {intrinsics.ppx}\n")
        f.write(f"0.0 {intrinsics.fy} {intrinsics.ppy}\n")
        f.write("0.0 0.0 1.0\n")
    return cam_k_path


def run_recording(args):
    import cv2
    import numpy as np
    import pyrealsense2 as rs

    dataset_dir = args.dataset_dir.expanduser().resolve()
    rgb_dir, depth_dir, masks_dir, mesh_dir = prepare_dataset_dirs(dataset_dir, args.overwrite, args.resume)
    frame_idx = choose_start_index(rgb_dir, args.start_index, args.resume)

    print("\n" + "=" * 60)
    print("🎬 RealSense RGB-D 录制器")
    print(f"输出数据集: {dataset_dir}")
    print(f"RGB 目录: {rgb_dir}")
    print(f"Depth 目录: {depth_dir}")
    print(f"Masks 目录: {masks_dir}")
    print(f"Mesh 目录: {mesh_dir}")
    print(f"分辨率/FPS: {args.width}x{args.height}@{args.fps}")
    print(f"起始帧号: {frame_idx:06d}")
    print("按 S 开始/暂停录制，按 Q 退出。")
    print("=" * 60 + "\n")

    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.depth, args.width, args.height, rs.format.z16, args.fps)
    config.enable_stream(rs.stream.color, args.width, args.height, rs.format.bgr8, args.fps)

    print("正在启动 RealSense 深度相机...")
    profile = pipeline.start(config)
    align = rs.align(rs.stream.color)

    color_stream = profile.get_stream(rs.stream.color)
    intrinsics = color_stream.as_video_stream_profile().get_intrinsics()
    cam_k_path = write_camera_intrinsics(dataset_dir, intrinsics)
    print(f"✅ 相机内参已保存: {cam_k_path}")

    is_recording = False
    saved_count = 0

    try:
        while True:
            frames = pipeline.wait_for_frames()
            aligned_frames = align.process(frames)
            depth_frame = aligned_frames.get_depth_frame()
            color_frame = aligned_frames.get_color_frame()

            if not depth_frame or not color_frame:
                continue

            depth_image = np.asanyarray(depth_frame.get_data())
            color_image = np.asanyarray(color_frame.get_data())
            depth_colormap = cv2.applyColorMap(cv2.convertScaleAbs(depth_image, alpha=0.03), cv2.COLORMAP_JET)
            preview = np.hstack((color_image, depth_colormap))

            status_color = (0, 0, 255) if is_recording else (0, 255, 0)
            status_text = f"REC: {saved_count} frames, next {frame_idx:06d}" if is_recording else "PAUSED (Press S to start)"
            cv2.putText(preview, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
            cv2.imshow("RealSense RGB-D Recorder", preview)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("s"):
                is_recording = not is_recording
                print(f"🔴 录像状态: {'录制中' if is_recording else '已暂停'}")

            if is_recording:
                cv2.imwrite(str(rgb_dir / f"{frame_idx:06d}.png"), color_image)
                cv2.imwrite(str(depth_dir / f"{frame_idx:06d}.png"), depth_image)
                frame_idx += 1
                saved_count += 1
    finally:
        pipeline.stop()
        cv2.destroyAllWindows()
        print(f"🎉 录制结束！本次保存 {saved_count} 帧，数据集目录: {dataset_dir}")


def main():
    args = parse_args()
    run_recording(args)


if __name__ == "__main__":
    main()
