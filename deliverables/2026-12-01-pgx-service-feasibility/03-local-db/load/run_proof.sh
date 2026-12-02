#!/usr/bin/env bash
# Reproducible proof: throw-away PostgreSQL cluster -> schema.sql -> load_clinpgx.py -> verify.sql -> tests.sql -> stop.
# Starts ITS OWN server on 127.0.0.1:$PGX_PORT (default 55433) with trust auth on loopback only; stops only that server.
# Env: PGBIN (dir with initdb/pg_ctl/psql), PYBIN (python with psycopg 3), WORK (scratch dir for the cluster)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; DB_DIR="$(dirname "$HERE")"
ROOT="${ROOT:-/home/naser/Documents/claude/HUVYA/Pharmacogenomics}"
PGBIN="${PGBIN:-/home/naser/micromamba/envs/variantdb-postgres/bin}"
PYBIN="${PYBIN:-/home/naser/micromamba/envs/variantdb-postgres/bin/python}"
WORK="${WORK:-$(mktemp -d)}"; PORT="${PGX_PORT:-55433}"; SCHEMA="${SCHEMA:-ref_20261105}"
DSN="host=127.0.0.1 port=$PORT dbname=pgx user=pgxadmin"
export PGOPTIONS="-c client_min_messages=warning"
PSQL="$PGBIN/psql -h 127.0.0.1 -p $PORT -U pgxadmin -v ON_ERROR_STOP=1"
mkdir -p "$WORK"
echo "cluster dir: $WORK/pg  (port $PORT)"
"$PGBIN/initdb" -D "$WORK/pg" -U pgxadmin --auth=trust -E UTF8 --locale=C.UTF-8 >"$WORK/initdb.log"
"$PGBIN/pg_ctl" -D "$WORK/pg" -o "-p $PORT -c unix_socket_directories='' -c listen_addresses=127.0.0.1" -l "$WORK/pg.log" -w start >/dev/null
trap '"$PGBIN/pg_ctl" -D "$WORK/pg" -m fast stop >/dev/null' EXIT
$PSQL -d postgres -qc "CREATE DATABASE pgx"
$PSQL -d pgx -q -v ref_schema="$SCHEMA" -f "$DB_DIR/schema.sql" >"$WORK/schema.out"
echo "schema.sql applied"
/usr/bin/time -v "$PYBIN" "$HERE/load_clinpgx.py" --dsn "$DSN" --schema "$SCHEMA" --clinpgx "$ROOT/work/clinpgx" --pharmcat "$ROOT/PharmCAT" \
   --label "ClinPGx 2026-11-05 + PharmCAT 3.4.0" --activate 2> >(grep -E "Elapsed|Maximum resident" >&2)
$PSQL -d pgx -f "$HERE/verify.sql"
echo "=== main-query latency (pgbench, 1 client, 5 s, warm cache): 3 rsIDs + 1 position + 2 genes ==="
"$PGBIN/pgbench" -n -h 127.0.0.1 -p $PORT -U pgxadmin -f "$HERE/bench_query.sql" -T 5 -c 1 pgx | grep -E "latency average|tps"
$PSQL -d pgx -f "$HERE/tests.sql"

echo; echo "=== REFRESH REHEARSAL: second release side by side, diff, activate, roll back ==="
SCHEMA2="ref_20270501"
$PSQL -d pgx -q -v ref_schema="$SCHEMA2" -f "$DB_DIR/schema.sql" >/dev/null && echo "schema.sql applied again for a NEW release schema ($SCHEMA2): global parts untouched"
if $PSQL -d pgx -q -v ref_schema="$SCHEMA2" -f "$DB_DIR/schema.sql" >/dev/null 2>&1; then echo "UNEXPECTED: re-applying an existing release schema succeeded"; exit 1; else echo "re-applying the same release schema fails, as designed (releases are immutable)"; fi
"$PYBIN" "$HERE/load_clinpgx.py" --dsn "$DSN" --schema "$SCHEMA2" --clinpgx "$ROOT/work/clinpgx" --pharmcat "$ROOT/PharmCAT" --label "SIMULATED re-release" >/dev/null
echo "-- simulate upstream changes in the new release: 1 level change, 1 gene removed, 1 new gene"
$PSQL -d pgx -q -c "UPDATE $SCHEMA2.clinical_annotation SET level_of_evidence = '2A' WHERE clinical_annotation_id = (SELECT min(clinical_annotation_id) FROM $SCHEMA2.clinical_annotation WHERE level_of_evidence = '3')" \
      -c "DELETE FROM $SCHEMA2.gene WHERE gene_id = (SELECT min(gene_id) FROM $SCHEMA2.gene g WHERE NOT EXISTS (SELECT 1 FROM $SCHEMA2.clinical_annotation_gene c WHERE c.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.variant_gene v WHERE v.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.variant_annotation_gene va WHERE va.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.guideline_gene gg WHERE gg.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.drug_label_gene dg WHERE dg.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.pathway_gene p WHERE p.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.cpic_gene_drug_pair cp WHERE cp.gene_id = g.gene_id) AND NOT EXISTS (SELECT 1 FROM $SCHEMA2.allele_definition_set d WHERE d.gene_id = g.gene_id))" \
      -c "INSERT INTO $SCHEMA2.gene (gene_id, symbol, is_vip, has_variant_annotation, has_cpic_guideline) VALUES ('PA999999999', 'NEWGENE1', false, false, false)"
$PSQL -d pgx -v old="$SCHEMA" -v new="$SCHEMA2" -f "$HERE/diff_releases.sql" | grep -v " 0 |        0 |       0 |      0$" | head -30
$PSQL -d pgx -qAt -c "SELECT prov.activate_release(release_id) FROM prov.reference_release WHERE schema_name = '$SCHEMA2'" >/dev/null
$PSQL -d pgx -At -c "SELECT 'after activate: ' || string_agg(schema_name || '=' || status, ', ' ORDER BY release_id) FROM prov.reference_release" -c "SELECT 'ref.gene rows now: ' || count(*) FROM ref.gene"
$PSQL -d pgx -qAt -c "SELECT prov.activate_release(release_id) FROM prov.reference_release WHERE schema_name = '$SCHEMA'" >/dev/null
$PSQL -d pgx -At -c "SELECT 'after ROLLBACK: ' || string_agg(schema_name || '=' || status, ', ' ORDER BY release_id) FROM prov.reference_release" -c "SELECT 'ref.gene rows now: ' || count(*) FROM ref.gene"
echo "-- reports keep pointing at the release they were built from:"
$PSQL -d pgx -c "SELECT r.report_id IS NOT NULL AS report_exists, p.schema_name AS built_from, p.status AS release_status FROM smp.report r JOIN prov.reference_release p ON p.release_id = r.ref_release_id" 2>&1 | head -5 || true
du -sh "$WORK/pg" | sed 's/^/cluster size on disk: /'
