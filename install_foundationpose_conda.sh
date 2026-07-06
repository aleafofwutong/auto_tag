#!/usr/bin/env bash
set -Eeuo pipefail

ENV_NAME="${ENV_NAME:-foundationpose}"
PYTHON_VERSION="${PYTHON_VERSION:-3.9}"
INSTALL_KAOLIN="${INSTALL_KAOLIN:-1}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

log() {
  printf '\n[%s] %s\n' "$(date '+%H:%M:%S')" "$*"
}

fail() {
  printf '\nERROR: %s\n' "$*" >&2
  exit 1
}

command -v conda >/dev/null 2>&1 || fail "conda not found. Please install Miniconda or Anaconda first, then rerun this script."

if [[ "$(uname -s)" != "Linux" ]]; then
  printf 'WARNING: this installer is intended for Linux/Ubuntu with NVIDIA CUDA support. Current platform: %s\n' "$(uname -s)"
fi

if ! command -v nvidia-smi >/dev/null 2>&1; then
  printf 'WARNING: nvidia-smi not found. FoundationPose normally requires an NVIDIA GPU and working driver.\n'
fi

log "Preparing conda environment: ${ENV_NAME} (Python ${PYTHON_VERSION})"
if conda env list | awk '{print $1}' | grep -qx "${ENV_NAME}"; then
  log "Conda environment ${ENV_NAME} already exists; reusing it."
else
  conda create -n "${ENV_NAME}" "python=${PYTHON_VERSION}" -y
fi

# shellcheck disable=SC1091
eval "$(conda shell.bash hook)"
conda activate "${ENV_NAME}"

if [[ "${PYTHON_VERSION}" != "3.9" ]]; then
  printf 'WARNING: PYTHON_VERSION=%s was requested, but this project is tested with Python 3.9.\n' "${PYTHON_VERSION}"
fi

log "Installing compatible Python build tools"
python -m pip install --upgrade "pip<25" wheel
python -m pip install "setuptools<70"

log "Installing visdom with the prepared setuptools/pkg_resources environment"
python -m pip install --no-build-isolation visdom==0.2.4

log "Installing Eigen 3.4.0 from conda-forge"
conda install -c conda-forge eigen=3.4.0 -y

log "Installing Python requirements"
python -m pip install -r requirements.txt

log "Installing NVDiffRast"
NVDIFFRAST_SOURCE="${NVDIFFRAST_SOURCE:-git+ssh://git@github.com/NVlabs/nvdiffrast.git}"
python -m pip install --quiet --no-cache-dir --no-build-isolation "${NVDIFFRAST_SOURCE}"

if [[ "${INSTALL_KAOLIN}" == "1" ]]; then
  log "Installing Kaolin 0.15.0 for PyTorch 2.0.0 CUDA 11.8"
  python -m pip install --quiet --no-cache-dir kaolin==0.15.0 \
    -f https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.0.0_cu118.html
else
  log "Skipping Kaolin because INSTALL_KAOLIN=${INSTALL_KAOLIN}"
fi

log "Installing PyTorch3D for Python 3.9 + CUDA 11.8 + PyTorch 2.0.0"
python -m pip install --quiet --no-index --no-cache-dir pytorch3d \
  -f https://dl.fbaipublicfiles.com/pytorch3d/packaging/wheels/py39_cu118_pyt200/download.html

PYBIND11_CMAKE_DIR="${CONDA_PREFIX}/lib/python3.9/site-packages/pybind11/share/cmake/pybind11"
if [[ ! -d "${PYBIND11_CMAKE_DIR}" ]]; then
  PYBIND11_CMAKE_DIR="$(python -m pybind11 --cmakedir)"
fi

export CMAKE_PREFIX_PATH="${PYBIND11_CMAKE_DIR}:${CONDA_PREFIX}:${CMAKE_PREFIX_PATH:-}"

log "Building local C++/CUDA extensions with build_extensions_conda.sh"
bash build_extensions_conda.sh

log "Running sanity checks"
python - <<'PY'
import sys
import torch
import pybind11

print("Python:", sys.version.replace("\n", " "))
print("Torch:", torch.__version__, "CUDA:", torch.version.cuda, "CUDA available:", torch.cuda.is_available())
print("pybind11:", pybind11.__version__)
PY

log "Install finished. Activate the environment with: conda activate ${ENV_NAME}"
