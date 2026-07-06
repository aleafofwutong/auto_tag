# 维护指南

## 代码边界

本仓库包含两类代码：

1. 上游 FoundationPose / BundleSDF 代码。
2. 本项目新增的 KFS 自动标注流程。

维护原则：

- 尽量不要大规模移动或重写上游代码。
- KFS 新逻辑优先放在清晰的入口脚本或未来的 `kfs_autoannotator/` 包中。
- 修改命令行参数后，同步更新 `README.md` 和 `docs/CLI_REFERENCE.md`。
- 修改数据目录或输出目录后，同步更新 `docs/DATASET_FORMAT.md` 和 `.gitignore`。

## 关键入口

- `kfs_auto_annotate.py`：推荐一键标注入口。
- `kfs_record_rgbd.py`：RealSense RGB-D 录制。
- `kfs_draw_first_frame_mask.py`：第一帧 mask 标注。
- `run_demo.py`：FoundationPose tracking。
- `kfs_generate_yolo_seg_labels.py`：YOLO-Seg 标签生成。
- `install_foundationpose_conda.sh`：本地 Conda 安装。
- `build_extensions_conda.sh`：本地扩展编译。
- `clean_foundationpose_env.sh`：环境和编译产物清理。

## 不应提交的内容

- `datasets/`
- `runs/`
- `debug/`
- `segmentation_dataset_delivery*/`
- `weights/`
- `demo_data/`
- Python 缓存、C++/CUDA 编译产物、`.so` 文件
- 本地配置：`configs/*.local.yaml`

`kfs_model.obj` 是当前项目需要的 mesh，不要因为它是 `.obj` 后缀就统一忽略或删除。

## 提交前检查

```bash
python -m py_compile kfs_record_rgbd.py kfs_auto_annotate.py kfs_draw_first_frame_mask.py kfs_generate_yolo_seg_labels.py
python kfs_record_rgbd.py --help
python kfs_auto_annotate.py --help
python kfs_draw_first_frame_mask.py --help
python kfs_generate_yolo_seg_labels.py --help
```

如果有可用测试数据，可运行 dry-run：

```bash
python kfs_auto_annotate.py \
  --dataset-dir datasets/my_d455_dataset \
  --mesh-file kfs_model.obj \
  --output-dir segmentation_dataset_delivery \
  --class-id 8 \
  --dry-run
```

不要在没有用户确认时运行相机录制或 GPU-heavy tracking。

## 维护建议

后续如果继续重构，建议逐步新增：

```text
kfs_autoannotator/
  config.py
  dataset.py
  cleanup.py
  labels.py
  recording.py
```

先抽公共逻辑，再让根目录脚本作为兼容 wrapper，避免一次性移动上游文件导致 import 断裂。
