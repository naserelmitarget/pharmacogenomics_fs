#!/usr/bin/env bash
# =============================================================================
# Run the PGx pipeline on one VCF and produce a PharmCAT report.
#
#   VCF ──► build check ──► subset to PGx regions ──► DP/GQ gate ──►
#       ──► PharmCAT preprocessor ──► Named Allele Matcher ──► Phenotyper
#       ──► Reporter ──► report + "not assessed" summary + provenance
#
# Usage:
#   bash pgx/run/run_pgx_from_vcf.sh -i sample.vcf.gz -o outdir [options]
#
# Options:
#   -i, --input FILE       input VCF, bgzipped or plain, GRCh38           (required)
#   -o, --outdir DIR       output directory                               (required)
#   -s, --sample ID        sample to extract from a multi-sample VCF
#       --gvcf             input is a gVCF (passes -G to the preprocessor)
#       --outside FILE     outside-call TSV (CYP2D6, HLA-A, HLA-B, MT-RNR1)
#       --min-dp N         no-call genotypes below this depth      (default ${MIN_DP})
#       --min-gq N         no-call genotypes below this GQ         (default ${MIN_GQ})
#       --no-qc-gate       skip the DP/GQ gate. Not recommended; see below.
#       --threads N        threads for bcftools                   (default ${THREADS})
#       --keep-intermediate
#
# WHY THE DP/GQ GATE EXISTS
#   PharmCAT does not interpret QUAL or FILTER at all: a variant that failed
#   your caller's filters is still used to call a star allele. Low-coverage
#   off-target reads in exome data can therefore produce a confident-looking
#   diplotype from a handful of reads. This script converts genotypes below
#   the thresholds into explicit no-calls BEFORE PharmCAT sees them, so they
#   are reported as missing rather than as a confident call.
#
# WHAT THIS SCRIPT WILL NOT DO
#   It never passes --missing-to-ref, --absent-to-ref or --unspecified-to-ref.
#   Those flags tell PharmCAT to treat a position your data never covered as
#   a confident reference call. On exome data that silently turns a CYP2C19*17
#   or VKORC1 carrier into a reported normal metaboliser. The guard below
#   refuses to run if anyone adds them.
# =============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

INPUT=""; OUTDIR=""; SAMPLE=""; IS_GVCF=0; OUTSIDE=""
QC_GATE=1; KEEP=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    -i|--input)   INPUT="$2"; shift 2 ;;
    -o|--outdir)  OUTDIR="$2"; shift 2 ;;
    -s|--sample)  SAMPLE="$2"; shift 2 ;;
    --gvcf)       IS_GVCF=1; shift ;;
    --outside)    OUTSIDE="$2"; shift 2 ;;
    --min-dp)     MIN_DP="$2"; shift 2 ;;
    --min-gq)     MIN_GQ="$2"; shift 2 ;;
    --no-qc-gate) QC_GATE=0; shift ;;
    --threads)    THREADS="$2"; shift 2 ;;
    --keep-intermediate) KEEP=1; shift ;;
    -0|--missing-to-ref|--absent-to-ref|--unspecified-to-ref)
      pgx_die "refusing to run: $1 converts uncovered positions into confident reference calls. See the header of this script." ;;
    -h|--help)    sed -n '2,45p' "$0"; exit 0 ;;
    *) pgx_die "unknown option: $1" ;;
  esac
done

[[ -n "${INPUT}"  ]] || pgx_die "missing -i/--input"
[[ -n "${OUTDIR}" ]] || pgx_die "missing -o/--outdir"
[[ -s "${INPUT}"  ]] || pgx_die "input not found or empty: ${INPUT}"

pgx_need bcftools; pgx_need bgzip; pgx_need tabix
command -v "${DOCKER_BIN}" >/dev/null 2>&1 || pgx_die "docker not found"
"${DOCKER_BIN}" image inspect "${PHARMCAT_IMAGE}" >/dev/null 2>&1 \
  || pgx_die "image ${PHARMCAT_IMAGE} not present. Run pgx/env/01_pull_containers.sh"

mkdir -p "${OUTDIR}"
OUTDIR="$(cd "${OUTDIR}" && pwd)"
TMP="${OUTDIR}/_tmp"; mkdir -p "${TMP}"
BASE="$(basename "${INPUT}")"; BASE="${BASE%.gz}"; BASE="${BASE%.vcf}"; BASE="${BASE%.g}"
[[ -n "${SAMPLE}" ]] && BASE="${SAMPLE}"
LOG="${OUTDIR}/${BASE}.pipeline.log"
: > "${LOG}"
log() { pgx_log "$*"; printf '[%s] %s\n' "$(date +'%F %T')" "$*" >> "${LOG}"; }

log "=== PGx run: ${BASE} ==="
log "input=${INPUT} gvcf=${IS_GVCF} qc_gate=${QC_GATE} min_dp=${MIN_DP} min_gq=${MIN_GQ}"

# ---------------------------------------------------------------------------
# 1. Genome build check. PharmCAT is GRCh38 only and liftover is discouraged.
# ---------------------------------------------------------------------------
HDR="$(bcftools view -h "${INPUT}" 2>/dev/null | head -200 || true)"
if grep -qiE 'GRCh37|hg19|b37' <<< "${HDR}"; then
  pgx_die "input header mentions GRCh37/hg19. PharmCAT accepts GRCh38 only and liftover is not a safe fix."
fi
if grep -qE '^##contig=<ID=chr' <<< "${HDR}"; then CHR_PREFIX=1; else CHR_PREFIX=0; fi
log "chr-prefixed contigs: ${CHR_PREFIX} (the preprocessor fixes this either way)"

# ---------------------------------------------------------------------------
# 2. Ensure bgzipped + indexed, and extract the sample if asked.
# ---------------------------------------------------------------------------
STAGED="${TMP}/${BASE}.staged.vcf.gz"
VIEW_ARGS=(--threads "${THREADS}" -Oz -o "${STAGED}")
[[ -n "${SAMPLE}" ]] && VIEW_ARGS+=(-s "${SAMPLE}")
log "Staging input"
bcftools view "${VIEW_ARGS[@]}" "${INPUT}" >> "${LOG}" 2>&1
bcftools index -f --threads "${THREADS}" "${STAGED}" >> "${LOG}" 2>&1

N_SAMPLES="$(bcftools query -l "${STAGED}" | wc -l)"
log "samples in staged VCF: ${N_SAMPLES}"
[[ "${N_SAMPLES}" -ge 1 ]] || pgx_die "no samples in ${INPUT}"

# ---------------------------------------------------------------------------
# 3. Subset to the PharmCAT regions. This is purely a speed step: the
#    preprocessor would discard everything else anyway. Padding keeps indels
#    at region edges intact.
# ---------------------------------------------------------------------------
REGIONS=""
for cand in "${PGX_REFS}/pharmcat-${PHARMCAT_VERSION}/pharmcat_regions.bed" \
            "${PGX_ROOT}/PharmCAT/pharmcat_regions.bed"; do
  [[ -s "${cand}" ]] && { REGIONS="${cand}"; break; }
done
if [[ -z "${REGIONS}" ]]; then
  log "extracting pharmcat_regions.bed from the container"
  "${DOCKER_BIN}" run ${DOCKER_COMMON_ARGS} -v "${TMP}:/out" "${PHARMCAT_IMAGE}" \
    sh -c 'cp /pharmcat/pharmcat_regions.bed /out/' >> "${LOG}" 2>&1 || true
  [[ -s "${TMP}/pharmcat_regions.bed" ]] && REGIONS="${TMP}/pharmcat_regions.bed"
fi

SUBSET="${TMP}/${BASE}.subset.vcf.gz"
if [[ -n "${REGIONS}" ]]; then
  # Match the input's contig naming to the BED's.
  BEDUSE="${REGIONS}"
  if [[ "${CHR_PREFIX}" -eq 0 ]]; then
    BEDUSE="${TMP}/regions.nochr.bed"; sed 's/^chr//' "${REGIONS}" > "${BEDUSE}"
  fi
  log "Subsetting to PharmCAT regions ($(wc -l < "${BEDUSE}") regions)"
  bcftools view --threads "${THREADS}" -R "${BEDUSE}" -Oz -o "${SUBSET}" "${STAGED}" >> "${LOG}" 2>&1
  bcftools index -f --threads "${THREADS}" "${SUBSET}" >> "${LOG}" 2>&1
else
  log "WARNING: no regions BED found; passing the whole VCF to PharmCAT (slower)"
  cp -f "${STAGED}" "${SUBSET}"; bcftools index -f "${SUBSET}" >> "${LOG}" 2>&1
fi
log "records after subsetting: $(bcftools index -n "${SUBSET}" 2>/dev/null || echo '?')"

# ---------------------------------------------------------------------------
# 4. Quality gate. Genotypes below the thresholds become ./. so that PharmCAT
#    treats them as missing rather than as confident calls.
# ---------------------------------------------------------------------------
GATED="${TMP}/${BASE}.gated.vcf.gz"
if [[ "${QC_GATE}" -eq 1 ]]; then
  FMT_FIELDS="$(bcftools view -h "${SUBSET}" | grep -oP '(?<=^##FORMAT=<ID=)[A-Za-z0-9_]+' | sort -u | tr '\n' ',')"
  EXPR=""
  [[ ",${FMT_FIELDS}" == *",DP,"* ]] && EXPR="FMT/DP<${MIN_DP}"
  if [[ ",${FMT_FIELDS}" == *",GQ,"* ]]; then
    [[ -n "${EXPR}" ]] && EXPR="${EXPR} || FMT/GQ<${MIN_GQ}" || EXPR="FMT/GQ<${MIN_GQ}"
  fi
  if [[ -n "${EXPR}" ]]; then
    log "QC gate: setting genotypes to ./. where ${EXPR}"
    BEFORE="$(bcftools query -f '[%GT\n]' "${SUBSET}" | grep -cvE '^\.[/|]\.$' || true)"
    bcftools +setGT "${SUBSET}" -Oz -o "${GATED}" -- -t q -n . -i "${EXPR}" >> "${LOG}" 2>&1
    bcftools index -f --threads "${THREADS}" "${GATED}" >> "${LOG}" 2>&1
    AFTER="$(bcftools query -f '[%GT\n]' "${GATED}" | grep -cvE '^\.[/|]\.$' || true)"
    log "genotypes called before gate: ${BEFORE}, after: ${AFTER}, newly no-called: $((BEFORE-AFTER))"
    printf 'metric\tvalue\n called_genotypes_before_gate\t%s\n called_genotypes_after_gate\t%s\n newly_nocalled_by_gate\t%s\n min_dp\t%s\n min_gq\t%s\n' \
      "${BEFORE}" "${AFTER}" "$((BEFORE-AFTER))" "${MIN_DP}" "${MIN_GQ}" > "${OUTDIR}/${BASE}.qc_gate.tsv"
  else
    log "WARNING: neither FORMAT/DP nor FORMAT/GQ present; QC gate skipped. Calls are unfiltered."
    cp -f "${SUBSET}" "${GATED}"; bcftools index -f "${GATED}" >> "${LOG}" 2>&1
    printf 'metric\tvalue\n qc_gate\tskipped_no_DP_or_GQ_in_FORMAT\n' > "${OUTDIR}/${BASE}.qc_gate.tsv"
  fi
else
  log "QC gate disabled by --no-qc-gate"
  cp -f "${SUBSET}" "${GATED}"; bcftools index -f "${GATED}" >> "${LOG}" 2>&1
  printf 'metric\tvalue\n qc_gate\tdisabled_by_user\n' > "${OUTDIR}/${BASE}.qc_gate.tsv"
fi

# ---------------------------------------------------------------------------
# 4b. Reduce FORMAT to what PharmCAT actually reads, and restore the correct
#     REF/ALT representation at every PGx position.
#
#     Two separate problems, both fatal if left alone.
#
#     (a) PharmCAT needs only GT, plus PS when phasing is available. Caller
#         specific FORMAT fields survive into the preprocessor's
#         `bcftools norm -m+` step, which then fails to merge them across
#         multiallelic records ("could not merge FORMAT tag AD"). Dropping
#         them costs nothing and removes the failure.
#
#     (b) A reference-only record emerges from gVCF expansion as ALT=".".
#         That is fine for SNVs but meaningless for an indel, where the
#         alternate allele defines the position. PharmCAT skips those records,
#         so indel-defined alleles silently go missing. Merging against
#         pharmcat_positions.vcf injects the expected REF/ALT at every
#         defining position, which is the route PharmCAT's own documentation
#         recommends for exactly this case.
# ---------------------------------------------------------------------------
SLIM="${TMP}/${BASE}.slim.vcf.gz"
FMT_KEEP="GT"
bcftools view -h "${GATED}" | grep -q '^##FORMAT=<ID=PS,' && FMT_KEEP="GT,PS"
log "Reducing FORMAT to ${FMT_KEEP}"
# Upper-case the REF and ALT bases. A soft-masked reference FASTA (UCSC hg38.fa
# writes repeats in lower case) makes gVCF expansion emit lower-case REF bases,
# and PharmCAT compares them case-sensitively against its upper-case position
# list. Any defining position inside a masked repeat is then silently dropped:
# VKORC1's only position sits in one, and DPYD, RYR1, CYP3A4 and CYP2B6 lose
# many positions. Nothing errors; genes just come back as not called.
N_LOWER="$(bcftools query -f '%REF\n' "${GATED}" | grep -c '[acgtn]' || true)"
log "records with a lower-case REF base (fixed below): ${N_LOWER}"
bcftools annotate --threads "${THREADS}" -x "^FORMAT/${FMT_KEEP//,/,FORMAT/}" \
  -Ov "${GATED}" 2>> "${LOG}" \
  | awk 'BEGIN{FS=OFS="\t"} /^#/{print; next} {$4=toupper($4); $5=toupper($5); print}' \
  | bgzip -@ "${THREADS}" -c > "${SLIM}"
bcftools index -f --threads "${THREADS}" "${SLIM}" >> "${LOG}" 2>&1

MERGED="${SLIM}"
POSVCF=""
for cand in "${PGX_REFS}/pharmcat-${PHARMCAT_VERSION}/pharmcat_positions.vcf.bgz" \
            "${PGX_ROOT}/PharmCAT/pharmcat_positions.vcf.bgz"; do
  [[ -s "${cand}" ]] && { POSVCF="${cand}"; break; }
done
if [[ -z "${POSVCF}" ]]; then
  "${DOCKER_BIN}" run ${DOCKER_COMMON_ARGS} -v "${TMP}:/out" "${PHARMCAT_IMAGE}" \
    sh -c 'cp /pharmcat/pharmcat_positions.vcf.bgz /pharmcat/pharmcat_positions.vcf.bgz.csi /out/' \
    >> "${LOG}" 2>&1 || true
  [[ -s "${TMP}/pharmcat_positions.vcf.bgz" ]] && POSVCF="${TMP}/pharmcat_positions.vcf.bgz"
fi
if [[ -n "${POSVCF}" ]]; then
  log "Merging with pharmcat_positions.vcf.bgz to fix REF/ALT at defining positions"
  MERGED="${TMP}/${BASE}.merged.vcf.gz"
  # The merge adds the expected REF/ALT at every defining position without
  # inventing a genotype for the real sample: untouched positions stay missing.
  #
  # CAUTION: pharmcat_positions.vcf is NOT sites-only. It carries one built-in
  # sample named "PharmCAT" whose genotype is 0/0 at every position. Merged in
  # as it is, PharmCAT treats it as a second, all-reference sample and writes a
  # second report per run (it reads *38/*38 for CYP2C19, for instance), which a
  # collator can easily pick up instead of the real one. It is dropped here.
  if bcftools merge --threads "${THREADS}" -m both --force-samples -Ou "${SLIM}" "${POSVCF}" 2>> "${LOG}" \
       | bcftools view --threads "${THREADS}" -s '^PharmCAT' -Oz -o "${MERGED}" 2>> "${LOG}"; then
    bcftools index -f --threads "${THREADS}" "${MERGED}" >> "${LOG}" 2>&1
  else
    log "WARNING: merge with positions VCF failed; continuing without it"; MERGED="${SLIM}"
  fi
  log "samples after merge: $(bcftools query -l "${MERGED}" | tr '\n' ' ')"
  log "records after merge: $(bcftools index -n "${MERGED}" 2>/dev/null || echo '?')"
else
  log "WARNING: pharmcat_positions.vcf.bgz not found; indel-defined alleles may be missed"
fi

# ---------------------------------------------------------------------------
# 5. PharmCAT. Preprocessor + matcher + phenotyper + reporter in the pinned
#    container. The container carries its own GRCh38 reference, so no network.
# ---------------------------------------------------------------------------
RUNDIR="${TMP}/pharmcat_in"; mkdir -p "${RUNDIR}"
cp -f "${MERGED}" "${RUNDIR}/${BASE}.vcf.gz"
# PharmCAT indexes the input in place, so this mount cannot be read-only.
# Supplying the index up front avoids it having to rebuild one.
cp -f "${MERGED}.csi" "${RUNDIR}/${BASE}.vcf.gz.csi" 2>/dev/null ||   bcftools index -f "${RUNDIR}/${BASE}.vcf.gz" >> "${LOG}" 2>&1
# PharmCAT auto-discovers <sample>.outside.tsv next to the input.
if [[ -n "${OUTSIDE}" ]]; then
  [[ -s "${OUTSIDE}" ]] || pgx_die "outside-call file not found: ${OUTSIDE}"
  SID="${SAMPLE:-$(bcftools query -l "${MERGED}" | head -1)}"
  cp -f "${OUTSIDE}" "${RUNDIR}/${SID}.outside.tsv"
  log "outside calls supplied for sample ${SID}: $(wc -l < "${OUTSIDE}") lines"
fi

PC_ARGS=(-o /work/out -reporterJson -reporterCallsOnlyTsv)
[[ "${IS_GVCF}" -eq 1 ]] && PC_ARGS+=(-G)
[[ "${KEEP}"    -eq 1 ]] && PC_ARGS+=(-k)

mkdir -p "${TMP}/out"
log "Running pharmcat_pipeline (${PHARMCAT_IMAGE})"
set +e
"${DOCKER_BIN}" run ${DOCKER_COMMON_ARGS} \
  -v "${RUNDIR}:/work/in" -v "${TMP}/out:/work/out" \
  -u "$(id -u):$(id -g)" \
  "${PHARMCAT_IMAGE}" \
  /pharmcat/pharmcat_pipeline "/work/in/${BASE}.vcf.gz" "${PC_ARGS[@]}" >> "${LOG}" 2>&1
PC_RC=$?
set -e
log "pharmcat_pipeline exit code: ${PC_RC}"
if [[ ${PC_RC} -ne 0 ]]; then
  pgx_log "PharmCAT failed. Last 25 lines of ${LOG}:"
  tail -25 "${LOG}" >&2
  pgx_die "PharmCAT returned ${PC_RC}"
fi

cp -f "${TMP}"/out/* "${OUTDIR}/" 2>/dev/null || true

# ---------------------------------------------------------------------------
# 6. Turn PharmCAT's missing positions into an explicit "not assessed" list.
#    This is the step that keeps the report honest: a gene whose defining
#    position was never covered must read "not assessed", never "normal".
# ---------------------------------------------------------------------------
MATCH_JSON="$(ls "${OUTDIR}"/*.match.json 2>/dev/null | grep -v '\.PharmCAT\.' | head -1 || true)"
if [[ -n "${MATCH_JSON}" ]]; then
  python3 "${SCRIPT_DIR}/../lib/summarise_calls.py" \
    --match-json "${MATCH_JSON}" \
    --out-prefix "${OUTDIR}/${BASE}" >> "${LOG}" 2>&1 \
    || log "WARNING: summarise_calls.py failed; see ${LOG}"
fi

# ---------------------------------------------------------------------------
# 7. Provenance sidecar. Everything needed to reproduce or audit this run.
# ---------------------------------------------------------------------------
REPORT_JSON="$(ls "${OUTDIR}"/*.report.json 2>/dev/null | grep -v '\.PharmCAT\.' | head -1 || true)"
PCAT_DATA_VER="$(python3 -c "
import json,sys
try:
    d=json.load(open('${REPORT_JSON}')); print(d.get('dataVersion',''))
except Exception: print('')
" 2>/dev/null)"
python3 - > "${OUTDIR}/${BASE}.provenance.json" <<PY
import json, hashlib, os, subprocess, datetime
def sha(p):
    try:
        h=hashlib.sha256()
        with open(p,'rb') as f:
            for b in iter(lambda: f.read(1<<20), b''): h.update(b)
        return h.hexdigest()
    except Exception: return None
def run(c):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip().split('\n')[0]
    except Exception: return None
print(json.dumps({
  "sample": "${BASE}",
  "run_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
  "input": {"path": os.path.abspath("${INPUT}"), "sha256": sha("${INPUT}"),
            "size_bytes": os.path.getsize("${INPUT}") if os.path.exists("${INPUT}") else None,
            "is_gvcf": bool(${IS_GVCF})},
  "pharmcat": {"image": "${PHARMCAT_IMAGE}", "version": "${PHARMCAT_VERSION}",
               "data_version": "${PCAT_DATA_VER}",
               "digest": run("${DOCKER_BIN} image inspect ${PHARMCAT_IMAGE} --format '{{index .RepoDigests 0}}'")},
  "quality_gate": {"applied": bool(${QC_GATE}), "min_dp": ${MIN_DP}, "min_gq": ${MIN_GQ},
                   "missing_to_ref_flags_used": False},
  "tools": {"bcftools": run("bcftools --version | head -1"),
            "samtools": run("samtools --version | head -1"),
            "host": run("uname -srm")},
  "genome_build": "${GENOME_BUILD}",
  "outside_calls": os.path.abspath("${OUTSIDE}") if "${OUTSIDE}" else None,
}, indent=2))
PY

[[ ${KEEP} -eq 0 ]] && rm -rf "${TMP}"
log "=== done: ${OUTDIR} ==="
pgx_log "Outputs in ${OUTDIR}:"
ls -1 "${OUTDIR}" | sed 's/^/  /' >&2
