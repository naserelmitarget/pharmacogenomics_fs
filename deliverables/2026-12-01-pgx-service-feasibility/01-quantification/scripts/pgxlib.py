"""Shared paths, loaders and parsers for the PGx quantification (piece 1).

Inputs are read-only. Paths are derived from this file's location so the
scripts run unchanged on any checkout:
    <BASE>/deliverables/<task>/01-quantification/scripts/pgxlib.py
Override with env vars PGXQ_BASE, PGXQ_OUT, PGXQ_SCRATCH.
"""
from __future__ import annotations

import csv
import glob
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("PGXQ_OUT", HERE.parent))
BASE = Path(os.environ.get("PGXQ_BASE", HERE.parents[3]))
CLINPGX = BASE / "work" / "clinpgx"
PHARMCAT = BASE / "PharmCAT"
CONFIG = HERE / "config"
TABLES = OUT_DIR / "tables"
SCRATCH = Path(os.environ.get("PGXQ_SCRATCH", Path(tempfile.gettempdir()) / "pgxq_scratch"))
TABLES.mkdir(parents=True, exist_ok=True)
SCRATCH.mkdir(parents=True, exist_ok=True)

PARAMS = json.loads((CONFIG / "params.json").read_text())
LEVEL_ORDER = PARAMS["level_order"]
LEVEL_RANK = {lv: i for i, lv in enumerate(LEVEL_ORDER)}

# --------------------------------------------------------------------------- files
FILES = {
    "summary_annotations": CLINPGX / "summaryAnnotations/summary_annotations.tsv",
    "summary_ann_alleles": CLINPGX / "summaryAnnotations/summary_ann_alleles.tsv",
    "summary_ann_evidence": CLINPGX / "summaryAnnotations/summary_ann_evidence.tsv",
    "clinical_variants": CLINPGX / "clinicalVariants/clinicalVariants.tsv",
    "variants": CLINPGX / "variants/variants.tsv",
    "genes": CLINPGX / "genes/genes.tsv",
    "drugs": CLINPGX / "drugs/drugs.tsv",
    "chemicals": CLINPGX / "chemicals/chemicals.tsv",
    "var_drug_ann": CLINPGX / "variantAnnotations/var_drug_ann.tsv",
    "var_pheno_ann": CLINPGX / "variantAnnotations/var_pheno_ann.tsv",
    "var_fa_ann": CLINPGX / "variantAnnotations/var_fa_ann.tsv",
    "study_parameters": CLINPGX / "variantAnnotations/study_parameters.tsv",
    "drug_labels": CLINPGX / "drugLabels/drugLabels.tsv",
    "drug_labels_by_gene": CLINPGX / "drugLabels/drugLabels.byGene.tsv",
    "cpic_genes_drugs": CLINPGX / "cpic-genes-drugs.tsv",
    "phenotypes": CLINPGX / "phenotypes/phenotypes.tsv",
    "relationships": CLINPGX / "relationships/relationships.tsv",
    "pharmcat_positions_vcf": PHARMCAT / "pharmcat_positions.vcf",
    "pharmcat_regions_bed": PHARMCAT / "pharmcat_regions.bed",
    "pharmcat_genes_drugs_md": PHARMCAT / "docs/Genes-Drugs.md",
    "pharmcat_phenotypes_tsv": PHARMCAT / "docs/phenotypes.tsv",
}
PHARMCAT_DEFS = PHARMCAT / "src/main/resources/org/pharmgkb/pharmcat/definition/alleles"
GUIDELINE_DIR = CLINPGX / "guidelineAnnotations.json"


def read_tsv(key_or_path, **kw) -> pd.DataFrame:
    p = FILES.get(key_or_path, key_or_path)
    return pd.read_csv(p, sep="\t", dtype=str, keep_default_na=False, **kw)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save(df: pd.DataFrame, name: str, index=False):
    """Write a final table to tables/ (CSV)."""
    df.to_csv(TABLES / name, index=index)
    return df


def spickle(obj, name):
    pd.to_pickle(obj, SCRATCH / name)


def lpickle(name):
    return pd.read_pickle(SCRATCH / name)


def ordered(values, order):
    rank = {v: i for i, v in enumerate(order)}
    return sorted(values, key=lambda v: rank.get(v, len(order)))


# --------------------------------------------------------------------------- splitting
def split(s: str, sep: str) -> list[str]:
    return [t.strip() for t in str(s).split(sep) if t.strip()] if s else []


_PHENO_PREFIX = r"(?:Side Effect|Disease|Other|Efficacy|PK|PD)"


def split_typed_terms(s: str) -> list[tuple[str, str]]:
    """'Side Effect:X, Disease:Diabetes Mellitus, Type 2' -> [('Side Effect','X'),('Disease','Diabetes Mellitus, Type 2')]"""
    if not s:
        return []
    if '"' in s:  # list was CSV-quoted because an item contains ', '
        parts = next(csv.reader([s], skipinitialspace=True))
    else:
        parts = re.split(r", (?=" + _PHENO_PREFIX + r":)", s)
    out = []
    for p in parts:
        m = re.match(r"^(" + _PHENO_PREFIX + r"):(.*)$", p.strip())
        out.append((m.group(1), m.group(2).strip()) if m else ("", p.strip()))
    return out


class DrugSplitter:
    """Variant-annotation Drug(s) fields use ', ' as separator but some ClinPGx
    drug-class names contain ', ' (e.g. 'Ace Inhibitors, Plain'). Greedy longest
    match against the chemical vocabulary; unknown pieces are kept and logged."""

    def __init__(self, names):
        self.vocab = {n.lower() for n in names}
        self.unknown = {}

    def __call__(self, s: str) -> list[str]:
        if not s:
            return []
        if '"' in s:  # whole list CSV-quoted when an item contains ', '
            return [t.strip() for t in next(csv.reader([s], skipinitialspace=True)) if t.strip()]
        toks = s.split(", ")
        out, i = [], 0
        while i < len(toks):
            hit = None
            for j in range(len(toks), i, -1):
                cand = ", ".join(toks[i:j])
                if cand.lower() in self.vocab:
                    hit = (cand, j)
                    break
            if hit is None:
                cand = toks[i].strip()
                self.unknown[cand] = self.unknown.get(cand, 0) + 1
                hit = (cand, i + 1)
            out.append(hit[0].strip())
            i = hit[1]
        return out


# --------------------------------------------------------------------------- entity typing
RS_RE = re.compile(r"^rs\d+$")
HGVS_RE = re.compile(r"(?:^|\b)(?:NC|NG|NM|NT|NW|NR|NP)_\d+(?:\.\d+)?:[cgmnpr]\.|^chr[\dXYM]+[:_]\d+")
PHENO_GROUP_RE = re.compile(PARAMS["gene_phenotype_group_regex"], re.I)
PLACEHOLDER_RE = re.compile(r"^\S+ haplotype$|^[A-Z0-9][A-Z0-9-]*$")


def entity_type(tok: str) -> str:
    t = tok.strip()
    if RS_RE.match(t):
        return "rsID"
    if HGVS_RE.search(t):
        return "HGVS/positional"
    if "*" in t:
        return "star_allele"
    if PHENO_GROUP_RE.search(t):
        return "gene_phenotype_group"
    if PLACEHOLDER_RE.match(t):
        return "gene_level_placeholder"
    return "named_haplotype"


def star_gene(tok: str) -> str:
    return tok.split("*", 1)[0].strip() if "*" in tok else ""


def normalise_token(tok: str, etype: str, rs_map: dict) -> str:
    t = re.sub(r"\s+", " ", tok.strip())
    if etype == "rsID":
        t = t.lower()
        return rs_map.get(t, t)
    if etype == "star_allele":
        t = re.sub(r"\s*\*\s*", "*", t)
    return t


def core_allele(norm: str, etype: str) -> str:
    """Sensitivity collapse: HLA to 2 fields, star sub-alleles (*4A, *45.001) to core."""
    if etype != "star_allele":
        return norm
    gene, allele = norm.split("*", 1)
    if gene.startswith("HLA-"):
        allele = ":".join(allele.split(":")[:2])
    else:
        allele = re.sub(r"^(\d+)(?:[A-Z]+|\.\d+)$", r"\1", allele)
    return f"{gene}*{allele}"


def rs_merge_map(variants: pd.DataFrame) -> dict:
    """retired/synonym rsID -> current ClinPGx Variant Name (only unambiguous)."""
    names = set(variants["Variant Name"])
    cand = {}
    for name, syn in zip(variants["Variant Name"], variants["Synonyms"]):
        for t in split(syn, ","):
            if RS_RE.match(t) and t != name and t not in names:
                cand.setdefault(t, set()).add(name)
    return {k: next(iter(v)) for k, v in cand.items() if len(v) == 1}


# --------------------------------------------------------------------------- HGVS c.
C_POS_RE = re.compile(r"^([-*]?)(\d+)(?:([+-])(\d+))?")


def parse_c(pos: str):
    """'219-237A>G' -> ('', 219, -237); '-806C>T' -> ('-', 806, 0); '*45+3' -> ('*',45,3)"""
    m = C_POS_RE.match(pos)
    if not m:
        return None
    pre, base, sgn, off = m.group(1), int(m.group(2)), m.group(3), m.group(4)
    o = 0 if off is None else (int(off) if sgn == "+" else -int(off))
    return pre, base, o


def c_class(pre: str, off: int, in_gene_body: bool, P=PARAMS) -> str:
    a = abs(off)
    if off != 0:
        if pre == "":
            if a <= P["splice_canonical_max_offset"]:
                return "splice_canonical"
            if a <= P["splice_region_max_offset"]:
                return "splice_region"
            if a <= P["near_intronic_max_offset"]:
                return "intronic_near_exon"
            return "intronic_deep"
        # intron inside a UTR (c.-N+k / c.*N+k)
        return "intronic_near_exon" if a <= P["near_intronic_max_offset"] else "intronic_deep"
    if pre == "":
        return "coding"
    if pre == "-":
        return "utr5" if in_gene_body else "upstream_flank"
    return "utr3" if in_gene_body else "downstream_flank"


REGION_ORDER = ["coding", "splice_canonical", "splice_region", "intronic_near_exon", "utr5", "utr3",
                "intronic_deep", "noncoding_transcript", "upstream_flank", "downstream_flank",
                "intragenic_unresolved", "outside_gene_body_unresolved"]
REGION_BUCKET = {
    "coding": "coding/splice",
    "splice_canonical": "coding/splice",
    "splice_region": "coding/splice",
    "intronic_near_exon": "near-exon intronic (9-50 bp)",
    "utr5": "UTR",
    "utr3": "UTR",
    "intronic_deep": "deep intronic (>50 bp)",
    "noncoding_transcript": "non-coding transcript",
    "upstream_flank": "upstream/downstream/intergenic",
    "downstream_flank": "upstream/downstream/intergenic",
    "intragenic_unresolved": "unresolved (in gene body)",
    "outside_gene_body_unresolved": "upstream/downstream/intergenic",
}
BUCKET_ORDER = ["coding/splice", "near-exon intronic (9-50 bp)", "UTR", "deep intronic (>50 bp)",
                "non-coding transcript", "upstream/downstream/intergenic", "unresolved (in gene body)"]


def nc_to_chr(acc: str) -> str:
    m = re.match(r"^NC_0*(\d+)\.\d+$", acc)
    if not m:
        return ""
    n = int(m.group(1))
    return {23: "chrX", 24: "chrY", 12920: "chrM"}.get(n, f"chr{n}")


# --------------------------------------------------------------------------- reference tables
def load_rules(name):
    return read_tsv(CONFIG / name)


def guideline_table() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(str(GUIDELINE_DIR / "PA*.json"))):
        g = json.load(open(f))["guideline"]
        genes = [x.get("symbol", "") for x in g.get("relatedGenes", [])] or [""]
        chems = [x.get("name", "") for x in g.get("relatedChemicals", [])] or [""]
        for ge in genes:
            for ch in chems:
                rows.append({"guideline_id": g["id"], "source": g.get("source", ""), "name": g.get("name", ""),
                             "recommendation": g.get("recommendation"), "gene": ge, "drug": ch.lower()})
    return pd.DataFrame(rows)


def pharmcat_genes_drugs():
    """Parse PharmCAT docs/Genes-Drugs.md -> (matched_genes, outside_genes, drug table)."""
    txt = FILES["pharmcat_genes_drugs_md"].read_text()
    sec_match = txt.split("### Genes PharmCAT will attempt to match")[1].split("### Genes handled by outside callers")[0]
    sec_out = txt.split("### Genes handled by outside callers")[1].split("## Drugs")[0]
    sec_drugs = txt.split("## Drugs")[1]
    gre = re.compile(r"^\| \[([^\]]+)\]", re.M)
    matched, outside = gre.findall(sec_match), gre.findall(sec_out)
    drows = []
    for line in sec_drugs.splitlines():
        if line.startswith("| ") and not line.startswith("| Drug") and not line.startswith("| :"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            drows.append({"drug": cells[0].lower(), "CPIC": bool(cells[1]), "DPWG": bool(cells[2]),
                          "FDA_label": bool(cells[3]), "FDA_PGx_assoc": bool(cells[4])})
    m = re.search(r"lists the (\d+) drugs", sec_drugs)
    stated = int(m.group(1)) if m else None
    return matched, outside, pd.DataFrame(drows), stated


def pharmcat_positions() -> pd.DataFrame:
    rows = []
    with open(FILES["pharmcat_positions_vcf"]) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            info = f[7]
            gene = info.split("PX=")[1].split(";")[0] if "PX=" in info else ""
            rows.append({"chrom": f[0], "pos": int(f[1]), "id": f[2], "ref": f[3], "alt": f[4],
                         "gene": gene, "poi": "POI" in info.split(";")})
    return pd.DataFrame(rows)


def pharmcat_definitions() -> dict:
    out = {}
    for f in sorted(PHARMCAT_DEFS.glob("*_translation.json")):
        d = json.load(open(f))
        out[d["gene"]] = d
    return out


def pharmcat_named_alleles() -> dict:
    df = read_tsv("pharmcat_phenotypes_tsv").fillna("")  # rows are ragged (trailing tabs missing)
    return {g: set(split(a, ";")) for g, a in zip(df["Gene"], df["Named Alleles"])}
