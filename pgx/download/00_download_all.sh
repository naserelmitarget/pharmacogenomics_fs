#!/usr/bin/env bash
# Fetch every reference dataset the service needs, in order.
#
# All routes are documented bulk downloads or public APIs. Nothing here
# scrapes a website. That is a deliberate choice, not only a courtesy:
#   * ClinPGx publishes a bulk download API, so scraping its pages would be
#     slower, more fragile and would breach its robots directives.
#   * CPIC publishes a PostgREST API over the same database its website uses.
#   * PharmVar publishes per-gene download files.
#   * gnomAD publishes a GraphQL API.
# Scraping would only become necessary for a source with no bulk or API route,
# and none of the sources this service depends on is in that position.
#
# Usage: bash pgx/download/00_download_all.sh [--skip-pharmvar] [--with-gnomad]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

SKIP_PHARMVAR=0; WITH_GNOMAD=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-pharmvar) SKIP_PHARMVAR=1; shift ;;
    --with-gnomad)   WITH_GNOMAD=1; shift ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) pgx_die "unknown option: $1" ;;
  esac
done

pgx_log "=== 1/5 ClinPGx bulk data ==="
bash "${SCRIPT_DIR}/01_download_clinpgx.sh"

pgx_log "=== 2/5 PharmCAT release artefacts ==="
bash "${SCRIPT_DIR}/02_download_pharmcat.sh"

pgx_log "=== 3/5 CPIC database (includes population frequencies) ==="
bash "${SCRIPT_DIR}/03_download_cpic.sh"

if [[ ${SKIP_PHARMVAR} -eq 0 ]]; then
  pgx_log "=== 4/5 PharmVar allele definitions ==="
  bash "${SCRIPT_DIR}/04_download_pharmvar.sh"
else
  pgx_log "=== 4/5 PharmVar skipped ==="
fi

if [[ ${WITH_GNOMAD} -eq 1 ]]; then
  pgx_log "=== 5/5 gnomAD per-ancestry frequencies (slow: one request per variant) ==="
  POS="${PGX_ROOT}/PharmCAT/pharmcat_positions.vcf"
  [[ -s "${POS}" ]] || POS="${PGX_REFS}/pharmcat-${PHARMCAT_VERSION}/pharmcat_positions.vcf"
  python3 "${SCRIPT_DIR}/05_fetch_gnomad_frequencies.py" \
    --from-vcf "${POS}" --out "${PGX_REFS}/gnomad_pgx_frequencies.csv" --sleep 1.5
else
  pgx_log "=== 5/5 gnomAD skipped (pass --with-gnomad to include it) ==="
fi

pgx_log "All downloads complete. Build the local database with:"
pgx_log "  python pgx/db/build_local_db.py --out work/pgx.duckdb"
