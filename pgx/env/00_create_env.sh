#!/usr/bin/env bash
# Create the core PGx conda environment as a self-contained prefix inside the
# project. Nothing is installed into a shared conda root, and nothing outside
# this project is modified.
#
# Usage: bash pgx/env/00_create_env.sh [--force]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

FORCE=0
[[ "${1:-}" == "--force" ]] && FORCE=1

[[ -x "${MAMBA_BIN}" ]] || pgx_die "mamba not found at ${MAMBA_BIN}. Set CONDA_ROOT."

if [[ -d "${PGX_ENV}" && ${FORCE} -eq 0 ]]; then
  pgx_log "Environment already exists at ${PGX_ENV}. Use --force to rebuild."
else
  [[ ${FORCE} -eq 1 && -d "${PGX_ENV}" ]] && { pgx_log "Removing ${PGX_ENV}"; rm -rf "${PGX_ENV}"; }
  pgx_log "Creating environment at ${PGX_ENV} (aarch64, conda-forge + bioconda)"
  "${MAMBA_BIN}" create -p "${PGX_ENV}" -y \
    -c conda-forge -c bioconda \
    "python=3.11" \
    "bcftools>=1.24" "samtools>=1.24" "htslib>=1.24" \
    "openjdk>=17" \
    "whatshap>=2.0" \
    "pandas" "pysam" "pyyaml" "requests" \
    "python-duckdb" "matplotlib" "python-pptx"
fi

pgx_log "Writing lock file"
"${MAMBA_BIN}" list -p "${PGX_ENV}" --explicit > "${SCRIPT_DIR}/environment.lock.txt" 2>/dev/null \
  || "${MAMBA_BIN}" list -p "${PGX_ENV}" > "${SCRIPT_DIR}/environment.lock.txt"

pgx_log "Done. Activate with:  export PATH=${PGX_ENV}/bin:\$PATH"
pgx_log "Next: bash pgx/env/01_pull_containers.sh"
