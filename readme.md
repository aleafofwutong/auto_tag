这是基于 FoundationPose 制作的适用于 RC 赛场标注 KFS 的自动化标注脚本。

使用方法如下：

## 0. 环境搭建（本地 Conda 推荐流程）

推荐环境：Ubuntu/Linux + NVIDIA 显卡 + 已安装 NVIDIA 驱动 + Miniconda/Anaconda。

本项目本地安装建议固定使用下面这套组合：

- Python 3.9
- PyTorch 2.0.0 + CUDA 11.8 wheel
- pybind11 2.12.0（由 `requirements.txt` 安装）
- Eigen 3.4.0（由 conda-forge 安装）

### 一键安装

在项目根目录运行：

```bash
bash install_foundationpose_conda.sh
```

安装完成后启用环境：

```bash
conda activate foundationpose
```

### 环境检查

```bash
python --version
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
python -c "import pybind11; print(pybind11.__version__)"
python -c "import mycpp; print('mycpp ok')"
```

正常情况下应看到 Python 3.9、torch 2.0.0+cu118、pybind11 2.12.0，并且 `mycpp` 可以导入。

### 重要避坑

- 不要用系统 Python 3.13 直接编译本项目，旧版系统 pybind11 会和 Python 3.13 不兼容。
- 本地 Conda 安装不要运行 `build_all.sh`。这个脚本是 Docker 环境用的，里面会访问 `/kaolin`。
- 本地 Conda 安装应使用 `build_all_conda.sh`，上面的一键安装脚本会自动调用它。
- 权重文件和官方 demo 数据仍需按 FoundationPose 原始说明单独下载准备，安装脚本不会自动下载这些大文件。

### 安装报错：`visdom` / `pkg_resources`

如果安装时出现：

```text
ModuleNotFoundError: No module named 'pkg_resources'
ERROR: Failed to build 'visdom'
```

这通常不是 CUDA、torch 或显卡问题，而是 `visdom` 的旧构建脚本依赖 `setuptools` 里的 `pkg_resources`。可以在 `foundationpose` 环境中运行：

```bash
conda activate foundationpose
python -m pip install "setuptools<70" wheel
python -m pip install --no-build-isolation visdom==0.2.4
python -m pip install -r requirements.txt
```

之后继续运行：

```bash
bash install_foundationpose_conda.sh
```

### 安装报错：NVDiffRast 要求 `--no-build-isolation`

如果安装 NVDiffRast 时出现：

```text
ERROR! Cannot compile nvdiffrast CUDA extension.
Please ensure that:
1. You have PyTorch installed
2. You run 'pip install' with --no-build-isolation flag
```

说明 pip 的隔离构建环境看不到当前 Conda 环境里的 PyTorch。手动修复命令是：

```bash
conda activate foundationpose
python -c "import torch; print(torch.__version__, torch.version.cuda)"
python -m pip install --quiet --no-cache-dir --no-build-isolation git+ssh://git@github.com/NVlabs/nvdiffrast.git
```

安装脚本已经改成默认带 `--no-build-isolation`。

### 安装报错：GitHub 连接超时

如果 HTTPS 方式出现：

```text
fatal: 无法访问 'https://github.com/NVlabs/nvdiffrast.git/'
Failed to connect to github.com port 443: 连接超时
```

这不是依赖版本问题，而是当前网络连不上 GitHub HTTPS。安装脚本默认已改用 SSH：`git+ssh://git@github.com/NVlabs/nvdiffrast.git`。如果你想先手动克隆到本地，也可以：

```bash
# 网络允许时手动克隆到项目旁边或任意目录
# 也可以用浏览器下载 zip 后解压
mkdir -p third_party
git clone git@github.com:NVlabs/nvdiffrast.git third_party/nvdiffrast

# 使用本地路径继续安装
NVDIFFRAST_SOURCE=./third_party/nvdiffrast bash install_foundationpose_conda.sh
```

如果你有 GitHub 镜像源，也可以这样覆盖安装源：

```bash
NVDIFFRAST_SOURCE='git+ssh://git@你的镜像地址/NVlabs/nvdiffrast.git' bash install_foundationpose_conda.sh
```

---

## 1. 一键交互式自动标注（推荐）

当你已经录好 RGB-D 数据，并且数据集目录里有下面这些文件后：

```text
my_d455_dataset/
  rgb/000000.png
  depth/000000.png
  cam_K.txt
```

运行：

```bash
conda activate foundationpose
python auto_annotate.py
```

脚本会交互式引导你完成：

1. 检查 RGB-D 数据集结构。
2. 在第一帧上手动画出目标 mask。
3. 调用 FoundationPose 追踪整段序列，生成 `ob_in_cam/*.txt` 位姿。
4. 根据 3D 模型和位姿自动生成 YOLO-Seg 的 `images/` 和 `labels/`。
5. 询问是否删除可选调试文件。

也可以一次性指定参数：

```bash
python auto_annotate.py \
  --dataset-dir my_d455_dataset \
  --mesh-file kfs_model.obj \
  --output-dir segmentation_dataset_delivery \
  --class-id 8 \
  --debug-dir runs/my_d455_dataset/debug
```

第一帧 mask 窗口操作：

- 鼠标左键：添加轮廓点
- 鼠标右键或 `u`：撤销上一个点
- `r`：清空重画
- `Enter`：保存 mask
- `q` 或 `Esc`：退出不保存

最终输出目录结构：

```text
segmentation_dataset_delivery/
  images/
  labels/
  vis_check/   # 检查用图片，可按提示清理
```

清理策略是保守的：脚本只会询问是否删除 `track_vis/`、`model_tf.obj`、`scene_complete.ply`、`vis_check/` 这类可选调试文件；不会自动删除原始 `rgb/`、`depth/`、`cam_K.txt`、第一帧 mask、位姿文件、最终图片和标签。

---

## 2. 手动分阶段流程（调试用）

### 第一阶段：片场录制 (数据采集)

确保你的 D455/D435 相机已连接，并且桌面上摆好了你的纸箱和标定好的环境。

**1. 启动录制脚本：**
```bash
python record.py
```
* **操作要领**：在弹出的双屏画面中，对准纸箱，按下键盘 `s` 键开始录制，围绕纸箱平滑移动。录制足够多角度后，按下 `q` 键保存并退出。
* **产出物**：`my_d455_dataset` 文件夹下的 `rgb` 和 `depth` 图片序列，以及 `cam_K.txt` 内参文件。

---

### 第二阶段：打下锚点 (第一帧抠图)

告诉 FoundationPose 你的纸箱在第一帧的哪里。

**2. 启动抠图脚本：**
```bash
python 第一帧图像处理.py --dataset-dir my_d455_dataset --overwrite
```
* **操作要领**：在弹出的 `000000.png` 窗口中，用鼠标沿着纸箱的边缘点一圈，形成一个闭合的多边形。点完后，果断按下 **回车键 (Enter)**。
* **产出物**：`my_d455_dataset/masks` 文件夹下的 `000000.png` 二值化掩膜。

---

### 第三阶段：算法引擎点火 (6D 追踪)

让 FoundationPose 接管画面，计算出每一帧完美的物理空间位姿。

**3. 启动追踪脚本：**
*(注意：运行前如果想保留上一次的成果，记得把之前的 `debug` 文件夹重命名备份)*
```bash
python run_demo.py --mesh_file kfs_model.obj --test_scene_dir my_d455_dataset
```
* **操作要领**：什么都不用做，坐和放宽，看着终端里的进度条滚动，欣赏实时弹出的绿色追踪框紧紧咬住纸箱。
* **产出物**：`debug/ob_in_cam/` 目录下的一大堆 `.txt` 姿态矩阵文件。

---

### 第四阶段：数据兵工厂 (生成分割标签)

把刚才算出来的 3D 姿态和 3D Mesh 模型，通过“光栅化”和“凸包截断”降维打击，变成完美的 2D 多边形掩膜。

**4. 启动自动标注脚本：**
```bash
python mesh_to_polygon.py --dataset-dir my_d455_dataset --mesh-file kfs_model.obj --pose-dir debug/ob_in_cam --output-dir segmentation_dataset_delivery --class-id 8
```
* **操作要领**：等脚本跑完即可。
* **产出物**：生成一个名为 `segmentation_dataset_delivery` 的文件夹。里面包含了归一化好的 YOLO-Seg 格式 `.txt` 标签和对应的图片。

---
