"""Q5 part 1: load manifest, parse checks, provenance (checksums, release dates)."""
import csv
import glob
import json
import platform
import sys

import pandas as pd

from pgxlib import FILES, GUIDELINE_DIR, PHARMCAT, PHARMCAT_DEFS, read_tsv, save, sha256

csv.field_size_limit(sys.maxsize)

PK = {
    "summary_annotations": ["Summary Annotation ID"],
    "summary_ann_alleles": ["Summary Annotation ID", "Genotype/Allele"],
    "summary_ann_evidence": ["Summary Annotation ID", "Evidence ID"],
    "clinical_variants": None,
    "variants": ["Variant ID"],
    "genes": ["PharmGKB Accession Id"],
    "drugs": ["PharmGKB Accession Id"],
    "chemicals": ["PharmGKB Accession Id"],
    "var_drug_ann": ["Variant Annotation ID"],
    "var_pheno_ann": ["Variant Annotation ID"],
    "var_fa_ann": ["Variant Annotation ID"],
    "study_parameters": ["Study Parameters ID"],
    "drug_labels": ["PharmGKB ID"],
    "drug_labels_by_gene": ["Gene ID"],
    "cpic_genes_drugs": ["Drug", "Gene"],
    "phenotypes": ["PharmGKB Accession Id"],
    "relationships": ["Entity1_id", "Entity2_id"],
    "pharmcat_phenotypes_tsv": ["Gene"],
}

rows, issues = [], []
for key, path in FILES.items():
    rec = {"key": key, "path": str(path.relative_to(FILES["genes"].parents[3])), "bytes": path.stat().st_size,
           "sha256": sha256(path)}
    created = glob.glob(str(path.parent / "CREATED_*.txt"))
    rec["clinpgx_created"] = created[0].split("CREATED_")[1].replace(".txt", "") if created else ""
    with open(path, newline="", encoding="utf-8") as fh:
        rec["physical_lines"] = sum(1 for _ in fh)
    if path.suffix == ".tsv":
        with open(path, newline="", encoding="utf-8") as fh:
            rd = csv.reader(fh, delimiter="\t")
            header = next(rd)
            nf = len(header)
            n, bad, multiline = 0, 0, 0
            for r in rd:
                n += 1
                if len(r) != nf:
                    bad += 1
                    if bad <= 5:
                        issues.append({"file": key, "record": n, "issue": f"field count {len(r)} != header {nf}"})
                if any("\n" in c for c in r):
                    multiline += 1
        df = read_tsv(key)
        rec.update({"header_fields": nf, "csv_records": n, "pandas_rows": len(df), "field_count_mismatch": bad,
                    "records_with_embedded_newline": multiline,
                    "duplicate_full_rows": int(df.duplicated().sum()),
                    "empty_columns": ";".join(c for c in df.columns if (df[c] == "").all())})
        if PK.get(key):
            rec["primary_key"] = "+".join(PK[key])
            rec["pk_duplicates"] = int(df.duplicated(PK[key]).sum())
        if multiline:
            issues.append({"file": key, "record": "", "issue": f"{multiline} records contain quoted embedded newlines "
                           "(physical lines > records); parsed correctly by csv/pandas"})
        if bad:
            issues.append({"file": key, "record": "", "issue": f"{bad} records with wrong field count "
                           "(ragged trailing empty fields; pandas pads with empty values)"})
    elif path.suffix == ".vcf":
        with open(path) as fh:
            body = [l for l in fh if not l.startswith("#")]
        rec["csv_records"] = rec["pandas_rows"] = len(body)
        rec["header_fields"] = 10
    elif path.suffix == ".bed":
        rec["csv_records"] = rec["pandas_rows"] = rec["physical_lines"]
    rows.append(rec)

# guideline JSONs
gfiles = sorted(glob.glob(str(GUIDELINE_DIR / "PA*.json")))
bad = 0
for f in gfiles:
    try:
        json.load(open(f))["guideline"]
    except Exception as e:  # noqa
        bad += 1
        issues.append({"file": "guidelineAnnotations.json", "record": f, "issue": repr(e)})
created = glob.glob(str(GUIDELINE_DIR / "CREATED_*.txt"))
rows.append({"key": "guideline_annotations_json", "path": "work/clinpgx/guidelineAnnotations.json/PA*.json",
             "csv_records": len(gfiles), "pandas_rows": len(gfiles) - bad,
             "clinpgx_created": created[0].split("CREATED_")[1].replace(".txt", "") if created else ""})
defs = sorted(PHARMCAT_DEFS.glob("*_translation.json"))
versions = {json.load(open(d)).get("version") for d in defs}
rows.append({"key": "pharmcat_allele_definitions", "path": str(PHARMCAT_DEFS.relative_to(PHARMCAT.parent)),
             "csv_records": len(defs), "pandas_rows": len(defs), "clinpgx_created": ";".join(sorted(map(str, versions)))})

man = pd.DataFrame(rows)
save(man, "q5_load_manifest.csv")
save(pd.DataFrame(issues, columns=["file", "record", "issue"]), "q5_parse_issues.csv")

# provenance sidecar
chg = (PHARMCAT / "CHANGELOG.md").read_text().splitlines()
pc_version = next((l for l in chg if l.startswith("## [")), "").split("]")[0].replace("## [", "")
vcf_date = next((l for l in open(FILES["pharmcat_positions_vcf"]) if l.startswith("##fileDate")), "").strip()
prov = pd.DataFrame([
    {"item": "python", "value": platform.python_version()},
    {"item": "pandas", "value": pd.__version__},
    {"item": "pharmcat_version_from_CHANGELOG", "value": pc_version},
    {"item": "pharmcat_positions_vcf_header_fileDate", "value": vcf_date},
    {"item": "pharmcat_allele_definition_versions", "value": ";".join(sorted(map(str, versions)))},
    {"item": "clinpgx_created_dates", "value": ";".join(sorted(set(man.loc[man.key != "pharmcat_allele_definitions", "clinpgx_created"].dropna()) - {""}))},
    {"item": "genome_build", "value": "GRCh38 (genes/VERSIONS.txt; VCF contig header GRCh38.p14)"},
])
save(prov, "q5_provenance.csv")
print(man[["key", "physical_lines", "csv_records", "pandas_rows", "field_count_mismatch",
           "records_with_embedded_newline", "pk_duplicates"]].to_string())
