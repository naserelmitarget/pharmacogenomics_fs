#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Central configuration for the PGx service scripts.
# Every script sources this file. Edit here, not in the scripts.
# ---------------------------------------------------------------------------

# --- Project layout --------------------------------------------------------
# Project root: this file lives in <root>/pgx/config/, so go up two levels.
# Override with PGX_ROOT if you keep the code and the data apart.
PGX_ROOT="${PGX_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
PGX_CODE="${PGX_ROOT}/pgx"
PGX_ENVS="${PGX_CODE}/envs"
PGX_ENV="${PGX_ENVS}/pgx"               # conda prefix env created by env/00_create_env.sh
PGX_REFS="${PGX_ROOT}/work/refs"        # downloaded reference data
PGX_WORK="${PGX_ROOT}/work"             # scratch + extracted databases
PGX_OUT="${PGX_ROOT}/work/out"          # per-sample results
PGX_LOGS="${PGX_ROOT}/work/logs"

# --- Conda -----------------------------------------------------------------
# The conda/mamba installation used to BUILD the env. Not the env itself.
# Where conda/mamba lives. Detected from PATH; override with CONDA_ROOT.
CONDA_ROOT="${CONDA_ROOT:-$(conda info --base 2>/dev/null || echo "${HOME}/miniforge3")}"
MAMBA_BIN="${CONDA_ROOT}/bin/mamba"

# --- Pinned versions (the version of record for every run) -----------------
PHARMCAT_VERSION="3.4.0"
PHARMCAT_IMAGE="pgkb/pharmcat:${PHARMCAT_VERSION}"
CLINPGX_RELEASE="2026-11-05"            # date stamp of the ClinPGx bulk download in use
GENOME_BUILD="GRCh38"                   # PharmCAT accepts GRCh38 only. No liftover.

# --- Container runtime -----------------------------------------------------
# This host's docker bridge network is broken, and PharmCAT needs no network,
# so every container runs with --network none. Remove only if you know better.
DOCKER_BIN="${DOCKER_BIN:-docker}"
DOCKER_COMMON_ARGS="--rm --network none"

# --- Compute ---------------------------------------------------------------
# Kunpeng 920 aarch64, 192 physical cores. Leave headroom for other users.
THREADS="${THREADS:-16}"
MAX_PARALLEL_SAMPLES="${MAX_PARALLEL_SAMPLES:-8}"

# --- Quality gates ---------------------------------------------------------
# Genotypes below these are set to ./. (no-call) before PharmCAT sees them.
# Rationale: PharmCAT ignores QUAL and FILTER entirely, so the filtering has
# to happen upstream or low-confidence calls become confident star alleles.
MIN_DP=20
MIN_GQ=20

# --- Safety ----------------------------------------------------------------
# PharmCAT preprocessor flags that turn missing positions into reference calls.
# They must never be enabled: on WES they would convert an uncaptured
# CYP2C19*17 or VKORC1 site into a confident normal-metaboliser call.
FORBID_MISSING_TO_REF=1

# --- Derived ---------------------------------------------------------------
export PATH="${PGX_ENV}/bin:${PATH}"

pgx_log()  { printf '[%s] %s\n' "$(date +'%Y-%m-%d %H:%M:%S')" "$*" >&2; }
pgx_die()  { printf '[%s] ERROR: %s\n' "$(date +'%Y-%m-%d %H:%M:%S')" "$*" >&2; exit 1; }

pgx_need() {
  # pgx_need <command> [friendly name]
  command -v "$1" >/dev/null 2>&1 || pgx_die "required tool not found: ${2:-$1}"
}

mkdir -p "${PGX_REFS}" "${PGX_OUT}" "${PGX_LOGS}" 2>/dev/null || true
