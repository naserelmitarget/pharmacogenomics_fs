#!/usr/bin/env python3
"""
Collate a batch of per-sample PharmCAT results into cohort tables.

Outputs (prefix given by --out-prefix):
  <p>.diplotypes.tsv        one row per sample x gene: diplotype, phenotype, status
  <p>.allele_counts.tsv     allele counts and frequencies per gene x population
  <p>.phenotype_counts.tsv  phenotype counts per gene x population
  <p>.callrate.tsv          per gene: how often a confident call was obtained
  <p>.actionable.tsv        per sample: count of actionable phenotypes

Counting rules, stated because they change the numbers:
  * An allele frequency denominator counts only samples where the gene was
    confidently called. Samples with a missing-position flag are excluded from
    the frequency denominator and reported separately in the call-rate table.
    Pooling them would inflate the apparent frequency of reference alleles,
    which is the exact bias a PGx service must not introduce.
  * Diplotypes reported as several equally-scoring possibilities are counted
    as unresolved, never as the first listed option.
  * "Actionable" means a phenotype that is not the normal/reference category,
    using PharmCAT's own phenotype string. It is a yield measure, not a claim
    that the patient needs an intervention.
"""
import argparse
import csv
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

NORMAL_PHENOS = {
    "normal metabolizer", "normal function", "normal risk", "normal",
    "favorable response genotype", "reference/reference",
    "factor v leiden negative", "prothrombin 20210a negative",
    "normal transporter function", "indeterminate",
}


def is_actionable(pheno: str) -> bool:
    if not pheno:
        return False
    p = pheno.strip().lower()
    if p in NORMAL_PHENOS or p in {"n/a", "unknown", ""}:
        return False
    return True


def load_report_tsv(path):
    """PharmCAT's -reporterCallsOnlyTsv output. First line is a version banner."""
    rows = []
    with open(path) as fh:
        lines = fh.read().splitlines()
    if not lines:
        return rows
    start = 1 if lines[0].lower().startswith("pharmcat") else 0
    rd = csv.DictReader(lines[start:], delimiter="\t")
    for r in rd:
        rows.append({(k or "").strip(): (v or "").strip() for k, v in r.items()})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out-prefix", required=True)
    args = ap.parse_args()

    # Sample metadata (population labels etc.) from the manifest.
    meta = {}
    with open(args.manifest) as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            sid = (r.get("sample_id") or "").strip()
            if sid:
                meta[sid] = {k: (v or "").strip() for k, v in r.items()}

    extra_cols = []
    for c in ("population", "superpop", "sex"):
        if any(c in m for m in meta.values()):
            extra_cols.append(c)

    rows = []
    sample_dirs = sorted(glob.glob(os.path.join(args.batch_dir, "samples", "*")))
    for sd in sample_dirs:
        sid = os.path.basename(sd)
        gc = glob.glob(os.path.join(sd, "*.gene_calls.tsv"))
        # Never read a report for the built-in "PharmCAT" pseudo-sample (an
        # all-reference sample that older runs leaked into the output).
        rt = [x for x in glob.glob(os.path.join(sd, "*.report.tsv")) if ".PharmCAT." not in x]
        if not gc:
            print(f"  no gene_calls for {sid}", file=sys.stderr)
            continue

        status_by_gene, missing_by_gene = {}, {}
        with open(gc[0]) as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                status_by_gene[r["gene"]] = r["call_status"]
                missing_by_gene[r["gene"]] = r.get("n_missing_positions", "0")

        pheno_by_gene, dip_by_gene = {}, {}
        if rt:
            for r in load_report_tsv(rt[0]):
                g = r.get("Gene", "")
                if not g:
                    continue
                pheno_by_gene[g] = r.get("Phenotype", "")
                dip_by_gene[g] = r.get("Source Diplotype", "")

        m = meta.get(sid, {})
        for gene, status in status_by_gene.items():
            rows.append({
                "sample_id": sid,
                **{c: m.get(c, "") for c in extra_cols},
                "gene": gene,
                "call_status": status,
                "diplotype": dip_by_gene.get(gene, ""),
                "phenotype": pheno_by_gene.get(gene, ""),
                "n_missing_positions": missing_by_gene.get(gene, "0"),
                "actionable": "yes" if (status == "called" and is_actionable(pheno_by_gene.get(gene, ""))) else "no",
            })

    if not rows:
        print("no results found", file=sys.stderr)
        sys.exit(1)

    cols = (["sample_id"] + extra_cols +
            ["gene", "call_status", "diplotype", "phenotype", "n_missing_positions", "actionable"])
    with open(f"{args.out_prefix}.diplotypes.tsv", "w") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")

    group_col = "superpop" if "superpop" in extra_cols else ("population" if "population" in extra_cols else None)

    # ---- Allele counts. Only confidently called samples enter the denominator.
    allele_counts = defaultdict(Counter)     # (gene, group) -> allele -> count
    allele_totals = Counter()                # (gene, group) -> total alleles
    unresolved = Counter()                   # (gene, group) -> samples dropped
    for r in rows:
        if r["gene"] in {"CYP2D6", "HLA-A", "HLA-B", "MT-RNR1"}:
            continue  # never called from the VCF; counting them would mislead
        grp = r.get(group_col, "") if group_col else "ALL"
        if r["call_status"] != "called":
            unresolved[(r["gene"], grp)] += 1
            continue
        dip = r["diplotype"]
        if not dip or " OR " in dip:
            unresolved[(r["gene"], grp)] += 1
            continue
        parts = dip.split("/")
        if len(parts) != 2:
            unresolved[(r["gene"], grp)] += 1
            continue
        for a in parts:
            allele_counts[(r["gene"], grp)][a.strip()] += 1
            allele_totals[(r["gene"], grp)] += 1

    with open(f"{args.out_prefix}.allele_counts.tsv", "w") as fh:
        fh.write("gene\tgroup\tallele\tcount\ttotal_alleles\tfrequency\tn_samples_unresolved\n")
        for (gene, grp), ctr in sorted(allele_counts.items()):
            tot = allele_totals[(gene, grp)]
            for allele, n in ctr.most_common():
                fh.write(f"{gene}\t{grp}\t{allele}\t{n}\t{tot}\t{n/tot:.6f}\t{unresolved[(gene, grp)]}\n")

    # ---- Phenotype counts
    pheno_counts = defaultdict(Counter)
    for r in rows:
        if r["call_status"] != "called" or not r["phenotype"]:
            continue
        grp = r.get(group_col, "") if group_col else "ALL"
        pheno_counts[(r["gene"], grp)][r["phenotype"]] += 1
    with open(f"{args.out_prefix}.phenotype_counts.tsv", "w") as fh:
        fh.write("gene\tgroup\tphenotype\tn_samples\tn_called_samples\tproportion\tactionable\n")
        for (gene, grp), ctr in sorted(pheno_counts.items()):
            tot = sum(ctr.values())
            for ph, n in ctr.most_common():
                fh.write(f"{gene}\t{grp}\t{ph}\t{n}\t{tot}\t{n/tot:.6f}\t"
                         f"{'yes' if is_actionable(ph) else 'no'}\n")

    # ---- Call rate per gene
    per_gene = defaultdict(Counter)
    for r in rows:
        per_gene[r["gene"]][r["call_status"]] += 1
    with open(f"{args.out_prefix}.callrate.tsv", "w") as fh:
        fh.write("gene\tn_samples\tn_called\tn_called_with_missing\tn_ambiguous\tn_not_called\tcall_rate\n")
        for gene, ctr in sorted(per_gene.items()):
            tot = sum(ctr.values())
            c = ctr["called"]
            fh.write(f"{gene}\t{tot}\t{c}\t{ctr['called_with_missing_positions']}\t"
                     f"{ctr['ambiguous']}\t{ctr['not_called']}\t{c/tot:.4f}\n")

    # ---- Per-sample actionable yield
    by_sample = defaultdict(lambda: {"actionable": 0, "called": 0})
    for r in rows:
        if r["call_status"] == "called":
            by_sample[r["sample_id"]]["called"] += 1
            if r["actionable"] == "yes":
                by_sample[r["sample_id"]]["actionable"] += 1
    with open(f"{args.out_prefix}.actionable.tsv", "w") as fh:
        hdr = ["sample_id"] + extra_cols + ["n_genes_called", "n_actionable_phenotypes"]
        fh.write("\t".join(hdr) + "\n")
        for sid, d in sorted(by_sample.items()):
            m = meta.get(sid, {})
            fh.write("\t".join([sid] + [m.get(c, "") for c in extra_cols] +
                               [str(d["called"]), str(d["actionable"])]) + "\n")

    n_samples = len({r["sample_id"] for r in rows})
    with_any = sum(1 for d in by_sample.values() if d["actionable"] > 0)
    print(f"collated {n_samples} samples, {len(rows)} sample x gene rows", file=sys.stderr)
    print(f"samples with >=1 actionable phenotype: {with_any}/{n_samples} "
          f"({100*with_any/max(n_samples,1):.1f}%)", file=sys.stderr)


if __name__ == "__main__":
    main()
