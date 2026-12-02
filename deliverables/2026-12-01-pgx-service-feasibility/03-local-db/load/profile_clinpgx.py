#!/usr/bin/env python3
"""Profile the ClinPGx bulk TSV files: row counts, key uniqueness, null rate of key
columns, multi-valued fields (delimiter detection) and cross-file foreign-key coverage.

Read-only. Standard library only.  Usage:
    python3 profile_clinpgx.py /path/to/work/clinpgx            > profile.md
"""
import csv, sys, os, re, collections, json

csv.field_size_limit(10**9)
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as fh:
        r = csv.reader(fh, delimiter="\t")
        h = next(r)
        rows = [dict(zip(h, row)) for row in r]
    return h, rows


def nullrate(rows, col):
    n = len(rows)
    e = sum(1 for r in rows if r[col].strip() == "")
    return e, n, (100.0 * e / n if n else 0.0)


def dupes(rows, cols):
    c = collections.Counter(tuple(r[k] for k in cols) for r in rows)
    return sum(1 for v in c.values() if v > 1), sum(v - 1 for v in c.values() if v > 1)


def delim_scan(rows, col, cands=(";", ", ", ",", "|")):
    out = {}
    for d in cands:
        k = sum(1 for r in rows if d in r[col])
        if k:
            out[d] = k
    return out


def section(t):
    print(f"\n### {t}\n")


F = {
    "genes": ("genes/genes.tsv", ["PharmGKB Accession Id"], ["PharmGKB Accession Id", "Symbol", "HGNC ID", "NCBI Gene ID", "Ensembl Id", "Chromosome", "Chromosomal Start - GRCh38"]),
    "drugs": ("drugs/drugs.tsv", ["PharmGKB Accession Id"], ["PharmGKB Accession Id", "Name", "Type", "RxNorm Identifiers", "ATC Identifiers"]),
    "chemicals": ("chemicals/chemicals.tsv", ["PharmGKB Accession Id"], ["PharmGKB Accession Id", "Name", "Type"]),
    "variants": ("variants/variants.tsv", ["Variant ID"], ["Variant ID", "Variant Name", "Gene IDs", "Gene Symbols", "Location"]),
    "clinicalVariants": ("clinicalVariants/clinicalVariants.tsv", ["variant", "gene", "level of evidence", "chemicals", "phenotypes", "type"], ["variant", "gene", "type", "level of evidence", "chemicals", "phenotypes"]),
    "summary_annotations": ("summaryAnnotations/summary_annotations.tsv", ["Summary Annotation ID"], ["Summary Annotation ID", "Variant/Haplotypes", "Gene", "Level of Evidence", "Drug(s)", "Phenotype(s)"]),
    "summary_ann_alleles": ("summaryAnnotations/summary_ann_alleles.tsv", ["Summary Annotation ID", "Genotype/Allele"], ["Summary Annotation ID", "Genotype/Allele", "Allele Function"]),
    "summary_ann_evidence": ("summaryAnnotations/summary_ann_evidence.tsv", ["Summary Annotation ID", "Evidence ID"], ["Summary Annotation ID", "Evidence ID", "PMID"]),
    "summary_ann_history": ("summaryAnnotations/summary_ann_history.tsv", ["Summary Annotation ID", "Date (YYYY-MM-DD)", "Type", "Comment"], ["Summary Annotation ID", "Date (YYYY-MM-DD)"]),
    "var_drug_ann": ("variantAnnotations/var_drug_ann.tsv", ["Variant Annotation ID"], ["Variant Annotation ID", "Variant/Haplotypes", "Gene", "Drug(s)", "PMID"]),
    "var_pheno_ann": ("variantAnnotations/var_pheno_ann.tsv", ["Variant Annotation ID"], ["Variant Annotation ID", "Variant/Haplotypes", "Gene", "Drug(s)", "PMID"]),
    "var_fa_ann": ("variantAnnotations/var_fa_ann.tsv", ["Variant Annotation ID"], ["Variant Annotation ID", "Variant/Haplotypes", "Gene", "Drug(s)", "PMID"]),
    "study_parameters": ("variantAnnotations/study_parameters.tsv", ["Study Parameters ID"], ["Study Parameters ID", "Variant Annotation ID"]),
    "drugLabels": ("drugLabels/drugLabels.tsv", ["PharmGKB ID"], ["PharmGKB ID", "Source", "Chemicals", "Genes"]),
    "drugLabels.byGene": ("drugLabels/drugLabels.byGene.tsv", ["Gene ID"], ["Gene ID", "Gene Symbol", "Label IDs"]),
    "phenotypes": ("phenotypes/phenotypes.tsv", ["PharmGKB Accession Id"], ["PharmGKB Accession Id", "Name"]),
    "relationships": ("relationships/relationships.tsv", ["Entity1_id", "Entity1_type", "Entity2_id", "Entity2_type", "Evidence", "Association", "PK", "PD", "PMIDs"], ["Entity1_id", "Entity1_type", "Entity2_id", "Entity2_type"]),
    "automated_annotations": ("automated_annotations/automated_annotations.tsv", ["Chemical ID", "Variation ID", "Literature ID", "Sentence"], ["Chemical ID", "Variation ID", "Gene IDs", "PMID"]),
}

D = {}
print("# ClinPGx bulk file profile\n")
print("| file | rows | cols | key columns | key dupes (groups/extra rows) | key null % |")
print("|---|---|---|---|---|---|")
for name, (rel, key, nullcols) in F.items():
    h, rows = read(rel)
    D[name] = rows
    dg, de = dupes(rows, key)
    kn = "; ".join(f"{c}: {nullrate(rows, c)[2]:.1f}" for c in key[:1])
    print(f"| {name} | {len(rows)} | {len(h)} | {' + '.join(key)} | {dg}/{de} | {kn} |")

section("Null rate of selected columns (% empty)")
for name, (rel, key, nullcols) in F.items():
    rows = D[name]
    print(f"- **{name}**: " + ", ".join(f"{c} {nullrate(rows, c)[2]:.1f}%" for c in nullcols))

section("Multi-valued fields: delimiter evidence (number of rows containing the delimiter)")
mv = [
    ("genes", "Alternate Names"), ("genes", "Alternate Symbols"), ("genes", "Cross-references"),
    ("drugs", "Generic Names"), ("drugs", "Trade Names"), ("drugs", "Cross-references"), ("drugs", "Type"),
    ("drugs", "External Vocabulary"), ("drugs", "RxNorm Identifiers"), ("drugs", "ATC Identifiers"), ("drugs", "Dosing Guideline Sources"),
    ("variants", "Gene IDs"), ("variants", "Gene Symbols"), ("variants", "Synonyms"),
    ("clinicalVariants", "variant"), ("clinicalVariants", "chemicals"), ("clinicalVariants", "phenotypes"), ("clinicalVariants", "type"),
    ("summary_annotations", "Variant/Haplotypes"), ("summary_annotations", "Drug(s)"), ("summary_annotations", "Phenotype(s)"), ("summary_annotations", "Level Modifiers"),
    ("var_drug_ann", "Variant/Haplotypes"), ("var_drug_ann", "Drug(s)"), ("var_drug_ann", "Phenotype Category"), ("var_pheno_ann", "Drug(s)"),
    ("drugLabels", "Chemicals"), ("drugLabels", "Genes"), ("drugLabels", "Variants/Haplotypes"),
    ("drugLabels.byGene", "Label IDs"),
    ("phenotypes", "Alternate Names"), ("phenotypes", "External Vocabulary"),
    ("relationships", "Evidence"), ("relationships", "PMIDs"),
]
for name, col in mv:
    rows = D[name]
    print(f"- {name}.`{col}`: {delim_scan(rows, col)}")

section("Observed value sets (low-cardinality)")
for name, col in [("clinicalVariants", "level of evidence"), ("clinicalVariants", "type"), ("summary_annotations", "Level of Evidence"),
                  ("summary_annotations", "Phenotype Category"), ("summary_ann_alleles", "Allele Function"),
                  ("summary_ann_evidence", "Evidence Type"), ("summary_ann_history", "Type"),
                  ("drugs", "Type"), ("chemicals", "Type"), ("drugLabels", "Source"), ("drugLabels", "Testing Level"),
                  ("relationships", "Entity1_type"), ("relationships", "Entity2_type"), ("relationships", "Association"),
                  ("study_parameters", "Study Type"), ("study_parameters", "Biogeographical Groups"), ("drugs", "Top CPIC Pairs Level"),
                  ("genes", "Chromosome")]:
    c = collections.Counter(r[col] for r in D[name])
    print(f"- {name}.`{col}` ({len(c)} distinct): {dict(c.most_common(12))}")

section("Foreign-key coverage (child value found in parent key)")


def cover(label, child_vals, parent_set):
    vals = [v for v in child_vals if v != ""]
    miss = [v for v in vals if v not in parent_set]
    uniq_miss = sorted(set(miss))
    print(f"- {label}: {len(vals) - len(miss)}/{len(vals)} found ({100.0 * (len(vals) - len(miss)) / max(1, len(vals)):.1f}%); "
          f"distinct missing {len(uniq_miss)} e.g. {uniq_miss[:5]}")


gene_ids = {r["PharmGKB Accession Id"] for r in D["genes"]}
gene_sym = {r["Symbol"] for r in D["genes"]}
sym_count = collections.Counter(r["Symbol"] for r in D["genes"])
print(f"- genes.Symbol is NOT unique: {sum(1 for v in sym_count.values() if v > 1)} duplicated symbols (e.g. {[k for k, v in sym_count.items() if v > 1][:5]})")
chem_ids = {r["PharmGKB Accession Id"] for r in D["chemicals"]}
chem_names = {r["Name"].lower() for r in D["chemicals"]}
drug_ids = {r["PharmGKB Accession Id"] for r in D["drugs"]}
print(f"- drugs subset of chemicals (by id): {len(drug_ids & chem_ids)}/{len(drug_ids)}")
cover("clinicalVariants.gene -> genes.Symbol", [r["gene"] for r in D["clinicalVariants"]], gene_sym)
cover("summary_annotations.Gene -> genes.Symbol", [r["Gene"] for r in D["summary_annotations"]], gene_sym)
cover("var_drug_ann.Gene -> genes.Symbol", [r["Gene"] for r in D["var_drug_ann"]], gene_sym)
cover("var_pheno_ann.Gene -> genes.Symbol", [r["Gene"] for r in D["var_pheno_ann"]], gene_sym)
cover("var_fa_ann.Gene -> genes.Symbol", [r["Gene"] for r in D["var_fa_ann"]], gene_sym)
cover("variants.Gene IDs(split ',') -> genes.id", [g.strip() for r in D["variants"] for g in r["Gene IDs"].split(",")], gene_ids)
cover("drugLabels.byGene.Gene ID -> genes.id", [r["Gene ID"] for r in D["drugLabels.byGene"]], gene_ids)
sa_ids = {r["Summary Annotation ID"] for r in D["summary_annotations"]}
cover("summary_ann_alleles.id -> summary_annotations", [r["Summary Annotation ID"] for r in D["summary_ann_alleles"]], sa_ids)
cover("summary_ann_evidence.id -> summary_annotations", [r["Summary Annotation ID"] for r in D["summary_ann_evidence"]], sa_ids)
cover("summary_ann_history.id -> summary_annotations", [r["Summary Annotation ID"] for r in D["summary_ann_history"]], sa_ids)
va_ids = {r["Variant Annotation ID"] for n in ("var_drug_ann", "var_pheno_ann", "var_fa_ann") for r in D[n]}
print(f"- variant annotation IDs unique across the 3 files: total {sum(len(D[n]) for n in ('var_drug_ann', 'var_pheno_ann', 'var_fa_ann'))} rows, {len(va_ids)} distinct ids")
cover("study_parameters.Variant Annotation ID -> var_*_ann", [r["Variant Annotation ID"] for r in D["study_parameters"]], va_ids)
ev_va = [r["Evidence ID"] for r in D["summary_ann_evidence"] if r["Evidence Type"].startswith("Variant")]
cover("summary_ann_evidence.Evidence ID (variant-type) -> var_*_ann", ev_va, va_ids)
dl_ids = {r["PharmGKB ID"] for r in D["drugLabels"]}
ev_lab = [r["Evidence ID"] for r in D["summary_ann_evidence"] if r["Evidence Type"].startswith("Drug Label")]
cover("summary_ann_evidence.Evidence ID (label-type) -> drugLabels", ev_lab, dl_ids)
cover("relationships.Entity1_id (Gene) -> genes", [r["Entity1_id"] for r in D["relationships"] if r["Entity1_type"] == "Gene"], gene_ids)
cover("relationships.Entity2_id (Chemical) -> chemicals", [r["Entity2_id"] for r in D["relationships"] if r["Entity2_type"] == "Chemical"], chem_ids)
ph_ids = {r["PharmGKB Accession Id"] for r in D["phenotypes"]}
cover("relationships.Entity2_id (Disease/Phenotype) -> phenotypes", [r["Entity2_id"] for r in D["relationships"] if r["Entity2_type"] in ("Disease", "Phenotype")], ph_ids)
var_ids = {r["Variant ID"] for r in D["variants"]}
cover("relationships.Entity1_id (SNV) -> variants.Variant ID", [r["Entity1_id"] for r in D["relationships"] if r["Entity1_type"] in ("SNV", "Variant")], var_ids)

section("Semicolon/comma token coverage: drug names -> chemicals.Name")
cv_tokens = [t.strip() for r in D["clinicalVariants"] for t in r["chemicals"].split(";") if t.strip()]
miss = [t for t in cv_tokens if t.lower() not in chem_names]
print(f"- clinicalVariants.chemicals tokens (split ';') matched by lower(chemicals.Name): {len(cv_tokens) - len(miss)}/{len(cv_tokens)}; missing e.g. {sorted(set(miss))[:8]}")
sa_tokens = [t.strip() for r in D["summary_annotations"] for t in r["Drug(s)"].split(";") if t.strip()]
miss = [t for t in sa_tokens if t.lower() not in chem_names]
print(f"- summary_annotations.Drug(s) tokens matched: {len(sa_tokens) - len(miss)}/{len(sa_tokens)}; missing e.g. {sorted(set(miss))[:8]}")
dn = collections.Counter(r["Name"].lower() for r in D["chemicals"])
print(f"- chemicals.Name case-insensitive duplicates: {sum(1 for v in dn.values() if v > 1)}")

section("clinicalVariants.tsv vs summary_annotations.tsv (are they the same 5192 rows?)")
sa_key = collections.defaultdict(list)
for r in D["summary_annotations"]:
    n = lambda x: x.replace(";", ",")   # summary_* files use ';', clinicalVariants.tsv uses ','
    sa_key[(n(r["Variant/Haplotypes"]), n(r["Gene"]), r["Level of Evidence"], n(r["Drug(s)"]), n(r["Phenotype(s)"]))].append(r["Summary Annotation ID"])
hit = amb = miss = 0
for r in D["clinicalVariants"]:
    k = (r["variant"], r["gene"], r["level of evidence"], r["chemicals"], r["phenotypes"])
    ids = sa_key.get(k, [])
    if len(ids) == 1: hit += 1
    elif len(ids) > 1: amb += 1
    else: miss += 1
print(f"- natural-key join after normalising ';'->',' (variant, gene, level, chemicals, phenotypes): unique match {hit}, ambiguous {amb}, no match {miss}")
cvs = collections.Counter((r["variant"], r["gene"], r["level of evidence"], r["chemicals"], r["phenotypes"]) for r in D["clinicalVariants"])
sac = collections.Counter((n(r["Variant/Haplotypes"]), n(r["Gene"]), r["Level of Evidence"], n(r["Drug(s)"]), n(r["Phenotype(s)"])) for r in D["summary_annotations"])
print(f"- multiset identical (clinicalVariants == summary_annotations on those 5 fields): {cvs == sac}")

section("Gene location (GRCh38) availability")
g38 = sum(1 for r in D["genes"] if r["Chromosomal Start - GRCh38"])
print(f"- genes with GRCh38 start: {g38}/{len(D['genes'])}; Has Variant Annotation=Yes: {sum(1 for r in D['genes'] if r['Has Variant Annotation']=='Yes')}; Has CPIC Dosing Guideline=Yes: {sum(1 for r in D['genes'] if r['Has CPIC Dosing Guideline']=='Yes')}")
loc = [r["Location"] for r in D["variants"]]
print(f"- variants.Location patterns: {collections.Counter(re.sub(r'[0-9]+', 'N', x)[:22] for x in loc).most_common(6)}")
print(f"- variants with rsID-style name: {sum(1 for r in D['variants'] if re.fullmatch(r'rs[0-9]+', r['Variant Name']))}/{len(D['variants'])}")
print(f"- clinicalVariants.variant forms: rsID-only {sum(1 for r in D['clinicalVariants'] if re.fullmatch(r'rs[0-9]+', r['variant']))}, star-allele/haplotype-like {sum(1 for r in D['clinicalVariants'] if '*' in r['variant'])}, other {sum(1 for r in D['clinicalVariants'] if not re.fullmatch(r'rs[0-9]+', r['variant']) and '*' not in r['variant'])}")

section("JSON files")
gdir = os.path.join(ROOT, "guidelineAnnotations.json")
gl = [f for f in os.listdir(gdir) if f.endswith(".json")]
src = collections.Counter()
nrg = nrc = 0
for f in gl:
    d = json.load(open(os.path.join(gdir, f)))["guideline"]
    src[d.get("source")] += 1
    nrg += len(d.get("relatedGenes", [])); nrc += len(d.get("relatedChemicals", []))
print(f"- guidelineAnnotations.json: {len(gl)} files; by source {dict(src)}; gene links {nrg}; chemical links {nrc}")
pw = json.load(open(os.path.join(ROOT, "pathways.json", "pathways.json")))
print(f"- pathways.json: {len(pw)} pathways; gene links {sum(len(p.get('genes', [])) for p in pw)}; chemical links {sum(len(p.get('chemicals', [])) for p in pw)}; interactions {sum(len(p.get('interactions', [])) for p in pw)}")
cp = list(csv.reader(open(os.path.join(ROOT, "cpic-genes-drugs.tsv"), encoding="utf-8"), delimiter="\t"))
print(f"- cpic-genes-drugs.tsv: {len(cp) - 1} rows; header {cp[0]}")
