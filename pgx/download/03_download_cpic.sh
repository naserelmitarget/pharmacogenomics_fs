#!/usr/bin/env bash
# Dump the CPIC database through its public PostgREST API.
#
# Route: https://api.cpicpgx.org/v1/<table>  — no API key, no scraping.
# Verified working 2026-12-01.
#
# Why this matters beyond PharmCAT: CPIC publishes curated ALLELE FREQUENCIES
# BY POPULATION GROUP. The view `population_frequency_view` carries nine
# groups, one of which is "Near Eastern" — the closest curated reference group
# to an Omani or Gulf population that any major PGx resource provides.
#
# Usage: bash pgx/download/03_download_cpic.sh
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

OUT="${PGX_REFS}/cpic"
API="https://api.cpicpgx.org/v1"
mkdir -p "${OUT}"

# Tables worth keeping. The frequency ones are listed first because they are
# the reason this script exists.
TABLES=(
  population_frequency_view     # gene x allele x population group, weighted mean freq
  allele_frequency              # raw per-study frequencies
  population                    # the study populations behind allele_frequency
  allele                        # star alleles with function assignments
  allele_definition             # allele -> defining variants
  allele_location_value         # the actual base at each defining position
  sequence_location             # genomic coordinates of defining positions
  gene                          # gene-level metadata, CPIC level
  drug                          # drug vocabulary with RxNorm / ATC
  pair                          # gene-drug pairs with CPIC level and PGx testing status
  pair_view                     # the same, denormalised and readable
  guideline                     # CPIC guidelines
  recommendation                # the prescribing recommendations themselves
  recommendation_view           # denormalised recommendations
  diplotype                     # diplotype -> phenotype / activity score
  gene_result                   # phenotype definitions per gene
  gene_result_diplotype
  gene_result_lookup
  term                          # controlled vocabulary
  test_alert                    # point-of-care alert text
  publication                   # citations
  change_log                    # what changed and when; use this to detect updates
)

pgx_log "Dumping ${#TABLES[@]} CPIC tables to ${OUT}"
for t in "${TABLES[@]}"; do
  pgx_log "  ${t}"
  # PostgREST caps page size, so page explicitly with Range headers.
  # Each page is written to its own file: PostgREST pretty-prints, so a page
  # is not a single line and cannot be accumulated line by line.
  offset=0; limit=1000; page=0; partdir="${OUT}/.${t}.parts.d"
  rm -rf "${partdir}"; mkdir -p "${partdir}"
  while :; do
    pf="$(printf '%s/%05d.json' "${partdir}" "${page}")"
    curl -fsSL --retry 3 --retry-delay 5 \
         -H "Range-Unit: items" -H "Range: ${offset}-$((offset+limit-1))" \
         -o "${pf}" "${API}/${t}" 2>/dev/null || { rm -f "${pf}"; break; }
    n="$(python3 -c 'import sys,json
try: print(len(json.load(open(sys.argv[1]))))
except Exception: print(-1)' "${pf}")"
    if [[ "${n}" -le 0 ]]; then rm -f "${pf}"; break; fi
    page=$((page+1)); offset=$((offset+limit))
    [[ "${n}" -lt "${limit}" ]] && break
    [[ ${page} -gt 500 ]] && { pgx_log "  WARNING: ${t} exceeded 500 pages, stopping"; break; }
    sleep 0.5
  done

  # Concatenate the JSON pages into one array, then also write a flat TSV.
  python3 - "${partdir}" "${OUT}/${t}.json" "${OUT}/${t}.tsv" <<'PY'
import sys, json, csv, os, glob
partdir, js_out, tsv_out = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for f in sorted(glob.glob(os.path.join(partdir, '*.json'))):
    with open(f) as fh:
        rows.extend(json.load(fh))
with open(js_out, 'w') as fh:
    json.dump(rows, fh, indent=1, default=str)
if rows:
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(tsv_out, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys, delimiter='\t', extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, default=str) if isinstance(v, (list, dict)) else v)
                        for k, v in r.items()})
print(f"    {len(rows)} rows", file=sys.stderr)
PY
  rm -rf "${partdir}"
  sleep 1
done

{
  printf 'table\trows\tsha256\tdownloaded_utc\n'
  for j in "${OUT}"/*.json; do
    [[ -s "$j" ]] || continue
    n="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$j" 2>/dev/null || echo '?')"
    printf '%s\t%s\t%s\t%s\n' "$(basename "$j" .json)" "$n" \
      "$(sha256sum "$j" | cut -d' ' -f1)" "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
  done
} > "${OUT}/MANIFEST.tsv"

pgx_log "Done. ${OUT}/MANIFEST.tsv"
pgx_log "Population groups available:"
python3 -c "
import json,collections,sys
try:
    rows=json.load(open('${OUT}/population_frequency_view.json'))
    for k,v in sorted(collections.Counter(r['population_group'] for r in rows).items()):
        print(f'  {v:6d}  {k}')
except Exception as e:
    print('  (could not summarise:', e, ')')
"
