#!/usr/bin/env bash
# Download the PharmCAT release artefacts that sit outside the container:
# the allele-position VCF, the region BED and the preprocessor.
#
# You do NOT need these to run the service (the pinned container carries its
# own copies). They are useful for analysis: deciding which positions a capture
# kit covers, building force-calling intervals, and auditing what changed
# between releases.
#
# Usage: bash pgx/download/02_download_pharmcat.sh [version]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

VER="${1:-${PHARMCAT_VERSION}}"
OUT="${PGX_REFS}/pharmcat-${VER}"
BASE="https://github.com/PharmGKB/PharmCAT/releases/download/v${VER}"
mkdir -p "${OUT}"

FILES=(
  pharmcat_positions.vcf
  pharmcat_positions.vcf.bgz
  pharmcat_positions.vcf.bgz.csi
  pharmcat_positions.uniallelic.vcf.bgz
  pharmcat_positions.uniallelic.vcf.bgz.csi
  pharmcat_regions.bed
  pharmcat-${VER}-all.jar
  pharmcat-preprocessor-${VER}.tar.gz
)

pgx_log "Downloading PharmCAT ${VER} release files to ${OUT}"
for f in "${FILES[@]}"; do
  pgx_log "  ${f}"
  curl -fsSL --retry 3 --retry-delay 5 -o "${OUT}/${f}" "${BASE}/${f}" \
    || pgx_log "  WARNING: ${f} not available for v${VER}"
  sleep 1
done

# As an offline fallback, copy the positions files out of the pinned container.
if [[ ! -s "${OUT}/pharmcat_positions.vcf" ]] && command -v "${DOCKER_BIN}" >/dev/null 2>&1; then
  pgx_log "GitHub download failed; extracting positions from the container instead"
  "${DOCKER_BIN}" run ${DOCKER_COMMON_ARGS} -v "${OUT}:/out" "${PHARMCAT_IMAGE}" \
    sh -c 'cp /pharmcat/pharmcat_positions.vcf /pharmcat/pharmcat_regions.bed /out/' || true
fi

{
  printf 'file\tsize_bytes\tsha256\n'
  for f in "${OUT}"/*; do
    [[ -f "$f" ]] || continue
    printf '%s\t%s\t%s\n' "$(basename "$f")" "$(stat -c%s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)"
  done
} > "${OUT}/MANIFEST.tsv"
pgx_log "Done. ${OUT}/MANIFEST.tsv"
