#!/usr/bin/env bash
# check_toolchain.sh - report whether this host can run the PharmCAT pipeline natively.
# Read-only: prints versions against the minima in PharmCAT/docs/using/Setup-PharmCAT.md
# (Java >= 17, Python >= 3.10.14, bcftools >= 1.18, htslib/bgzip >= 1.18; 1.24 recommended)
# and PharmCAT/preprocessor/pcat/common.py (MIN_BCFTOOLS_VERSION / MIN_BGZIP_VERSION = 1.18).
set -u

ver_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }

check() { # name, found_version, min
  local name=$1 found=$2 min=$3
  if [ -z "$found" ]; then printf '%-12s %-12s need >= %-8s MISSING\n' "$name" "-" "$min"
  elif ver_ge "$found" "$min"; then printf '%-12s %-12s need >= %-8s OK\n' "$name" "$found" "$min"
  else printf '%-12s %-12s need >= %-8s TOO OLD\n' "$name" "$found" "$min"; fi
}

jv=$(java -version 2>&1 | awk -F'"' '/version/{print $2; exit}')
pv=$(python3 -c 'import platform;print(platform.python_version())' 2>/dev/null)
bv=$(bcftools --version 2>/dev/null | awk 'NR==1{print $2}')
gv=$(bgzip --version 2>/dev/null | awk 'NR==1{print $3}')
sv=$(samtools --version 2>/dev/null | awk 'NR==1{print $2}')
nv=$(nextflow -v 2>/dev/null | awk '{print $3}')

check java      "${jv%%+*}" 17
check python3   "$pv" 3.10.14
check bcftools  "${bv%%+*}" 1.18
check bgzip     "${gv%%+*}" 1.18
check samtools  "${sv%%+*}" 1.18
check nextflow  "$nv" 23.04
if docker info >/dev/null 2>&1; then echo "docker       usable"; else echo "docker       NOT usable by this user (daemon permission or not installed)"; fi
if command -v apptainer >/dev/null || command -v singularity >/dev/null; then echo "apptainer    present"; else echo "apptainer    MISSING"; fi
python3 - <<'EOF'
for m in ("pandas", "colorama", "packaging"):
    try:
        mod = __import__(m); print(f"py:{m:<9} {getattr(mod, '__version__', '?')}")
    except Exception:
        print(f"py:{m:<9} MISSING")
EOF
