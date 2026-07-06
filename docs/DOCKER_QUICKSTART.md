# Docker 启动流程

> 本文档是 Docker 路径的快速备忘。本地 Conda 环境优先参考 `docs/INSTALL.md`。

## 启动容器

在仓库根目录运行：

```bash
sudo systemctl start docker
xhost +local:docker
bash docker/run_container.sh
```

进入容器后，如果是第一次使用，需要在容器内编译扩展：

```bash
bash build_extensions_docker.sh
```

注意：`build_extensions_docker.sh` 是 Docker 专用脚本，可能假设 `/kaolin` 存在。本地 Conda 环境请使用：

```bash
bash build_extensions_conda.sh
```

## 容器内运行 demo

```bash
python run_demo.py
```

运行 KFS 数据集：

```bash
python run_demo.py --mesh_file kfs_model.obj --test_scene_dir datasets/my_d455_dataset
```
