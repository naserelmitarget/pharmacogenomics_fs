#!/usr/bin/env bash
# Run the PGx pipeline over many samples in parallel and collate the results.
#
# Usage:
#   bash pgx/run/run_batch.sh -m samples.tsv -o outdir [-j 8] [-r GRCh38.fa]
#
# The manifest is a TSV with a header and at least these columns:
#   sample_id    path                       type
#   HG03683      /data/HG03683.g.vcf.gz     gvcf
#   NA12878      /data/NA12878.vcf.gz       vcf
# Optional extra columns are carried through to the summary: population,
# superpop, sex, and outside_calls (path to a <sample>.outside.tsv).
#
# `type` is gvcf or vcf. A gvcf is expanded by prepare_gvcf.sh first, which
# needs -r/--ref.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

MANIFEST=""; OUTDIR=""; JOBS="${MAX_PARALLEL_SAMPLES}"; REF=""; PER_JOB_THREADS=4
while [[ $# -gt 0 ]]; do
  case "$1" in
    -m|--manifest) MANIFEST="$2"; shift 2 ;;
    -o|--outdir)   OUTDIR="$2"; shift 2 ;;
    -j|--jobs)     JOBS="$2"; shift 2 ;;
    -r|--ref)      REF="$2"; shift 2 ;;
    -t|--threads-per-job) PER_JOB_THREADS="$2"; shift 2 ;;
    -h|--help)     sed -n '2,20p' "$0"; exit 0 ;;
    *) pgx_die "unknown option: $1" ;;
  esac
done
[[ -s "${MANIFEST}" ]] || pgx_die "missing -m/--manifest"
[[ -n "${OUTDIR}"   ]] || pgx_die "missing -o/--outdir"
mkdir -p "${OUTDIR}"; OUTDIR="$(cd "${OUTDIR}" && pwd)"
mkdir -p "${OUTDIR}/samples" "${OUTDIR}/logs" "${OUTDIR}/prepared"

pgx_log "Batch run: $(($(wc -l < "${MANIFEST}") - 1)) samples, ${JOBS} at a time, ${PER_JOB_THREADS} threads each"

# One sample. Runs in a subshell so a failure never kills the batch.
run_one() {
  local sid="$1" path="$2" type="$3" outside="$4"
  local log="${OUTDIR}/logs/${sid}.log"
  local sout="${OUTDIR}/samples/${sid}"
  {
    echo "=== ${sid} start $(date -Is) ==="
    local input="${path}"
    if [[ "${type}" == "gvcf" ]]; then
      [[ -s "${REF}" ]] || { echo "FAIL: gvcf needs --ref"; exit 1; }
      input="${OUTDIR}/prepared/${sid}.pgx.vcf.gz"
      bash "${SCRIPT_DIR}/prepare_gvcf.sh" -i "${path}" -r "${REF}" -o "${input}" \
           --threads "${PER_JOB_THREADS}" || { echo "FAIL: prepare_gvcf"; exit 1; }
    fi
    local args=(-i "${input}" -o "${sout}" --threads "${PER_JOB_THREADS}")
    [[ -n "${outside}" && -s "${outside}" ]] && args+=(--outside "${outside}")
    bash "${SCRIPT_DIR}/run_pgx_from_vcf.sh" "${args[@]}" || { echo "FAIL: run_pgx_from_vcf"; exit 1; }
    echo "=== ${sid} done $(date -Is) ==="
  } > "${log}" 2>&1
  if grep -q "^FAIL:" "${log}"; then
    printf '%s\tFAILED\n' "${sid}" >> "${OUTDIR}/status.tsv"
    pgx_log "  ${sid}: FAILED (see ${log})"
  else
    printf '%s\tOK\n'     "${sid}" >> "${OUTDIR}/status.tsv"
    pgx_log "  ${sid}: ok"
  fi
  # Prepared VCFs are large and reproducible; drop them to save disk.
  rm -f "${OUTDIR}/prepared/${sid}.pgx.vcf.gz" "${OUTDIR}/prepared/${sid}.pgx.vcf.gz.csi"
}
export -f run_one pgx_log
export OUTDIR SCRIPT_DIR REF PER_JOB_THREADS

: > "${OUTDIR}/status.tsv"
# Read the manifest by column NAME, so column order does not matter.
python3 - "${MANIFEST}" > "${OUTDIR}/.jobs.tsv" <<'PY'
import sys, csv
with open(sys.argv[1]) as fh:
    rd = csv.DictReader(fh, delimiter='\t')
    for r in rd:
        sid = (r.get('sample_id') or '').strip()
        path = (r.get('path') or '').strip()
        typ = (r.get('type') or 'vcf').strip().lower()
        out = (r.get('outside_calls') or '').strip()
        if sid and path:
            print(f"{sid}\t{path}\t{typ}\t{out}")
PY

N=$(wc -l < "${OUTDIR}/.jobs.tsv")
pgx_log "Dispatching ${N} jobs"
# xargs gives bounded parallelism without a dependency on GNU parallel.
tr '\t' '\037' < "${OUTDIR}/.jobs.tsv" \
  | xargs -P "${JOBS}" -I{} bash -c 'IFS=$'"'"'\037'"'"' read -r s p t o <<< "{}"; run_one "$s" "$p" "$t" "$o"'

pgx_log "Collating"
python3 "${SCRIPT_DIR}/../lib/collate_batch.py" \
  --batch-dir "${OUTDIR}" --manifest "${MANIFEST}" --out-prefix "${OUTDIR}/cohort"

OK=$(grep -c $'\tOK$'     "${OUTDIR}/status.tsv" || true)
BAD=$(grep -c $'\tFAILED$' "${OUTDIR}/status.tsv" || true)
pgx_log "Batch finished: ${OK} ok, ${BAD} failed. Results in ${OUTDIR}"
