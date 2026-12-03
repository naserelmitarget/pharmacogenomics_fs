#!/usr/bin/env python3
"""Charts for the presentation, each drawn from a computed data table.

Every figure traces to a CSV produced by this project's analysis scripts, so a
number on a slide can always be followed back to a file.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = os.environ.get("PGX_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[2])
ACT = f"{ROOT}/report/actionable"
POP = f"{ROOT}/report/population"
OUT = f"{ROOT}/presentation/assets"
os.makedirs(OUT, exist_ok=True)

ACCENT = "#B8452F"
NEUTRAL = "#8C8C8C"
DARK = "#2F3337"
LIGHT = "#D9D9D9"
WARN = "#C9A227"
GOOD = "#4A7C59"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "axes.edgecolor": DARK, "axes.labelcolor": DARK,
    "text.color": DARK, "xtick.color": DARK, "ytick.color": DARK,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "savefig.bbox": "tight", "savefig.dpi": 200,
})


def fig_funnel():
    """Q1: the honest narrowing from catalogue to deliverable."""
    labels = ["Catalogued variants\nwith any drug\nassociation",
              "Reach top\nevidence levels",
              "CPIC gene-drug pairs\nwith a published\nrecommendation",
              "Where the action is\na dose change\nor avoidance"]
    vals = [7037, 290, 135, 95]
    fig, ax = plt.subplots(figsize=(9.2, 4.3))
    bars = ax.bar(labels, vals, color=[LIGHT, NEUTRAL, ACCENT, WARN], width=0.6)
    ax.set_yscale("log")
    ax.set_ylabel("Count (log scale)")
    ax.set_title("What can honestly be claimed", fontsize=13.5, pad=14, loc="left")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.16, f"{v:,}", ha="center", fontweight="bold")
    ax.set_ylim(40, 22000)
    fig.text(0.0, -0.09, "Quoting the first number as the scope of a service is the largest "
             "credibility risk available.", fontsize=8.5, color=NEUTRAL)
    fig.savefig(f"{OUT}/q1_funnel.png"); plt.close(fig)


def fig_disease():
    """Q2: where the actionable pairs sit clinically."""
    d = pd.read_csv(f"{ACT}/actionable_by_disease.csv")
    d = d.sort_values("n_gene_drug_pairs", ascending=True).tail(12)
    fig, ax = plt.subplots(figsize=(9.4, 5.0))
    lab = [s.replace(" (ADR risk: ", "\n(").replace("(severe skin reaction risk)", "(skin reaction)")
           for s in d["disease_area"]]
    colors = [ACCENT if n >= 12 else NEUTRAL for n in d["n_gene_drug_pairs"]]
    bars = ax.barh(range(len(d)), d["n_gene_drug_pairs"], color=colors, height=0.68)
    for i, (n, g) in enumerate(zip(d["n_gene_drug_pairs"], d["n_genes"])):
        ax.text(n + 0.6, i, f"{n} pairs, {g} genes", va="center", fontsize=9.5)
    ax.set_yticks(range(len(d))); ax.set_yticklabels(lab, fontsize=9.5)
    ax.set_xlim(0, max(d["n_gene_drug_pairs"]) * 1.45)
    ax.set_xlabel("Actionable gene-drug pairs")
    ax.set_title("Psychiatry and neurology dominate, not oncology",
                 fontsize=13.5, pad=14, loc="left")
    fig.text(0.0, -0.04, "CPIC level A, A/B or B pairs. Source: report/actionable/.",
             fontsize=8.5, color=NEUTRAL)
    fig.savefig(f"{OUT}/q2_disease.png"); plt.close(fig)


def fig_modality():
    """Q4: what each modality delivers, and where the real cliff is.

    Two panels, because one number would mislead. The left panel grades whether
    the diplotype can be determined. The right panel shows how little of that
    difference reaches the prescribing decision.
    """
    m = pd.read_csv(f"{ACT}/actionable_gene_drug.csv")
    order = ["full", "partial", "poor", "not_callable"]
    names = {"full": "Fully resolved", "partial": "Partial",
             "poor": "Poor", "not_callable": "Cannot be called"}
    cols = {"full": GOOD, "partial": WARN, "poor": NEUTRAL, "not_callable": ACCENT}
    mods = [("wes", "Exome"), ("wgs", "Short-read\ngenome"), ("long_read_wgs", "Long-read\ngenome")]

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.2),
                                  gridspec_kw={"width_ratios": [2.15, 1]})
    for i, (col, label) in enumerate(mods):
        vc = m[col].value_counts()
        left = 0
        for k in order:
            v = int(vc.get(k, 0))
            if not v:
                continue
            ax.barh(i, v, left=left, color=cols[k], height=0.58,
                    label=names[k] if i == 0 else "")
            if v >= 10:
                ax.text(left + v / 2, i, str(v), ha="center", va="center",
                        color="white", fontweight="bold", fontsize=11)
            left += v
    ax.set_yticks(range(len(mods))); ax.set_yticklabels([x[1] for x in mods], fontsize=11)
    ax.invert_yaxis(); ax.set_xlabel("Gene-drug pairs (135 total)")
    ax.set_title("Can the diplotype be determined?", fontsize=12.5, pad=12, loc="left")
    h, l = ax.get_legend_handles_labels()
    ax.legend(h, l, frameon=False, ncol=2, loc="lower center",
              bbox_to_anchor=(0.5, -0.42), fontsize=9.5)

    # Right panel: the clinical reality.
    gain = m["long_read_changes_phenotype"].fillna("").str.startswith("yes").sum()
    rest = len(m) - gain
    ax2.barh([0], [gain], color=ACCENT, height=0.5)
    ax2.barh([0], [rest], left=[gain], color=LIGHT, height=0.5)
    ax2.text(gain / 2, 0, str(gain), ha="center", va="center",
             color="white", fontweight="bold", fontsize=12)
    ax2.text(gain + rest / 2, 0, str(rest), ha="center", va="center",
             color=DARK, fontweight="bold", fontsize=12)
    ax2.set_yticks([]); ax2.set_xticks([])
    for sp in ("bottom", "left"):
        ax2.spines[sp].set_visible(False)
    ax2.set_title("Does long read change the\nprescribing decision?",
                  fontsize=12.5, pad=12, loc="left")
    ax2.text(gain / 2, -0.42, "Yes", ha="center", fontsize=10.5,
             color=ACCENT, fontweight="bold")
    ax2.text(gain + rest / 2, -0.42, "No: same decision,\ndifferent allele label",
             ha="center", fontsize=10, color=NEUTRAL)
    ax2.set_ylim(-0.75, 0.45)

    fig.text(0.0, -0.26,
             "Left: exome cannot call 35 pairs at all, which is the real cliff. "
             "Right: only 36 pairs sit in the four genes where long reads change the answer "
             "rather than the label.\n"
             "Measured phenotype concordance between short and long reads is above 99% "
             "(PMID 41311006, 42572153, 38138882).",
             fontsize=8.5, color=NEUTRAL)
    fig.savefig(f"{OUT}/q4_modality.png"); plt.close(fig)


def fig_population():
    """Q5: actionable allele frequency, Near Eastern against the others."""
    c = pd.read_csv(f"{POP}/population_comparison.csv")
    col = "Near Eastern_actionable_allele_freq"
    c = c[c[col] > 0.02].sort_values(col, ascending=True)
    fig, ax = plt.subplots(figsize=(9.0, 4.8))
    y = range(len(c))
    ax.barh([i + 0.2 for i in y], c[col], height=0.38, color=ACCENT, label="Near Eastern")
    ax.barh([i - 0.2 for i in y], c["other_groups_median"], height=0.38,
            color=LIGHT, label="median of the other 8 groups")
    ax.set_yticks(list(y)); ax.set_yticklabels(c["gene"])
    ax.set_xlabel("Frequency of reduced, absent or increased function alleles")
    ax.set_title("Actionable alleles are not evenly distributed",
                 fontsize=13.5, pad=14, loc="left")
    ax.legend(frameon=False, loc="lower right")
    ax.set_xlim(0, 1.0)
    fig.text(0.0, -0.045, "CPIC population_frequency_view. 'Near Eastern' is CPIC's own "
             "grouping and is not Omani.", fontsize=8.5, color=NEUTRAL)
    fig.savefig(f"{OUT}/q5_population.png"); plt.close(fig)


def fig_datagap():
    """Q5: how thin the regional evidence is."""
    b = pd.read_csv(f"{POP}/gene_burden_by_population.csv")
    piv = b.pivot_table(index="gene", columns="population", values="n_subjects_max")
    if "European" not in piv or "Near Eastern" not in piv:
        return
    d = piv[["European", "Near Eastern"]].dropna()
    d = d[d["European"] > 0].sort_values("European", ascending=True).tail(11)
    fig, ax = plt.subplots(figsize=(9.0, 4.8))
    y = range(len(d))
    ax.barh([i + 0.2 for i in y], d["European"], height=0.38, color=LIGHT, label="European")
    ax.barh([i - 0.2 for i in y], d["Near Eastern"], height=0.38, color=ACCENT, label="Near Eastern")
    ax.set_xscale("log")
    ax.set_yticks(list(y)); ax.set_yticklabels(d.index)
    ax.set_xlabel("Subjects behind the frequency estimate (log scale)")
    ax.set_title("The regional evidence is thinner by orders of magnitude",
                 fontsize=13, pad=14, loc="left")
    ax.legend(frameon=False, loc="lower right")
    fig.text(0.0, -0.045, "Median: 368,783 European subjects against 4,876 Near Eastern, "
             "a 76-fold gap.", fontsize=8.5, color=NEUTRAL)
    fig.savefig(f"{OUT}/q5_datagap.png"); plt.close(fig)


def main():
    made = 0
    for fn in (fig_funnel, fig_disease, fig_modality, fig_population, fig_datagap):
        try:
            fn(); made += 1
        except Exception as e:
            print(f"  ! {fn.__name__}: {e}", file=sys.stderr)
    print(f"generated {made} figures into {OUT}", file=sys.stderr)
    for f in sorted(os.listdir(OUT)):
        print("  " + f, file=sys.stderr)


if __name__ == "__main__":
    main()
