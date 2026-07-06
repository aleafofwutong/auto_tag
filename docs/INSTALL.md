# 安装指南

## 推荐环境

- Ubuntu/Linux
- NVIDIA GPU 和可用驱动
- Miniconda 或 Anaconda
- Python 3.9
- PyTorch 2.0.0 + CUDA 11.8 wheel

## 一键安装

```bash
bash install_foundationpose_conda.sh
conda activate foundationpose
```

安装脚本会：

1. 创建或复用 `foundationpose` Conda 环境。
2. 安装兼容的 pip/setuptools/wheel。
3. 安装 `requirements.txt`。
4. 安装 NVDiffRast、Kaolin、PyTorch3D。
5. 调用 `build_extensions_conda.sh` 编译本地扩展。

## 可配置环境变量

```bash
ENV_NAME=foundationpose bash install_foundationpose_conda.sh
INSTALL_KAOLIN=0 bash install_foundationpose_conda.sh
NVDIFFRAST_SOURCE=./third_party/nvdiffrast bash install_foundationpose_conda.sh
```

默认 NVDiffRast 源为 SSH：

```bash
git+ssh://git@github.com/NVlabs/nvdiffrast.git
```

如果 GitHub SSH 可用，直接运行安装脚本即可。如果要使用本地源码：

```bash
mkdir -p third_party
git clone git@github.com:NVlabs/nvdiffrast.git third_party/nvdiffrast
NVDIFFRAST_SOURCE=./third_party/nvdiffrast bash install_foundationpose_conda.sh
```

## 常见问题

### `visdom` 报 `pkg_resources`

```text
ModuleNotFoundError: No module named 'pkg_resources'
ERROR: Failed to build 'visdom'
```

修复：

```bash
conda activate foundationpose
python -m pip install "setuptools<70" wheel
python -m pip install --no-build-isolation visdom==0.2.4
python -m pip install -r requirements.txt
```

### NVDiffRast 要求 `--no-build-isolation`

```text
ERROR! Cannot compile nvdiffrast CUDA extension.
```

修复：

```bash
conda activate foundationpose
python -c "import torch; print(torch.__version__, torch.version.cuda)"
python -m pip install --quiet --no-cache-dir --no-build-isolation git+ssh://git@github.com/NVlabs/nvdiffrast.git
```

### `build_extensions_docker.sh` 和 `build_extensions_conda.sh` 的区别

- `build_extensions_conda.sh`：本地 Conda 环境使用。
- `build_extensions_docker.sh`：Docker 容器内使用，可能假设 `/kaolin` 存在。

本地安装请使用：

```bash
bash build_extensions_conda.sh
```
