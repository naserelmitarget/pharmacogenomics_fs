#!/usr/bin/env bash
# Reproduce piece 1 (QUANTIFY) from the read-only inputs.
# Usage: bash run.sh            (scratch defaults to $TMPDIR/pgxq_scratch)
#        PGXQ_SCRATCH=/some/dir bash run.sh
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PGXQ_SCRATCH="${PGXQ_SCRATCH:-${TMPDIR:-/tmp}/pgxq_scratch}"
mkdir -p "$PGXQ_SCRATCH"
cd "$HERE"
python3 -c "import pandas, sys; print('python', sys.version.split()[0], 'pandas', pandas.__version__)"
for s in s00_profile_inputs.py s01_build_long.py s02_q1_counts.py s03_q2_categories.py \
         s04_q3_callability.py s05_q4_pharmcat_overlap.py s06_q5_sanity.py s07_make_report.py; do
  echo "=== $s"
  python3 "$s" > "$PGXQ_SCRATCH/${s%.py}.log"
done
echo "done: $(dirname "$HERE")/REPORT.md and tables/"
