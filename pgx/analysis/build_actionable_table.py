#!/usr/bin/env python3
"""
Build the master actionable-pharmacogenomics table.

One artifact that answers four questions at once:
  Q1  which genes and alleles have an actionable, dosable drug target
  Q2  how those sort into disease categories
  Q3  what the target drugs are and what they cost
  Q4  how many are detectable from exome, genome and long-read genome data

Sources, all local:
  work/pgx.duckdb              CPIC pairs, recommendations, alleles; ClinPGx annotations
  report/cost/drug_costs.csv   167 prices, 41 of them Omani
  PharmCAT/pharmcat_positions.vcf   the 1,226 allele-defining positions

Outputs (to report/actionable/):
  actionable_gene_drug.csv     one row per gene x drug, the master table
  actionable_by_disease.csv    rolled up by disease category
  gene_modality_table.csv      per gene: exome / genome / long-read detectability
  alleles_by_gene.csv          the alleles behind each gene, with function
  SUMMARY.md                   the headline counts, with the exact filter used

A note on what "actionable" means here, because the word is abused.
A gene-drug pair is counted as actionable only if CPIC assigns it level A or B.
That means CPIC judged the evidence sufficient to change prescribing, and
published a recommendation. It is NOT the same as "a variant has been
associated with this drug in some study", which is where the inflated counts
in this field come from.
"""
import json
import os
import re
import sys

import duckdb
import pandas as pd

ROOT = os.environ.get("PGX_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[2])
DB = f"{ROOT}/work/pgx.duckdb"
OUT = f"{ROOT}/report/actionable"

# ---------------------------------------------------------------------------
# ATC first level -> the disease/indication area a clinician would recognise.
# ATC classifies by what the drug treats, so a drug with several ATC codes can
# land in several areas; we keep the first and record the rest.
# ---------------------------------------------------------------------------
ATC1 = {
    "A": "Gastrointestinal & metabolism",
    "B": "Blood & clotting",
    "C": "Cardiovascular",
    "D": "Dermatology",
    "G": "Genitourinary & sex hormones",
    "H": "Systemic hormones",
    "J": "Infection (systemic)",
    "L": "Oncology & immunomodulation",
    "M": "Musculoskeletal",
    "N": "Nervous system",
    "P": "Antiparasitic",
    "R": "Respiratory",
    "S": "Sensory organs",
    "V": "Various",
}

# Where ATC misleads for PGx purposes, override. ATC classifies by indication,
# but the PGx action is often about a toxicity in a different organ, and a few
# drugs sit in an ATC class that hides their main PGx use.
DRUG_AREA_OVERRIDE = {
    # Newer drugs with no ATC code in the CPIC dump. Classified by indication.
    "siponimod": "Nervous system",
    "plazomicin": "Infection (systemic)",
    "eliglustat": "Metabolic (inherited disease)",
    "velaglucerase alfa": "Metabolic (inherited disease)",
    "oliceridine": "Nervous system",
    "divalproex sodium": "Nervous system",
    "brivaracetam": "Nervous system",
    "belinostat": "Oncology & immunomodulation",
    "allopurinol": "Rheumatology (ADR risk: severe skin reaction)",
    "rasburicase": "Oncology & immunomodulation",
    "azathioprine": "Immunosuppression & autoimmune",
    "mercaptopurine": "Oncology & immunomodulation",
    "thioguanine": "Oncology & immunomodulation",
    "tacrolimus": "Transplantation",
    "abacavir": "Infection (systemic)",
    "carbamazepine": "Nervous system (ADR risk: severe skin reaction)",
    "oxcarbazepine": "Nervous system (ADR risk: severe skin reaction)",
    "phenytoin": "Nervous system",
    "warfarin": "Blood & clotting",
    "clopidogrel": "Cardiovascular",
    "primaquine": "Antiparasitic (ADR risk: haemolysis)",
    "tafenoquine": "Antiparasitic (ADR risk: haemolysis)",
    "dapsone": "Infection (ADR risk: haemolysis)",
    "nitrofurantoin": "Infection (ADR risk: haemolysis)",
    # ATC artefacts. ATC assigns a drug its code by a specific licensed
    # indication, which for several NSAIDs is not the use that matters here.
    # Celecoxib carries an oncology code (familial adenomatous polyposis) and
    # ibuprofen a cardiovascular one (closure of a patent ductus arteriosus),
    # but the CYP2C9 recommendation is about ordinary analgesic and
    # anti-inflammatory use. Left uncorrected, these put NSAIDs in the oncology
    # and cardiology rows and overstate both.
    "celecoxib": "Musculoskeletal & analgesia (NSAID)",
    "ibuprofen": "Musculoskeletal & analgesia (NSAID)",
    "flurbiprofen": "Musculoskeletal & analgesia (NSAID)",
    "lornoxicam": "Musculoskeletal & analgesia (NSAID)",
    "meloxicam": "Musculoskeletal & analgesia (NSAID)",
    "piroxicam": "Musculoskeletal & analgesia (NSAID)",
    "tenoxicam": "Musculoskeletal & analgesia (NSAID)",
    "diclofenac": "Musculoskeletal & analgesia (NSAID)",
    "naproxen": "Musculoskeletal & analgesia (NSAID)",
    "indomethacin": "Musculoskeletal & analgesia (NSAID)",
    # Volatile anaesthetics and succinylcholine: the PGx issue is malignant
    # hyperthermia in the operating theatre, not a nervous-system indication.
    "desflurane": "Anaesthesia (ADR risk: malignant hyperthermia)",
    "enflurane": "Anaesthesia (ADR risk: malignant hyperthermia)",
    "halothane": "Anaesthesia (ADR risk: malignant hyperthermia)",
    "isoflurane": "Anaesthesia (ADR risk: malignant hyperthermia)",
    "methoxyflurane": "Anaesthesia (ADR risk: malignant hyperthermia)",
    "sevoflurane": "Anaesthesia (ADR risk: malignant hyperthermia)",
    "succinylcholine": "Anaesthesia (ADR risk: malignant hyperthermia)",
}


def classify_action(text):
    """Turn CPIC's recommendation prose into one of a few prescribing actions.

    Deliberately conservative: anything not clearly matched returns 'other',
    which keeps the counts honest rather than forcing every row into a bucket.
    """
    if not isinstance(text, str) or not text.strip():
        return "no recommendation text"
    t = text.lower()
    if re.search(r"\b(is not recommended|avoid|contraindicat|do not use|should not be (used|administered))", t):
        return "avoid / use alternative"
    if re.search(r"\b(alternative (agent|drug|therapy)|select (a )?(an )?alternative|consider an alternative)", t):
        return "avoid / use alternative"
    if re.search(r"\breduce\b.*\bdose\b|\bdose reduction\b|\blower (starting )?dose\b|\bdecrease\b.*\bdose\b|\bstart.{0,20}\breduced\b", t):
        return "reduce dose"
    if re.search(r"\bincrease\b.*\bdose\b|\bhigher (starting )?dose\b", t):
        return "increase dose"
    if re.search(r"\bstandard dosing\b|\bper standard\b|\bnormal starting dose\b|\blabel.recommended dosage\b", t):
        return "standard dosing (reassurance)"
    if re.search(r"\bmonitor\b|\bclose(ly)? (clinical )?(monitoring|follow)", t):
        return "monitor more closely"
    return "other"


def q(sql, params=None):
    c = duckdb.connect(DB, read_only=True)
    try:
        return c.execute(sql, params or []).df()
    finally:
        c.close()


def main():
    os.makedirs(OUT, exist_ok=True)

    # ---- Q1: the actionable gene-drug pairs ------------------------------
    pairs = q("""
        SELECT p.genesymbol AS gene,
               d.name       AS drug,
               p.cpiclevel  AS cpic_level,
               p.clinpgxlevel AS clinpgx_level,
               p.pgxtesting AS fda_label_pgx_testing,
               d.atcid      AS atc_raw,
               p.guidelineid AS guideline_id,
               p.drugid      AS drug_id
        FROM src_cpic_pair p
        LEFT JOIN src_cpic_drug d ON d.drugid = p.drugid
        WHERE COALESCE(p.removed,'false') NOT IN ('true','t','True')
          AND p.cpiclevel IN ('A','A/B','B')
    """)
    pairs["drug"] = pairs["drug"].fillna("").str.strip()
    pairs = pairs[pairs["drug"] != ""].copy()

    # Disease area from ATC, with the overrides above.
    def area(row):
        dn = (row["drug"] or "").lower()
        if dn in DRUG_AREA_OVERRIDE:
            return DRUG_AREA_OVERRIDE[dn]
        raw = row["atc_raw"]
        codes = []
        if isinstance(raw, str) and raw.strip():
            try:
                codes = json.loads(raw)
            except Exception:
                codes = re.findall(r"[A-Z]\d{2}[A-Z]{2}\d{2}", raw)
        if isinstance(codes, list) and codes:
            return ATC1.get(str(codes[0])[0], "Unclassified")
        return "Unclassified (no ATC code)"

    def atc_list(raw):
        if isinstance(raw, str) and raw.strip():
            try:
                return ";".join(json.loads(raw))
            except Exception:
                return raw
        return ""

    pairs["disease_area"] = pairs.apply(area, axis=1)
    pairs["atc_codes"] = pairs["atc_raw"].map(atc_list)

    # ---- the prescribing action, from CPIC's own recommendation text -----
    recs = q("""
        SELECT drugid AS drug_id, guidelineid AS guideline_id,
               drugrecommendation, classification, lookupkey
        FROM src_cpic_recommendation
        WHERE drugrecommendation IS NOT NULL
    """)
    recs["action"] = recs["drugrecommendation"].map(classify_action)
    # Per gene-drug pair, record the distinct actions CPIC specifies across
    # phenotypes. A pair that only ever says "standard dosing" is not actionable
    # in the sense that matters, so this distinction has to survive.
    agg = (recs.groupby("drug_id")
                .agg(actions=("action", lambda s: ";".join(sorted(set(s)))),
                     n_recommendations=("action", "size"))
                .reset_index())
    pairs = pairs.merge(agg, on="drug_id", how="left")
    pairs["actions"] = pairs["actions"].fillna("no recommendation text")
    pairs["has_dose_or_avoid_action"] = pairs["actions"].str.contains(
        "reduce dose|increase dose|avoid / use alternative", regex=True, na=False)

    # ---- Q3: prices ------------------------------------------------------
    try:
        dc = pd.read_csv(f"{ROOT}/report/cost/drug_costs.csv")
        dc["drug_l"] = dc["drug"].str.lower().str.strip()
        dc["price_usd_num"] = pd.to_numeric(dc["price_usd"], errors="coerce")
        om = dc[dc["country_or_region"].str.contains("Oman", case=False, na=False)]
        om_min = (om.dropna(subset=["price_usd_num"])
                    .groupby("drug_l")["price_usd_num"].min()
                    .rename("oman_cheapest_unit_price_usd"))
        any_min = (dc.dropna(subset=["price_usd_num"])
                     .groupby("drug_l")["price_usd_num"].min()
                     .rename("cheapest_unit_price_any_country_usd"))
        priced = dc.groupby("drug_l")["country_or_region"].apply(
            lambda s: ";".join(sorted(set(s)))).rename("price_sources")
        pairs["drug_l"] = pairs["drug"].str.lower().str.strip()
        pairs = (pairs.merge(om_min, left_on="drug_l", right_index=True, how="left")
                      .merge(any_min, left_on="drug_l", right_index=True, how="left")
                      .merge(priced, left_on="drug_l", right_index=True, how="left"))
    except FileNotFoundError:
        print("  ! drug_costs.csv not found; price columns omitted", file=sys.stderr)

    # ---- Q4: detectability per gene --------------------------------------
    mod = build_modality_table()
    pairs = pairs.merge(mod[["gene", "gene_class", "wes", "wgs", "long_read_wgs",
                             "grade_source", "long_read_changes_phenotype",
                             "n_defining_positions", "modality_note"]],
                        on="gene", how="left")

    cols = ["gene", "gene_class", "drug", "disease_area", "cpic_level", "clinpgx_level",
            "fda_label_pgx_testing", "actions", "has_dose_or_avoid_action",
            "n_recommendations", "atc_codes",
            "oman_cheapest_unit_price_usd", "cheapest_unit_price_any_country_usd",
            "price_sources", "wes", "wgs", "long_read_wgs", "grade_source",
            "long_read_changes_phenotype", "n_defining_positions", "modality_note"]
    cols = [c for c in cols if c in pairs.columns]
    master = pairs[cols].sort_values(["cpic_level", "gene", "drug"]).drop_duplicates()
    master.to_csv(f"{OUT}/actionable_gene_drug.csv", index=False)

    # ---- Q2: rolled up by disease area -----------------------------------
    by_dis = (master.groupby("disease_area")
                    .agg(n_gene_drug_pairs=("drug", "size"),
                         n_genes=("gene", "nunique"),
                         n_drugs=("drug", "nunique"),
                         n_level_A=("cpic_level", lambda s: (s == "A").sum()),
                         genes=("gene", lambda s: ";".join(sorted(set(s)))))
                    .reset_index()
                    .sort_values("n_gene_drug_pairs", ascending=False))
    by_dis.to_csv(f"{OUT}/actionable_by_disease.csv", index=False)

    mod.to_csv(f"{OUT}/gene_modality_table.csv", index=False)

    # ---- the alleles behind the genes ------------------------------------
    genes = sorted(master["gene"].unique())
    alleles = q(f"""
        SELECT genesymbol AS gene, name AS allele,
               clinicalfunctionalstatus AS clinical_function,
               functionalstatus AS function,
               activityvalue AS activity_value
        FROM src_cpic_allele
        WHERE genesymbol IN ({",".join("'" + g.replace("'", "''") + "'" for g in genes)})
    """)
    alleles = alleles.drop_duplicates()
    alleles["is_reduced_or_no_function"] = alleles["clinical_function"].fillna("").str.lower().isin(
        ["no function", "decreased function", "possible decreased function", "partial function"])
    alleles.sort_values(["gene", "allele"]).to_csv(f"{OUT}/alleles_by_gene.csv", index=False)

    write_summary(master, by_dis, mod, alleles)
    print(f"gene-drug pairs: {len(master)}  genes: {master.gene.nunique()}  "
          f"drugs: {master.drug.nunique()}  disease areas: {by_dis.shape[0]}", file=sys.stderr)
    print(f"wrote 5 files to {OUT}", file=sys.stderr)


def build_modality_table():
    """Per-gene detectability from exome, genome and long-read genome data.

    Grades come from report/technical/longread_gene_table.csv wherever that
    file covers a gene, because those grades were derived against published
    benchmarks. Genes it does not cover fall back to the defaults below.

    IMPORTANT CAVEAT, which the grades alone do not convey. These columns grade
    whether the DIPLOTYPE can be determined correctly. They do not grade
    whether the PHENOTYPE, and therefore the prescribing decision, changes.
    Those two are not the same thing, and the gap between them is large:

      * Samarasinghe 2026 (PMID 41311006, 259 samples): genotype and phenotype
        concordance between short and long reads both above 99%, even though
        77 genotypes were reassigned across 9 genes in 58 of 100 subjects.
      * John 2026 (PMID 42572153, NAT2, 1,828 long-read samples): long-read
        diplotype accuracy above 99% against short-read 64% — yet that
        difference changed only 4% of phenotype calls.
      * Barthelemy 2023 (PMID 38138882, 13 samples): haplotype concordance
        38.4% and diplotype 61.5%, but phenotype and activity score 100%.

    So a long-read upgrade mostly relabels alleles. Read the phenotype_impact
    column, not the modality grade, when deciding what a clinician gains.
    """
    # Genes PharmCAT cannot call from a VCF under any modality.
    OUTSIDE_CALLER = {
        "CYP2D6": ("not_callable", "poor", "full",
                   "paralogues CYP2D7/8, *5 deletion, duplications and hybrid alleles."),
        "HLA-A": ("not_callable", "partial", "full",
                  "hyperpolymorphic allele typing, not variant calling."),
        "HLA-B": ("not_callable", "partial", "full",
                  "as HLA-A. Carries HLA-B*57:01, *15:02 and *58:01."),
        "MT-RNR1": ("poor", "partial", "partial",
                    "mitochondrial heteroplasmy and NUMT mis-mapping."),
    }
    EXOME_LOST = {
        "VKORC1": ("not_callable", "full", "full",
                   "its only position, rs9923231, lies about 1.6 kb upstream."),
        "CYP3A5": ("not_callable", "full", "full",
                   "the *3 variant rs776746 is intronic. DANGEROUS on exome data: the "
                   "reference base is the FUNCTIONAL allele, so a silent no-call "
                   "defaulted to reference reports the minority phenotype as established."),
        "IFNL3": ("not_callable", "full", "full",
                  "rs12979860 lies about 3.1 kb upstream."),
        "CYP2C19": ("partial", "partial", "full",
                    "*17 (rs12248560) is about 781 bp upstream and lost on exome data."),
        "CYP3A4": ("partial", "full", "full",
                   "*22 (rs35599367) is intronic."),
        "UGT1A1": ("partial", "partial", "full",
                   "*80 is upstream and lost on exome data. *28 is a TA promoter repeat "
                   "that short reads size unreliably on any short-read modality."),
        "DPYD": ("partial", "partial", "partial",
                 "a DISTANCE problem, not a paralogue one: the defining variants are tens "
                 "to hundreds of kilobases apart, beyond even long reads. PharmCAT returns "
                 "no diplotype at all when unphased."),
        "CFTR": ("partial", "full", "full", "rs75039782 is about 2.5 kb intronic."),
        "G6PD": ("partial", "partial", "partial",
                 "X-linked: a heterozygous woman is a mosaic whose genotype does not "
                 "predict her enzyme activity. No sequencing modality fixes that."),
    }
    PHASE = {
        "TPMT": ("partial", "partial", "full",
                 "*3A (two variants in cis) versus *3B/*3C (in trans) needs phase. The two "
                 "positions are 8.3 kb apart: beyond short reads, inside a routine long read."),
        "NAT2": ("partial", "partial", "full",
                 "haplotype assignment depends on phase across several positions."),
        "CYP2B6": ("partial", "partial", "full",
                   "some allele combinations stay ambiguous without phase."),
        "NUDT15": ("partial", "partial", "full", "phase-dependent allele assignment."),
    }
    MENDELIAN = {
        "OTC": "ornithine transcarbamylase deficiency",
        "ASL": "argininosuccinate lyase deficiency",
        "ASS1": "citrullinaemia type I",
        "CPS1": "carbamoyl phosphate synthetase I deficiency",
        "NAGS": "N-acetylglutamate synthase deficiency",
        "POLG": "POLG-related mitochondrial disease",
        "HPRT1": "Lesch-Nyhan syndrome",
        "GBA": "Gaucher disease",
        "SCN1A": "SCN1A-related epilepsy",
        "ABL2": "ABL2-related",
    }
    # The four genes where a long-read upgrade changes the clinical answer, not
    # merely the allele label. Everything else is relabelling.
    PHENOTYPE_GAIN = {
        "CYP2D6": "yes: structural variants change the activity score, not just the label",
        "HLA-A": "yes: a typing result that short reads cannot produce reliably",
        "HLA-B": "yes: a typing result that short reads cannot produce reliably",
        "UGT1A1": "yes: *28 repeat sizing changes the phenotype",
    }

    pos = {}
    vcf = f"{ROOT}/PharmCAT/pharmcat_positions.vcf"
    if os.path.exists(vcf):
        with open(vcf) as fh:
            for line in fh:
                if line.startswith("#"):
                    continue
                p = line.split("\t")
                if len(p) < 8:
                    continue
                m = re.search(r"PX=([^;:\s]+)", p[7])
                if m:
                    for g in m.group(1).split(","):
                        pos[g] = pos.get(g, 0) + 1

    # Benchmarked grades, where available, take precedence over the defaults.
    bench = {}
    lr_csv = f"{ROOT}/report/technical/longread_gene_table.csv"
    if os.path.exists(lr_csv):
        try:
            lr = pd.read_csv(lr_csv)
            for _, r in lr.iterrows():
                bench[str(r["gene"]).strip()] = (
                    str(r["short_read_wes"]).strip(),
                    str(r["short_read_wgs"]).strip(),
                    str(r["long_read_wgs"]).strip(),
                    str(r.get("confidence", "")).strip())
        except Exception as e:
            print(f"  ! could not read {lr_csv}: {e}", file=sys.stderr)

    rows = []
    allg = sorted(set(list(pos.keys()) + list(OUTSIDE_CALLER) + list(EXOME_LOST)
                      + list(PHASE) + list(MENDELIAN)))
    for g in allg:
        if g in MENDELIAN:
            wes, wgs, lr_g = "full", "full", "full"
            note = (f"not a metabolising enzyme: the association is {MENDELIAN[g]}, where the "
                    "drug is hazardous in affected patients. All modalities call the variants, "
                    "but the deliverable is a pathogenic/benign classification, not a "
                    "metaboliser phenotype.")
            gclass = "Mendelian disease gene (classification, not phenotype)"
        elif g in OUTSIDE_CALLER:
            wes, wgs, lr_g, note = OUTSIDE_CALLER[g]
            gclass = "needs a dedicated caller"
        elif g in EXOME_LOST:
            wes, wgs, lr_g, note = EXOME_LOST[g]
            gclass = "ADME/response gene, exome-fragile"
        elif g in PHASE:
            wes, wgs, lr_g, note = PHASE[g]
            gclass = "ADME/response gene, phase-sensitive"
        else:
            wes, wgs, lr_g = "full", "full", "full"
            note = "defining positions are coding or near-splice; all modalities call them."
            gclass = "ADME/response gene, straightforward"

        conf = "project default"
        if g in bench:
            b_wes, b_wgs, b_lr, b_conf = bench[g]
            valid = {"full", "partial", "poor", "not_callable"}
            if {b_wes, b_wgs, b_lr} <= valid:
                wes, wgs, lr_g = b_wes, b_wgs, b_lr
                conf = f"benchmarked ({b_conf})" if b_conf else "benchmarked"

        rows.append({"gene": g, "gene_class": gclass,
                     "n_defining_positions": pos.get(g, 0),
                     "wes": wes, "wgs": wgs, "long_read_wgs": lr_g,
                     "grade_source": conf,
                     "long_read_changes_phenotype": PHENOTYPE_GAIN.get(
                         g, "no: relabels the allele, same prescribing decision"),
                     "modality_note": note})
    return pd.DataFrame(rows)


def write_summary(master, by_dis, mod, alleles):
    lvlA = master[master["cpic_level"] == "A"]
    dose = master[master["has_dose_or_avoid_action"]]
    with open(f"{OUT}/SUMMARY.md", "w") as fh:
        fh.write("# Actionable pharmacogenomics: the headline counts\n\n")
        fh.write("Generated by `pgx/analysis/build_actionable_table.py` from the local "
                 "database. Every number here is reproducible by re-running it.\n\n")
        fh.write("## What counts as actionable\n\n")
        fh.write("A gene-drug pair is counted only if CPIC assigns it **level A, A/B or B**: "
                 "evidence CPIC judged sufficient to change prescribing, with a published "
                 "recommendation. This is deliberately much stricter than \"a variant has "
                 "been associated with this drug somewhere\", which is how the inflated "
                 "counts in this field are produced.\n\n")
        fh.write("## Headline\n\n")
        fh.write("| Measure | Count |\n|---|---|\n")
        fh.write(f"| Gene-drug pairs, CPIC level A, A/B or B | {len(master)} |\n")
        fh.write(f"| of which CPIC level A | {len(lvlA)} |\n")
        fh.write(f"| Distinct genes | {master.gene.nunique()} |\n")
        fh.write(f"| Distinct drugs | {master.drug.nunique()} |\n")
        fh.write(f"| Pairs where the action is a dose change or avoidance | {len(dose)} |\n")
        fh.write(f"| Disease areas covered | {by_dis.shape[0]} |\n")
        fh.write(f"| Alleles catalogued across these genes | {len(alleles)} |\n")
        fh.write(f"| of which reduced or no function | {int(alleles.is_reduced_or_no_function.sum())} |\n\n")
        fh.write("## By disease area\n\n")
        fh.write("| Disease area | Pairs | Genes | Drugs | Level A |\n|---|---|---|---|---|\n")
        for _, r in by_dis.iterrows():
            fh.write(f"| {r.disease_area} | {r.n_gene_drug_pairs} | {r.n_genes} | "
                     f"{r.n_drugs} | {r.n_level_A} |\n")
        fh.write("\n## What kind of gene each one is\n\n")
        fh.write("This distinction matters more than the headline count. Only the first "
                 "two classes yield a metaboliser phenotype that a prescriber can act on "
                 "directly.\n\n")
        gc = (master.drop_duplicates("gene").groupby("gene_class")
                    .agg(n_genes=("gene", "nunique"),
                         genes=("gene", lambda s: ";".join(sorted(set(s)))))
                    .reset_index().sort_values("n_genes", ascending=False))
        fh.write("| Gene class | Genes | Which |\n|---|---|---|\n")
        for _, r in gc.iterrows():
            fh.write(f"| {r.gene_class} | {r.n_genes} | {r.genes} |\n")
        fh.write("\n## Detectability by sequencing modality\n\n")
        fh.write("Counting genes, not pairs, because detectability is a property of the gene.\n\n")
        # Restrict to the genes that actually carry an actionable pair, so the
        # modality counts and the gene counts above describe the same set.
        act_mod = mod[mod["gene"].isin(set(master["gene"]))]
        fh.write(f"Of the {master.gene.nunique()} genes with an actionable pair:\n\n")
        for col, label in [("wes", "Exome"), ("wgs", "Short-read genome"),
                           ("long_read_wgs", "Long-read genome")]:
            vc = act_mod[col].value_counts()
            parts = ", ".join(f"{k} {v}" for k, v in vc.items())
            fh.write(f"- **{label}:** {parts}\n")
        fh.write("\nSame counts at the level of gene-drug pairs:\n\n")
        fh.write("| Modality | Pairs fully callable | Partial | Poor | Not callable |\n")
        fh.write("|---|---|---|---|---|\n")
        for col, label in [("wes", "Exome"), ("wgs", "Short-read genome"),
                           ("long_read_wgs", "Long-read genome")]:
            vc = master[col].value_counts()
            fh.write(f"| {label} | {vc.get('full',0)} | {vc.get('partial',0)} | "
                     f"{vc.get('poor',0)} | {vc.get('not_callable',0)} |\n")
        fh.write(f"\nTotal pairs: {len(master)}.\n\n")

        # The correction that matters most in this whole file.
        fh.write("## Read this before quoting the long-read column\n\n")
        fh.write("The grades above describe whether the **diplotype** can be determined "
                 "correctly. They do **not** describe whether the **phenotype**, and so the "
                 "prescribing decision, changes. Three independent benchmarks show those are "
                 "very different quantities:\n\n")
        fh.write("| Study | Diplotype or haplotype agreement, short vs long | Phenotype agreement |\n")
        fh.write("|---|---|---|\n")
        fh.write("| Samarasinghe 2026, 259 samples (PMID 41311006) | 77 genotypes reassigned "
                 "across 9 genes in 58 of 100 subjects | **above 99%** |\n")
        fh.write("| John 2026, NAT2, 1,828 samples (PMID 42572153) | long-read above 99% vs "
                 "short-read **64%** | difference changed only **4%** of calls |\n")
        fh.write("| Barthelemy 2023, 13 samples (PMID 38138882) | haplotype 38.4%, "
                 "diplotype 61.5% | **100%** |\n\n")
        gain = master[master["long_read_changes_phenotype"].fillna("").str.startswith("yes")]
        fh.write(f"**A long-read upgrade mostly relabels alleles.** Of the {len(master)} pairs, "
                 f"**{len(gain)} ({100*len(gain)/max(len(master),1):.0f}%) sit in genes where "
                 "long reads change the clinical answer rather than the allele name**: "
                 f"{', '.join(sorted(gain.gene.unique()))}. For the rest, a short-read genome "
                 "reaches the same prescribing decision by a less precise route.\n\n")
        fh.write("That is the number to use when deciding whether long-read sequencing is "
                 "worth its cost for a pharmacogenomic indication.\n\n")
        fh.write("Grades come from `../technical/longread_gene_table.csv` where it covers a "
                 "gene; the `grade_source` column records which. ")
        fh.write("Per-gene detail with the reason for each call: `gene_modality_table.csv`. "
                 "Published long-read benchmarks, where any exist: "
                 "`../technical/LONGREAD.md`.\n")


if __name__ == "__main__":
    main()
