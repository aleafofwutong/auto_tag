# 与上游 FoundationPose 的关系

本仓库基于 NVIDIA FoundationPose，并在其基础上增加了适用于 KFS 数据采集和 YOLO-Seg 自动标注的流程。

## 上游说明

原始 FoundationPose 说明保留在：

- `docs/FOUNDATIONPOSE_ORIGINAL_README.md`

主要上游目录包括：

- `learning/`
- `bundlesdf/`
- `mycpp/`
- `assets/`
- `docker/`
- `estimater.py`
- `datareader.py`
- `Utils.py`
- `run_demo.py`
- `run_linemod.py`
- `run_ycb_video.py`

这些文件和目录尽量保持接近上游，除非确实需要适配本项目流程。

## 本项目新增或重点维护的内容

- `kfs_auto_annotate.py`：一键交互式自动标注。
- `kfs_record_rgbd.py`：RealSense RGB-D 数据采集。
- `kfs_draw_first_frame_mask.py`：第一帧 mask 绘制。
- `kfs_generate_yolo_seg_labels.py`：由位姿和 mesh 生成 YOLO-Seg 标签。
- `install_foundationpose_conda.sh`：本地 Conda 安装流程。
- `clean_foundationpose_env.sh`：本地环境/构建产物清理。
- `README.md` 和 `docs/`：本 fork 的主要使用与维护文档。
- `configs/kfs_auto_annotate.example.yaml`：推荐配置示例。

## 合并上游更新时的注意事项

- 优先避免覆盖本项目的 KFS 入口脚本和文档。
- 上游更新 `run_demo.py` 时，注意保留本项目对 debug 输出目录的安全处理。
- 上游更新依赖时，重新核对 PyTorch、CUDA、Kaolin、PyTorch3D、NVDiffRast 的版本组合。
- 不要提交本地生成的 `weights/`、`demo_data/`、`debug/`、`runs/`、`datasets/`。
