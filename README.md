# KFS Auto Annotator based on FoundationPose

这是一个基于 NVIDIA FoundationPose 的 KFS RGB-D 自动标注仓库。它的目标是：录制 RealSense RGB-D 数据，利用 FoundationPose 估计 6D 位姿，再自动生成可用于 YOLO-Seg 训练的 `images/` 和 `labels/`。

## 这个仓库包含什么

| 类型 | 路径 | 说明 |
| --- | --- | --- |
| KFS 推荐入口 | `kfs_auto_annotate.py` | 一键交互式自动标注流程 |
| KFS 录制 | `kfs_record_rgbd.py` | RealSense RGB-D 数据采集 |
| KFS mask | `kfs_draw_first_frame_mask.py` | 第一帧目标 mask 绘制 |
| KFS 标签 | `kfs_generate_yolo_seg_labels.py` | 位姿 + mesh 转 YOLO-Seg 标签 |
| FoundationPose tracking | `run_demo.py` | 上游 model-based tracking 入口 |
| 上游代码 | `learning/`, `bundlesdf/`, `mycpp/`, `estimater.py`, `datareader.py`, `Utils.py` | 尽量保持接近 FoundationPose 上游 |
| 安装/构建 | `install_foundationpose_conda.sh`, `build_extensions_conda.sh`, `build_extensions_docker.sh`, `clean_foundationpose_env.sh` | 本地安装、编译和清理 |
| 文档 | `docs/` | 安装、使用、数据格式、CLI、维护说明 |
| 配置示例 | `configs/kfs_auto_annotate.example.yaml` | 推荐默认参数示例 |

原版 FoundationPose README 保留在 [docs/FOUNDATIONPOSE_ORIGINAL_README.md](docs/FOUNDATIONPOSE_ORIGINAL_README.md)。

## 快速开始

### 1. 安装环境

推荐环境：Ubuntu/Linux + NVIDIA GPU + NVIDIA 驱动 + Miniconda/Anaconda。

```bash
bash install_foundationpose_conda.sh
conda activate foundationpose
```

更多安装说明见 [docs/INSTALL.md](docs/INSTALL.md)。

### 2. 准备或录制 RGB-D 数据

如果还没有数据集，使用 RealSense 录制：

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset
```

录制窗口：

- `s`：开始/暂停录制
- `q`：退出并保存

如果已经有数据集，它应满足：

```text
datasets/my_d455_dataset/
  rgb/000000.png
  depth/000000.png
  cam_K.txt
```

详细格式见 [docs/DATASET_FORMAT.md](docs/DATASET_FORMAT.md)。

### 3. 一键交互式自动标注（推荐）

```bash
python kfs_auto_annotate.py
```

或显式指定参数：

```bash
python kfs_auto_annotate.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --output-dir segmentation_dataset_delivery \
  --class-id 8 \
  --debug-dir runs/my_d455_dataset/debug
```

流程会自动引导完成：

1. 检查 RGB-D 数据集结构。
2. 绘制或复用第一帧 mask。
3. 调用 FoundationPose 生成每帧 `ob_in_cam/*.txt` 位姿。
4. 自动生成 YOLO-Seg `images/` 和 `labels/`。
5. 询问是否清理可选调试文件。

完整使用说明见 [docs/USAGE.md](docs/USAGE.md)，参数说明见 [docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)。

## 手动分阶段流程

### 第一阶段：RGB-D 录制

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset
```

追加录制：

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset --resume
```

清空后重录：

```bash
python kfs_record_rgbd.py --dataset-dir datasets/my_d455_dataset --overwrite
```

### 第二阶段：第一帧 mask

```bash
python kfs_draw_first_frame_mask.py --dataset-dir datasets/my_d455_dataset --overwrite
```

窗口操作：

- 鼠标左键：添加轮廓点
- 鼠标右键或 `u`：撤销上一个点
- `r`：清空重画
- `Enter`：保存 mask
- `q` 或 `Esc`：退出不保存

### 第三阶段：FoundationPose 追踪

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

### 第四阶段：生成 YOLO-Seg 标签

```bash
python kfs_generate_yolo_seg_labels.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --pose-dir runs/my_d455_dataset/debug/ob_in_cam \
  --output-dir segmentation_dataset_delivery \
  --class-id 8
```

最终输出：

```text
segmentation_dataset_delivery/
  images/
  labels/
  vis_check/
```

## 清理与生成物边界

一般不应提交这些本地生成物：

- `datasets/`
- `runs/`
- `debug/`
- `segmentation_dataset_delivery*/`
- `weights/`
- `demo_data/`
- 编译产物和 `.so` 文件

环境和编译产物清理：

```bash
bash clean_foundationpose_env.sh
```

注意：`clean_foundationpose_env.sh` 用于删除 Conda 环境和本地编译产物，不会清理数据集。

## 维护说明

- 维护者指南：[docs/MAINTAINING.md](docs/MAINTAINING.md)
- 上游关系说明：[docs/UPSTREAM_FOUNDATIONPOSE.md](docs/UPSTREAM_FOUNDATIONPOSE.md)
- 数据格式：[docs/DATASET_FORMAT.md](docs/DATASET_FORMAT.md)
- CLI 参考：[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)

提交前建议运行：

```bash
python -m py_compile kfs_record_rgbd.py kfs_auto_annotate.py kfs_draw_first_frame_mask.py kfs_generate_yolo_seg_labels.py
python kfs_record_rgbd.py --help
python kfs_auto_annotate.py --help
python kfs_draw_first_frame_mask.py --help
python kfs_generate_yolo_seg_labels.py --help
```
