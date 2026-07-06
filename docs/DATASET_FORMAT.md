# 数据集与输出格式

本文档描述 KFS 自动标注流程使用的输入和输出目录约定。

## 输入 RGB-D 数据集

推荐放在 `datasets/` 下，例如：

```text
datasets/my_d455_dataset/
  rgb/
    000000.png
    000001.png
  depth/
    000000.png
    000001.png
  masks/
    000000.png
  mesh/
  cam_K.txt
```

说明：

- `rgb/`：彩色图，文件名建议为 6 位数字，例如 `000000.png`。
- `depth/`：与 RGB 对齐的深度图，单位为毫米，文件名应与 `rgb/` 对应。
- `masks/000000.png`：第一帧目标二值 mask，由 `kfs_draw_first_frame_mask.py` 或 `kfs_auto_annotate.py` 生成。
- `cam_K.txt`：3x3 相机内参矩阵。
- `mesh/`：可选目录，用于放置该数据集相关模型文件。

`cam_K.txt` 示例：

```text
600.0 0.0 320.0
0.0 600.0 240.0
0.0 0.0 1.0
```

## FoundationPose 中间输出

默认建议放到 `runs/<dataset-name>/debug/`：

```text
runs/my_d455_dataset/debug/
  ob_in_cam/
    000000.txt
    000001.txt
  track_vis/
  model_tf.obj
  scene_complete.ply
```

说明：

- `ob_in_cam/*.txt`：每帧目标在相机坐标系下的 4x4 位姿矩阵，是后续生成标签的关键中间结果。
- `track_vis/`、`model_tf.obj`、`scene_complete.ply`：调试/可视化产物，可在最终标签生成后清理。

## YOLO-Seg 输出

默认输出到 `segmentation_dataset_delivery/`：

```text
segmentation_dataset_delivery/
  images/
    000000.png
    000001.png
  labels/
    000000.txt
    000001.txt
  vis_check/
    000000_seg.jpg
```

每个 label 文件为 YOLO-Seg 格式：

```text
class_id x1 y1 x2 y2 ... xn yn
```

所有坐标均归一化到 `[0, 1]`。

## 不应提交到 Git 的内容

这些通常是本地生成物或大文件：

- `datasets/`
- `runs/`
- `debug/`
- `segmentation_dataset_delivery*/`
- `weights/`
- `demo_data/`
- RealSense `.bag` 录制文件
