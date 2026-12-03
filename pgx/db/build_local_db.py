#!/usr/bin/env python3
"""
Build a local PGx reference database from the downloaded sources.

Engine: DuckDB. One file, no server, no administration, and it reads TSV and
JSON directly. For a reference database that is rebuilt from scratch on every
upstream release and only ever read afterwards, a server-based engine buys
nothing. The PostgreSQL design in deliverables/.../03-local-db/schema.sql
remains the right choice once several people write to it concurrently and an
audit trail is required; this is the analysis and lookup copy.

Sources (all obtained through documented bulk or API routes, never scraping):
  work/clinpgx/            ClinPGx bulk TSV + JSON, CC BY-SA 4.0
  work/refs/cpic/          CPIC PostgREST dump, including population frequencies
  PharmCAT/                allele-defining positions

Design: every table is loaded as-is into a `src_` layer, then a small set of
curated views sits on top. Keeping the raw layer means an upstream change is
visible as a schema diff rather than silently altering a derived number.

Usage:
  python pgx/db/build_local_db.py --out work/pgx.duckdb
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import sys
import time

import duckdb


def sha256(path, limit=None):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sniff_delim(path):
    with open(path, "r", errors="replace") as fh:
        head = fh.readline()
    return "\t" if head.count("\t") >= head.count(",") else ","


def load_tabular(con, table, path, manifest):
    """Load one delimited file. All columns as VARCHAR: upstream types are not
    stable between releases and silent coercion is how wrong numbers appear."""
    delim = sniff_delim(path)
    try:
        con.execute(f"""
            CREATE OR REPLACE TABLE "{table}" AS
            SELECT * FROM read_csv(?, delim=?, header=true, all_varchar=true,
                                   ignore_errors=true, quote='"', escape='"')
        """, [path, delim])
        n = con.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        manifest.append({"table": table, "source": path, "rows": n,
                         "sha256": sha256(path), "size_bytes": os.path.getsize(path)})
        return n
    except Exception as e:
        print(f"  ! {table}: {e}", file=sys.stderr)
        return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--clinpgx-dir", default="work/clinpgx")
    ap.add_argument("--cpic-dir", default="work/refs/cpic")
    ap.add_argument("--pharmcat-vcf", default="PharmCAT/pharmcat_positions.vcf")
    args = ap.parse_args()

    t0 = time.time()
    if os.path.exists(args.out):
        os.remove(args.out)
    con = duckdb.connect(args.out)
    manifest = []

    # ---------------- ClinPGx ------------------------------------------------
    print("Loading ClinPGx", file=sys.stderr)
    for path in sorted(glob.glob(os.path.join(args.clinpgx_dir, "**", "*.tsv"), recursive=True)):
        name = os.path.splitext(os.path.basename(path))[0]
        parent = os.path.basename(os.path.dirname(path))
        # Frequency files are one per gene; keep the gene in the table name.
        if "frequencies" in parent.lower():
            table = f"src_clinpgx_freq_{name}".lower()
        else:
            table = f"src_clinpgx_{name}".lower()
        table = "".join(c if c.isalnum() or c == "_" else "_" for c in table)
        n = load_tabular(con, table, path, manifest)
        if n:
            print(f"  {table:52s} {n:>8,}", file=sys.stderr)

    # Guideline annotations are one JSON file per guideline.
    gdir = os.path.join(args.clinpgx_dir, "guidelineAnnotations.json")
    if os.path.isdir(gdir):
        rows = []
        for f in sorted(glob.glob(os.path.join(gdir, "*.json"))):
            try:
                with open(f) as fh:
                    d = json.load(fh)
                g = d.get("guideline", d)
                rows.append({
                    "guideline_id": g.get("id", ""),
                    "name": g.get("name", ""),
                    "source": g.get("source", ""),
                    "has_recommendation": str(g.get("recommendation", "")),
                    "related_genes": ";".join(x.get("symbol", "") for x in (g.get("relatedGenes") or [])),
                    "related_chemicals": ";".join(x.get("name", "") for x in (g.get("relatedChemicals") or [])),
                    "url": g.get("url", ""),
                    "file": os.path.basename(f),
                })
            except Exception as e:
                print(f"  ! {f}: {e}", file=sys.stderr)
        if rows:
            con.execute("CREATE OR REPLACE TABLE src_clinpgx_guidelines AS SELECT * FROM (VALUES " +
                        ",".join("(" + ",".join("?" for _ in rows[0]) + ")" for _ in rows) +
                        ") AS t(" + ",".join(f'"{k}"' for k in rows[0]) + ")",
                        [v for r in rows for v in r.values()])
            print(f"  {'src_clinpgx_guidelines':52s} {len(rows):>8,}", file=sys.stderr)
            manifest.append({"table": "src_clinpgx_guidelines", "source": gdir,
                             "rows": len(rows), "sha256": "", "size_bytes": 0})

    # ---------------- CPIC ---------------------------------------------------
    print("Loading CPIC", file=sys.stderr)
    for path in sorted(glob.glob(os.path.join(args.cpic_dir, "*.tsv"))):
        name = os.path.splitext(os.path.basename(path))[0]
        table = f"src_cpic_{name}".lower()
        n = load_tabular(con, table, path, manifest)
        if n:
            print(f"  {table:52s} {n:>8,}", file=sys.stderr)

    # ---------------- PharmCAT positions ------------------------------------
    if os.path.exists(args.pharmcat_vcf):
        print("Loading PharmCAT positions", file=sys.stderr)
        rows = []
        with open(args.pharmcat_vcf) as fh:
            for line in fh:
                if line.startswith("#"):
                    continue
                p = line.rstrip("\n").split("\t")
                if len(p) < 8:
                    continue
                info = dict(kv.split("=", 1) for kv in p[7].split(";") if "=" in kv)
                rows.append((p[0], int(p[1]), p[2], p[3], p[4], info.get("PX", ""), info.get("POI", "")))
        if rows:
            con.execute("""CREATE OR REPLACE TABLE src_pharmcat_positions
                           (chrom VARCHAR, pos BIGINT, rsid VARCHAR, ref VARCHAR,
                            alt VARCHAR, gene VARCHAR, poi VARCHAR)""")
            con.executemany("INSERT INTO src_pharmcat_positions VALUES (?,?,?,?,?,?,?)", rows)
            print(f"  {'src_pharmcat_positions':52s} {len(rows):>8,}", file=sys.stderr)
            manifest.append({"table": "src_pharmcat_positions", "source": args.pharmcat_vcf,
                             "rows": len(rows), "sha256": sha256(args.pharmcat_vcf),
                             "size_bytes": os.path.getsize(args.pharmcat_vcf)})

    # ---------------- Provenance --------------------------------------------
    con.execute("""CREATE OR REPLACE TABLE build_manifest
                   (table_name VARCHAR, source VARCHAR, rows BIGINT,
                    sha256 VARCHAR, size_bytes BIGINT)""")
    con.executemany("INSERT INTO build_manifest VALUES (?,?,?,?,?)",
                    [(m["table"], m["source"], m["rows"], m["sha256"], m["size_bytes"])
                     for m in manifest])
    con.execute("""CREATE OR REPLACE TABLE build_info AS
                   SELECT ? AS built_utc, ? AS duckdb_version, ? AS n_tables""",
                [time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 duckdb.__version__, len(manifest)])

    # ---------------- Curated views -----------------------------------------
    # Thin, documented views over the raw layer. Each one exists because a
    # question in the feasibility study needs it.
    views = {
        # Allele frequency by population group, with the function assignment.
        "v_allele_frequency_by_population": """
            SELECT f.genesymbol AS gene, f.name AS allele, f.population_group AS population,
                   TRY_CAST(f.subjectcount AS BIGINT) AS n_subjects,
                   TRY_CAST(f.freq_weighted_avg AS DOUBLE) AS frequency,
                   a.clinicalfunctionalstatus AS clinical_function,
                   TRY_CAST(a.activityvalue AS DOUBLE) AS activity_value
            FROM src_cpic_population_frequency_view f
            LEFT JOIN (SELECT DISTINCT genesymbol, name, clinicalfunctionalstatus, activityvalue
                       FROM src_cpic_allele) a
              ON a.genesymbol = f.genesymbol AND a.name = f.name
        """,
        # Gene-drug pairs with their CPIC level and whether testing is flagged.
        "v_gene_drug_pairs": """
            SELECT p.genesymbol AS gene, d.name AS drug, p.cpiclevel AS cpic_level,
                   p.clinpgxlevel AS clinpgx_level, p.pgxtesting AS pgx_testing,
                   p.usedforrecommendation AS used_for_recommendation
            FROM src_cpic_pair p
            LEFT JOIN src_cpic_drug d ON d.drugid = p.drugid
            WHERE COALESCE(p.removed,'false') NOT IN ('true','t','True')
        """,
        # ClinPGx clinical annotations, which carry the 1A-4 evidence levels.
        "v_clinical_annotations": """
            SELECT * FROM src_clinpgx_clinicalvariants
        """,
        # Which PharmCAT positions belong to which gene.
        "v_pharmcat_positions": """
            SELECT gene, count(*) AS n_positions,
                   sum(CASE WHEN rsid = '.' THEN 1 ELSE 0 END) AS n_without_rsid
            FROM src_pharmcat_positions GROUP BY gene ORDER BY n_positions DESC
        """,
    }
    made = 0
    for name, sql in views.items():
        try:
            con.execute(f"CREATE OR REPLACE VIEW {name} AS {sql}")
            made += 1
        except Exception as e:
            print(f"  ! view {name}: {e}", file=sys.stderr)

    con.close()
    size_mb = os.path.getsize(args.out) / 1e6
    total = sum(m["rows"] for m in manifest)
    print(f"\nBuilt {args.out}: {len(manifest)} tables, {made} views, "
          f"{total:,} rows, {size_mb:.1f} MB, in {time.time()-t0:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
