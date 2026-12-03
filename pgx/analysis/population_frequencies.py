#!/usr/bin/env python3
"""
Build the population distribution of actionable pharmacogenomic alleles.

Inputs (produced by pgx/download/03_download_cpic.sh):
  <cpic>/population_frequency_view.tsv   gene x allele x population group
  <cpic>/allele.tsv                      allele function assignments
Optional cross-checks:
  <clinpgx>/pharmgkb_haplotype_frequencies_UKBB/*.tsv
  gnomAD per-ancestry frequencies CSV

Outputs:
  allele_frequency_by_population.csv   every allele, tagged with its function
  gene_burden_by_population.csv        per gene x population: the summed
                                       frequency of reduced/no-function alleles
  phenotype_frequency_by_population.csv  HWE-derived phenotype frequencies
  population_comparison.csv            Near Eastern against the other groups
  POPULATION_NOTES.md                  what the numbers mean and do not mean

METHOD NOTES, because they change the numbers
  * `freq_weighted_avg` is CPIC's subject-count-weighted mean across the
    studies behind a population group. It is not a single cohort estimate and
    carries no confidence interval here.
  * "Near Eastern" is CPIC's own grouping. It is NOT Omani. It pools Middle
    Eastern populations of very different history and is the closest available
    proxy, not a substitute for local data.
  * Phenotype frequencies are computed under Hardy-Weinberg equilibrium from
    allele frequencies. Real populations with high consanguinity, which
    includes Oman, carry an excess of homozygotes, so HWE UNDERESTIMATES the
    homozygous (typically poor metaboliser) classes there. The direction of
    that bias is stated wherever a phenotype number is used.
  * Alleles are grouped by CPIC's clinical function assignment. Alleles of
    uncertain or unknown function are counted in their own column and never
    folded into either the normal or the reduced bucket.
"""
import argparse
import os
import sys

import pandas as pd

# CPIC clinical function strings, normalised into buckets.
NO_FUNCTION = {"no function", "none"}
DECREASED = {"decreased function", "possible decreased function", "partial function"}
INCREASED = {"increased function", "possible increased function"}
NORMAL = {"normal function", "reference", "normal"}
UNCERTAIN = {"uncertain function", "unknown function", "uncertain", "unknown", "n/a"}


def bucket(fs, gene="", allele=""):
    """Map CPIC's function wording onto a small set of buckets.

    CPIC does not use one vocabulary. Metabolising enzymes get
    normal/decreased/no function; G6PD gets WHO classes; MT-RNR1 gets a risk
    statement; RYR1 and CACNA1S get a malignant-hyperthermia flag; and HLA,
    VKORC1 and CYP4F2 carry no function string at all because the actionable
    unit is the presence of a named allele rather than an activity level.
    Mapping them all with one rule silently zeroes out several of the most
    clinically important genes, so each vocabulary is handled explicitly.
    """
    f = fs.strip().lower() if isinstance(fs, str) and fs.strip() else ""
    g = (gene or "").strip().upper()
    a = (allele or "").strip()

    # --- Genes with no function string: the allele name carries the meaning.
    if not f:
        if g == "VKORC1":
            # The only VKORC1 position is rs9923231. The variant (T, -1639A)
            # allele raises warfarin sensitivity and lowers the dose required.
            return "decreased_function" if "variant" in a.lower() else "normal_function"
        if g in {"HLA-A", "HLA-B"}:
            # Risk alleles for severe cutaneous and hypersensitivity reactions
            # (B*57:01 abacavir, B*15:02 carbamazepine, B*58:01 allopurinol,
            # A*31:01 carbamazepine). Carriage itself is the actionable state.
            return "no_function" if a.startswith("*") else "normal_function"
        if g == "CYP4F2":
            # *3 (rs2108622) raises the warfarin dose requirement.
            return "decreased_function" if a not in {"*1", "Reference"} else "normal_function"
        return "unknown"

    # --- Standard activity vocabulary
    if f in NO_FUNCTION:
        return "no_function"
    if f in DECREASED:
        return "decreased_function"
    if f in INCREASED:
        return "increased_function"
    if f in NORMAL:
        return "normal_function"
    if f in UNCERTAIN:
        return "uncertain"

    # --- G6PD: WHO deficiency classes
    if "deficien" in f:
        return "no_function"
    if f.startswith("iv/") or "normal" in f:
        return "normal_function"

    # --- MT-RNR1: aminoglycoside hearing-loss risk
    if "increased risk" in f:
        return "no_function"
    if "uncertain risk" in f:
        return "uncertain"
    if "normal risk" in f:
        return "normal_function"

    # --- RYR1 / CACNA1S: malignant hyperthermia susceptibility
    if "malignant hyperthermia" in f:
        return "no_function"

    if "variable" in f or "uncertain" in f or "unknown" in f:
        return "uncertain"
    return "other"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cpic-dir", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--focus-group", default="Near Eastern",
                    help="the population group the comparison is written around")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    pf = pd.read_csv(os.path.join(args.cpic_dir, "population_frequency_view.tsv"), sep="\t")
    al = pd.read_csv(os.path.join(args.cpic_dir, "allele.tsv"), sep="\t")

    # Attach each allele's clinical function.
    fn = (al[["genesymbol", "name", "clinicalfunctionalstatus", "functionalstatus", "activityvalue"]]
          .drop_duplicates(subset=["genesymbol", "name"]))
    df = pf.merge(fn, on=["genesymbol", "name"], how="left")
    df["function"] = df["clinicalfunctionalstatus"].fillna(df["functionalstatus"])
    df["function_bucket"] = [bucket(f, g, a) for f, g, a
                             in zip(df["function"], df["genesymbol"], df["name"])]

    df = df.rename(columns={"genesymbol": "gene", "name": "allele",
                            "population_group": "population",
                            "freq_weighted_avg": "frequency",
                            "subjectcount": "n_subjects"})
    keep = ["gene", "allele", "population", "n_subjects", "frequency",
            "freq_avg", "freq_min", "freq_max", "function", "function_bucket", "activityvalue"]
    df[keep].sort_values(["gene", "population", "frequency"], ascending=[True, True, False]) \
            .to_csv(os.path.join(args.outdir, "allele_frequency_by_population.csv"), index=False)

    # ---- Per gene x population burden of non-normal alleles -----------------
    # Subject counts vary between alleles within one gene x population cell,
    # because CPIC draws each allele's frequency from whichever studies report
    # it. Putting n_subjects in the index would therefore split a single cell
    # into several partial rows. Aggregate the frequencies first, then attach
    # the largest and smallest subject counts seen in that cell so the reader
    # can judge how thin the evidence is.
    piv = (df.pivot_table(index=["gene", "population"],
                          columns="function_bucket", values="frequency",
                          aggfunc="sum", fill_value=0.0)
             .reset_index())
    ncounts = (df.groupby(["gene", "population"])["n_subjects"]
                 .agg(n_subjects_max="max", n_subjects_min="min", n_subjects_median="median")
                 .reset_index())
    piv = piv.merge(ncounts, on=["gene", "population"], how="left")
    piv["n_subjects"] = piv["n_subjects_max"]
    for c in ["no_function", "decreased_function", "increased_function",
              "normal_function", "uncertain", "other", "unknown"]:
        if c not in piv.columns:
            piv[c] = 0.0
    # For HLA, MT-RNR1, RYR1 and CACNA1S the `no_function` column means
    # "carries the risk allele", not "has no enzyme activity". The column name
    # is kept for consistency; the distinction is stated in POPULATION_NOTES.md.
    piv["reduced_function_total"] = piv["no_function"] + piv["decreased_function"]
    piv["actionable_allele_freq"] = piv["reduced_function_total"] + piv["increased_function"]
    # Frequencies in a group need not sum to 1: CPIC tabulates the alleles it
    # has data for, not an exhaustive partition. Record the shortfall so the
    # reader can see how complete each gene x population cell is.
    piv["frequency_sum_all_alleles"] = piv[
        ["no_function", "decreased_function", "increased_function",
         "normal_function", "uncertain", "other", "unknown"]].sum(axis=1)
    piv = piv.sort_values(["gene", "actionable_allele_freq"], ascending=[True, False])
    piv.to_csv(os.path.join(args.outdir, "gene_burden_by_population.csv"), index=False)

    # ---- Phenotype frequencies under HWE ------------------------------------
    # p(normal/normal), p(het), p(hom reduced) from the summed reduced-function
    # allele frequency. This is a coarse two-allele model; it is honest about
    # being coarse and is only used where a gene's phenotype really is driven
    # by reduced-function allele dosage.
    DOSAGE_GENES = {"CYP2C19", "CYP2C9", "CYP2B6", "CYP3A5", "DPYD", "NUDT15",
                    "TPMT", "SLCO1B1", "UGT1A1", "CYP2D6", "CYP4F2"}
    rows = []
    for _, r in piv.iterrows():
        if r["gene"] not in DOSAGE_GENES:
            continue
        q = float(r["reduced_function_total"])
        q = min(max(q, 0.0), 1.0)
        p = 1.0 - q
        rows.append({
            "gene": r["gene"], "population": r["population"],
            "n_subjects_max": r["n_subjects_max"],
            "n_subjects_min": r["n_subjects_min"],
            "reduced_function_allele_freq": round(q, 6),
            "pred_freq_two_normal": round(p * p, 6),
            "pred_freq_one_reduced": round(2 * p * q, 6),
            "pred_freq_two_reduced": round(q * q, 6),
            "pred_freq_any_reduced": round(1 - p * p, 6),
            "model": "Hardy-Weinberg, two-allele (normal vs reduced). Underestimates "
                     "homozygotes where consanguinity is high.",
        })
    pheno = pd.DataFrame(rows).sort_values(["gene", "pred_freq_any_reduced"], ascending=[True, False])
    pheno.to_csv(os.path.join(args.outdir, "phenotype_frequency_by_population.csv"), index=False)

    # ---- Focus group against the others -------------------------------------
    focus = args.focus_group
    comp_rows = []
    for gene, g in piv.groupby("gene"):
        g = g.set_index("population")
        if focus not in g.index:
            continue
        f_val = float(g.loc[focus, "actionable_allele_freq"])
        others = g.drop(index=focus)["actionable_allele_freq"]
        if others.empty:
            continue
        comp_rows.append({
            "gene": gene,
            f"{focus}_actionable_allele_freq": round(f_val, 6),
            "other_groups_median": round(float(others.median()), 6),
            "other_groups_min": round(float(others.min()), 6),
            "other_groups_max": round(float(others.max()), 6),
            "highest_group": others.idxmax(),
            "lowest_group": others.idxmin(),
            "ratio_focus_to_median": round(f_val / float(others.median()), 3) if others.median() > 0 else None,
            "focus_rank_of_9": int((g["actionable_allele_freq"] > f_val).sum()) + 1,
            "n_subjects_focus_max": int(g.loc[focus, "n_subjects_max"]),
            "n_subjects_focus_min": int(g.loc[focus, "n_subjects_min"]),
        })
    comp = pd.DataFrame(comp_rows).sort_values(f"{focus}_actionable_allele_freq", ascending=False)
    comp.to_csv(os.path.join(args.outdir, "population_comparison.csv"), index=False)

    # Genes with NO data for the focus group. This absence is a finding in its
    # own right: it is where a service cannot borrow a published frequency and
    # must generate local data instead.
    all_genes = set(piv["gene"])
    have = set(piv.loc[piv["population"] == focus, "gene"])
    gaps = sorted(all_genes - have)
    gap_rows = []
    for gene in gaps:
        g = piv[piv["gene"] == gene]
        gap_rows.append({
            "gene": gene,
            "focus_group": focus,
            "status": "no frequency data for this group in CPIC",
            "n_other_groups_with_data": int(g["population"].nunique()),
            "highest_elsewhere_group": g.loc[g["actionable_allele_freq"].idxmax(), "population"]
                                        if len(g) else "",
            "highest_elsewhere_freq": round(float(g["actionable_allele_freq"].max()), 6) if len(g) else None,
        })
    pd.DataFrame(gap_rows).to_csv(
        os.path.join(args.outdir, "focus_group_data_gaps.csv"), index=False)

    # ---- Notes ---------------------------------------------------------------
    groups = sorted(df["population"].unique())
    with open(os.path.join(args.outdir, "POPULATION_NOTES.md"), "w") as fh:
        fh.write("# Population distribution of actionable PGx alleles\n\n")
        fh.write("Source: CPIC `population_frequency_view`, downloaded through the public "
                 "PostgREST API. Allele function from CPIC `allele.clinicalfunctionalstatus`.\n\n")
        fh.write(f"Genes covered: {df['gene'].nunique()} "
                 f"({', '.join(sorted(df['gene'].unique()))}).\n\n")
        fh.write(f"Population groups ({len(groups)}): {', '.join(groups)}.\n\n")
        fh.write("## How to read these files\n\n")
        fh.write("- `allele_frequency_by_population.csv` is the raw joined table.\n")
        fh.write("- `gene_burden_by_population.csv` sums allele frequencies by function class. "
                 "`frequency_sum_all_alleles` shows how much of each cell CPIC actually tabulates; "
                 "a value well below 1 means the gene is incompletely characterised in that group.\n")
        fh.write("- `phenotype_frequency_by_population.csv` applies Hardy-Weinberg to the summed "
                 "reduced-function frequency. It is a coarse two-allele model.\n")
        fh.write(f"- `population_comparison.csv` sets {focus} against the other eight groups.\n\n")
        fh.write("## Three cautions that must travel with these numbers\n\n")
        fh.write(f"1. **{focus} is not Omani.** It is CPIC's grouping of Middle Eastern "
                 "populations, pooled across studies of differing design. It is the closest "
                 "available proxy and no more than that.\n")
        fh.write("2. **Hardy-Weinberg underestimates homozygotes in consanguineous populations.** "
                 "Predicted poor-metaboliser frequencies are therefore a floor, not an estimate, "
                 "for Oman.\n")
        fh.write("3. **Subject counts differ by orders of magnitude between groups.** European "
                 "estimates rest on hundreds of thousands of subjects; several other groups rest "
                 "on a few thousand. Equal-looking frequencies are not equally certain. The "
                 "`n_subjects` column is in every output for this reason.\n")

    print(f"genes: {df['gene'].nunique()}  populations: {len(groups)}  rows: {len(df)}", file=sys.stderr)
    print(f"wrote 4 CSVs and POPULATION_NOTES.md to {args.outdir}", file=sys.stderr)


if __name__ == "__main__":
    main()
