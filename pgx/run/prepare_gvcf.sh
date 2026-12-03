#!/usr/bin/env bash
# Convert a gVCF into a VCF that PharmCAT can actually use.
#
# WHY THIS IS NEEDED
#   PharmCAT requires a genotype at EVERY allele-defining position, including
#   homozygous-reference ones. A position absent from the VCF is treated as a
#   no-call, not as reference, so a plain variants-only VCF makes most genes
#   uncallable. A gVCF already carries that information, but inside reference
#   blocks (one record with an END tag covering many bases), which PharmCAT
#   does not read. The preprocessor's -G flag only silences the gVCF check; it
#   does not expand the blocks.
#
#   This script expands the blocks into per-base records, so a position inside
#   a confidently-covered reference block becomes an explicit 0/0 and a
#   position in no block stays missing. That distinction is the whole point:
#   genuinely uncovered positions must remain missing.
#
# Usage:
#   bash pgx/run/prepare_gvcf.sh -i sample.g.vcf.gz -r /path/GRCh38.fa -o out.vcf.gz
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

IN=""; REF=""; OUT=""; REGIONS=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    -i|--input)   IN="$2"; shift 2 ;;
    -r|--ref)     REF="$2"; shift 2 ;;
    -o|--output)  OUT="$2"; shift 2 ;;
    -R|--regions) REGIONS="$2"; shift 2 ;;
    --threads)    THREADS="$2"; shift 2 ;;
    -h|--help)    sed -n '2,20p' "$0"; exit 0 ;;
    *) pgx_die "unknown option: $1" ;;
  esac
done
[[ -s "${IN}"  ]] || pgx_die "missing or empty -i/--input"
[[ -n "${OUT}" ]] || pgx_die "missing -o/--output"
[[ -s "${REF}" ]] || pgx_die "missing -r/--ref (an indexed GRCh38 FASTA)"
[[ -s "${REF}.fai" ]] || pgx_die "reference is not indexed: ${REF}.fai not found. Run samtools faidx."
pgx_need bcftools

# Default to the PharmCAT regions: expanding the whole genome would be absurd.
if [[ -z "${REGIONS}" ]]; then
  for cand in "${PGX_REFS}/pharmcat-${PHARMCAT_VERSION}/pharmcat_regions.bed" \
              "${PGX_ROOT}/PharmCAT/pharmcat_regions.bed"; do
    [[ -s "${cand}" ]] && { REGIONS="${cand}"; break; }
  done
fi
[[ -s "${REGIONS}" ]] || pgx_die "no regions BED found; pass -R explicitly"

TMPD="$(mktemp -d)"; trap 'rm -rf "${TMPD}"' EXIT
pgx_log "Subsetting gVCF to $(wc -l < "${REGIONS}") PGx regions"
bcftools view --threads "${THREADS}" -R "${REGIONS}" -Oz -o "${TMPD}/sub.vcf.gz" "${IN}"
bcftools index -f --threads "${THREADS}" "${TMPD}/sub.vcf.gz"
pgx_log "  records in regions: $(bcftools index -n "${TMPD}/sub.vcf.gz")"

pgx_log "Expanding reference blocks (gvcf2vcf)"
bcftools convert --gvcf2vcf -f "${REF}" "${TMPD}/sub.vcf.gz" -Oz -o "${TMPD}/exp.vcf.gz"
bcftools index -f --threads "${THREADS}" "${TMPD}/exp.vcf.gz"
pgx_log "  records after expansion: $(bcftools index -n "${TMPD}/exp.vcf.gz")"

# Drop the <NON_REF> / <*> placeholder ALT alleles that gVCFs carry. PharmCAT
# has no use for them and they confuse allele matching.
pgx_log "Trimming <NON_REF> placeholder alleles"
bcftools view --threads "${THREADS}" -Ou "${TMPD}/exp.vcf.gz" \
  | bcftools annotate --threads "${THREADS}" -Ou -x 'INFO/END' \
  | bcftools view --threads "${THREADS}" --trim-alt-alleles -Oz -o "${OUT}"
bcftools index -f --threads "${THREADS}" "${OUT}"

# PharmCAT detects a gVCF from the ##GVCFBlock header lines as well as from
# the records, and aborts. The blocks are gone by this point, so the header
# lines are stale and must go too, or the output is rejected as a gVCF.
pgx_log "Stripping stale gVCF header lines"
bcftools view -h "${OUT}" | grep -vE '^##(GVCFBlock|ALT=<ID=NON_REF)' > "${TMPD}/hdr.txt"
bcftools reheader -h "${TMPD}/hdr.txt" -o "${TMPD}/reheaded.vcf.gz" "${OUT}"
mv -f "${TMPD}/reheaded.vcf.gz" "${OUT}"
bcftools index -f --threads "${THREADS}" "${OUT}"

pgx_log "Wrote ${OUT} ($(bcftools index -n "${OUT}") records)"
NONREF_LEFT="$(bcftools view -H "${OUT}" | grep -c 'NON_REF' || true)"
pgx_log "  records still mentioning NON_REF: ${NONREF_LEFT}"
