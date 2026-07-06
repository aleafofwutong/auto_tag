import pyrealsense2 as rs
import numpy as np
import cv2
import os

# 1. 搭建属于 D435 的真实世界片场
base_dir = "/home/legendswen/KFS_数据集/my_d455_dataset_14"
os.makedirs(os.path.join(base_dir, 'rgb'), exist_ok=True)
os.makedirs(os.path.join(base_dir, 'depth'), exist_ok=True)
# 这里预留 masks 文件夹，等录完视频咱们再提第一帧的 Mask
os.makedirs(os.path.join(base_dir, 'masks'), exist_ok=True) 
os.makedirs(os.path.join(base_dir, 'mesh'), exist_ok=True)

# 2. 唤醒 D435 相机管道
pipeline = rs.pipeline()
config = rs.config()
# 开启 640x480 30帧 的彩色和深度流 (FoundationPose 最喜欢的黄金分辨率)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)

print("正在启动 D455 深度相机...")
profile = pipeline.start(config)

# 3. 🌟 核心魔法：硬件级 RGB-D 像素对齐
align_to = rs.stream.color
align = rs.align(align_to)

# 4. 自动窃取真实的相机内参并保存
color_stream = profile.get_stream(rs.stream.color)
intrinsics = color_stream.as_video_stream_profile().get_intrinsics()
with open(os.path.join(base_dir, "cam_K.txt"), "w") as f:
    f.write(f"{intrinsics.fx} 0.0 {intrinsics.ppx}\n")
    f.write(f"0.0 {intrinsics.fy} {intrinsics.ppy}\n")
    f.write("0.0 0.0 1.0\n")
print("✅ D455 真实内参已自动提取并保存！")

# 5. 开始录影循环
frame_idx = 0
is_recording = False

print("\n" + "="*50)
print("🎬 D455 录影机已就绪！")
print("👉 按下键盘 'S' 键：开始 / 暂停录制")
print("👉 按下键盘 'Q' 键：退出并保存")
print("="*50 + "\n")

try:
    while True:
        frames = pipeline.wait_for_frames()
        # 强制将深度图和彩色图的画面对齐
        aligned_frames = align.process(frames)
        depth_frame = aligned_frames.get_depth_frame()
        color_frame = aligned_frames.get_color_frame()

        if not depth_frame or not color_frame:
            continue

        # 转换为 Numpy 数组
        # 深度图格式为 16-bit，单位默认正好是毫米(mm)，完美契合 FoundationPose！
        depth_image = np.asanyarray(depth_frame.get_data())
        color_image = np.asanyarray(color_frame.get_data())

        # 渲染深度伪彩色图用来给人类观看
        depth_colormap = cv2.applyColorMap(cv2.convertScaleAbs(depth_image, alpha=0.03), cv2.COLORMAP_JET)
        images = np.hstack((color_image, depth_colormap))

        # 在画面上显示录制状态
        status_color = (0, 0, 255) if is_recording else (0, 255, 0)
        status_text = f"REC: {frame_idx} frames" if is_recording else "PAUSED (Press 'S' to start)"
        cv2.putText(images, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)

        cv2.imshow('RealSense D435 - Master Director', images)

        key = cv2.waitKey(1)
        if key & 0xFF == ord('q'):
            break
        elif key & 0xFF == ord('s'):
            is_recording = not is_recording
            print(f"🔴 录像状态: {'录制中' if is_recording else '已暂停'}")

        # 如果正在录制，就把对齐好的 RGB 和 Depth 存进文件夹
        if is_recording:
            cv2.imwrite(os.path.join(base_dir, 'rgb', f"{frame_idx:06d}.png"), color_image)
            cv2.imwrite(os.path.join(base_dir, 'depth', f"{frame_idx:06d}.png"), depth_image)
            frame_idx += 1

finally:
    pipeline.stop()
    cv2.destroyAllWindows()
    print(f"🎉 拍摄杀青！共录制了 {frame_idx} 帧完美的 RGB-D 数据，保存在 {base_dir}")