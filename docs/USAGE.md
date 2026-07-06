# 使用指南

## 推荐流程：一键交互式自动标注

```bash
conda activate foundationpose
python kfs_auto_annotate.py
```

脚本会引导完成：

1. 检查 RGB-D 数据集结构。
2. 绘制或复用第一帧 mask。
3. 调用 FoundationPose 追踪整段序列。
4. 根据 mesh 和位姿生成 YOLO-Seg 标签。
5. 询问是否清理可选调试文件。

带参数示例：

```bash
python kfs_auto_annotate.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --output-dir segmentation_dataset_delivery \
  --class-id 8 \
  --debug-dir runs/my_d455_dataset/debug
```

## 录制 RGB-D 数据

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset
```

常用参数：

```bash
python kfs_record_rgbd.py \
  --dataset-dir datasets/my_d455_dataset \
  --width 640 \
  --height 480 \
  --fps 30
```

如果继续往已有数据集追加帧：

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset --resume
```

如果确认要清空后重录：

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset --overwrite
```

录制窗口快捷键：

- `s`：开始/暂停录制
- `q`：退出并保存

## 绘制第一帧 mask

```bash
python kfs_draw_first_frame_mask.py --dataset-dir datasets/my_d455_dataset --overwrite
```

窗口快捷键：

- 鼠标左键：添加轮廓点
- 鼠标右键或 `u`：撤销上一个点
- `r`：清空重画
- `Enter`：保存 mask
- `q` 或 `Esc`：退出不保存

## 手动运行 FoundationPose 追踪

```bash
python run_demo.py \
  --mesh_file kfs_model.obj \
  --test_scene_dir datasets/my_d455_dataset \
  --debug_dir runs/my_d455_dataset/debug
```

关键输出：

```text
runs/my_d455_dataset/debug/ob_in_cam/*.txt
```

## 手动生成 YOLO-Seg 标签

```bash
python kfs_generate_yolo_seg_labels.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --pose-dir runs/my_d455_dataset/debug/ob_in_cam \
  --output-dir segmentation_dataset_delivery \
  --class-id 8
```

## 清理策略

`kfs_auto_annotate.py` 只会询问是否清理可选调试产物：

- `track_vis/`
- `model_tf.obj`
- `scene_complete.ply`
- `vis_check/`

默认保留：

- 原始 `rgb/` 和 `depth/`
- `cam_K.txt`
- 第一帧 mask
- `ob_in_cam/*.txt` 位姿文件
- 最终 `images/` 和 `labels/`

环境和构建产物清理使用：

```bash
bash clean_foundationpose_env.sh
```

注意：`clean_foundationpose_env.sh` 会删除 Conda 环境和本地编译产物，不会清理数据集。