#!/usr/bin/env python3
"""Independent recount of the 01-quantification headline numbers (piece 6, validation).

Written from the ClinPGx README PDFs and the raw files only; it does not import or copy
01-quantification/scripts. Reads inputs read-only; writes recount_results.csv next to itself.

Usage:  python recount.py [PROJECT_ROOT]
PROJECT_ROOT defaults to four levels above this file (…/Pharmacogenomics).
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[2]
CP = ROOT / "work" / "clinpgx"
PC = ROOT / "PharmCAT"
QT = HERE.parent / "01-quantification" / "tables"  # only used to read their numbers for comparison

LEVELS = ["1A", "1B", "2A", "2B", "3", "4"]
RANK = {lv: i for i, lv in enumerate(LEVELS)}

RS = re.compile(r"^rs\d+$")
# HGVS-like or positional token: "c.1236G>A (HapB3)", "DPYD c.1129-5923C>G", "chr1:97306236 (GRCh38)"
HGVS = re.compile(r"(^|\s)[cgmnpr]\.[-*0-9]|^chr[0-9XYM]+:\d+")
PHENO_GROUP = re.compile(r"metaboli[sz]er|acetylator|activity|deficiency", re.I)
PLACEHOLDER = re.compile(r"^[A-Z0-9-]+ haplotype$")
BARE_GENE = re.compile(r"^[A-Z][A-Z0-9-]+$")


def read_tsv(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, sep="\t", dtype=str, keep_default_na=False)


def classify(tok: str) -> str:
    if RS.match(tok):
        return "rsid"
    if "*" in tok:
        return "star"
    if HGVS.search(tok):
        return "hgvs"
    if PHENO_GROUP.search(tok):
        return "pheno_group"
    if PLACEHOLDER.match(tok) or BARE_GENE.match(tok):
        return "placeholder"
    return "named"


def norm(tok: str, kind: str) -> str:
    t = re.sub(r"\s+", " ", tok.strip())
    if kind == "star":
        t = re.sub(r"\s*\*\s*", "*", t)
    if kind == "rsid":
        t = t.lower()
    return t


def tokens(field: str):
    for raw in field.split(","):
        t = raw.strip()
        if t:
            k = classify(t)
            yield norm(t, k), k


def split_semi(s: str):
    return [x.strip() for x in s.split(";") if x.strip()]


results: list[dict] = []


def put(hid: str, metric: str, value, note: str = "") -> None:
    results.append({"id": hid, "metric": metric, "recount": value, "note": note})


# ---------------------------------------------------------------- summary annotations
sa = read_tsv(CP / "summaryAnnotations" / "summary_annotations.tsv")
sa["lvl"] = sa["Level of Evidence"].str.strip().str.upper()
assert set(sa["lvl"]) <= set(LEVELS), set(sa["lvl"]) - set(LEVELS)

sa_ent: dict[tuple[str, str], str] = {}  # (norm token, kind) -> best level
sa_any: dict[str, set] = defaultdict(set)  # level -> set of (tok,kind)
for _, r in sa.iterrows():
    for t, k in tokens(r["Variant/Haplotypes"]):
        key = (t, k)
        sa_any[r["lvl"]].add(key)
        if key not in sa_ent or RANK[r["lvl"]] < RANK[sa_ent[key]]:
            sa_ent[key] = r["lvl"]

VAR = {"rsid", "hgvs"}
HAP = {"star", "named"}


def nv(keys):
    return sum(1 for _, k in keys if k in VAR)


def nh(keys):
    return sum(1 for _, k in keys if k in HAP)


put("H3", "SA distinct variants (rsID+HGVS)", nv(sa_ent))
put("H4", "SA distinct haplotypes (star+named)", nh(sa_ent))
sa_genes = {g for s in sa["Gene"] for g in split_semi(s)}
sa_drugs = {d.lower() for s in sa["Drug(s)"] for d in split_semi(s)}
put("H5", "SA distinct genes", len(sa_genes))
put("H5", "SA distinct drugs (lower-case)", len(sa_drugs))
put("Q5", "SA x drug rows (each SA row x each ';' drug)", sum(len(split_semi(s)) for s in sa["Drug(s)"]))

for lv in LEVELS:
    put(f"L{lv}", f"level {lv}: n SA rows", int((sa["lvl"] == lv).sum()))
    put(f"L{lv}", f"level {lv}: variants with >=1 annotation at level", nv(sa_any[lv]))
    put(f"L{lv}", f"level {lv}: haplotypes with >=1 annotation at level", nh(sa_any[lv]))
    best = [key for key, b in sa_ent.items() if b == lv]
    put(f"L{lv}", f"level {lv}: variants best level", nv(best))
    put(f"L{lv}", f"level {lv}: haplotypes best level", nh(best))

best12 = [key for key, b in sa_ent.items() if b in {"1A", "1B", "2A", "2B"}]
best1 = [key for key, b in sa_ent.items() if b in {"1A", "1B"}]
put("H7", "entities best level 1A-2B (var+hap)", nv(best12) + nh(best12))
put("H7", "  variants", nv(best12))
put("H7", "  haplotypes", nh(best12))
put("H8", "entities best level 1A/1B (var+hap)", nv(best1) + nh(best1))

# ---------------------------------------------------------------- variant annotations
va_keys: set = set()
va_kinds_raw: dict[str, set] = defaultdict(set)
for f in ["var_drug_ann", "var_pheno_ann", "var_fa_ann"]:
    d = read_tsv(CP / "variantAnnotations" / f"{f}.tsv")
    d = d[d["Drug(s)"].str.strip() != ""]
    for v in d["Variant/Haplotypes"]:
        for t, k in tokens(v):
            va_keys.add((t, k))
            va_kinds_raw[k].add(t)

union = set(sa_ent) | va_keys
put("H1", "SA or drug-linked VA: distinct variants (rsID+HGVS)", nv(union))
put("H1", "  of which rsID", sum(1 for _, k in union if k == "rsid"))
put("H1", "  of which HGVS/positional", sum(1 for _, k in union if k == "hgvs"),
    "; ".join(sorted(t for t, k in union if k == "hgvs")))
put("H2", "SA or drug-linked VA: distinct haplotypes (star+named)", nh(union))
put("H2", "  of which star", sum(1 for _, k in union if k == "star"))
put("H2", "  of which named", sum(1 for _, k in union if k == "named"),
    "; ".join(sorted(t for t, k in union if k == "named")))
put("H1/H2", "excluded: gene phenotype groups", sum(1 for _, k in union if k == "pheno_group"))
put("H1/H2", "excluded: placeholders / bare gene", sum(1 for _, k in union if k == "placeholder"),
    "; ".join(sorted(t for t, k in union if k == "placeholder")))

# HGVS-to-rsID dedup sensitivity: map HGVS tokens to rsIDs via variants.tsv synonyms
vt = read_tsv(CP / "variants" / "variants.tsv")
syn2rs: dict[str, set] = defaultdict(set)
for _, r in vt.iterrows():
    name = r["Variant Name"].strip()
    if not RS.match(name):
        continue
    for s in r["Synonyms"].split(","):
        syn2rs[s.strip()].add(name)
    loc = r["Location"].strip()
    if loc:
        syn2rs[loc].add(name)
rs_union = {t for t, k in union if k == "rsid"}
mapped = {}
for t, k in union:
    if k != "hgvs":
        continue
    probes = [t, re.sub(r"\s*\(.*\)$", "", t).split(" ")[-1]]
    m = re.match(r"chr1:(\d+)", t)
    if m:
        probes.append(f"NC_000001.11:{m.group(1)}")
    hits = set()
    for p in probes:
        for key, rs in syn2rs.items():
            if key == p or key.endswith(":" + p):
                hits |= rs
    mapped[t] = sorted(hits)
put("H1-sens", "HGVS tokens resolvable to an rsID already in the set",
    sum(1 for t, h in mapped.items() if h and set(h) & rs_union),
    "; ".join(f"{t} -> {','.join(h) or 'none'}" for t, h in mapped.items()))

# edge-case probes ------------------------------------------------------------
put("probe", "SA Drug(s) cells containing ',' (comma inside a drug name)",
    int(sa["Drug(s)"].str.contains(",").sum()))
put("probe", "SA Variant/Haplotypes leading/trailing whitespace", int((sa["Variant/Haplotypes"] != sa["Variant/Haplotypes"].str.strip()).sum()))
put("probe", "SA rows with empty Gene", int((sa["Gene"].str.strip() == "").sum()))
put("probe", "SA rows with multi-gene ';'", int(sa["Gene"].str.contains(";").sum()))
put("probe", "star tokens differing only by case (SA+VA)",
    sum(1 for v in pd.Series([t for t, k in union if k == "star"]).str.upper().value_counts() if v > 1))
put("probe", "star tokens without a gene prefix (start with '*')", sum(1 for t, k in union if k == "star" and t.startswith("*")))
put("probe", "rsIDs not a Variant Name in variants.tsv (possibly retired)",
    len(rs_union - set(vt["Variant Name"].str.strip().str.lower())))

# ---------------------------------------------------------------- CPIC
cp = read_tsv(CP / "cpic-genes-drugs.tsv")
cp["pair"] = list(zip(cp["Gene"].str.strip(), cp["Drug"].str.strip().str.lower()))
for lv in ["A", "B", "C", "D", "Retired"]:
    put("H9" if lv == "A" else "CPIC", f"CPIC level {lv}: distinct gene-drug pairs",
        cp.loc[cp["CPIC Level"].str.strip() == lv, "pair"].nunique())
sa_pairs = set()
for _, r in sa.iterrows():
    for g in split_semi(r["Gene"]):
        for d in split_semi(r["Drug(s)"]):
            sa_pairs.add((g, d.lower()))
put("H9", "CPIC A pairs with >=1 SA row on (gene, lower drug)",
    len(set(cp.loc[cp["CPIC Level"] == "A", "pair"]) & sa_pairs))

# ---------------------------------------------------------------- FDA labels
FDA_ORDER = ["Testing Required", "Testing Recommended", "Actionable PGx", "Informative PGx", "No Clinical PGx", ""]
dl = read_tsv(CP / "drugLabels" / "drugLabels.tsv")
fda = dl[dl["Source"].str.strip() == "FDA"]
best_fda: dict[tuple, str] = {}
for _, r in fda.iterrows():
    tl = r["Testing Level"].strip()
    for g in split_semi(r["Genes"]):
        for c in split_semi(r["Chemicals"]):
            p = (g, c.lower())
            if p not in best_fda or FDA_ORDER.index(tl) < FDA_ORDER.index(best_fda[p]):
                best_fda[p] = tl
for tl in FDA_ORDER:
    put("H10" if tl == "Testing Required" else "FDA", f"FDA pairs best testing level '{tl or '(blank)'}'",
        sum(1 for v in best_fda.values() if v == tl))
put("probe", "FDA labels with empty Genes (dropped from pairs)", int((fda["Genes"].str.strip() == "").sum()))

# ---------------------------------------------------------------- guideline annotations (H11)
src_pairs: dict[tuple, set] = defaultdict(set)
for jf in sorted((CP / "guidelineAnnotations.json").glob("*.json")):
    g = json.loads(jf.read_text())["guideline"]
    src = g.get("source", "")
    genes = [x.get("symbol", "") for x in g.get("relatedGenes", [])]
    chems = [x.get("name", "").lower() for x in g.get("relatedChemicals", [])]
    for ge in genes:
        for ch in chems:
            src_pairs[(ge, ch)].add(src)
cpic_dpwg = sum(1 for s in src_pairs.values() if {"CPIC", "DPWG"} <= s)
cpic_only = sum(1 for s in src_pairs.values() if "CPIC" in s and "DPWG" not in s)
dpwg_only = sum(1 for s in src_pairs.values() if "DPWG" in s and "CPIC" not in s)
put("H11", "guideline pairs CPIC and DPWG", cpic_dpwg)
put("H11", "guideline pairs CPIC (no DPWG)", cpic_only)
put("H11", "guideline pairs DPWG (no CPIC)", dpwg_only)

# ---------------------------------------------------------------- PharmCAT positions
vcf_rows = []
with open(PC / "pharmcat_positions.vcf") as fh:
    for line in fh:
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        info = dict(kv.split("=", 1) if "=" in kv else (kv, True) for kv in f[7].split(";"))
        vcf_rows.append({"chrom": f[0], "pos": int(f[1]), "id": f[2], "gene": info.get("PX", "")})
vcf = pd.DataFrame(vcf_rows)
put("H12", "PharmCAT VCF positions (data lines)", len(vcf))
put("H12", "  distinct chrom:pos", vcf[["chrom", "pos"]].drop_duplicates().shape[0])
put("Q4", "PharmCAT VCF positions with rsID", int(vcf["id"].str.match(r"^rs\d+").sum()))

gn = read_tsv(CP / "genes" / "genes.tsv")
gn = gn[(gn["Chromosomal Start - GRCh38"] != "") & (gn["Chromosomal Stop - GRCh38"] != "")]
gcoord = {r["Symbol"]: (r["Chromosome"], int(float(r["Chromosomal Start - GRCh38"])), int(float(r["Chromosomal Stop - GRCh38"])))
          for _, r in gn.iterrows()}


def in_own_gene(r) -> bool:
    for g in str(r["gene"]).split(","):
        c = gcoord.get(g)
        if c and c[0] == r["chrom"] and c[1] <= r["pos"] <= c[2]:
            return True
    return False


vcf["in_own_gene"] = vcf.apply(in_own_gene, axis=1)
put("H12/H13", "PharmCAT positions inside their own (PX) gene's GRCh38 start..stop, 1-based inclusive",
    int(vcf["in_own_gene"].sum()))
put("H12/H13", "PharmCAT positions outside their PX gene body (or no PX gene)",
    int((~vcf["in_own_gene"]).sum()),
    "; ".join(f"{r.gene or '-'}:{r.chrom}:{r.pos}:{r.id}" for r in vcf[~vcf["in_own_gene"]].itertuples()))
# zero-based-start sensitivity
vcf["in_own_gene_0b"] = vcf.apply(
    lambda r: any((c := gcoord.get(g)) and c[0] == r["chrom"] and c[1] < r["pos"] <= c[2] + 1 for g in str(r["gene"]).split(",")), axis=1)
put("H12/H13", "  sensitivity: same, treating genes.tsv start as 0-based", int(vcf["in_own_gene_0b"].sum()))

# ---------------------------------------------------------------- PharmCAT T2 overlap (simplified, H14)
defs_rs, defs_pos, defs_alleles = set(), set(), defaultdict(set)
for jf in sorted((PC / "src/main/resources/org/pharmgkb/pharmcat/definition/alleles").glob("*_translation.json")):
    d = json.loads(jf.read_text())
    for v in d["variants"]:
        if v.get("rsid"):
            defs_rs.add(v["rsid"].lower())
        defs_pos.add((v["chromosome"], v["position"]))
    for a in d["namedAlleles"]:
        defs_alleles[d["gene"]].add(a["name"])
ph = list(csv.reader(io.StringIO((PC / "docs" / "phenotypes.tsv").read_text()), delimiter="\t"))
for row in ph[1:]:
    if len(row) >= 2:
        for a in row[1].split(";"):
            defs_alleles[row[0]].add(a.strip())
pc_rs = set(vcf["id"].str.lower()) | defs_rs
vcf_pos = set(zip(vcf["chrom"], vcf["pos"]))
vt_idx = vt.assign(k=vt["Variant Name"].str.strip().str.lower()).set_index("k")
# variant -> gene map from SA rows (for haplotypes, gene is the prefix before '*')
t2 = 0
t2_var = 0
not_t2 = []
for (t, k), b in sa_ent.items():
    if b not in {"1A", "1B", "2A", "2B"} or k not in VAR | HAP:
        continue
    hit = False
    if k == "rsid":
        hit = t in pc_rs
        if not hit and t in vt_idx.index:
            # (a) a ClinPGx HGVS synonym tail (e.g. 'm.1555A>G') is a PharmCAT named allele
            tails = {x.strip().split(":", 1)[1] for x in vt_idx.at[t, "Synonyms"].split(",") if ":" in x}
            hit = any(tails & al for al in defs_alleles.values())
            # (b) strict same-site match: single-base ClinPGx location equal to a PharmCAT VCF position
            loc = vt_idx.at[t, "Location"]
            m = re.match(r"NC_0+(\d+)\.\d+:(\d+)$", loc)
            if not hit and m:
                hit = (f"chr{int(m.group(1))}", int(m.group(2))) in vcf_pos
    elif k == "star":
        g, _, a = t.partition("*")
        hit = ("*" + a) in defs_alleles.get(g, set()) or t in defs_alleles.get(g, set())
    elif k == "named":
        hit = any(t.endswith(x) or x in t for g in defs_alleles for x in defs_alleles[g] if len(x) > 3)
    t2 += hit
    t2_var += hit and k in VAR
    if not hit:
        not_t2.append(t)
put("H14", "level 1A-2B entities defined in PharmCAT (T2: rsID in VCF/defs, HGVS-name or exact single-base site; star/named allele in defs/phenotypes.tsv)", t2,
    "not defined: " + "; ".join(sorted(not_t2)))
put("H14", "  of which variants", t2_var)

# ---------------------------------------------------------------- H16 bounds (grouping rules not re-derived)
atc_by_name: dict[str, str] = {}
for f in ["chemicals/chemicals.tsv", "drugs/drugs.tsv"]:  # drugs.tsv read last so it wins
    t = read_tsv(CP / f)
    atc_by_name.update({n.strip().lower(): a.strip() for n, a in zip(t["Name"], t["ATC Identifiers"])})
sxd = [(r["Phenotype(s)"].strip(), d.lower()) for _, r in sa.iterrows() for d in split_semi(r["Drug(s)"])]
noatc = [(ph, d) for ph, d in sxd if not atc_by_name.get(d, "")]
put("H16", "SA x drug rows whose drug has no ATC code (upper bound for 'unmapped')", len(noatc))
put("H16", "  of which phenotype blank (lower bound for 'unmapped')", sum(1 for ph, _ in noatc if ph == ""))
put("H16", "SA x drug rows with blank phenotype", sum(1 for ph, _ in sxd if ph == ""))
put("H16", "distinct SA drugs without ATC", len({d for _, d in noatc}))

# ---------------------------------------------------------------- compare to their tables
out = pd.DataFrame(results)
out.to_csv(HERE / "recount_results.csv", index=False)
print(out.to_string(max_colwidth=120))
