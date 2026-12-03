#!/usr/bin/env bash
# Download the ClinPGx (formerly PharmGKB) bulk data files and unpack them.
#
# Route: the documented bulk-download API. No scraping is needed or used.
#   https://api.clinpgx.org/v1/download/file/data/<name>.zip  -> redirects to s3.pgkb.org
#
# Licence: ClinPGx bulk data is CC BY-SA 4.0. Attribution is required, changes
# must be stated, and ShareAlike applies to anything you redistribute.
# The files may not be sold. Keep the LICENSE.txt that ships inside each zip.
#
# Usage: bash pgx/download/01_download_clinpgx.sh [outdir]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

RAW_DIR="${1:-${PGX_ROOT}/ClinPGX}"
EXTRACT_DIR="${PGX_WORK}/clinpgx"
BASE="https://api.clinpgx.org/v1/download/file/data"
mkdir -p "${RAW_DIR}" "${EXTRACT_DIR}"

# The bulk files. 'genes' and 'drugs' are vocabularies; 'summaryAnnotations'
# (clinical annotations) and 'variantAnnotations' carry the evidence levels;
# 'guidelineAnnotations.json' carries CPIC/DPWG recommendations.
FILES=(
  variants                                # variant vocabulary + rsID synonyms
  genes                                   # gene vocabulary + GRCh38 coordinates
  drugs                                   # drug vocabulary + ATC + CPIC top level
  chemicals                               # superset of drugs
  phenotypes                              # phenotype vocabulary
  relationships                           # gene/drug/variant/phenotype edges
  clinicalVariants                        # curated clinical variants
  summaryAnnotations                      # clinical annotations with levels 1A-4
  variantAnnotations                      # var_drug_ann / var_pheno_ann / var_fa_ann
  automated_annotations                   # text-mined annotations
  drugLabels                              # FDA/EMA/other label annotations
  guidelineAnnotations.json               # CPIC, DPWG and other guidelines
  pathways.json                           # pathway diagrams
  pharmgkb_haplotype_frequencies_UKBB     # star-allele frequencies, UK Biobank
  pharmgkb_haplotype_frequencies_AllOfUs  # star-allele frequencies, All of Us
)

pgx_log "Downloading ${#FILES[@]} ClinPGx bulk files to ${RAW_DIR}"
for f in "${FILES[@]}"; do
  out="${RAW_DIR}/${f}.zip"
  pgx_log "  ${f}.zip"
  # -z: only re-download if the remote copy is newer than the local one.
  curl -fsSL --retry 3 --retry-delay 5 -o "${out}" -z "${out}" "${BASE}/${f}.zip" \
    || pgx_log "  WARNING: ${f}.zip failed; continuing"
  sleep 1   # be polite to the server
done

# cpic-genes-drugs.tsv is served from the ClinPGx site, not the data API.
curl -fsSL --retry 3 -o "${RAW_DIR}/cpic-genes-drugs.tsv" \
  "https://api.clinpgx.org/v1/download/file/attachment/cpic-genes-drugs.tsv" \
  || pgx_log "  WARNING: cpic-genes-drugs.tsv failed (also obtainable from the CPIC API, see 03_download_cpic.sh)"

pgx_log "Unpacking into ${EXTRACT_DIR}"
for z in "${RAW_DIR}"/*.zip; do
  [[ -s "$z" ]] || continue
  name="$(basename "$z" .zip)"
  mkdir -p "${EXTRACT_DIR}/${name}"
  unzip -oq "$z" -d "${EXTRACT_DIR}/${name}" || pgx_log "  WARNING: could not unpack $z"
done
[[ -s "${RAW_DIR}/cpic-genes-drugs.tsv" ]] && cp -f "${RAW_DIR}/cpic-genes-drugs.tsv" "${EXTRACT_DIR}/"

# Record exactly what was downloaded. This manifest is the version of record.
MAN="${EXTRACT_DIR}/MANIFEST.tsv"
{
  printf 'file\tsize_bytes\tsha256\tdownloaded_utc\n'
  for z in "${RAW_DIR}"/*.zip "${RAW_DIR}"/cpic-genes-drugs.tsv; do
    [[ -s "$z" ]] || continue
    printf '%s\t%s\t%s\t%s\n' "$(basename "$z")" "$(stat -c%s "$z")" \
      "$(sha256sum "$z" | cut -d' ' -f1)" "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
  done
} > "${MAN}"

# The CREATED_*.txt files inside the zips give the ClinPGx release date.
pgx_log "ClinPGx release dates found:"
find "${EXTRACT_DIR}" -name 'CREATED_*.txt' -printf '  %f\n' 2>/dev/null | sort -u | head
pgx_log "Done. Manifest: ${MAN}"
