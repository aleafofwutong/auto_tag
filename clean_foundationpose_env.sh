#!/usr/bin/env bash
set -Eeuo pipefail

ENV_NAME="${ENV_NAME:-foundationpose}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

printf 'This will remove the conda environment "%s" and local build artifacts.\n' "${ENV_NAME}"
printf 'Project root: %s\n' "${ROOT_DIR}"
printf 'Press Ctrl+C within 5 seconds to cancel...\n'
sleep 5

if command -v conda >/dev/null 2>&1; then
  # Make conda activation/deactivation available in non-interactive shells.
  eval "$(conda shell.bash hook)"

  # Deactivate if the target environment is currently active.
  if [[ "${CONDA_DEFAULT_ENV:-}" == "${ENV_NAME}" ]]; then
    conda deactivate
  fi

  if conda env list | awk '{print $1}' | grep -qx "${ENV_NAME}"; then
    printf '\nRemoving conda environment: %s\n' "${ENV_NAME}"
    conda env remove -n "${ENV_NAME}" -y
  else
    printf '\nConda environment not found, skipping: %s\n' "${ENV_NAME}"
  fi

  printf '\nCleaning conda package/cache files.\n'
  conda clean -a -y
else
  printf '\nWARNING: conda not found. Skipping conda environment removal.\n'
fi

printf '\nRemoving local build artifacts.\n'
rm -rf "${ROOT_DIR}/mycpp/build"
rm -rf "${ROOT_DIR}/bundlesdf/mycuda/build"
rm -rf "${ROOT_DIR}/bundlesdf/mycuda"/*.egg-info
rm -f "${ROOT_DIR}/bundlesdf/mycuda"/*.so

printf '\nDelete finished.\n'
