# CLI 参考

## `kfs_auto_annotate.py`

推荐入口，一键串联 mask、tracking、label generation。

```bash
python kfs_auto_annotate.py --help
```

常用示例：

```bash
python kfs_auto_annotate.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --output-dir segmentation_dataset_delivery \
  --class-id 8 \
  --debug-dir runs/my_d455_dataset/debug
```

常用参数：

- `--dataset-dir`：RGB-D 数据集目录。
- `--mesh-file`：目标 3D mesh。
- `--output-dir`：YOLO-Seg 输出目录。
- `--class-id`：YOLO 类别 ID。
- `--debug-dir`：FoundationPose 中间输出目录。
- `--dry-run`：只打印流程，不执行。
- `--redo-mask`：强制重画第一帧 mask。
- `--cleanup-debug`：成功后清理可选调试文件。

## `kfs_record_rgbd.py`

录制 RealSense RGB-D 数据。

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset
```

常用参数：

- `--dataset-dir`：输出数据集目录。
- `--width` / `--height` / `--fps`：相机流参数。
- `--resume`：追加录制。
- `--overwrite`：清空已有录制数据后重录。
- `--start-index`：指定起始帧号。

## `kfs_draw_first_frame_mask.py`

绘制第一帧 mask。

```bash
python kfs_draw_first_frame_mask.py --dataset-dir datasets/my_d455_dataset --overwrite
```

常用参数：

- `--dataset-dir`：数据集目录。
- `--frame-id`：默认 `000000`。
- `--image-file`：直接指定 RGB 图片。
- `--mask-out`：直接指定输出 mask。
- `--overwrite`：覆盖已有 mask。

## `run_demo.py`

FoundationPose model-based tracking 入口。

```bash
python run_demo.py \
  --mesh_file kfs_model.obj \
  --test_scene_dir datasets/my_d455_dataset \
  --debug_dir runs/my_d455_dataset/debug
```

常用参数：

- `--mesh_file`：mesh 文件。
- `--test_scene_dir`：RGB-D 数据集目录。
- `--debug_dir`：pose 和可视化输出目录。
- `--debug`：调试等级。
- `--est_refine_iter`：第一帧注册迭代次数。
- `--track_refine_iter`：后续帧追踪迭代次数。

## `kfs_generate_yolo_seg_labels.py`

从 FoundationPose 位姿生成 YOLO-Seg 标签。

```bash
python kfs_generate_yolo_seg_labels.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --pose-dir runs/my_d455_dataset/debug/ob_in_cam \
  --output-dir segmentation_dataset_delivery \
  --class-id 8
```

常用参数：

- `--dataset-dir`：用于推断 `cam_K.txt` 和 `rgb/`。
- `--mesh-file`：目标 mesh。
- `--cam-k`：相机内参文件，覆盖默认推断。
- `--pose-dir`：`ob_in_cam/*.txt` 目录。
- `--image-dir`：RGB 图片目录。
- `--output-dir`：YOLO-Seg 输出目录。
- `--class-id`：YOLO 类别 ID。
- `--vis-every`：每隔多少帧输出检查图，`0` 表示关闭。
- `--clean-output`：清理生成的 `images/`、`labels/`、`vis_check/` 后重新生成。
