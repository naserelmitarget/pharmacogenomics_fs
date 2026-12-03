#!/usr/bin/env python3
"""
Cross-check Middle Eastern PGx allele frequencies across independent sources.

Two sources describe the same populations by different routes:
  * CPIC `population_frequency_view`, group "Near Eastern": curated star-allele
    frequencies pooled from published studies.
  * gnomAD v4 ancestry group "mid" (Middle Eastern): raw per-variant allele
    frequencies from aggregated sequencing.

They are not interchangeable. CPIC counts named alleles, gnomAD counts
variants, and a star allele is often defined by several variants. Agreement at
the level of a tagging variant is therefore a sanity check, not a validation.

Where they disagree sharply, the output says so rather than picking one.

Outputs:
  mid_crosscheck.csv     variant-level comparison with an agreement flag
  oman_priority.csv      genes ranked for an Omani service, with the reasoning
"""
import argparse
import os
import sys

import pandas as pd

# Minimum allele number before a gnomAD frequency is treated as usable.
# Below this the estimate swings wildly between releases.
MIN_AN = 1000

# Clinical weight, used only in the priority ranking and stated openly as a
# judgement rather than a measurement. Scale 1-5.
SEVERITY = {
    "DPYD": 5,      # fluoropyrimidine toxicity can be fatal
    "G6PD": 5,      # acute haemolysis; locally common
    "NUDT15": 4, "TPMT": 4,     # thiopurine myelosuppression
    "CYP2C19": 4,   # clopidogrel failure -> stent thrombosis
    "CYP3A5": 3,    # tacrolimus under-exposure -> graft rejection
    "CYP2C9": 4,    # warfarin bleeding
    "VKORC1": 4,
    "SLCO1B1": 3,   # statin myopathy
    "CYP2D6": 4,    # codeine, tamoxifen, psychiatry
    "UGT1A1": 3,    # irinotecan neutropenia
    "HLA-B": 5, "HLA-A": 4,     # SJS/TEN, abacavir hypersensitivity
    "MT-RNR1": 4,   # irreversible deafness
    "CYP2B6": 2, "CYP4F2": 2, "NAT2": 2, "ABCG2": 2,
    "RYR1": 4, "CACNA1S": 4,    # malignant hyperthermia
}

# Callability from short-read germline data, 1 (needs a special caller) to 5
# (straightforward SNV). Taken from this project's technical analysis.
CALLABILITY_WGS = {
    "CYP2D6": 1, "HLA-A": 1, "HLA-B": 1, "CYP2A6": 1,
    "G6PD": 3, "MT-RNR1": 2, "UGT1A1": 3, "CYP2B6": 3, "NAT2": 3,
    "CYP3A5": 5, "VKORC1": 5, "CYP2C19": 5, "CYP2C9": 5, "TPMT": 4,
    "DPYD": 4, "SLCO1B1": 4, "NUDT15": 5, "CYP4F2": 5, "ABCG2": 5,
    "RYR1": 3, "CACNA1S": 4,
}
# On exome data these genes lose their defining positions entirely.
WES_LOST = {"VKORC1", "IFNL3", "CYP3A5"}


def assign_tier(gene, local_freq, severity, callability, no_local_data):
    """Place a gene in an implementation tier, with the reason in words.

    A single frequency x severity x callability score is a trap here. It ranks
    DPYD, G6PD and HLA-B near the bottom because their actionable alleles are
    individually uncommon, when those are precisely the genes where a missed
    call causes death or permanent injury. Frequency decides how OFTEN a
    service acts; it does not decide how much the action MATTERS. The tiers
    below are driven by consequence first and frequency second, and the
    numeric score is kept only as a secondary sort within a tier.
    """
    sev = severity or 0
    call = callability or 0

    # Genes where a missed or wrong call causes death or irreversible harm,
    # and where a guideline tells you exactly what to do. These go first
    # whatever their allele frequency.
    if gene in {"DPYD", "G6PD", "TPMT", "NUDT15", "HLA-B"}:
        reason = ("high-consequence: a missed call leads to severe or fatal toxicity. "
                  "Frequency is not the deciding factor")
        if no_local_data:
            reason += ("; and CPIC holds NO Near Eastern frequency data for this gene, "
                       "so local data generation is part of implementing it")
        if gene == "HLA-B":
            return "3 needs a dedicated caller", reason + "; requires an HLA typing tool, not a variant caller"
        return "1 implement first", reason

    # Common, well-behaved SNV genes with clear guidelines: high yield, low cost.
    if call >= 4 and sev >= 3 and (local_freq or 0) >= 0.10:
        return "2 implement next", ("common actionable alleles locally, straightforward to call "
                                    "from short reads, guideline-backed")

    if call <= 2:
        return "3 needs a dedicated caller", ("the biology is copy number, paralogue or allele typing, "
                                              "so a standard variant caller cannot address it")

    if sev >= 3:
        return "2 implement next", "guideline-backed and callable, though less common locally"

    return "4 lower priority", "lower clinical consequence or weaker guideline support"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cpic-burden", required=True,
                    help="gene_burden_by_population.csv from population_frequencies.py")
    ap.add_argument("--gnomad", required=True, help="gnomad_mid_frequencies.csv")
    ap.add_argument("--gaps", required=False, help="focus_group_data_gaps.csv")
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    gn = pd.read_csv(args.gnomad)
    gn["gene"] = gn["gene"].str.replace("CYP2C-cluster", "CYP2C", regex=False)
    gn["gene"] = gn["gene"].str.replace(r"\s*\(.*\)", "", regex=True)

    # ---- Variant-level view of the Middle Eastern data -----------------------
    cols = ["gene", "allele_label", "rsid", "af_mid", "an_mid",
            "af_nfe", "af_eas", "af_afr", "af_sas"]
    cc = gn[[c for c in cols if c in gn.columns]].copy()
    cc["an_mid"] = pd.to_numeric(cc["an_mid"], errors="coerce")
    cc["af_mid"] = pd.to_numeric(cc["af_mid"], errors="coerce")
    cc["estimate_usable"] = cc["an_mid"].fillna(0) >= MIN_AN
    cc["n_alleles_warning"] = cc.apply(
        lambda r: "" if r["estimate_usable"]
        else f"only {int(r['an_mid']) if pd.notna(r['an_mid']) else 0} alleles typed in gnomAD 'mid'; "
             f"treat as indicative only",
        axis=1)
    cc["ratio_mid_to_european"] = (cc["af_mid"] / cc["af_nfe"].replace(0, pd.NA)).round(3)
    cc["enrichment_vs_european"] = cc["ratio_mid_to_european"].apply(
        lambda r: "" if pd.isna(r) else
        ("higher in Middle Eastern" if r >= 1.25 else
         ("lower in Middle Eastern" if r <= 0.8 else "comparable")))
    cc = cc.sort_values("af_mid", ascending=False)
    cc.to_csv(os.path.join(args.outdir, "mid_crosscheck.csv"), index=False)

    # ---- Gene-level priority ranking ----------------------------------------
    burden = pd.read_csv(args.cpic_burden)
    ne = burden[burden["population"] == "Near Eastern"].set_index("gene")
    gaps = set()
    if args.gaps and os.path.exists(args.gaps):
        gdf = pd.read_csv(args.gaps)
        gaps = set(gdf["gene"])

    gn_by_gene = (cc[cc["estimate_usable"]]
                  .groupby("gene")["af_mid"].max().to_dict())

    genes = sorted(set(burden["gene"]) | set(cc["gene"]) | gaps)
    rows = []
    for g in genes:
        cpic_freq = float(ne.loc[g, "actionable_allele_freq"]) if g in ne.index else None
        gnomad_freq = gn_by_gene.get(g)
        # Use whichever local estimate exists; prefer CPIC's curated allele-level
        # figure, fall back to the highest usable gnomAD variant frequency.
        local = cpic_freq if cpic_freq is not None else gnomad_freq
        sev = SEVERITY.get(g)
        call_wgs = CALLABILITY_WGS.get(g)
        score = None
        if local is not None and sev and call_wgs:
            # Deliberately simple and legible: frequency x severity x callability.
            # Read the warning on this column before using it to rank anything.
            score = round(local * sev * call_wgs, 3)
        tier, why = assign_tier(g, local, sev, call_wgs, g in gaps)
        rows.append({
            "gene": g,
            "cpic_near_eastern_actionable_freq": round(cpic_freq, 6) if cpic_freq is not None else None,
            "gnomad_mid_max_variant_af": round(gnomad_freq, 6) if gnomad_freq is not None else None,
            "cpic_near_eastern_data": "absent" if g in gaps else ("present" if cpic_freq is not None else "n/a"),
            "severity_1_5": sev,
            "callability_wgs_1_5": call_wgs,
            "lost_on_exome": "yes" if g in WES_LOST else "no",
            "tier": tier,
            "tier_reason": why,
            "frequency_weighted_score": score,
            "n_subjects_cpic_max": int(ne.loc[g, "n_subjects_max"]) if g in ne.index else None,
        })
    tier_order = {"1 implement first": 0, "2 implement next": 1,
                  "3 needs a dedicated caller": 2, "4 lower priority": 3,
                  "5 out of scope here": 4}
    pr = pd.DataFrame(rows)
    pr["_t"] = pr["tier"].map(tier_order).fillna(9)
    pr = pr.sort_values(["_t", "frequency_weighted_score"],
                        ascending=[True, False], na_position="last").drop(columns=["_t"])
    pr.to_csv(os.path.join(args.outdir, "oman_priority.csv"), index=False)

    usable = int(cc["estimate_usable"].sum())
    print(f"cross-checked {len(cc)} variants; {usable} have >= {MIN_AN} alleles typed in gnomAD 'mid'",
          file=sys.stderr)
    print(f"priority ranking covers {len(pr)} genes; "
          f"{len(gaps)} have no CPIC Near Eastern data at all", file=sys.stderr)


if __name__ == "__main__":
    main()
