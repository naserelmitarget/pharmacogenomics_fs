# PGx service feasibility, piece 1: QUANTIFY

Generated 2026-12-01 by `scripts/s07_make_report.py`; every number below is read from `tables/` and reproduced by `bash scripts/run.sh` from the read-only inputs. Research use only. ClinPGx data are CC BY-SA 4.0; derived tables in `tables/` inherit that licence.

Inputs: ClinPGx bulk files created 2026-11-05; PharmCAT 3.4.0 (allele definitions version 2026-07-13-11-40); genome build GRCh38 (genes/VERSIONS.txt; VCF contig header GRCh38.p14). Software: Python 3.10.12, pandas 2.3.3. Input checksums: `tables/q5_load_manifest.csv`.

Tags: `[file]` verified from the delivered files; `[high]`, `[med]`, `[guess]` are claims not verified from the files.

## Headline numbers

| id | value | what | exact filter | table |
|---|---|---|---|---|
| H1 | 7037 | distinct variants (rsID + HGVS) with >=1 drug association | summary_annotations.tsv all rows + var_drug/var_pheno/var_fa_ann rows with non-empty Drug(s); Variant/Haplotypes split on ', '; token is ^rs\d+$ or HGVS; distinct after normalisation | q1_overview_entities.csv (scope 'SA or VA drug-linked', dedup) |
| H2 | 605 | distinct haplotypes/star alleles with >=1 drug association | same rows as H1; token contains '*' (star/HLA allele) or is a named haplotype (e.g. 'G6PD A- 202A_376G'); metabolizer-phenotype groups and '<GENE> haplotype' placeholders excluded | q1_overview_entities.csv |
| H3 | 2845 | distinct variants in clinical (summary) annotations, all levels | summary_annotations.tsv only, rsID/HGVS tokens | q1_overview_entities.csv |
| H4 | 438 | distinct haplotypes in clinical (summary) annotations, all levels | summary_annotations.tsv only, star/named tokens | q1_overview_entities.csv |
| H5 | 1089 / 659 | distinct genes / drugs in clinical annotations (variant+haplotype rows) | Gene split on ';' (rows with empty Gene excluded from gene count); Drug(s) split on ';', lower-cased | q1_overview_entities.csv |
| H6 | 120 / 123 | variants / haplotypes with >=1 level 1A summary annotation | Level of Evidence == '1A' | q1_by_clinpgx_level.csv |
| H7 | 340 (154 var + 186 hap) | distinct variants+haplotypes with best level in 1A-2B | min level over the entity's summary annotations in {1A,1B,2A,2B} | q4_pharmcat_coverage_summary.csv |
| H8 | 290 | distinct variants+haplotypes with best level 1A or 1B | as H7 with {1A,1B} | q4_pharmcat_coverage_summary.csv |
| H9 | 93 / 84 | CPIC level A gene-drug pairs / of which with >=1 SA variant or haplotype | cpic-genes-drugs.tsv CPIC Level == 'A'; join to SA on (gene, lower(drug)) | q1_by_cpic_level.csv |
| H10 | 272 | FDA-label gene-drug pairs at 'Testing Required' | drugLabels.tsv Source == 'FDA'; Genes x Chemicals split on ';'; best Testing Level per pair | q1_by_fda_testing_level.csv |
| H11 | 58 / 257 / 54 | gene-drug pairs with CPIC+DPWG / CPIC only / DPWG only guideline annotation | guidelineAnnotations.json: relatedGenes x relatedChemicals per guideline, grouped by source | q1_by_guideline_source.csv |
| H12 | 917 of 1226 (74.8%) | PharmCAT positions in coding or splice (abs. intronic offset <= 8 bp) sequence | pharmcat_positions.vcf; class from HGVS c./p. synonyms on the gene's primary NM_ transcript (proxy), PharmCAT allele names or exon inference (see Q3) | q3_region_bucket_summary.csv |
| H13 | 294 | PharmCAT positions whose exon/intron status could not be resolved from local files | inside genes.tsv GRCh38 gene body, no HGVS/name/inference evidence | q3_region_bucket_summary.csv |
| H14 | 264 of 340 (77.6%) | level 1A-2B variants+haplotypes defined in PharmCAT (T2) | rsID in PharmCAT VCF/definitions/position, or allele in docs/phenotypes.tsv for the gene (incl. outside-call genes) | q4_pharmcat_coverage_summary.csv |
| H15 | 219 of 340 (64.4%) | level 1A-2B variants+haplotypes PharmCAT calls from a VCF without an outside caller | T2 and gene is in 'Genes PharmCAT will attempt to match' (or gene-less PharmCAT position) | q4_pharmcat_coverage_summary.csv |
| H16 | 4915 / 1938 / 171 of 7024 | summary-annotation x drug rows grouped by phenotype text / by ATC fallback / unmapped | config/disease_group_rules.tsv then config/atc_to_disease_group.tsv | q2_residue_summary.csv |

SA = ClinPGx summary (clinical) annotations, `summary_annotations.tsv`. VA = variant annotations (`var_drug_ann`, `var_pheno_ann`, `var_fa_ann`). 'Drug-linked' VA = `Drug(s)` not empty. Entity = one variant or one haplotype after splitting lists. Levels are ClinPGx levels of evidence.

## Definitions used everywhere

- A drug association is any SA row (all SA rows carry a drug) or any VA row with a non-empty `Drug(s)`. A stricter VA view keeps only `Significance == yes` and `Is/Is Not associated == Associated with` ('positive').
- `Variant/Haplotypes` is split on `', '` (SA lists such as `CYP2C9*1, CYP2C9*3`). Each token is typed: `rsID` (`^rs\d+$`), `HGVS/positional`, `star_allele` (contains `*`, includes HLA alleles), `named_haplotype` (e.g. `G6PD A- 202A_376G`, `SLC6A4 HTTLPR short form (S allele)`), `gene_phenotype_group` (e.g. `CYP2D6 poor metabolizer`) and `gene_level_placeholder` (e.g. `GSTM1 haplotype`). Variants = rsID + HGVS; haplotypes = star + named. The last two types are not defined alleles and are reported separately, never in variant or haplotype counts.
- Normalisation (dedup): retired rsIDs mapped to the current ClinPGx rsID via `variants.tsv` synonyms (only when unambiguous), whitespace around `*` removed. A sensitivity 'core allele' collapse (HLA to 2 fields, `*4A`/`*45.001` to the core) is reported but not used in headlines.
- VA drug lists are split on `', '` with a greedy match against the ClinPGx chemical vocabulary, because drug-class names contain commas (`Ace Inhibitors, Plain`); CSV-quoted lists are parsed as CSV.
- Gene-drug pair linkage: an SA entity inherits a CPIC level, FDA testing level or guideline source when its (gene, drug) pair has one. This does not mean the specific variant is in the CPIC allele table or named on the label (direct links are in `q1_direct_evidence_links.csv` and `q1_fda_label_named_variants.csv`).

## Q1. Variants and haplotypes with a drug association

### Overview (after dedup)

| scope | n_rsID | n_HGVS/positional | n_star_allele | n_named_haplotype | n_variants(rsID+HGVS) | n_haplotypes(star+named) | n_gene_phenotype_group | n_gene_level_placeholder | n_genes | n_drugs | n_gene_drug_pairs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SA (clinical/summary annotations, all levels) | 2845 | 0 | 433 | 5 | 2845 | 438 | 0 | 3 | 1089 | 659 | 3687 |
| VA drug-linked (any significance) | 7024 | 1 | 595 | 9 | 7025 | 604 | 122 | 11 | 1996 | 1141 | 9213 |
| VA drug-linked, significant & 'Associated with' | 4018 | 0 | 473 | 8 | 4018 | 481 | 91 | 6 | 1498 | 980 | 6032 |
| SA or VA drug-linked | 7036 | 1 | 595 | 10 | 7037 | 605 | 122 | 11 | 2017 | 1149 | 9379 |
| SA or VA drug-linked positive | 4393 | 0 | 543 | 10 | 4393 | 553 | 91 | 6 | 1604 | 1020 | 6506 |

Raw, dedup and core-collapsed versions of every row: `tables/q1_overview_entities.csv`.

### By ClinPGx level of evidence (SA)

Columns `n_variants(...)`/`n_haplotypes(...)` count entities with at least one annotation at that level (an entity can appear at several levels); `*_best_level` counts each entity once, at its highest level.

| level | n_summary_annotations | n_variants(rsID+HGVS) | n_haplotypes(star+named) | n_variants_best_level | n_haplotypes_best_level | n_genes | n_drugs | n_gene_drug_pairs |
|---|---|---|---|---|---|---|---|---|
| 1A | 314 | 120 | 123 | 120 | 123 | 23 | 97 | 119 |
| 1B | 18 | 8 | 68 | 7 | 40 | 9 | 14 | 17 |
| 2A | 46 | 19 | 53 | 11 | 14 | 19 | 32 | 42 |
| 2B | 25 | 16 | 9 | 16 | 9 | 19 | 23 | 26 |
| 3 | 4479 | 2656 | 376 | 2617 | 252 | 1073 | 626 | 3494 |
| 4 | 310 | 164 | 45 | 74 | 0 | 113 | 122 | 267 |
| all levels | 5192 | 2845 | 438 | 2845 | 438 | 1089 | 659 | 3687 |

### By annotation type

| annotation_type | n_variants(rsID+HGVS) | n_haplotypes(star+named) | n_genes | n_drugs |
|---|---|---|---|---|
| clinical (SA) only | 12 | 1 | 6 | 13 |
| variant annotation (VA) only | 4192 | 167 | 1411 | 614 |
| both SA and VA | 2833 | 437 | 1122 | 1073 |
| VA: var_drug_ann | 3818 | 282 | 1253 | 1055 |
| VA: var_pheno_ann | 3827 | 356 | 1364 | 1081 |
| VA: var_fa_ann | 672 | 289 | 147 | 781 |

### By CPIC level (pair-level linkage)

`n_cpic_*` describe `cpic-genes-drugs.tsv` itself; the other columns are SA entities linked through their (gene, drug) pair. `_best` gives each entity its highest CPIC level; `_any` is non-exclusive.

| CPIC level | n_cpic_pairs | n_cpic_genes | n_cpic_drugs | n_cpic_pairs_with_SA_variant | n_variants_best | n_haplotypes_best | n_variants_any | n_haplotypes_any | n_level1A_1B_entities_any | n_genes(SA-linked) | n_drugs(SA-linked) | n_gene_drug_pairs(SA-linked) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 93 | 21 | 75 | 84 | 233 | 180 | 233 | 180 | 237 | 21 | 67 | 84 |
| B | 15 | 3 | 11 | 15 | 2 | 4 | 2 | 35 | 23 | 3 | 11 | 15 |
| C | 207 | 20 | 101 | 80 | 38 | 16 | 47 | 65 | 3 | 18 | 46 | 80 |
| Retired | 4 | 2 | 2 | 4 | 12 | 0 | 12 | 0 | 3 | 2 | 2 | 4 |
| (no CPIC level) |  |  |  |  | 2319 | 238 | 2407 | 345 | 96 | 1087 | 618 | 3504 |

CPIC level D does not occur in `cpic-genes-drugs.tsv` (levels present: A, B, C, Retired) `[file]`. `drugs.tsv` carries a drug-level 'Top CPIC Pairs Level' that does include D, but it cannot be attributed to a gene:

| Top CPIC Pairs Level (drugs.tsv, drug-level) | n_drugs |
|---|---|
| (none) | 3446 |
| C | 117 |
| A | 78 |
| B/C | 53 |
| D | 36 |
| B | 22 |
| A/B | 9 |
| C/D | 8 |
| Retired | 1 |

### By FDA label testing level (pair-level linkage)

| FDA testing level | n_fda_label_pairs | n_fda_genes | n_fda_drugs | n_variants_best | n_haplotypes_best | n_variants_any | n_haplotypes_any | n_level1A_1B_entities_any | n_genes(SA-linked) | n_drugs(SA-linked) | n_gene_drug_pairs(SA-linked) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Testing Required | 272 | 96 | 149 | 158 | 15 | 158 | 15 | 77 | 13 | 24 | 27 |
| Testing Recommended | 12 | 6 | 9 | 9 | 49 | 9 | 53 | 32 | 4 | 6 | 9 |
| Actionable PGx | 151 | 29 | 103 | 98 | 89 | 99 | 97 | 109 | 13 | 42 | 49 |
| Informative PGx | 92 | 25 | 70 | 33 | 35 | 35 | 82 | 57 | 13 | 34 | 37 |
| No Clinical PGx | 49 | 19 | 39 | 1 | 0 | 2 | 25 | 9 | 3 | 10 | 10 |
| (blank: label annotated, no testing level) | 301 | 139 | 140 | 14 | 9 | 23 | 22 | 18 | 11 | 13 | 15 |
| (no FDA testing level) |  |  |  | 2291 | 241 | 2414 | 364 | 137 | 1084 | 616 | 3540 |

The blank testing level means ClinPGx annotated an FDA label but assigned no PGx testing level `[file]`. Variants or haplotypes named explicitly on FDA labels (`Variants/Haplotypes` column):

| testing | n_entities_named_in_FDA_label | n_of_which_in_SA |
|---|---|---|
| (blank: label annotated, no testing level) | 3 | 1 |
| Actionable PGx | 16 | 13 |
| Informative PGx | 14 | 10 |
| No Clinical PGx | 6 | 4 |
| Testing Recommended | 8 | 6 |
| Testing Required | 132 | 65 |

### By CPIC / DPWG guideline presence (pair-level linkage)

| guideline_category | n_guideline_pairs | n_genes | n_drugs | n_variants_best | n_haplotypes_best | n_variants_any | n_haplotypes_any | n_level1A_1B_entities_any | n_genes(SA-linked) | n_drugs(SA-linked) | n_gene_drug_pairs(SA-linked) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| (no guideline_category) |  |  |  | 2290 | 229 | 2375 | 343 | 86 | 1086 | 611 | 3460 |
| CPIC and DPWG | 58 | 13 | 48 | 121 | 175 | 121 | 175 | 140 | 13 | 46 | 56 |
| CPIC only | 257 | 27 | 140 | 152 | 25 | 159 | 76 | 126 | 24 | 80 | 125 |
| DPWG only | 54 | 12 | 47 | 23 | 8 | 30 | 42 | 23 | 11 | 30 | 34 |
| other source only (CERSI) | 1 | 1 | 1 |  |  |  |  |  |  |  |  |
| other source only (CPNDS) | 7 | 4 | 3 | 3 | 0 | 5 | 2 | 0 | 3 | 3 | 5 |
| other source only (RNPGx) | 11 | 9 | 7 | 15 | 1 | 22 | 6 | 0 | 6 | 5 | 7 |

Guideline annotations by source (`recommendation` flag from the JSON):

| source | n_guideline_annotations | n_with_recommendation |
|---|---|---|
| ACR | 1 | 1 |
| AHA | 1 | 1 |
| AIOM | 2 | 2 |
| AusNZ | 1 | 1 |
| CERSI | 1 | 1 |
| CFF | 1 | 1 |
| CPIC | 78 | 57 |
| CPNDS | 6 | 6 |
| DPWG | 111 | 67 |
| RNPGx | 16 | 14 |
| SEFF/SEOM | 1 | 1 |

Direct evidence: summary annotations that cite a guideline or label as supporting evidence (`summary_ann_evidence.tsv`):

| evidence_link | n_summary_annotations | n_variants(rsID+HGVS) | n_haplotypes(star+named) | n_genes | n_drugs |
|---|---|---|---|---|---|
| SA cites CPIC guideline | 324 | 112 | 121 | 24 | 82 |
| SA cites DPWG guideline | 111 | 9 | 111 | 15 | 54 |
| SA cites any guideline | 348 | 114 | 125 | 26 | 100 |
| SA cites FDA label | 67 | 49 | 45 | 9 | 18 |
| SA cites any drug label | 67 | 49 | 45 | 9 | 18 |

### Cross-checks against other ClinPGx files

| check | value |
|---|---|
| rsIDs in SA (dedup) | 2845 |
| variants.tsv rsIDs with Clinical Annotation count > 0 | 3101 |
|   SA rsIDs missing from that set | 0 |
|   extra rsIDs in variants.tsv set (not a direct SA token) | 256 |
|   of which in a gene that has star-allele/named-haplotype SAs (counted via haplotype definitions) [med] | 256 |
| rsIDs in SA at level 1A-2B (dedup) | 154 |
| variants.tsv rsIDs with Level 1/2 Clinical Annotation count > 0 | 331 |
|   SA level 1A-2B rsIDs missing from that set | 0 |
|   extra rsIDs in variants.tsv set (not a direct SA token) | 177 |
| relationships.tsv distinct variant/haplotype entities linked to a Chemical (any association; SNV type is allele-level HGVS naming so not comparable 1:1 with rsIDs) | 20873 |
| relationships.tsv same, Association == 'associated' | 13547 |
|   relationships.tsv entity type SNV | 13142 |
|   relationships.tsv entity type Variant | 7116 |
|   relationships.tsv entity type StarAllele | 366 |
|   relationships.tsv entity type HlaAllele | 191 |
|   relationships.tsv entity type Haplotype | 46 |
|   relationships.tsv entity type GeneCopyNumberVariation | 12 |
| SA/label evidence IDs not resolvable to guideline JSON or drugLabels.tsv | 1 |

Every SA rsID appears in `variants.tsv` with a non-zero clinical-annotation count. The extra rsIDs counted in `variants.tsv` all sit in genes with star-allele summary annotations; they are counted there through haplotype definitions `[med]`. `relationships.tsv` names many SNVs at allele level (HGVS with a specific allele), so its entity count is not comparable 1:1.

## Q2. Phenotype category and disease/indication group

### Phenotype category

Mapping: `scripts/config/phenotype_category_map.tsv` (PD folded into 'other' `[med]`). Multi-category annotations count in each of their categories (106 SA annotations have more than one).

| source | bucket | raw_values | n_annotations | n_variants | n_haplotypes | n_genes | n_drugs |
|---|---|---|---|---|---|---|---|
| SA | dosage | Dosage | 284 | 180 | 61 | 102 | 81 |
| SA | efficacy | Efficacy | 2105 | 1453 | 82 | 701 | 393 |
| SA | metabolism/PK | Metabolism/PK | 684 | 312 | 286 | 119 | 230 |
| SA | other | Other;PD | 274 | 217 | 57 | 103 | 131 |
| SA | toxicity | Toxicity | 1953 | 1202 | 203 | 543 | 341 |
| VA drug-linked | dosage | Dosage | 2443 | 692 | 86 | 236 | 158 |
| VA drug-linked | efficacy | Efficacy | 9619 | 3618 | 183 | 1302 | 621 |
| VA drug-linked | metabolism/PK | Metabolism/PK | 7031 | 1441 | 374 | 336 | 579 |
| VA drug-linked | other | Other;PD | 1305 | 712 | 90 | 256 | 250 |
| VA drug-linked | toxicity | Toxicity | 8978 | 2742 | 335 | 1009 | 586 |
| VA drug-linked | unspecified |  | 53 | 34 | 13 | 31 | 39 |

By level (distinct SA entities): `tables/q2_phenotype_category_by_level_entities.csv`.

### Disease/indication group

Rules (all editable, no code change needed):

1. Each term of SA `Phenotype(s)` (split on `;`) is matched against `scripts/config/disease_group_rules.tsv`, ordered regexes, first match wins. Rules of kind `adr` (adverse-reaction terms such as Stevens-Johnson Syndrome, Neutropenia) and `outcome` (Overall survival, platelet reactivity) are recognised but are not indications.
2. If a row has at least one indication term, its group(s) come from the phenotype text.
3. Otherwise (blank phenotype, or only ADR/outcome terms) the group comes from the drug's ATC codes (`drugs.tsv` `ATC Identifiers`, chemicals.tsv as fallback), longest prefix in `scripts/config/atc_to_disease_group.tsv` (level 1 letter, level 2 = first 3 characters, a few 4-character overrides).
4. Otherwise 'Unmapped'. The full term-to-group map that was applied is `tables/q2_phenotype_term_to_group_map.csv`.

All group labels are `[guess]` or `[med]` (tag per rule in the config) pending biology-expert review.

| disease_group | n_annotations | n_variants | n_haplotypes | n_genes | n_drugs | n_sa_drug_rows_from_phenotype | n_sa_drug_rows_from_ATC |
|---|---|---|---|---|---|---|---|
| Oncology | 1192 | 806 | 94 | 378 | 125 | 1663 | 251 |
| Cardiovascular (incl. lipids and thrombosis) | 804 | 477 | 88 | 264 | 122 | 504 | 432 |
| Psychiatry | 743 | 499 | 59 | 242 | 73 | 801 | 130 |
| Substance use | 508 | 342 | 57 | 120 | 35 | 460 | 90 |
| Pain and anaesthesia | 413 | 217 | 92 | 105 | 69 | 129 | 605 |
| Infectious disease | 389 | 195 | 118 | 104 | 107 | 390 | 160 |
| Immunology/inflammatory/rheumatology | 257 | 188 | 77 | 123 | 43 | 258 | 56 |
| Neurology | 240 | 122 | 107 | 80 | 69 | 211 | 77 |
| Respiratory | 210 | 169 | 70 | 68 | 46 | 194 | 38 |
| Metabolic/endocrine | 210 | 159 | 31 | 96 | 59 | 147 | 80 |
| Unmapped | 164 | 110 | 91 | 55 | 61 | 0 | 0 |
| Transplantation | 128 | 71 | 19 | 45 | 17 | 147 | 0 |
| Gastroenterology/hepatology | 90 | 50 | 44 | 48 | 32 | 31 | 69 |
| Ophthalmology/ENT | 79 | 51 | 41 | 44 | 33 | 22 | 62 |
| Haematology | 54 | 52 | 0 | 30 | 19 | 60 | 4 |
| Dermatology | 52 | 35 | 45 | 24 | 14 | 0 | 52 |
| Reproductive/obstetric | 44 | 29 | 20 | 30 | 28 | 25 | 36 |
| Other/various | 37 | 29 | 6 | 15 | 5 | 0 | 37 |
| Musculoskeletal/other | 28 | 26 | 0 | 18 | 15 | 28 | 9 |
| Renal/urology | 25 | 18 | 25 | 15 | 14 | 22 | 6 |

Residue and how each row was grouped:

| item | value |
|---|---|
| sa_drug_rows_total | 7024 |
| sa_drug_rows_blank_phenotype | 1215 |
| sa_drug_rows_with_only_adr_or_outcome_terms | 894 |
| sa_drug_rows_grouped_by_phenotype | 4915 |
| sa_drug_rows_grouped_by_ATC_fallback | 1938 |
| sa_drug_rows_unmapped | 171 |
| distinct_phenotype_terms | 364 |
| distinct_phenotype_terms_unmapped | 0 |
| sa_drug_term_instances_unmapped | 0 |
| distinct_sa_drugs | 661 |
| distinct_sa_drugs_without_ATC | 105 |
| sa_annotations_multi_category | 106 |

Unmapped residue: 0 of 364 distinct phenotype terms are unmatched by the rules (`tables/q2_unmapped_phenotype_terms.csv`); 171 SA x drug rows (2.4%) end as 'Unmapped' because they have no indication term and their drug has no ATC code. 105 of 661 SA drugs have no ATC code (metabolites, drug classes, regimens such as FOLFIRI, radiotherapy); top of the list:

| drug | n_sa_rows | in_vocabulary | type |
|---|---|---|---|
| radiotherapy | 23 | True | Drug Class |
| cotinine | 22 | True | Metabolite |
| leucovorin | 21 | True | Drug, Biological Intermediate |
| mycophenolate mofetil | 20 | True | Drug |
| tapentadol | 17 | True | Drug |
| o-desmethyltramadol | 14 | True | Metabolite |
| sn-38 | 10 | True | Metabolite |
| desmethylnaproxen | 9 | True | Metabolite |
| carbocisteine | 8 | True | Drug |
| lopinavir | 8 | True | Drug |
| l-phenylalanine | 7 | True | Drug |
| pitrakinra | 6 | True | Drug |

Cross-check, phenotype text against ATC: of 4756 SA x drug rows that have both an indication term and an ATC-derived group, 3965 (83.4%) agree on at least one group; the confusion table is `tables/q2_crosscheck_phenotype_vs_atc_groups.csv`. Disagreement is expected where a drug is used outside its ATC class (e.g. immunosuppressants in oncology) `[med]`.

Cross-check with `clinicalVariants.tsv`: 5192 of 5192 SA rows match a clinicalVariants row on variant, gene, type, level, chemicals and phenotypes (clinicalVariants joins list items with ',' although names contain ', '; parsed with the vocabulary).

### Drug class (ATC level 1) x disease group, distinct variants+haplotypes, all levels

A drug with several ATC codes counts in each of its classes; an annotation with several groups counts in each.

| atc1_label | Cardiovascular (incl. lipids and thrombosis) | Dermatology | Gastroenterology/hepatology | Haematology | Immunology/inflammatory/rheumatology | Infectious disease | Metabolic/endocrine | Musculoskeletal/other | Neurology | Oncology | Ophthalmology/ENT | Other/various | Pain and anaesthesia | Psychiatry | Renal/urology | Reproductive/obstetric | Respiratory | Substance use | Transplantation | Unmapped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (no ATC) | 7 | 0 | 0 | 5 | 5 | 21 | 8 | 2 | 4 | 55 | 1 | 0 | 0 | 5 | 0 | 3 | 10 | 10 | 18 | 201 |
| A Alimentary tract and metabolism | 43 | 9 | 76 | 1 | 6 | 20 | 107 | 0 | 2 | 26 | 10 | 8 | 21 | 2 | 0 | 6 | 45 | 3 | 1 | 0 |
| B Blood and blood forming organs | 184 | 1 | 23 | 3 | 2 | 1 | 2 | 0 | 2 | 6 | 2 | 0 | 21 | 0 | 0 | 0 | 30 | 0 | 0 | 0 |
| C Cardiovascular system | 381 | 4 | 9 | 0 | 11 | 2 | 15 | 10 | 4 | 20 | 20 | 0 | 17 | 1 | 3 | 18 | 15 | 0 | 1 | 0 |
| D Dermatologicals | 7 | 80 | 14 | 1 | 42 | 25 | 1 | 0 | 1 | 18 | 45 | 17 | 32 | 2 | 6 | 10 | 17 | 71 | 56 | 0 |
| G Genito-urinary system and sex hormones | 69 | 10 | 6 | 0 | 10 | 10 | 5 | 0 | 1 | 3 | 4 | 0 | 18 | 2 | 28 | 44 | 2 | 0 | 0 | 0 |
| H Systemic hormonal preparations excl. sex hormones and insulins | 2 | 2 | 2 | 0 | 12 | 0 | 9 | 0 | 0 | 19 | 4 | 0 | 0 | 0 | 0 | 1 | 12 | 0 | 1 | 0 |
| J Antiinfectives for systemic use | 7 | 22 | 15 | 3 | 0 | 287 | 0 | 0 | 2 | 2 | 13 | 0 | 0 | 0 | 6 | 10 | 4 | 0 | 2 | 0 |
| L Antineoplastic and immunomodulating agents | 18 | 4 | 12 | 29 | 213 | 60 | 10 | 0 | 24 | 871 | 8 | 0 | 7 | 0 | 7 | 2 | 1 | 0 | 79 | 0 |
| M Musculo-skeletal system | 11 | 32 | 2 | 0 | 47 | 0 | 47 | 11 | 3 | 11 | 35 | 0 | 111 | 0 | 0 | 12 | 8 | 0 | 0 | 0 |
| N Nervous system | 46 | 0 | 24 | 1 | 0 | 1 | 4 | 4 | 200 | 15 | 0 | 0 | 260 | 552 | 0 | 8 | 47 | 340 | 0 | 0 |
| P Antiparasitic products, insecticides and repellents | 0 | 4 | 4 | 0 | 1 | 21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 5 | 0 | 0 |
| R Respiratory system | 6 | 5 | 5 | 1 | 12 | 3 | 0 | 0 | 1 | 16 | 13 | 0 | 28 | 0 | 0 | 2 | 200 | 27 | 1 | 0 |
| S Sensory organs | 30 | 43 | 10 | 1 | 40 | 13 | 0 | 0 | 4 | 21 | 89 | 0 | 36 | 0 | 0 | 4 | 22 | 23 | 18 | 0 |
| V Various | 0 | 17 | 0 | 18 | 0 | 0 | 10 | 0 | 0 | 1 | 0 | 35 | 0 | 2 | 0 | 0 | 1 | 71 | 0 | 0 |

### Same, distinct genes

| atc1_label | Cardiovascular (incl. lipids and thrombosis) | Dermatology | Gastroenterology/hepatology | Haematology | Immunology/inflammatory/rheumatology | Infectious disease | Metabolic/endocrine | Musculoskeletal/other | Neurology | Oncology | Ophthalmology/ENT | Other/various | Pain and anaesthesia | Psychiatry | Renal/urology | Reproductive/obstetric | Respiratory | Substance use | Transplantation | Unmapped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (no ATC) | 7 | 0 | 0 | 3 | 3 | 18 | 6 | 2 | 2 | 40 | 1 | 0 | 0 | 4 | 0 | 3 | 3 | 9 | 13 | 56 |
| A Alimentary tract and metabolism | 44 | 6 | 37 | 1 | 6 | 10 | 49 | 0 | 2 | 19 | 7 | 1 | 21 | 1 | 0 | 3 | 36 | 1 | 1 | 0 |
| B Blood and blood forming organs | 89 | 1 | 23 | 3 | 2 | 1 | 2 | 0 | 2 | 4 | 2 | 0 | 21 | 0 | 0 | 0 | 23 | 0 | 0 | 0 |
| C Cardiovascular system | 181 | 4 | 9 | 0 | 7 | 2 | 11 | 5 | 5 | 14 | 14 | 0 | 11 | 1 | 3 | 14 | 14 | 0 | 1 | 0 |
| D Dermatologicals | 7 | 24 | 8 | 1 | 11 | 10 | 1 | 0 | 3 | 14 | 13 | 6 | 5 | 2 | 3 | 5 | 15 | 38 | 28 | 0 |
| G Genito-urinary system and sex hormones | 47 | 5 | 3 | 0 | 4 | 5 | 4 | 0 | 3 | 3 | 3 | 0 | 10 | 2 | 8 | 27 | 2 | 0 | 0 | 0 |
| H Systemic hormonal preparations excl. sex hormones and insulins | 2 | 2 | 2 | 0 | 11 | 0 | 6 | 0 | 0 | 15 | 3 | 0 | 0 | 0 | 0 | 1 | 11 | 0 | 1 | 0 |
| J Antiinfectives for systemic use | 4 | 9 | 7 | 2 | 0 | 89 | 0 | 0 | 2 | 2 | 7 | 0 | 0 | 0 | 3 | 5 | 4 | 0 | 2 | 0 |
| L Antineoplastic and immunomodulating agents | 16 | 2 | 8 | 16 | 115 | 34 | 2 | 0 | 15 | 369 | 8 | 0 | 3 | 0 | 4 | 2 | 1 | 0 | 41 | 0 |
| M Musculo-skeletal system | 7 | 5 | 1 | 0 | 8 | 0 | 31 | 11 | 5 | 7 | 6 | 0 | 13 | 0 | 0 | 5 | 2 | 0 | 0 | 0 |
| N Nervous system | 47 | 0 | 24 | 1 | 0 | 1 | 5 | 2 | 62 | 11 | 0 | 0 | 100 | 241 | 0 | 8 | 28 | 96 | 0 | 0 |
| P Antiparasitic products, insecticides and repellents | 0 | 1 | 1 | 0 | 1 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 5 | 0 | 0 |
| R Respiratory system | 6 | 5 | 5 | 1 | 8 | 3 | 0 | 0 | 1 | 12 | 8 | 0 | 9 | 0 | 0 | 2 | 46 | 12 | 1 | 0 |
| S Sensory organs | 20 | 12 | 8 | 1 | 11 | 7 | 0 | 0 | 6 | 14 | 42 | 0 | 7 | 0 | 0 | 3 | 17 | 11 | 11 | 0 |
| V Various | 0 | 6 | 0 | 10 | 0 | 0 | 2 | 0 | 0 | 1 | 0 | 16 | 0 | 2 | 0 | 0 | 1 | 38 | 0 | 0 |

Level 1A-2B versions: `tables/q2_matrix_atc1_x_disease_{variants,genes}_level1A-2B.csv`; ATC level 2 (3 characters) long table: `tables/q2_atc2_x_disease_long.csv`; VA-based disease groups (secondary view): `tables/q2_disease_group_va.csv`.

## Q3. WES/WGS callability of PharmCAT positions and short-read difficulty

No exome capture BED and no transcript annotation (GTF/GFF) is in the inputs `[file]`, so 'inside an exome' cannot be measured here. Instead each PharmCAT position gets a transcript-relative class from evidence in the delivered files, in this order:

1. HGVS synonyms of the matching ClinPGx variant in `variants.tsv` (match by rsID, else GRCh38 position). `c.` on the gene's primary `NM_` transcript, i.e. the accession found on most ClinPGx variants assigned to that gene only (`tables/q3_primary_transcript_per_gene.csv`; one override, UGT1A1 to NM_000463, in `scripts/config/primary_transcript_overrides.tsv` `[high]`); if the variant has no `c.` on it, the most exome-favourable class over its other `NM_` transcripts. `p.` only means coding; `n.` only means non-coding transcript.
2. PharmCAT single-position named alleles whose name is a cDNA or protein change (RYR1/CACNA1S `c.` names, CFTR legacy and protein names, G6PD cDNA names).
3. Exon/intron inference on the gene's most common `NM_` transcript from the step-1 anchors: if the nearest known exonic bases on both sides are as far apart in the transcript as in the genome, no intron lies between them, so the position is exonic; if they are adjacent in the transcript but apart in the genome, the position is intronic. Leave-one-out on the anchors: 324 tested, 123 resolved, 123 agree, 0 disagree.
4. Otherwise only the gene body (`genes.tsv` GRCh38 start/stop) is known: 'unresolved (in gene body)' or flank.

Assumptions: splice canonical = intronic offset <= 2 bp, splice region <= 8 bp (both counted as coding/splice), near-exon intronic <= 50 bp; `c.-N`/`c.*N` without offset is UTR when inside the gene body, else up/downstream flank; gene coordinates are 1-based inclusive `[med]`.

| bucket | n_positions | share |
|---|---|---|
| coding/splice | 917 | 0.748 |
| near-exon intronic (9-50 bp) | 3 | 0.002 |
| UTR | 2 | 0.002 |
| deep intronic (>50 bp) | 5 | 0.004 |
| non-coding transcript | 0 | 0 |
| upstream/downstream/intergenic | 5 | 0.004 |
| unresolved (in gene body) | 294 | 0.24 |

By evidence source:

| region_class | 1 HGVS | 2 PharmCAT name | 3 inferred | 4 gene body |
|---|---|---|---|---|
| coding | 572 | 245 | 90 | 0 |
| splice_canonical | 7 | 1 | 0 | 0 |
| splice_region | 0 | 2 | 0 | 0 |
| intronic_near_exon | 2 | 1 | 0 | 0 |
| utr5 | 1 | 0 | 0 | 0 |
| utr3 | 1 | 0 | 0 | 0 |
| intronic_deep | 5 | 0 | 0 | 0 |
| upstream_flank | 3 | 0 | 0 | 0 |
| intragenic_unresolved | 0 | 0 | 0 | 294 |
| outside_gene_body_unresolved | 0 | 0 | 0 | 2 |

Transcript policy sensitivity (primary transcript versus the most exome-favourable class over any `NM_` transcript; changed positions in `tables/q3_transcript_policy_changed_positions.csv`):

|  | primary transcript (headline) | most exome-favourable of any NM_ (sensitivity) |
|---|---|---|
| coding/splice | 917 | 917 |
| near-exon intronic (9-50 bp) | 3 | 4 |
| UTR | 2 | 2 |
| deep intronic (>50 bp) | 5 | 5 |
| non-coding transcript | 0 | 0 |
| upstream/downstream/intergenic | 5 | 4 |
| unresolved (in gene body) | 294 | 294 |

Sensitivity to capture padding (positions in coding sequence or within N bp intronic of an exon; UTR, flank and unresolved never counted):

| padding_bp | n_positions_within_CDS_plus_padding | share |
|---|---|---|
| 2 | 915 | 0.746 |
| 8 | 917 | 0.748 |
| 20 | 917 | 0.748 |
| 50 | 920 | 0.75 |
| 100 | 920 | 0.75 |
| 150 | 920 | 0.75 |
| coding+UTR+50 | 922 |  |

Per gene:

| gene | coding/splice | near-exon intronic (9-50 bp) | UTR | deep intronic (>50 bp) | non-coding transcript | upstream/downstream/intergenic | unresolved (in gene body) | total |
|---|---|---|---|---|---|---|---|---|
|  | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| ABCG2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| CACNA1S | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| CFTR | 91 | 1 | 0 | 1 | 0 | 0 | 0 | 93 |
| CYP2B6 | 40 | 0 | 1 | 0 | 0 | 0 | 7 | 48 |
| CYP2C19 | 33 | 1 | 0 | 0 | 0 | 1 | 0 | 35 |
| CYP2C9 | 65 | 0 | 0 | 0 | 0 | 0 | 23 | 88 |
| CYP2D6 | 124 | 1 | 0 | 0 | 0 | 0 | 32 | 157 |
| CYP3A4 | 40 | 0 | 0 | 1 | 0 | 0 | 5 | 46 |
| CYP3A5 | 4 | 0 | 0 | 1 | 0 | 0 | 2 | 7 |
| CYP4F2 | 5 | 0 | 0 | 0 | 0 | 0 | 15 | 20 |
| DPYD | 82 | 0 | 0 | 1 | 0 | 0 | 0 | 83 |
| F2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| F5 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| G6PD | 12 | 0 | 0 | 0 | 0 | 0 | 159 | 171 |
| IFNL3 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| NAT2 | 39 | 0 | 0 | 0 | 0 | 0 | 8 | 47 |
| NUDT15 | 5 | 0 | 0 | 0 | 0 | 0 | 15 | 20 |
| RYR1 | 319 | 0 | 0 | 0 | 0 | 0 | 0 | 319 |
| SLCO1B1 | 12 | 0 | 0 | 0 | 0 | 0 | 23 | 35 |
| TPMT | 40 | 0 | 0 | 0 | 0 | 0 | 5 | 45 |
| UGT1A1 | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 4 |
| VKORC1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |

The same classification for ClinPGx level 1A-2B rsIDs (step 1 only), which matters for whether a WES design reaches the highest-evidence variants:

| bucket | level 1A/1B | level 2A/2B | All |
|---|---|---|---|
| UTR | 1 | 1 | 2 |
| coding/splice | 112 | 15 | 127 |
| deep intronic (>50 bp) | 6 | 9 | 15 |
| near-exon intronic (9-50 bp) | 0 | 1 | 1 |
| unresolved (in gene body) | 2 | 0 | 2 |
| upstream/downstream/intergenic | 6 | 1 | 7 |
| All | 127 | 27 | 154 |

Detail: `tables/q3_clinpgx_level12_rsids_classified.csv` (includes upstream variants such as CYP2C19*17 and the VKORC1 promoter SNV, and deep-intronic ones such as the CYP3A5*3 splice site and DPYD HapB3 `[med]`).

Public exome BEDs to test next (not downloaded, `[med]`): Agilent SureSelect Human All Exon V8 and V7; Twist Exome 2.0 and Twist Comprehensive Exome; IDT xGen Exome Hyb Panel v2; Illumina Exome 2.5 Enrichment; Roche KAPA HyperExome. Add a kit-agnostic baseline from GENCODE/MANE CDS +/- 50 bp and the gnomAD v4 exome calling intervals. Intersect each with `tables/q3_pharmcat_positions_classified.csv` (bedtools is installed) and report coverage per gene.

### Short-read difficulty classes

Class per gene from `scripts/config/gene_difficulty.tsv` (exact symbol or regex, first match wins), then genes that occur only in drug labels flagged 'Cancer Genome' and in no summary annotation become `C_nongermline_or_other` `[file]`, and every remaining gene defaults to `A_simple_snv_indel` `[guess]`. CYP2D6, HLA-A and HLA-B as special-caller genes are `[high]` (PharmCAT docs list them under 'Genes handled by outside callers'). CYP4F2 and CYP2B6 are labelled special-caller as in the brief but tagged `[guess]`: PharmCAT itself calls both from VCF.

| difficulty_class | n_genes | n_genes_with_L1A_1B | sa_gene_drug_pairs_all | sa_gene_drug_pairs_L1A-2B | cpic_pairs_all | cpic_pairs_A_B | fda_pairs_required_recommended_actionable |   of which Cancer Genome label | L1A_1B_variants | L1A_1B_haplotypes |
|---|---|---|---|---|---|---|---|---|---|---|
| A_simple_snv_indel | 1180 | 19 | 3392 | 117 | 248 | 68 | 346 | 171 | 121 | 87 |
| B_special_caller | 27 | 6 | 281 | 58 | 60 | 29 | 43 | 0 | 2 | 76 |
| C_nongermline_or_other | 37 | 1 | 14 | 7 | 11 | 11 | 46 | 40 | 3 | 0 |
| TOTAL (distinct) | 1244 | 26 | 3687 | 182 | 319 | 108 | 435 | 211 | 126 | 163 |

Gene-drug pairs: SA pairs from summary annotations; CPIC pairs from `cpic-genes-drugs.tsv`; FDA pairs from FDA labels at Testing Required/Recommended/Actionable (the 'of which Cancer Genome' column shows how many of those are tumour markers, mostly in class A by default because the same genes also carry germline annotations). Per gene: `tables/q3_gene_difficulty_per_gene.csv`.

| gene | difficulty_class | tag | pharmcat | L1A_1B_variants | L1A_1B_haplotypes | sa_gene_drug_pairs_L1A-2B | cpic_pairs_A_B |
|---|---|---|---|---|---|---|---|
| CFTR | A_simple_snv_indel | [med] | VCF-matched | 47 | 0 | 4 | 1 |
| RYR1 | A_simple_snv_indel | [med] | VCF-matched | 39 | 0 | 7 | 7 |
| CYP2C9 | A_simple_snv_indel | [med] | VCF-matched | 0 | 22 | 12 | 11 |
| DPYD | A_simple_snv_indel | [med] | VCF-matched | 21 | 0 | 3 | 2 |
| TPMT | A_simple_snv_indel | [med] | VCF-matched | 0 | 20 | 3 | 3 |
| CYP2C19 | A_simple_snv_indel | [med] | VCF-matched | 0 | 14 | 17 | 14 |
| NUDT15 | A_simple_snv_indel | [med] | VCF-matched | 1 | 8 | 2 | 3 |
| NAT2 | A_simple_snv_indel | [med] | VCF-matched | 0 | 7 | 3 | 1 |
| SLCO1B1 | A_simple_snv_indel | [med] | VCF-matched | 1 | 6 | 10 | 7 |
| VKORC1 | A_simple_snv_indel | [med] | VCF-matched | 5 | 0 | 3 | 1 |
| CYP3A5 | A_simple_snv_indel | [med] | VCF-matched | 0 | 4 | 1 | 1 |
| CYP3A4 | A_simple_snv_indel | [med] | VCF-matched | 0 | 3 | 3 | 0 |
| CACNA1S | A_simple_snv_indel | [med] | VCF-matched | 2 | 0 | 7 | 7 |
| G6PD | A_simple_snv_indel | [med] | VCF-matched | 0 | 2 | 1 | 8 |
| IFNL3 | A_simple_snv_indel | [med] | VCF-matched | 2 | 0 | 6 | 0 |
| IFNL4 | A_simple_snv_indel | [med] |  | 2 | 0 | 5 | 0 |
| ABCG2 | A_simple_snv_indel | [med] | VCF-matched | 1 | 0 | 2 | 1 |
| EGFR | A_simple_snv_indel | [guess] |  | 1 | 0 | 2 | 0 |
| UGT1A1 | A_simple_snv_indel | [med] | VCF-matched | 0 | 1 | 6 | 1 |
| CYP2D6 | B_special_caller | [high] | outside call | 0 | 36 | 30 | 19 |
| CYP2A6 | B_special_caller | [med] |  | 0 | 26 | 1 | 0 |
| CYP2B6 | B_special_caller | [guess] | VCF-matched | 1 | 9 | 5 | 2 |
| HLA-B | B_special_caller | [high] | outside call | 0 | 4 | 11 | 6 |
| CYP4F2 | B_special_caller | [guess] | VCF-matched | 1 | 0 | 2 | 1 |
| HLA-A | B_special_caller | [high] | outside call | 0 | 1 | 2 | 1 |
| MT-RNR1 | C_nongermline_or_other | [high] | outside call | 3 | 0 | 7 | 11 |

## Q4. Overlap with what PharmCAT reports

Coverage tiers for each distinct variant or haplotype whose best level is 1A-2B: T1 the gene is a PharmCAT gene (`docs/Genes-Drugs.md`, VCF-matched or outside-call); T2 the entity itself is defined in PharmCAT (rsID or GRCh38 position in `pharmcat_positions.vcf` or allele definitions, or the allele name in `docs/phenotypes.tsv`); T3 = T2 and at least one of its level 1/2 drugs is in PharmCAT's drug table. `T2_from_VCF_without_outside_caller` drops the CYP2D6, HLA-A, HLA-B and MT-RNR1 outside-call genes.

| subset | n_entities | T1_gene | T1_gene_share | T2_entity | T2_entity_share | T3_entity_and_drug | T3_entity_and_drug_share | T2_from_VCF_without_outside_caller | T2_from_VCF_without_outside_caller_share | T1_via_outside_call_gene | not_T2_but_core_allele_defined |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all level 1A-2B | 340 | 286 | 0.841 | 264 | 0.776 | 242 | 0.712 | 219 | 0.644 | 51 | 2 |
| level 1A-2B variants | 154 | 134 | 0.87 | 121 | 0.786 | 117 | 0.76 | 118 | 0.766 | 3 | 0 |
| level 1A-2B haplotypes | 186 | 152 | 0.817 | 143 | 0.769 | 125 | 0.672 | 101 | 0.543 | 48 | 2 |
| best level 1A | 243 | 242 | 0.996 | 239 | 0.984 | 238 | 0.979 | 210 | 0.864 | 30 | 0 |
| best level 1B | 47 | 20 | 0.426 | 15 | 0.319 | 1 | 0.021 | 1 | 0.021 | 14 | 0 |
| best level 2A | 25 | 21 | 0.84 | 8 | 0.32 | 3 | 0.12 | 6 | 0.24 | 6 | 2 |
| best level 2B | 25 | 3 | 0.12 | 2 | 0.08 | 0 | 0 | 2 | 0.08 | 1 | 0 |
| best level 1A/1B | 290 | 262 | 0.903 | 254 | 0.876 | 239 | 0.824 | 211 | 0.728 | 44 | 0 |
| best level 1A/1B variants | 127 | 125 | 0.984 | 118 | 0.929 | 117 | 0.921 | 115 | 0.906 | 3 | 0 |
| best level 1A/1B haplotypes | 163 | 137 | 0.84 | 136 | 0.834 | 122 | 0.748 | 96 | 0.589 | 41 | 0 |

At the annotation level: 348 of 403 level 1A-2B summary annotations have every listed variant/allele defined in PharmCAT, and 330 of them also have a drug in PharmCAT's list.

| item | value |
|---|---|
| PharmCAT genes matched from VCF (Genes-Drugs.md) | 21 |
| PharmCAT outside-call genes (Genes-Drugs.md) | 4 |
| PharmCAT drugs, rows parsed from Genes-Drugs.md | 197 |
| PharmCAT drugs, number stated in Genes-Drugs.md text | 197 |
| PharmCAT drugs with a ClinPGx level 1A-2B summary annotation | 97 |
| PharmCAT drugs with any ClinPGx summary annotation | 128 |
| PharmCAT VCF positions | 1226 |
| PharmCAT VCF positions with an rsID | 1018 |
| PharmCAT VCF rsIDs with any ClinPGx summary annotation | 166 |
| PharmCAT VCF rsIDs with a level 1A-2B summary annotation | 117 |
| positions in VCF vs allele-definition JSON (symmetric difference) | 1 |

Level 1A-2B genes that PharmCAT does not cover (entities, best level):

| gene | n_entities | best_level |
|---|---|---|
| CYP2A6 | 26 | 1B |
| HLA-C | 6 | 2B |
| EGFR | 2 | 1A |
| IFNL4 | 2 | 1B |
| ITPA | 2 | 2B |
| FCGR3A | 1 | 2B |
| TNF | 1 | 2B |
| SLC28A3 | 1 | 2B |
| SLC19A1 | 1 | 2A |
| SCN1A | 1 | 2B |
| MTHFR | 1 | 2A |
| HLA-DRB1 | 1 | 2B |
| HLA-DPB1 | 1 | 2B |
| CES1 | 1 | 2B |
| CHRNA5 | 1 | 2B |
| ATIC | 1 | 2B |
| APOE | 1 | 2B |
| ALDH2 | 1 | 2B |
| ADRB2 | 1 | 2A |
| ADD1 | 1 | 2B |
| ACE | 1 | 2A |
| XRCC1 | 1 | 2B |

In a PharmCAT gene but not defined in PharmCAT: 22 entities, e.g. HLA-B*15:11 (HLA-B, 1A), rs121908751 (CFTR, 1A), rs36210737 (CFTR, 1A), rs2359612 (VKORC1, 1B), rs7294 (VKORC1, 1B), rs8050894 (VKORC1, 1B), rs8099917 (IFNL3, 1B), rs9934438 (VKORC1, 1B), CYP2B6*30 (CYP2B6, 2A), HLA-B*13:01 (HLA-B, 2A), HLA-B*38:02 (HLA-B, 2A), HLA-B*40:01 (HLA-B, 2A). Full list: `tables/q4_level12_entities_pharmcat_coverage.csv`.

## Q5. Sanity: files loaded, parse problems, raw versus dedup

| key | physical_lines | csv_records | pandas_rows | field_count_mismatch | records_with_embedded_newline | pk_duplicates | clinpgx_created |
|---|---|---|---|---|---|---|---|
| summary_annotations | 5193 | 5192 | 5192 | 0 | 0 | 0 | 2026-11-05 |
| summary_ann_alleles | 16123 | 16122 | 16122 | 0 | 0 | 0 | 2026-11-05 |
| summary_ann_evidence | 15543 | 15542 | 15542 | 0 | 0 | 0 | 2026-11-05 |
| clinical_variants | 5193 | 5192 | 5192 | 0 | 0 |  | 2026-11-05 |
| variants | 7707 | 7706 | 7706 | 0 | 0 | 0 | 2026-11-05 |
| genes | 25042 | 25041 | 25041 | 0 | 0 | 0 | 2026-11-05 |
| drugs | 3771 | 3770 | 3770 | 0 | 0 | 0 | 2026-11-05 |
| chemicals | 5330 | 5329 | 5329 | 0 | 0 | 0 | 2026-11-05 |
| var_drug_ann | 13058 | 13057 | 13057 | 0 | 0 | 0 | 2026-11-05 |
| var_pheno_ann | 14580 | 14579 | 14579 | 0 | 0 | 0 | 2026-11-05 |
| var_fa_ann | 2199 | 2198 | 2198 | 0 | 0 | 0 | 2026-11-05 |
| study_parameters | 36134 | 36133 | 36133 | 0 | 0 | 0 | 2026-11-05 |
| drug_labels | 1448 | 1447 | 1447 | 0 | 0 | 0 | 2026-11-05 |
| drug_labels_by_gene | 241 | 240 | 240 | 0 | 0 | 0 | 2026-11-05 |
| cpic_genes_drugs | 320 | 319 | 319 | 0 | 0 | 0 |  |
| phenotypes | 1623 | 1622 | 1622 | 0 | 0 | 0 | 2026-11-05 |
| relationships | 258084 | 258083 | 258083 | 0 | 0 | 0 | 2026-11-05 |
| pharmcat_positions_vcf | 1248 | 1226 | 1226 |  |  |  |  |
| pharmcat_regions_bed | 23 | 23 | 23 |  |  |  |  |
| pharmcat_genes_drugs_md | 269 |  |  |  |  |  |  |
| pharmcat_phenotypes_tsv | 26 | 25 | 25 | 23 | 0 | 0 |  |
| guideline_annotations_json |  | 219 | 219 |  |  |  | 2026-11-05 |
| pharmcat_allele_definitions |  | 22 | 22 |  |  |  | 2026-07-13-11-40 |

Parse issues:

| file | record | issue |
|---|---|---|
| pharmcat_phenotypes_tsv | 1 | field count 4 != header 5 |
| pharmcat_phenotypes_tsv | 2 | field count 4 != header 5 |
| pharmcat_phenotypes_tsv | 3 | field count 4 != header 5 |
| pharmcat_phenotypes_tsv | 4 | field count 4 != header 5 |
| pharmcat_phenotypes_tsv | 5 | field count 4 != header 5 |
| pharmcat_phenotypes_tsv |  | 23 records with wrong field count (ragged trailing empty fields; pandas pads with empty values) |

Raw versus dedup, and what changed:

| item | raw | after_dedup | change | what_changed |
|---|---|---|---|---|
| SA rows (summary_annotations.tsv) | 5192 | 5192 | 0 | primary key unique |
| SA variant/haplotype token instances (after splitting ', ' lists) | 6611 | 6611 | 0 | 398 SA rows list >1 haplotype |
| SA distinct 'Variant/Haplotypes' field values (unsplit) -> distinct tokens (all types) | 3147 | 3286 | 139 | haplotype lists such as 'CYP2C9*1, CYP2C9*3' split into single alleles; shared alleles counted once |
| SA variant+haplotype: sum of per-level counts -> distinct over all levels | 3657 | 3283 | -374 | an entity with annotations at several levels counted once |
| SA distinct rsID: raw string -> normalised | 2845 | 2845 | 0 | rsID: retired rsIDs mapped to current via variants.tsv synonyms; star: whitespace around '*' removed |
| SA distinct rsID: normalised -> core allele | 2845 | 2845 | 0 | sensitivity only: HLA to 2 fields, *4A/*45.001 to *4/*45 (headline uses normalised) |
| SA distinct star/named haplotypes: raw string -> normalised | 438 | 438 | 0 | rsID: retired rsIDs mapped to current via variants.tsv synonyms; star: whitespace around '*' removed |
| SA distinct star/named haplotypes: normalised -> core allele | 438 | 433 | -5 | sensitivity only: HLA to 2 fields, *4A/*45.001 to *4/*45 (headline uses normalised) |
| SA distinct all variant+haplotype: raw string -> normalised | 3283 | 3283 | 0 | rsID: retired rsIDs mapped to current via variants.tsv synonyms; star: whitespace around '*' removed |
| SA distinct all variant+haplotype: normalised -> core allele | 3283 | 3278 | -5 | sensitivity only: HLA to 2 fields, *4A/*45.001 to *4/*45 (headline uses normalised) |
| SA rows: distinct (variant, gene, drugs, level) combinations | 5192 | 4908 | -284 | same variant-drug pair annotated more than once (different phenotype category/phenotype); kept as separate annotations |
| SA distinct drug strings: as written -> lower-case | 661 | 661 | 0 | case folding only |
| VA rows var_drug_ann | 13057 | 13057 | 0 | primary key unique |
| VA rows var_drug_ann with >=1 drug | 13057 | 13057 | 0 | rows without a drug are excluded from drug-association counts |
| VA rows var_pheno_ann | 14579 | 14579 | 0 | primary key unique |
| VA rows var_pheno_ann with >=1 drug | 13639 | 13639 | 0 | rows without a drug are excluded from drug-association counts |
| VA rows var_fa_ann | 2198 | 2198 | 0 | primary key unique |
| VA rows var_fa_ann with >=1 drug | 1531 | 1531 | 0 | rows without a drug are excluded from drug-association counts |
| VA (drug-linked) distinct rsID: raw -> normalised | 7024 | 7024 | 0 | as for SA |
| VA (drug-linked) distinct star/named haplotypes: raw -> normalised | 604 | 604 | 0 | as for SA |
| VA (drug-linked) distinct all variant+haplotype: raw -> normalised | 7629 | 7629 | 0 | as for SA |
| SA+VA distinct variant+haplotype: union of per-source counts -> distinct | 10912 | 7642 | -3270 | entities annotated in both SA and VA counted once |
| tokens excluded from variant/haplotype counts (metabolizer groups, gene-level placeholders) | 133 | 133 | 0 | e.g. 'CYP2D6 poor metabolizer', 'GSTM1 haplotype': not a defined variant or allele |

Other checks: SA drugs not in the ClinPGx vocabulary: 0; VA drugs not in the vocabulary: 0; gene symbols not in `genes.tsv`: 0; retired rsIDs remapped: 0. `pharmcat_positions.vcf` carries a 2023 `fileDate` header (##fileDate=2023-02-03T08:20:52.044-08:00) but its positions differ from the 2026-07-13-11-40 allele-definition JSONs by 1 position(s) (the warfarin position of interest rs12777823, which is not part of an allele definition).

## Caveats

- Counts are of curated ClinPGx records, not of evidence strength or clinical validity; level 3/4 dominate the totals. Use the level tables, not H1/H2, to size a clinical-grade service.
- SA rows with an empty `Gene` field (e.g. rs12777823) are excluded from gene and gene-drug pair counts but kept in entity counts.
- Pair-level linkage (CPIC, FDA, guideline) attributes a pair attribute to every SA variant of that gene and drug; a guideline annotation with several genes and drugs is expanded to all gene x drug combinations `[med]`.
- 'coding/splice' is a transcript class, not callability. Paralogs (CYP2D6/CYP2D7, CYP2A6/CYP2A7), copy-number and structural alleles, HLA, repeats (UGT1A1 TA repeat) and GC-rich exons need dedicated callers whatever the capture `[med]`.
- The primary transcript is a frequency proxy, not MANE (not in the inputs) `[med]`; the transcript-policy table shows how few positions depend on it.
- ATC codes describe every use of a drug, so a few cells of the drug-class matrix reflect secondary codes (e.g. ethanol carries D08 and V03 codes in drugs.tsv, so its alcohol-use annotations also appear under D and V; see `tables/q2_atc2_x_disease_long.csv`) `[file]`.
- Unresolved positions by gene: G6PD 159, CYP2D6 32, SLCO1B1 23, CYP2C9 23, CYP4F2 15, NUDT15 15, NAT2 8, CYP2B6 7, TPMT 5, CYP3A4 5, CYP3A5 2; a GTF/MANE annotation would resolve them in one step.
- Disease groups and difficulty classes are labels for review by biology-expert, not interpretations.

## Files

- `scripts/run.sh` runs `s00`..`s07`; shared code in `scripts/pgxlib.py`; all rules and thresholds in `scripts/config/`.
- `tables/q1_*`, `q2_*`, `q3_*`, `q4_*`, `q5_*`: one CSV per table above, plus per-entity and per-position detail.
- Hand-off: counts by level, gene and drug for data-scientist (`q1_*`, `q4_level12_entities_pharmcat_coverage.csv`); grouping and difficulty labels for biology-expert (`config/disease_group_rules.tsv`, `config/atc_to_disease_group.tsv`, `config/gene_difficulty.tsv`, `tables/q2_phenotype_term_to_group_map.csv`).
