#!/usr/bin/env bash
# Download PharmVar star-allele definitions.
#
# IMPORTANT (checked 2026-12-01): the PharmVar REST API at
# https://www.pharmvar.org/api-service/ now returns HTTP 401 without an API key.
# Keys are free but need a PharmVar account (Account Settings page).
# The per-gene download endpoint below still works WITHOUT a key, so that is
# the route this script uses. If it stops working, register for a key and set
# PHARMVAR_API_KEY in the environment.
#
# PharmVar is the naming authority for star alleles. PharmCAT bundles a
# snapshot of it, so for a run you use PharmCAT's copy; this download is for
# auditing what PharmCAT's snapshot contains and for genes PharmCAT omits
# (notably CYP2A6).
#
# Usage: bash pgx/download/04_download_pharmvar.sh [gene ...]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

OUT="${PGX_REFS}/pharmvar"
mkdir -p "${OUT}"

GENES=("$@")
if [[ ${#GENES[@]} -eq 0 ]]; then
  GENES=(CYP2A6 CYP2B6 CYP2C19 CYP2C9 CYP2D6 CYP3A4 CYP3A5 CYP4F2 DPYD NAT2 NUDT15 SLCO1B1 TPMT UGT1A1)
fi

pgx_log "Downloading PharmVar definitions for ${#GENES[@]} genes"
for g in "${GENES[@]}"; do
  url="https://www.pharmvar.org/get-download-file?name=${g}&refSeq=ALL&fileType=zip&version=current"
  pgx_log "  ${g}"
  if curl -fsSL --retry 3 --retry-delay 5 -o "${OUT}/${g}.zip" "${url}"; then
    # A key-protected or error response is small JSON, not a zip. Reject it.
    if ! unzip -tq "${OUT}/${g}.zip" >/dev/null 2>&1; then
      pgx_log "  WARNING: ${g} did not return a valid zip. Response was:"
      head -c 300 "${OUT}/${g}.zip" >&2; echo >&2
      rm -f "${OUT}/${g}.zip"
    else
      mkdir -p "${OUT}/${g}" && unzip -oq "${OUT}/${g}.zip" -d "${OUT}/${g}"
    fi
  else
    pgx_log "  WARNING: ${g} download failed"
  fi
  sleep 2   # be polite
done

{
  printf 'gene\tzip_sha256\tsize_bytes\n'
  for z in "${OUT}"/*.zip; do
    [[ -s "$z" ]] || continue
    printf '%s\t%s\t%s\n' "$(basename "$z" .zip)" "$(sha256sum "$z" | cut -d' ' -f1)" "$(stat -c%s "$z")"
  done
} > "${OUT}/MANIFEST.tsv"
pgx_log "Done. ${OUT}/MANIFEST.tsv"
