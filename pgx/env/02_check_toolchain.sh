#!/usr/bin/env bash
# Verify every prerequisite before a run. Exits non-zero if the toolchain
# cannot produce a valid result, so it is safe to call from a pipeline gate.
set -uo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

FAIL=0
ok()   { printf '  \033[32mPASS\033[0m  %-28s %s\n' "$1" "${2:-}"; }
bad()  { printf '  \033[31mFAIL\033[0m  %-28s %s\n' "$1" "${2:-}"; FAIL=1; }
warn() { printf '  \033[33mWARN\033[0m  %-28s %s\n' "$1" "${2:-}"; }

# Compare dotted versions: vge <have> <want>  -> 0 if have >= want
vge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }

echo "PGx toolchain check  ($(date +'%Y-%m-%d %H:%M:%S'))"
echo "Environment prefix: ${PGX_ENV}"
echo

echo "Core tools"
for t in bcftools samtools bgzip tabix python java; do
  if command -v "$t" >/dev/null 2>&1; then ok "$t" "$(command -v $t)"; else bad "$t" "not on PATH"; fi
done

# bcftools / samtools must be >= 1.18 for PharmCAT 3.4.0; 1.24+ recommended.
for t in bcftools samtools; do
  if command -v "$t" >/dev/null 2>&1; then
    V="$($t --version 2>/dev/null | head -1 | awk '{print $2}')"
    if vge "$V" 1.24; then ok "$t version" "$V (recommended >= 1.24)"
    elif vge "$V" 1.18; then warn "$t version" "$V meets the 1.18 minimum but PharmCAT recommends 1.24"
    else bad "$t version" "$V is below the 1.18 minimum"; fi
  fi
done

# PharmCAT 3.4.0 needs Java 17 or newer.
if command -v java >/dev/null 2>&1; then
  JV="$(java -version 2>&1 | head -1 | sed -E 's/.*"([0-9]+).*/\1/')"
  if [ "${JV:-0}" -ge 17 ] 2>/dev/null; then ok "java version" "$JV (>= 17)"
  else bad "java version" "$JV is below 17; PharmCAT 3.4.0 will not run"; fi
fi

echo
echo "Optional tools (degrade the product if absent, do not block a run)"
for t in whatshap; do
  if command -v "$t" >/dev/null 2>&1; then ok "$t" "$($t --version 2>&1 | head -1)"
  else warn "$t" "absent: no read-backed phasing, so TPMT *3A vs *3B/*3C stays ambiguous"; fi
done
command -v gatk >/dev/null 2>&1 && ok "gatk" "$(command -v gatk)" \
  || warn "gatk" "absent: force-calling from CRAM/BAM unavailable; VCF and gVCF input still work"

echo
echo "Container runtime"
if command -v "${DOCKER_BIN}" >/dev/null 2>&1; then
  ok "docker" "$(${DOCKER_BIN} --version 2>&1 | head -1)"
  if ${DOCKER_BIN} image inspect "${PHARMCAT_IMAGE}" >/dev/null 2>&1; then
    ok "pharmcat image" "${PHARMCAT_IMAGE} ($(${DOCKER_BIN} image inspect ${PHARMCAT_IMAGE} --format '{{.Architecture}}'))"
    V="$(${DOCKER_BIN} run ${DOCKER_COMMON_ARGS} ${PHARMCAT_IMAGE} /pharmcat/pharmcat --version 2>&1 | head -1)"
    [[ "$V" == *"${PHARMCAT_VERSION}"* ]] && ok "pharmcat runs" "$V" || bad "pharmcat runs" "unexpected output: $V"
  else
    bad "pharmcat image" "${PHARMCAT_IMAGE} not pulled. Run env/01_pull_containers.sh"
  fi
else
  bad "docker" "not found"
fi

echo
echo "Reference data"
[[ -s "${PGX_ROOT}/PharmCAT/pharmcat_positions.vcf" ]] \
  && ok "pharmcat_positions.vcf" "$(grep -vc '^#' ${PGX_ROOT}/PharmCAT/pharmcat_positions.vcf) positions" \
  || warn "pharmcat_positions.vcf" "absent from ${PGX_ROOT}/PharmCAT (the container carries its own copy)"
[[ -d "${PGX_WORK}/clinpgx" ]] \
  && ok "ClinPGx bulk" "${PGX_WORK}/clinpgx" \
  || warn "ClinPGx bulk" "absent. Run download/01_download_clinpgx.sh"

echo
echo "Compute"
ok "cores" "$(nproc) (THREADS=${THREADS})"
ok "memory" "$(free -g | awk '/^Mem:/{print $2}') GB"
ok "disk free" "$(df -h ${PGX_ROOT} | tail -1 | awk '{print $4}') on ${PGX_ROOT}"

echo
if [ ${FAIL} -eq 0 ]; then echo "Toolchain OK."; else echo "Toolchain NOT ready: fix the FAIL lines above."; fi
exit ${FAIL}
