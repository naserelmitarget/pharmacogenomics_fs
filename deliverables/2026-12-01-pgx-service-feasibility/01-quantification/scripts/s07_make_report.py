"""Assemble REPORT.md from the tables. Every number in the report is read from tables/ at build time."""
import datetime as dt

import pandas as pd

from pgxlib import CONFIG, OUT_DIR, PARAMS, TABLES

T = lambda n, **kw: pd.read_csv(TABLES / n, keep_default_na=False, **kw)  # noqa: E731


def md(df, maxrows=None):
    df = df.copy()
    if maxrows:
        df = df.head(maxrows)
    cols = ["" if str(c).startswith("Unnamed") else str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    def fmt(x):
        if isinstance(x, float) and x == x and x.is_integer():
            return str(int(x))
        if isinstance(x, str) and x.endswith(".0") and x[:-2].lstrip("-").isdigit():
            return x[:-2]
        return str(x).replace("|", "/")
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(fmt(x) for x in r) + " |")
    return "\n".join(out)


def I(x):  # noqa: E743  tables read as text keep '' for blanks; numbers may come back as '93.0'
    return int(float(x))


def pct(a, b):
    a, b = float(a), float(b)
    return f"{100 * a / b:.1f}%" if b else "n/a"


ov = T("q1_overview_entities.csv")
ovd = ov[ov.count_basis == "dedup"].set_index("scope")
lv = T("q1_by_clinpgx_level.csv").set_index("level")
cpic = T("q1_by_cpic_level.csv")
fda = T("q1_by_fda_testing_level.csv")
gls = T("q1_by_guideline_source.csv")
direct = T("q1_direct_evidence_links.csv")
xc = T("q1_crosschecks.csv")
at = T("q1_by_annotation_type.csv")
cat = T("q2_phenotype_category.csv")
dg = T("q2_disease_group_sa.csv")
res = T("q2_residue_summary.csv").set_index("item")["value"].astype(int)
q2x = T("q2_crosschecks.csv").set_index("check")["value"].astype(int)
noatc = T("q2_drugs_without_atc.csv")
rb = T("q3_region_bucket_summary.csv")
rev = T("q3_region_class_by_evidence.csv")
pad = T("q3_padding_sensitivity.csv")
rbg = T("q3_region_bucket_by_gene.csv")
rs12 = T("q3_clinpgx_level12_rsid_buckets.csv")
loo = T("q3_inference_leave_one_out.csv").iloc[0]
gds = T("q3_gene_difficulty_summary.csv")
gdp = T("q3_gene_difficulty_per_gene.csv")
cov = T("q4_pharmcat_coverage_summary.csv").set_index("subset")
ann = T("q4_level12_annotation_coverage.csv").iloc[0]
side = T("q4_pharmcat_side.csv").set_index("item")["value"]
ents = T("q4_level12_entities_pharmcat_coverage.csv")
g12 = T("q4_level12_genes_pharmcat.csv")
man = T("q5_load_manifest.csv")
iss = T("q5_parse_issues.csv")
dd = T("q5_dedup_effects.csv")
prov = T("q5_provenance.csv").set_index("item")["value"]

ALL = "SA or VA drug-linked"
SA = "SA (clinical/summary annotations, all levels)"
L12 = PARAMS["level12"]
c_all = cov.loc["all level 1A-2B"]
c_l1 = cov.loc["best level 1A/1B"]
n_pos = I(rb.n_positions.sum())
rbi = rb.set_index("bucket")["n_positions"]
cpic_i = cpic.set_index("CPIC level")
fda_i = fda.set_index("FDA testing level")
gls_i = gls.set_index("guideline_category")
gds_i = gds.set_index("difficulty_class")
l1_rows = lv.loc[[x for x in PARAMS["level1"]]]

# ------------------------------------------------------------------ headline table
head = [
    ("H1", I(ovd.loc[ALL, "n_variants(rsID+HGVS)"]), "distinct variants (rsID + HGVS) with >=1 drug association",
     "summary_annotations.tsv all rows + var_drug/var_pheno/var_fa_ann rows with non-empty Drug(s); Variant/Haplotypes split on ', '; token is ^rs\\d+$ or HGVS; distinct after normalisation", "q1_overview_entities.csv (scope 'SA or VA drug-linked', dedup)"),
    ("H2", I(ovd.loc[ALL, "n_haplotypes(star+named)"]), "distinct haplotypes/star alleles with >=1 drug association",
     "same rows as H1; token contains '*' (star/HLA allele) or is a named haplotype (e.g. 'G6PD A- 202A_376G'); metabolizer-phenotype groups and '<GENE> haplotype' placeholders excluded", "q1_overview_entities.csv"),
    ("H3", I(ovd.loc[SA, "n_variants(rsID+HGVS)"]), "distinct variants in clinical (summary) annotations, all levels",
     "summary_annotations.tsv only, rsID/HGVS tokens", "q1_overview_entities.csv"),
    ("H4", I(ovd.loc[SA, "n_haplotypes(star+named)"]), "distinct haplotypes in clinical (summary) annotations, all levels",
     "summary_annotations.tsv only, star/named tokens", "q1_overview_entities.csv"),
    ("H5", f"{I(ovd.loc[SA, 'n_genes'])} / {I(ovd.loc[SA, 'n_drugs'])}", "distinct genes / drugs in clinical annotations (variant+haplotype rows)",
     "Gene split on ';' (rows with empty Gene excluded from gene count); Drug(s) split on ';', lower-cased", "q1_overview_entities.csv"),
    ("H6", f"{I(lv.loc['1A', 'n_variants(rsID+HGVS)'])} / {I(lv.loc['1A', 'n_haplotypes(star+named)'])}", "variants / haplotypes with >=1 level 1A summary annotation",
     "Level of Evidence == '1A'", "q1_by_clinpgx_level.csv"),
    ("H7", f"{I(c_all.n_entities)} ({I(cov.loc['level 1A-2B variants', 'n_entities'])} var + {I(cov.loc['level 1A-2B haplotypes', 'n_entities'])} hap)",
     "distinct variants+haplotypes with best level in 1A-2B", "min level over the entity's summary annotations in {1A,1B,2A,2B}", "q4_pharmcat_coverage_summary.csv"),
    ("H8", f"{I(c_l1.n_entities)}", "distinct variants+haplotypes with best level 1A or 1B", "as H7 with {1A,1B}", "q4_pharmcat_coverage_summary.csv"),
    ("H9", f"{I(cpic_i.loc['A', 'n_cpic_pairs'])} / {I(cpic_i.loc['A', 'n_cpic_pairs_with_SA_variant'])}", "CPIC level A gene-drug pairs / of which with >=1 SA variant or haplotype",
     "cpic-genes-drugs.tsv CPIC Level == 'A'; join to SA on (gene, lower(drug))", "q1_by_cpic_level.csv"),
    ("H10", I(fda_i.loc["Testing Required", "n_fda_label_pairs"]), "FDA-label gene-drug pairs at 'Testing Required'",
     "drugLabels.tsv Source == 'FDA'; Genes x Chemicals split on ';'; best Testing Level per pair", "q1_by_fda_testing_level.csv"),
    ("H11", f"{I(gls_i.loc['CPIC and DPWG', 'n_guideline_pairs'])} / {I(gls_i.loc['CPIC only', 'n_guideline_pairs'])} / {I(gls_i.loc['DPWG only', 'n_guideline_pairs'])}",
     "gene-drug pairs with CPIC+DPWG / CPIC only / DPWG only guideline annotation", "guidelineAnnotations.json: relatedGenes x relatedChemicals per guideline, grouped by source", "q1_by_guideline_source.csv"),
    ("H12", f"{I(rbi['coding/splice'])} of {n_pos} ({pct(rbi['coding/splice'], n_pos)})", "PharmCAT positions in coding or splice (abs. intronic offset <= 8 bp) sequence",
     "pharmcat_positions.vcf; class from HGVS c./p. synonyms on the gene's primary NM_ transcript (proxy), PharmCAT allele names or exon inference (see Q3)", "q3_region_bucket_summary.csv"),
    ("H13", f"{I(rbi['unresolved (in gene body)'])}", "PharmCAT positions whose exon/intron status could not be resolved from local files",
     "inside genes.tsv GRCh38 gene body, no HGVS/name/inference evidence", "q3_region_bucket_summary.csv"),
    ("H14", f"{I(c_all.T2_entity)} of {I(c_all.n_entities)} ({pct(c_all.T2_entity, c_all.n_entities)})", "level 1A-2B variants+haplotypes defined in PharmCAT (T2)",
     "rsID in PharmCAT VCF/definitions/position, or allele in docs/phenotypes.tsv for the gene (incl. outside-call genes)", "q4_pharmcat_coverage_summary.csv"),
    ("H15", f"{I(c_all.T2_from_VCF_without_outside_caller)} of {I(c_all.n_entities)} ({pct(c_all.T2_from_VCF_without_outside_caller, c_all.n_entities)})",
     "level 1A-2B variants+haplotypes PharmCAT calls from a VCF without an outside caller", "T2 and gene is in 'Genes PharmCAT will attempt to match' (or gene-less PharmCAT position)", "q4_pharmcat_coverage_summary.csv"),
    ("H16", f"{res['sa_drug_rows_grouped_by_phenotype']} / {res['sa_drug_rows_grouped_by_ATC_fallback']} / {res['sa_drug_rows_unmapped']} of {res['sa_drug_rows_total']}",
     "summary-annotation x drug rows grouped by phenotype text / by ATC fallback / unmapped", "config/disease_group_rules.tsv then config/atc_to_disease_group.tsv", "q2_residue_summary.csv"),
]
headline = pd.DataFrame(head, columns=["id", "value", "what", "exact filter", "table"])

# ------------------------------------------------------------------ text
L = []
w = L.append
w("# PGx service feasibility, piece 1: QUANTIFY")
w("")
w(f"Generated {dt.date.today().isoformat()} by `scripts/s07_make_report.py`; every number below is read from `tables/` "
  "and reproduced by `bash scripts/run.sh` from the read-only inputs. Research use only. ClinPGx data are CC BY-SA 4.0; "
  "derived tables in `tables/` inherit that licence.")
w("")
w(f"Inputs: ClinPGx bulk files created {prov['clinpgx_created_dates']}; PharmCAT {prov['pharmcat_version_from_CHANGELOG']} "
  f"(allele definitions version {prov['pharmcat_allele_definition_versions']}); genome build {prov['genome_build']}. "
  f"Software: Python {prov['python']}, pandas {prov['pandas']}. Input checksums: `tables/q5_load_manifest.csv`.")
w("")
w("Tags: `[file]` verified from the delivered files; `[high]`, `[med]`, `[guess]` are claims not verified from the files.")
w("")
w("## Headline numbers")
w("")
w(md(headline))
w("")
w("SA = ClinPGx summary (clinical) annotations, `summary_annotations.tsv`. VA = variant annotations (`var_drug_ann`, "
  "`var_pheno_ann`, `var_fa_ann`). 'Drug-linked' VA = `Drug(s)` not empty. Entity = one variant or one haplotype after "
  "splitting lists. Levels are ClinPGx levels of evidence.")
w("")
w("## Definitions used everywhere")
w("")
w("- A drug association is any SA row (all SA rows carry a drug) or any VA row with a non-empty `Drug(s)`. "
  "A stricter VA view keeps only `Significance == yes` and `Is/Is Not associated == Associated with` ('positive').")
w("- `Variant/Haplotypes` is split on `', '` (SA lists such as `CYP2C9*1, CYP2C9*3`). Each token is typed: `rsID` "
  "(`^rs\\d+$`), `HGVS/positional`, `star_allele` (contains `*`, includes HLA alleles), `named_haplotype` (e.g. "
  "`G6PD A- 202A_376G`, `SLC6A4 HTTLPR short form (S allele)`), `gene_phenotype_group` (e.g. `CYP2D6 poor metabolizer`) "
  "and `gene_level_placeholder` (e.g. `GSTM1 haplotype`). Variants = rsID + HGVS; haplotypes = star + named. The last two "
  "types are not defined alleles and are reported separately, never in variant or haplotype counts.")
w("- Normalisation (dedup): retired rsIDs mapped to the current ClinPGx rsID via `variants.tsv` synonyms (only when "
  "unambiguous), whitespace around `*` removed. A sensitivity 'core allele' collapse (HLA to 2 fields, `*4A`/`*45.001` to "
  "the core) is reported but not used in headlines.")
w("- VA drug lists are split on `', '` with a greedy match against the ClinPGx chemical vocabulary, because drug-class "
  "names contain commas (`Ace Inhibitors, Plain`); CSV-quoted lists are parsed as CSV.")
w("- Gene-drug pair linkage: an SA entity inherits a CPIC level, FDA testing level or guideline source when its "
  "(gene, drug) pair has one. This does not mean the specific variant is in the CPIC allele table or named on the label "
  "(direct links are in `q1_direct_evidence_links.csv` and `q1_fda_label_named_variants.csv`).")
w("")

# Q1
w("## Q1. Variants and haplotypes with a drug association")
w("")
w("### Overview (after dedup)")
w("")
o = ovd.reset_index()[["scope", "n_rsID", "n_HGVS/positional", "n_star_allele", "n_named_haplotype", "n_variants(rsID+HGVS)",
                       "n_haplotypes(star+named)", "n_gene_phenotype_group", "n_gene_level_placeholder", "n_genes", "n_drugs", "n_gene_drug_pairs"]]
w(md(o))
w("")
w("Raw, dedup and core-collapsed versions of every row: `tables/q1_overview_entities.csv`.")
w("")
w("### By ClinPGx level of evidence (SA)")
w("")
w("Columns `n_variants(...)`/`n_haplotypes(...)` count entities with at least one annotation at that level (an entity can "
  "appear at several levels); `*_best_level` counts each entity once, at its highest level.")
w("")
w(md(lv.reset_index()[["level", "n_summary_annotations", "n_variants(rsID+HGVS)", "n_haplotypes(star+named)",
                       "n_variants_best_level", "n_haplotypes_best_level", "n_genes", "n_drugs", "n_gene_drug_pairs"]]))
w("")
w("### By annotation type")
w("")
w(md(at))
w("")
w("### By CPIC level (pair-level linkage)")
w("")
w("`n_cpic_*` describe `cpic-genes-drugs.tsv` itself; the other columns are SA entities linked through their (gene, drug) "
  "pair. `_best` gives each entity its highest CPIC level; `_any` is non-exclusive.")
w("")
w(md(cpic))
w("")
d_c = T("q1_cpic_level_drug_level_drugs_tsv.csv")
w(f"CPIC level D does not occur in `cpic-genes-drugs.tsv` (levels present: {', '.join(cpic['CPIC level'].iloc[:-1])}) `[file]`. "
  "`drugs.tsv` carries a drug-level 'Top CPIC Pairs Level' that does include D, but it cannot be attributed to a gene:")
w("")
w(md(d_c))
w("")
w("### By FDA label testing level (pair-level linkage)")
w("")
w(md(fda))
w("")
w("The blank testing level means ClinPGx annotated an FDA label but assigned no PGx testing level `[file]`. Variants or "
  "haplotypes named explicitly on FDA labels (`Variants/Haplotypes` column):")
w("")
w(md(T("q1_fda_label_named_variants.csv")))
w("")
w("### By CPIC / DPWG guideline presence (pair-level linkage)")
w("")
w(md(gls))
w("")
w("Guideline annotations by source (`recommendation` flag from the JSON):")
w("")
w(md(T("q1_guideline_annotations_by_source.csv")))
w("")
w("Direct evidence: summary annotations that cite a guideline or label as supporting evidence (`summary_ann_evidence.tsv`):")
w("")
w(md(direct[["evidence_link", "n_summary_annotations", "n_variants(rsID+HGVS)", "n_haplotypes(star+named)", "n_genes", "n_drugs"]]))
w("")
w("### Cross-checks against other ClinPGx files")
w("")
w(md(xc))
w("")
w("Every SA rsID appears in `variants.tsv` with a non-zero clinical-annotation count. The extra rsIDs counted in "
  "`variants.tsv` all sit in genes with star-allele summary annotations; they are counted there through haplotype "
  "definitions `[med]`. `relationships.tsv` names many SNVs at allele level (HGVS with a specific allele), so its "
  "entity count is not comparable 1:1.")
w("")

# Q2
w("## Q2. Phenotype category and disease/indication group")
w("")
w("### Phenotype category")
w("")
w("Mapping: `scripts/config/phenotype_category_map.tsv` (PD folded into 'other' `[med]`). Multi-category annotations count "
  f"in each of their categories ({res['sa_annotations_multi_category']} SA annotations have more than one).")
w("")
w(md(cat))
w("")
w("By level (distinct SA entities): `tables/q2_phenotype_category_by_level_entities.csv`.")
w("")
w("### Disease/indication group")
w("")
w("Rules (all editable, no code change needed):")
w("")
w("1. Each term of SA `Phenotype(s)` (split on `;`) is matched against `scripts/config/disease_group_rules.tsv`, ordered "
  "regexes, first match wins. Rules of kind `adr` (adverse-reaction terms such as Stevens-Johnson Syndrome, Neutropenia) and "
  "`outcome` (Overall survival, platelet reactivity) are recognised but are not indications.")
w("2. If a row has at least one indication term, its group(s) come from the phenotype text.")
w("3. Otherwise (blank phenotype, or only ADR/outcome terms) the group comes from the drug's ATC codes (`drugs.tsv` "
  "`ATC Identifiers`, chemicals.tsv as fallback), longest prefix in `scripts/config/atc_to_disease_group.tsv` (level 1 letter, "
  "level 2 = first 3 characters, a few 4-character overrides).")
w("4. Otherwise 'Unmapped'. The full term-to-group map that was applied is `tables/q2_phenotype_term_to_group_map.csv`.")
w("")
w("All group labels are `[guess]` or `[med]` (tag per rule in the config) pending biology-expert review.")
w("")
w(md(dg))
w("")
w("Residue and how each row was grouped:")
w("")
w(md(T("q2_residue_summary.csv")))
w("")
w(f"Unmapped residue: {res['distinct_phenotype_terms_unmapped']} of {res['distinct_phenotype_terms']} distinct phenotype terms "
  f"are unmatched by the rules (`tables/q2_unmapped_phenotype_terms.csv`); {res['sa_drug_rows_unmapped']} SA x drug rows "
  f"({pct(res['sa_drug_rows_unmapped'], res['sa_drug_rows_total'])}) end as 'Unmapped' because they have no indication term "
  f"and their drug has no ATC code. {res['distinct_sa_drugs_without_ATC']} of {res['distinct_sa_drugs']} SA drugs have no ATC "
  "code (metabolites, drug classes, regimens such as FOLFIRI, radiotherapy); top of the list:")
w("")
w(md(noatc, 12))
w("")
w(f"Cross-check, phenotype text against ATC: of {q2x['phenotype-vs-ATC: SA-drug rows with both group sources']} SA x drug "
  f"rows that have both an indication term and an ATC-derived group, {q2x['phenotype-vs-ATC: of which at least one group agrees']} "
  f"({pct(q2x['phenotype-vs-ATC: of which at least one group agrees'], q2x['phenotype-vs-ATC: SA-drug rows with both group sources'])}) "
  "agree on at least one group; the confusion table is `tables/q2_crosscheck_phenotype_vs_atc_groups.csv`. Disagreement is "
  "expected where a drug is used outside its ATC class (e.g. immunosuppressants in oncology) `[med]`.")
w("")
w(f"Cross-check with `clinicalVariants.tsv`: {q2x['rows matched on all 6 fields (multiset)']} of {q2x['SA rows']} SA rows match a "
  f"clinicalVariants row on variant, gene, type, level, chemicals and phenotypes (clinicalVariants joins list items with ',' "
  "although names contain ', '; parsed with the vocabulary).")
w("")
w("### Drug class (ATC level 1) x disease group, distinct variants+haplotypes, all levels")
w("")
w("A drug with several ATC codes counts in each of its classes; an annotation with several groups counts in each.")
w("")
w(md(T("q2_matrix_atc1_x_disease_variants_all.csv")))
w("")
w("### Same, distinct genes")
w("")
w(md(T("q2_matrix_atc1_x_disease_genes_all.csv")))
w("")
w("Level 1A-2B versions: `tables/q2_matrix_atc1_x_disease_{variants,genes}_level1A-2B.csv`; ATC level 2 (3 characters) "
  "long table: `tables/q2_atc2_x_disease_long.csv`; VA-based disease groups (secondary view): `tables/q2_disease_group_va.csv`.")
w("")

# Q3
w("## Q3. WES/WGS callability of PharmCAT positions and short-read difficulty")
w("")
w("No exome capture BED and no transcript annotation (GTF/GFF) is in the inputs `[file]`, so 'inside an exome' cannot be "
  "measured here. Instead each PharmCAT position gets a transcript-relative class from evidence in the delivered files, "
  "in this order:")
w("")
w("1. HGVS synonyms of the matching ClinPGx variant in `variants.tsv` (match by rsID, else GRCh38 position). `c.` on the "
  "gene's primary `NM_` transcript, i.e. the accession found on most ClinPGx variants assigned to that gene only "
  "(`tables/q3_primary_transcript_per_gene.csv`; one override, UGT1A1 to NM_000463, in "
  "`scripts/config/primary_transcript_overrides.tsv` `[high]`); if the variant has no `c.` on it, the most exome-favourable "
  "class over its other `NM_` transcripts. `p.` only means coding; `n.` only means non-coding transcript.")
w("2. PharmCAT single-position named alleles whose name is a cDNA or protein change (RYR1/CACNA1S `c.` names, CFTR legacy "
  "and protein names, G6PD cDNA names).")
w("3. Exon/intron inference on the gene's most common `NM_` transcript from the step-1 anchors: if the nearest known exonic "
  "bases on both sides are as far apart in the transcript as in the genome, no intron lies between them, so the position is "
  "exonic; if they are adjacent in the transcript but apart in the genome, the position is intronic. Leave-one-out on the "
  f"anchors: {I(loo.anchors_tested)} tested, {I(loo.resolved)} resolved, {I(loo.resolved_and_agree)} agree, "
  f"{I(loo.resolved_and_disagree)} disagree.")
w("4. Otherwise only the gene body (`genes.tsv` GRCh38 start/stop) is known: 'unresolved (in gene body)' or flank.")
w("")
w(f"Assumptions: splice canonical = intronic offset <= {PARAMS['splice_canonical_max_offset']} bp, splice region <= "
  f"{PARAMS['splice_region_max_offset']} bp (both counted as coding/splice), near-exon intronic <= "
  f"{PARAMS['near_intronic_max_offset']} bp; `c.-N`/`c.*N` without offset is UTR when inside the gene body, else up/downstream "
  "flank; gene coordinates are 1-based inclusive `[med]`.")
w("")
w(md(rb))
w("")
w("By evidence source:")
w("")
w(md(rev))
w("")
w("Transcript policy sensitivity (primary transcript versus the most exome-favourable class over any `NM_` transcript; "
  "changed positions in `tables/q3_transcript_policy_changed_positions.csv`):")
w("")
w(md(T("q3_transcript_policy_sensitivity.csv")))
w("")
w("Sensitivity to capture padding (positions in coding sequence or within N bp intronic of an exon; UTR, flank and "
  "unresolved never counted):")
w("")
w(md(pad))
w("")
w("Per gene:")
w("")
w(md(rbg))
w("")
w("The same classification for ClinPGx level 1A-2B rsIDs (step 1 only), which matters for whether a WES design reaches the "
  "highest-evidence variants:")
w("")
w(md(rs12))
w("")
w("Detail: `tables/q3_clinpgx_level12_rsids_classified.csv` (includes upstream variants such as CYP2C19*17 and the VKORC1 "
  "promoter SNV, and deep-intronic ones such as the CYP3A5*3 splice site and DPYD HapB3 `[med]`).")
w("")
w("Public exome BEDs to test next (not downloaded, `[med]`): Agilent SureSelect Human All Exon V8 and V7; Twist Exome 2.0 and "
  "Twist Comprehensive Exome; IDT xGen Exome Hyb Panel v2; Illumina Exome 2.5 Enrichment; Roche KAPA HyperExome. Add a "
  "kit-agnostic baseline from GENCODE/MANE CDS +/- 50 bp and the gnomAD v4 exome calling intervals. Intersect each with "
  "`tables/q3_pharmcat_positions_classified.csv` (bedtools is installed) and report coverage per gene.")
w("")
w("### Short-read difficulty classes")
w("")
w("Class per gene from `scripts/config/gene_difficulty.tsv` (exact symbol or regex, first match wins), then genes that occur "
  "only in drug labels flagged 'Cancer Genome' and in no summary annotation become `C_nongermline_or_other` `[file]`, "
  "and every remaining gene defaults to `A_simple_snv_indel` `[guess]`. CYP2D6, HLA-A and HLA-B as special-caller genes are "
  "`[high]` (PharmCAT docs list them under 'Genes handled by outside callers'). CYP4F2 and CYP2B6 are labelled "
  "special-caller as in the brief but tagged `[guess]`: PharmCAT itself calls both from VCF.")
w("")
w(md(gds))
w("")
w("Gene-drug pairs: SA pairs from summary annotations; CPIC pairs from `cpic-genes-drugs.tsv`; FDA pairs from FDA labels "
  "at Testing Required/Recommended/Actionable (the 'of which Cancer Genome' column shows how many of those are tumour "
  "markers, mostly in class A by default because the same genes also carry germline annotations). Per gene: "
  "`tables/q3_gene_difficulty_per_gene.csv`.")
w("")
w(md(gdp[gdp.L1A_1B_entities > 0][["gene", "difficulty_class", "tag", "pharmcat", "L1A_1B_variants", "L1A_1B_haplotypes",
                                    "sa_gene_drug_pairs_L1A-2B", "cpic_pairs_A_B"]].fillna("")))
w("")

# Q4
w("## Q4. Overlap with what PharmCAT reports")
w("")
w("Coverage tiers for each distinct variant or haplotype whose best level is 1A-2B: T1 the gene is a PharmCAT gene "
  "(`docs/Genes-Drugs.md`, VCF-matched or outside-call); T2 the entity itself is defined in PharmCAT (rsID or GRCh38 "
  "position in `pharmcat_positions.vcf` or allele definitions, or the allele name in `docs/phenotypes.tsv`); T3 = T2 and at "
  "least one of its level 1/2 drugs is in PharmCAT's drug table. `T2_from_VCF_without_outside_caller` drops the CYP2D6, "
  "HLA-A, HLA-B and MT-RNR1 outside-call genes.")
w("")
w(md(cov.reset_index()))
w("")
w(f"At the annotation level: {I(ann.all_tokens_defined_in_PharmCAT)} of {I(ann.n_level12_summary_annotations)} level 1A-2B "
  f"summary annotations have every listed variant/allele defined in PharmCAT, and {I(ann.and_drug_in_PharmCAT_list)} of them "
  "also have a drug in PharmCAT's list.")
w("")
w(md(side.reset_index()))
w("")
w("Level 1A-2B genes that PharmCAT does not cover (entities, best level):")
w("")
w(md(g12[g12.pharmcat_gene == "no"].sort_values("n_entities", ascending=False)[["gene", "n_entities", "best_level"]], 25))
w("")
nt2 = ents[(ents.T1_gene.astype(str) == "True") & (ents.T2_entity.astype(str) == "False")]
w(f"In a PharmCAT gene but not defined in PharmCAT: {len(nt2)} entities, e.g. "
  + ", ".join(f"{e} ({g}, {l})" for e, g, l in nt2[["entity", "genes", "best_level"]].head(12).values)
  + ". Full list: `tables/q4_level12_entities_pharmcat_coverage.csv`.")
w("")

# Q5
w("## Q5. Sanity: files loaded, parse problems, raw versus dedup")
w("")
w(md(man[["key", "physical_lines", "csv_records", "pandas_rows", "field_count_mismatch", "records_with_embedded_newline",
          "pk_duplicates", "clinpgx_created"]]))
w("")
w("Parse issues:")
w("")
w(md(iss) if len(iss) else "None.")
w("")
w("Raw versus dedup, and what changed:")
w("")
w(md(dd))
w("")
w("Other checks: SA drugs not in the ClinPGx vocabulary: "
  f"{len(T('q5_sa_drugs_not_in_vocabulary.csv'))}; VA drugs not in the vocabulary: {len(T('q5_va_drugs_not_in_vocabulary.csv'))}; "
  f"gene symbols not in `genes.tsv`: {len(T('q5_genes_not_in_genes_tsv.csv'))}; retired rsIDs remapped: "
  f"{len(T('q5_rsid_retired_to_current.csv'))}. `pharmcat_positions.vcf` carries a 2023 `fileDate` header "
  f"({prov['pharmcat_positions_vcf_header_fileDate']}) but its positions differ from the {prov['pharmcat_allele_definition_versions']} "
  f"allele-definition JSONs by {I(side['positions in VCF vs allele-definition JSON (symmetric difference)'])} position(s) "
  "(the warfarin position of interest rs12777823, which is not part of an allele definition).")
w("")
w("## Caveats")
w("")
w("- Counts are of curated ClinPGx records, not of evidence strength or clinical validity; level 3/4 dominate the totals. "
  "Use the level tables, not H1/H2, to size a clinical-grade service.")
w("- SA rows with an empty `Gene` field (e.g. rs12777823) are excluded from gene and gene-drug pair counts but kept in entity counts.")
w("- Pair-level linkage (CPIC, FDA, guideline) attributes a pair attribute to every SA variant of that gene and drug; a "
  "guideline annotation with several genes and drugs is expanded to all gene x drug combinations `[med]`.")
w("- 'coding/splice' is a transcript class, not callability. Paralogs (CYP2D6/CYP2D7, CYP2A6/CYP2A7), copy-number and "
  "structural alleles, HLA, repeats (UGT1A1 TA repeat) and GC-rich exons need dedicated callers whatever the capture `[med]`.")
w("- The primary transcript is a frequency proxy, not MANE (not in the inputs) `[med]`; the transcript-policy table shows how "
  "few positions depend on it.")
w("- ATC codes describe every use of a drug, so a few cells of the drug-class matrix reflect secondary codes (e.g. ethanol "
  "carries D08 and V03 codes in drugs.tsv, so its alcohol-use annotations also appear under D and V; see "
  "`tables/q2_atc2_x_disease_long.csv`) `[file]`.")
_u = rbg.assign(u=rbg["unresolved (in gene body)"].astype(float)).sort_values("u", ascending=False)
_u = _u[_u.u > 0]
w("- Unresolved positions by gene: " + ", ".join(f"{g} {I(n)}" for g, n in zip(_u.gene, _u.u))
  + "; a GTF/MANE annotation would resolve them in one step.")
w("- Disease groups and difficulty classes are labels for review by biology-expert, not interpretations.")
w("")
w("## Files")
w("")
w("- `scripts/run.sh` runs `s00`..`s07`; shared code in `scripts/pgxlib.py`; all rules and thresholds in `scripts/config/`.")
w("- `tables/q1_*`, `q2_*`, `q3_*`, `q4_*`, `q5_*`: one CSV per table above, plus per-entity and per-position detail.")
w("- Hand-off: counts by level, gene and drug for data-scientist (`q1_*`, `q4_level12_entities_pharmcat_coverage.csv`); "
  "grouping and difficulty labels for biology-expert (`config/disease_group_rules.tsv`, `config/atc_to_disease_group.tsv`, "
  "`config/gene_difficulty.tsv`, `tables/q2_phenotype_term_to_group_map.csv`).")
(OUT_DIR / "REPORT.md").write_text("\n".join(L) + "\n")
print("REPORT.md written,", len(L), "lines")
