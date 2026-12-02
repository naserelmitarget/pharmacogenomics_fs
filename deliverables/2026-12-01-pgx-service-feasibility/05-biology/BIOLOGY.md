# BIOLOGY — piece 5: biological interpretation of the PGx service feasibility study

Date 2026-12-01. Reviewer: biology-expert agent. No code was run; no file outside `05-biology/` was modified; nothing was sent or posted.

**Tags.** `[high]` = checked against a named delivered file or a source named in a delivered file, and reproducible from it. `[med]` = standard pharmacology, genetics or molecular biology that I did not verify against a source in this session. `[guess]` = my judgement.

**Companion files**
- `grouping_corrections.md` — task 1 in full: 36 numbered corrections to the disease-group, ATC and gene-difficulty rules.
- `gene_risk_table.csv` — task 3 in full: 38 genes ranked by risk of a wrong call, with mechanism, failure direction, orthogonal method and "not assessed" wording.

**What I read.** `01-quantification/REPORT.md` and its `scripts/config/*.tsv` and `tables/q2_phenotype_term_to_group_map.csv`, `q3_gene_difficulty_per_gene.csv`, `q4_level12_entities_pharmcat_coverage.csv`, `q1_fda_label_named_variants.csv`; `02-evidence/EVIDENCE.md`; `04-technical/TECHNICAL.md`. I did not open the raw ClinPGx bulk files.

---

## 0. Bottom line

1. **The groups are sensible; the scheme is not.** One label is being asked to encode indication, readout organ and claim type at once, and the ATC fallback actively mislabels toxicity annotations with the drug's indication. 894 ADR-only rows plus 1,215 blank-phenotype rows are routed this way, so **1,938 of 7,024 SA x drug rows (27.6 %) carry an indication they are not about** `[high: REPORT.md Q2 residue table]`. Fix is three columns, not longer regexes. Detail and 36 corrections in `grouping_corrections.md`.
2. **The honest denominator is 131, not 7,037.** Of the 290 entities at best ClinPGx level 1A/1B, **131 sit in the 17 germline ADME/response genes a short-read germline pipeline can actually address**; the other 159 are somatic (1), HLA allele typing (5), mitochondrial (3), structural-caller genes (62) or rare-variant Mendelian loci whose hard part is classification, not calling (88) `[high: arithmetic by me over `q3_gene_difficulty_per_gene.csv`, column `L1A_1B_entities`, which sums to exactly 290 across 26 genes and reconciles with headline H8]`.
3. **Both agents are right about the missing-position question, at different layers**, and the practically dangerous setting is the one that *removes* the warning. A missing rs12248560 does yield a `*1/*1` diplotype string from the matcher, but with the position enumerated in the report's missing-positions field; `--absent-to-ref` deletes that field entry while keeping the same string. The claim should be restated as "reads as `*1/*1` with a missing-position flag by default, and as an unflagged `*1/*1` if absent-to-reference is enabled". Section 3.3.
4. **CYP3A5, not CYP2D6, is the sharpest false-reassurance risk on WES**, because the reference sequence is the *functional* allele and `*3` is the common non-expresser. A no-call defaulted to reference reports the minority phenotype as if it were established `[high: TECHNICAL.md 2.2; med for the population-frequency direction]`.
5. **A service validated on European cohorts cannot claim equal performance.** The failure is not just allele frequency: star-allele **caller concordance itself varies by ancestry** `[high: EVIDENCE.md B2.3 citing PMID 42312650]`, so accuracy must be reported stratified, never pooled.
6. **The value proposition is falsifiable in five experiments** (section 6), three of which can be run on public data before any customer sample.

---

## 1. Task 1 — judgement on the grouping (summary)

The 20 groups map onto real clinical specialties and I would keep the names `[med]`. Six classes of error, with the full list in `grouping_corrections.md`:

| # | Error class | Clearest instance | Tag |
|---|---|---|---|
| 1 | One axis carrying indication + readout organ + claim type | HLA-B\*58:01/allopurinol lands in **Metabolic/endocrine** because allopurinol is ATC M04 and the phenotype text is a skin reaction | `[high]` config line 25 + residue table |
| 2 | Regex substring collisions | `Lupus erythematosus` and `Systemic lupus erythematosus` → **ADR**, because rule 11's `erythema` matches inside *erythematosus*, while `Lupus Nephritis` → Immunology | `[high]` reproducible from the two files |
| 3 | Same biology split across two groups | `Ototoxicity` → ADR but `Hearing Loss`/`Deafness` → Ophthalmology/ENT; this is the MT-RNR1 aminoglycoside story, filed under an indication that is not an indication for aminoglycosides | `[high]` map lines 69, 280-281 |
| 4 | Toxicity read as indication | `Suicide`, `suicidal ideation` → Psychiatry **indication**; `Congenital Abnormalities` → Musculoskeletal; `Choroidal Neovascularization` → Cardiovascular (token `vascular`) | `[high]` map lines 309-310, 195, 110 |
| 5 | ATC artefacts | `D Dermatologicals x Transplantation = 56` and `S Sensory organs x Transplantation = 18` are secondary-code artefacts; L04 sends every non-explicit tacrolimus row to Immunology, and Transplantation received **0** rows via ATC | `[high]` REPORT.md matrices and Q2 table |
| 6 | Somatic counted as germline | `EGFR` is class `A_simple_snv_indel` tagged `[guess] default (not reviewed)` and carries a **level 1A** entity (`rs121434568`, gefitinib) — an acquired tumour mutation; and **211 of 435** FDA pairs at Testing Required/Recommended/Actionable are Cancer Genome labels sitting in class A | `[high]` q4 coverage table line 4; REPORT.md Q3 difficulty summary |

One reproducibility defect: `q2_phenotype_term_to_group_map.csv` assigns `Cardiomyopathy, Dilated` to `adr`, which no regex in the delivered `disease_group_rules.tsv` produces (rule 36's `cardiomyopath` would send it to Cardiovascular) `[high]`. The label is the better one biologically — in PGx that term is anthracycline cardiotoxicity `[med]` — so this is a provenance problem for piece 1 to resolve, not a biology problem.

**The single most consequential correction** is to make the specimen type (germline / somatic tumour / viral) a property of the (gene, drug, variant) triple rather than of the gene, and to split the Oncology group — the largest, 806 variants and 378 genes — into germline oncology PGx (DPYD, TPMT, NUDT15, UGT1A1, CYP2D6/tamoxifen, MT-RNR1 and SLC28A3/anthracyclines, G6PD/rasburicase) and somatic tumour markers, which are out of scope `[high for the counts; med for the assignment]`.

---

## 2. Task 2 — what is germline-PGx relevant, and a defensible actionable core

### 2.1 The exact decomposition of the 290

Summing `L1A_1B_entities` over the 26 genes in `q3_gene_difficulty_per_gene.csv` gives exactly 290, reconciling with headline H8 `[high: arithmetic by me on the delivered table]`. I partition it by **what kind of object the entity is**, not by evidence level:

| Class | Entities | Genes | In scope for a germline short-read service? |
|---|---|---|---|
| **S1 Core germline ADME / drug-response SNV alleles** | **131** | CYP2C9 22, DPYD 21, TPMT 20, CYP2C19 14, CYP2B6 10, NUDT15 9, NAT2 7, SLCO1B1 7, VKORC1 5, CYP3A5 4, CYP3A4 3, G6PD 2, IFNL3 2, IFNL4 2, ABCG2 1, UGT1A1 1, CYP4F2 1 | **Yes** — this is the product |
| S2 Rare-variant Mendelian / susceptibility loci | 88 | CFTR 47, RYR1 39, CACNA1S 2 | Callable, but the deliverable is variant classification, not a metaboliser phenotype |
| S3 Structural-caller genes | 62 | CYP2D6 36, CYP2A6 26 | CYP2D6 only on WGS with two CN-aware callers; CYP2A6 has no PharmCAT route at all |
| S4 HLA allele typing | 5 | HLA-B 4, HLA-A 1 | Only with a validated HLA typer; unvalidated today |
| S5 Mitochondrial | 3 | MT-RNR1 3 | Yes, with a heteroplasmy-aware chrM caller and a stated limit of detection |
| S6 Somatic tumour marker | 1 | EGFR 1 | **No** — wrong specimen |
| **Total** | **290** | 26 genes | |

Within S1, four entities (IFNL3 2, IFNL4 2) are peginterferon/ribavirin response markers for a therapy largely displaced by direct-acting antivirals `[guess]`, leaving **127 entities of live therapeutic relevance**.

### 2.2 What is *not* germline PGx, and why each is a different kind of exclusion

- **Somatic tumour markers.** EGFR `rs121434568` (p.L858R, level 1A, gefitinib) and `rs121434569` (p.T790M, 2B) are acquired mutations `[high for the records; med for the somatic assignment]`. The failure mode is subtle: a germline pipeline will report them absent, which is *correct for the germline* and clinically irrelevant. Alongside these, 211 of 435 FDA Testing-Required/Recommended/Actionable pairs are Cancer Genome labels `[high: REPORT.md Q3]`. Any marketing that counts FDA "Testing Required" pairs as the service's addressable scope is counting tumour tests.
- **HLA alleles.** Not a genotype at defined positions but a 2-field allele name from a hyperpolymorphic locus; the output of a typing tool, not of a variant caller, and PharmCAT accepts it only as an outside call `[high: TECHNICAL.md 1.6]`. EVIDENCE.md records a `[MATERIAL GAP]`: no per-locus accuracy benchmark for HLA-B\*57:01, \*15:02 or HLA-A\*31:01 from WES/WGS `[high: EVIDENCE.md B1.7]`. These are reportable only after local validation.
- **Structural / copy-number genes.** CYP2D6, CYP2A6, GSTM1, GSTT1, UGT2B17, SULT1A1, LPA, CYP21A2, SMN1. The biology is gene dosage and paralogue conversion; the method is read-depth CNV, which needs cohort normalisation — a design constraint for a per-sample service `[high: EVIDENCE.md B1.6 citing PMID 31786673]`.
- **Repeat / VNTR loci.** UGT1A1 TA repeat, TYMS TSER, SLC6A4 5-HTTLPR, DRD4 exon-3 VNTR, MAOA uVNTR. Short reads size repeats badly; and all except UGT1A1 are level 3 or below.
- **Gene-level placeholders.** ClinPGx carries 11 tokens such as `GSTM1 haplotype` that are not defined alleles and 122 metabolizer-phenotype groups such as `CYP2D6 poor metabolizer` `[high: REPORT.md definitions and Q1 overview]`. Piece 1 correctly excludes them from the counts; a report must never treat them as callable entities.
- **Non-human genomes.** `Drug Resistance` annotations for antiretrovirals and HCV antivirals describe the pathogen's genome. A germline test cannot address them, and they should carry `specimen_axis = viral_pathogen` (see `grouping_corrections.md` C2.18) `[med]`.
- **X-linked and mosaic.** G6PD is in S1 and callable, but it belongs in a separate class for genotype-to-phenotype reliability: males are hemizygous so ploidy must be set from genetic sex, and heterozygous females are functional mosaics whose red-cell activity genotype does not predict `[med; the ploidy requirement is high from TECHNICAL.md 1.4]`. The reference standard is the enzyme activity assay.

### 2.3 Proposed definition: the clinically actionable core

> **Actionable core.** A (gene, allele-or-variant, drug) triple is in the actionable core if and only if all seven hold:
> 1. **Germline specimen.** The variant is inherited and present in blood or saliva DNA — not a somatic tumour marker and not a pathogen genome.
> 2. **Defined allele.** The entity is a named allele or variant in the pinned PharmCAT/PharmVar release — not a metabolizer-phenotype group, not a gene-level placeholder, not a bare gene symbol.
> 3. **Guideline-backed.** The (gene, drug) pair has a CPIC level A or B, or a DPWG recommendation, or an FDA label at Testing Required/Recommended — pair-level inheritance of a CPIC level is *not* sufficient on its own, because `REPORT.md` defines that linkage as transitive through the gene and drug, not through the variant.
> 4. **Known function.** CPIC or PharmVar assigns the allele a function (normal / decreased / no / increased / uncertain), and only the non-uncertain assignments count toward a phenotype.
> 5. **Callable on the offered modality**, at the offered depth, by the pinned caller, with a measured call rate from our own validation — not from a published cohort.
> 6. **Phenotype-determining.** Loss of the entity changes the predicted phenotype category, not only the diplotype string. This is the criterion that separates a reportable gap from a cosmetic one.
> 7. **Therapeutically live.** The drug is in current use.

Criteria 1-4 are knowledge-base properties and can be computed today from the delivered tables. Criteria 5-6 require the validation in section 6. Criterion 7 is an editorial decision that must be written down, not left implicit.

### 2.4 What this does to the headline numbers

| Headline as stated | What it is | What may be claimed | Tag |
|---|---|---|---|
| **7,037 variants, 605 haplotypes with a drug association** | Curated ClinPGx records at all evidence levels, union of summary and variant annotations | "7,037 distinct variants carry at least one curated drug association in ClinPGx 2026-11-05, of which 4,479 of 5,192 clinical annotations are level 3." Never "7,037 actionable variants" | `[high: REPORT.md H1, H2 and the level table]` |
| 2,845 variants / 1,089 genes in clinical annotations | Dominated by single-study candidate-gene associations: 1,073 of the 1,089 genes appear at level 3 | A literature inventory, not a panel | `[high: REPORT.md Q1 level table]` |
| **290 at best level 1A/1B** | The defensible evidence frontier | "290 entities across 26 genes reach ClinPGx level 1A or 1B" | `[high: H8 + my arithmetic]` |
| 264 of 340 (77.6 %) level 1A-2B defined in PharmCAT | A coverage-of-definitions statistic | "PharmCAT defines 77.6 % of level 1A-2B entities" — this is not an accuracy claim and not a yield claim | `[high: H14]` |
| 219 of 340 (64.4 %), and 211 of 290 (72.8 %) at 1A/1B, from a VCF without an outside caller | The true no-extra-tooling scope | The number to quote for a VCF-only product | `[high: H15 and Q4 table]` |
| **131 of 290** in the 17 core germline ADME/response genes | After removing somatic, HLA, mito, structural and Mendelian-VUS classes | The honest size of the interpretable deliverable | `[high: my arithmetic; med for the class assignments]` |
| On WES, minus VKORC1 (5), CYP3A5 (4), IFNL3 (2) entirely, plus CYP2C19\*17, CYP3A4\*22, UGT1A1\*80 | ~11 entities lost outright and three phenotype-determining alleles lost within surviving genes | WES is a reduced product with a named exclusion list, exactly as TECHNICAL.md 7.1 concluded | `[high: TECHNICAL.md 2.2 and per-gene entity counts]` |

The arc **7,037 → 290 → 131 → ~118 on WES** is the number that should go in front of a commercial reader, with each step labelled. Presenting 7,037 as scope is the single largest credibility risk in the whole study `[guess]`.

---

## 3. Task 3 — short-read callability by gene, and the missing-position question

### 3.1 Ranking

Full ranking of 38 genes with mechanism, failure direction, worst-case misreport, required orthogonal method and "not assessed" wording is in **`gene_risk_table.csv`**. Tiers:

- **R1 — do not call without a dedicated caller: CYP2D6, HLA-B, HLA-A, CYP2A6.** Mechanisms: paralogue plus copy number (CYP2D7/CYP2D8, \*5 deletion, duplications, \*13/\*36/\*68 hybrids); hyperpolymorphic allele typing; CYP2A7 gene conversion and the \*4 deletion. 67 of the 290 entities, and CYP2A6 has no PharmCAT route at all.
- **R2 — high risk, callable with specific care: G6PD, MT-RNR1, UGT2B17, GSTM1, GSTT1, CYP2B6, UGT1A1, CYP3A5, VKORC1, CYP2C19, TPMT, DPYD, SLCO1B1.** Mechanisms: X-linked ploidy and female mosaicism; mitochondrial heteroplasmy and NUMT mismapping; whole-gene deletions; paralogue hybrids plus phase; promoter repeat length; deep-intronic and upstream defining positions; cis/trans phase.
- **R3 — moderate: CFTR, RYR1, CYP2C9, NAT2, CYP3A4, NUDT15, CYP4F2, IFNL3, IFNL4.**
- **R4 — low: CACNA1S, ABCG2, F5, F2.**
- **R5 — out of scope on repeat/VNTR/paralogue grounds: SLC6A4, TYMS, LPA, SULT1A1, FCGR3A, HLA-C.**
- **R6 — somatic, wrong specimen: EGFR, KRAS/BRAF/ERBB2 and the other tumour-genome genes.**

### 3.2 The two phase traps worth naming explicitly

These are the cases where unphased short reads do not degrade the answer, they **invert** it, and neither is visible in a diplotype string without a phase flag `[med; the mechanism is standard genetics, not sourced here; the no-phase-no-call behaviour is high from TECHNICAL.md 1.4]`:

- **TPMT.** `*3A` is `rs1800460` and `rs1142345` in cis. A double heterozygote is either `*1/*3A` (one no-function allele) or `*3B/*3C` (two no-function alleles). The two positions are too far apart for read-backed phasing from 300-500 bp inserts `[med: TECHNICAL.md 1.4 states the 300-500 bp limit as [med]]`.
- **CYP2C19.** `*4B` is `*4` plus `*17` on one chromosome, so an unphased carrier of both SNVs is `*1/*4B` or `*4/*17`, with opposite phenotype consequences.

Report rule: where phase is unresolved, list the candidate diplotypes and assign **no** phenotype. This is what PharmCAT already does for DPYD when unphased, and what its "OR" diplotypes mean `[high: TECHNICAL.md 1.4]`.

### 3.3 The "missing CYP2C19\*17 silently reads as \*1/\*1" claim — reconciled

**Both agents are correct about different layers, and the claim needs one word changed.**

| Layer | Behaviour | Source |
|---|---|---|
| Preprocessor | A position absent from the input VCF stays absent. It is **not** inserted as `0/0` unless `-0`/`--missing-to-ref`, `--absent-to-ref` or `--unspecified-to-ref` is given; the docs label these "DANGEROUS" | `[high: TECHNICAL.md 1.2; EVIDENCE.md B3.2]` |
| Named Allele Matcher | An absent or no-called position is **dropped from consideration**, the diplotype score changes, and an allele whose only defining position is missing "could never be matched" | `[high: TECHNICAL.md 1.3]` |
| Reported result | Because `*1` is defined as reference at every position and `*17` is defined solely by rs12248560, dropping that position makes `*17` unmatchable and the best-scoring call becomes `*1/*1` — **with rs12248560 listed in the report's missing-positions field (TSV column 13)** | `[high: TECHNICAL.md 1.3, which states exactly this for the *1/*17 carrier]` |

So the evidence agent's statement ("absent positions are no-calls, not reference") is right about the *data*, and the technical agent's statement ("a \*1/\*17 carrier is reported \*1/\*1") is right about the *rendered diplotype*. The word that must change is **"silently"**: by default the loss is flagged, in a field that a downstream consumer must read and that a PDF template will drop if nobody wires it through.

**Biological consequence of each setting:**

- **Default (no absent-to-ref).** The diplotype string under-reports function-increasing and function-decreasing alleles alike, while the missing-positions field carries the truth. The clinical direction of error is **toward the reference phenotype**. For CYP2C19 that means rapid and ultrarapid metabolisers are under-detected; for a drug where the increased-function allele is the favourable direction this is conservative, and for others it is not. **Mandatory report behaviour: any gene with a missing phenotype-determining position is printed as "not assessed", and the diplotype string is suppressed, not printed with a footnote.**
- **With `--absent-to-ref` or `--missing-to-ref`.** The same `*1/*1` string is produced, but rs12248560 no longer appears as missing. The one safety signal is destroyed, and an unassayed position has been converted into a positive assertion of normal function. This is strictly worse than the default and TECHNICAL.md 7.2 is right to forbid it `[high]`.
- **The sharpest case is CYP3A5, not CYP2C19.** `*3` (rs776746) is the common non-expresser allele and sits 237 bp inside intron 3, so on WES it is lost; the reference sequence is the *functional* allele `[high for the position: TECHNICAL.md 2.2; med for the frequency direction]`. Absent-to-reference therefore reports "CYP3A5 \*1/\*1, normal expresser" — the minority phenotype in most populations — as an established finding, in the one gene whose only CPIC level A drug is tacrolimus. Same geometry for VKORC1, where rs9923231 is the gene's *only* PharmCAT position, so one defaulted position fabricates a whole-gene result.
- **A third, separate behaviour must not be confused with either.** For **CACNA1S, DPYD, G6PD, NUDT15, RYR1 and TPMT**, an *undocumented variant at a defining position* is set to reference rather than producing "Not called" `[high: TECHNICAL.md 1.3]`. That is a defensible curation choice — these genes carry many rare variants of unknown function and the convention is to score only known-function alleles — but it means **"normal metaboliser" in these six genes means "no known no-function allele was detected", not "both alleles were shown to be normal"**. That sentence belongs verbatim in the report for DPYD and TPMT, where the consequence of an unrecognised loss-of-function allele is the severe-toxicity direction.

### 3.4 What a "not assessed" report must say

Three properties, per gene, non-negotiable `[guess, but it follows from 3.3]`:

1. **Name the gene and the reason**, at the allele level where the loss is allele-specific: "CYP2C19 \*17 not assessed: the defining position is 781 bp upstream of the captured region." Not a generic coverage footnote.
2. **State the direction of the resulting ignorance**: "the reported diplotype is conditional on \*17 being absent" — so the reader knows which way the error runs.
3. **Refuse the phenotype**, not just annotate it. No activity score, no metaboliser label, no drug table row for that gene. A greyed-out row with "not assessed" is safe; a normal-metaboliser row with an asterisk is not.

---

## 4. Task 4 — population and ancestry

### 4.1 Alleles that a European-derived reference or validation set will under-serve

| Allele / locus | Ancestry where it matters | Consequence of missing it | Tag |
|---|---|---|---|
| **CYP2D6 \*17, \*29, \*45, \*46** | African and African-admixed | These are decreased-function alleles, frequent in African ancestry and rare in Europeans; a panel or caller tuned to \*3/\*4/\*5/\*6 reports them as `*1` and over-states metabolic capacity | `[med]` model knowledge |
| **CYP2D6 \*10, \*41, \*36-\*10 tandems** | East Asian | \*36 is a CYP2D7-hybrid conversion; without SV resolution a \*36+\*10 tandem reads as a functional allele | `[med]`; the hybrid-resolution requirement is `[high: EVIDENCE.md B1.6 citing PMID 37669183]` |
| **CYP2C19 \*2, \*3** | East Asian (both higher; \*3 effectively a non-European allele) | \*3 omission under-detects poor metabolisers; this one is well covered by PharmCAT, so the risk is in the *validation set*, not the definitions | `[med]` |
| **CYP2C9 \*5, \*6, \*8, \*11** | African | \*8 is common enough in African ancestry to change warfarin-sensitivity distributions and is rare in European reference sets; if the validation cohort has no carriers, sensitivity for them is unmeasured, not 100 % | `[med]` |
| **rs12777823 (CYP2C cluster POI)** | African ancestry, warfarin | It is intergenic, it is the one PharmCAT "position of interest" with no gene assignment, and it is one of the 9 positions a standard exome misses — so the single most ancestry-specific warfarin marker is the one WES cannot deliver | `[high: TECHNICAL.md 2.2 table and 2.1; REPORT.md Q5 note]` |
| **HLA-B\*15:02** | South-East Asian, Han Chinese, Thai, Indian | Carbamazepine hypersensitivity; the whole point of the allele is pre-exposure identification in these populations, and a false-negative typing call is the harm | `[med]` for the ancestry; `[high]` that ClinPGx holds HLA-B\*15:11 at level 1A and \*15:02 is the canonical companion |
| **HLA-B\*58:01** | Han Chinese, Thai, Korean, and present across others | Allopurinol severe cutaneous reactions; currently filed under Metabolic/endocrine by the grouping (section 1) | `[med]` |
| **HLA-B\*13:01, \*38:02** | Han Chinese and South-East Asian | dapsone and co-trimoxazole; both at level 2A in ClinPGx and **not defined in PharmCAT** | `[high: q4_level12_entities_pharmcat_coverage.csv lines 58-59]` |
| **HLA-A\*31:01** | Japanese and European | carbamazepine; at 1A/2B levels and dependent on HLA typing | `[med]` |
| **NUDT15 \*2, \*3** | East Asian, Hispanic | thiopurine intolerance; \*3 is the dominant no-function allele in East Asians and rare in Europeans | `[med]` |
| **G6PD variants** | African (A−, 202A/376G), Mediterranean, South and South-East Asian (Mahidol, Viangchan, Union) | Hundreds of variants with graded activity; a European-anchored variant list plus the X-linked mosaicism problem makes this the least genotype-predictable gene in the panel. ClinPGx carries the named haplotype `G6PD A- 202A_376G`, which is exactly the African allele | `[high]` that the named haplotype is in ClinPGx (REPORT.md definitions); `[med]` for the variant geography |
| **DPYD rare variants** | African; EVIDENCE.md names rs115232898 at ~3 % in Nigerians and absent in British, Peruvian and Han Chinese comparators | A fluoropyrimidine toxicity panel built on the four European consensus variants has unmeasured sensitivity in African-ancestry patients | `[high: EVIDENCE.md B2.3 citing PMID 41664142, underlying tier [med]]` |
| **SLCO1B1 \*31** | 3.0 % Afro-Caribbean, 3.9 % Sub-Saharan African | A no-function allele "rare or untested" in some groups; PharmCAT on 200,044 UK Biobank samples found phenotype proportions that looked similar across groups but were driven by different dominant alleles | `[high: EVIDENCE.md B2.3 citing PMID 37757824, underlying tier [med]]` |
| **CYP2B6 \*18** | African | efavirenz; it is in the level-1A set and PharmCAT-defined, so again the risk is validation-set composition | `[high: q4 coverage table line 101]` |
| **NAT2** | all; haplotype frequencies differ strongly | The unphased frequency-priority table embeds a population prior into the call, so an unphased NAT2 result is ancestry-conditional by construction | `[high: TECHNICAL.md 1.4]` |

### 4.2 What this means for a service validated mostly on European cohorts

1. **Sensitivity is unmeasured, not high, for alleles with no carriers in the validation set.** With 100 GeT-RM samples and the rule of three, zero discordances bounds the error at ≤3 % *for alleles that were present*. For CYP2C9\*8 or a rare DPYD African variant with zero carriers, the bound is vacuous `[high: TECHNICAL.md 2.4 states the rule of three; the extension to absent alleles is med]`.
2. **The error is not only in the panel, it is in the caller.** Star-allele caller concordance varies by ancestry `[high: EVIDENCE.md B2.3 citing PMID 42312650]`, and aligner or reference-build changes alone fabricated incorrect rare star alleles `[high: EVIDENCE.md B1.4 citing PMID 39123290]`. Non-European haplotypes are further from the reference, so they absorb more of this.
3. **Reference bias is a mechanism, not a disclaimer.** GRCh38 is one haplotype. Divergent haplotypes — the exact ones enriched in African ancestry, which carries the deepest human diversity — align worse, lose depth, and fail the DP/GQ gate preferentially. The result is that **no-call rates will be ancestry-stratified**, and a no-call defaulted to reference converts population diversity into false normality. This is the deepest reason never to use absent-to-reference.
4. **Reporting requirement.** Per-gene concordance, call rate and no-call rate must be reported **stratified by the validation sample's genetic-similarity group**, with per-stratum confidence intervals, and the strata with no carriers of a given allele named as unmeasured. A single pooled "99.5 % concordance" figure is not a performance claim for a multi-ancestry customer base.
5. **Design implication.** The validation cohort must be chosen for allele coverage, not sample count: deliberately include carriers of CYP2D6 \*17/\*29/\*36-\*10, CYP2C9 \*8, NUDT15 \*3, G6PD A−, HLA-B \*15:02/\*58:01/\*13:01, and SLCO1B1 \*31. The 1000 Genomes 30x set plus GeT-RM (363 samples, 34 loci) is the material `[high: EVIDENCE.md B4.2 citing PMID 40122159; TECHNICAL.md 2.4]`.
6. **The equity framing is also the commercial framing** `[guess]`: the populations whose alleles are least covered are the ones for whom a pre-emptive panel would add most, because their alleles are the ones least likely to be on a legacy array.

---

## 5. Task 5 — evidence tiers and the claims a service must not make

### 5.1 Tier of each main claim

Tiers: **T-A** replicated clinical with guideline recommendation (CPIC/DPWG); **T-B** replicated clinical association, no guideline; **T-C** single-cohort or candidate-gene association; **T-D** in vitro, in silico or inferred; **T-X** not an evidence claim at all (a count, a coverage statistic, a licence fact).

| Claim | Tier | How it must be hedged |
|---|---|---|
| 7,037 variants and 605 haplotypes with a drug association (H1, H2) | **T-X** then T-C | "distinct curated ClinPGx records, all evidence levels"; 4,479 of 5,192 clinical annotations are level 3, i.e. single-study candidate-gene. Never "actionable", never "we test for" |
| 290 entities at best level 1A/1B (H8) | **T-A** for the 1A fraction, **T-B** for 1B | "reach ClinPGx level 1A or 1B"; 1B means replicated but without a guideline recommendation in hand |
| 93 CPIC level A gene-drug pairs, 84 with a summary-annotation variant (H9) | **T-A** | "CPIC level A", and state that pair-level linkage does **not** mean the specific variant is in the CPIC allele table — `REPORT.md` says so explicitly |
| 272 FDA pairs at Testing Required (H10) | **T-X / regulatory** | A labelling cross-reference. FDA's own page says the table "is not intended to affect current regulatory requirements" and that genetics is "only one of many factors"; and 211 of 435 actionable FDA pairs are somatic Cancer Genome labels `[high: EVIDENCE.md B4.4; REPORT.md Q3]` |
| PharmCAT covers 77.6 % of level 1A-2B entities (H14) | **T-X** | A definitions-coverage statistic computed from the pinned release. It is not accuracy, not yield, not clinical validity |
| 917 of 1,226 positions (74.8 %) in coding/splice sequence (H12) | **T-X / T-D** | A transcript-annotation class with 294 positions unresolved and a frequency-proxy transcript, not MANE. `REPORT.md` says it correctly: "'coding/splice' is a transcript class, not callability" |
| Disease-group and difficulty labels (H16) | **T-D / opinion** | Already tagged `[med]`/`[guess]` by piece 1 — keep the tags visible in any downstream table; see `grouping_corrections.md` |
| >99 % genotype and phenotype concordance short vs long read over 20 pharmacogenes | **T-B**, single benchmark, abstract-only | "one benchmark reported >99 % concordance, while short reads contributed nearly twice as much to discordant cases, and long reads reassigned 77 genotypes in 58 of 100 subjects" `[high that EVIDENCE.md B1.1 says this, citing PMID 41311006; underlying tier med]` |
| 25 of 33 pharmacogenes ≥95 % diplotype concordance from WES | **T-B with a named weakness** | The reference was a **single computational caller, not orthogonally validated**; the authors say concordance "reflects agreement with this reference rather than clinical typing accuracy". Quote that caveat whenever the number is quoted `[high: EVIDENCE.md B1.1 citing PMID 43005534]` |
| StellarPGx CYP2D6 concordance 99 %, Cyrius 96.5-99.3 %, Aldy 82-92 % | **T-C** | Author-effect and truth-set dependent; the three published rankings contradict each other for dateable reasons. "Published figures range 82-99 % depending on truth set and definition version; we generate our own" `[high: EVIDENCE.md B1.2-B1.3]` |
| 99.33 % of participants have ≥1 actionable phenotype | **T-B, but a saturated metric** | EVIDENCE.md B2.1 is explicit: ~99-100 % once ~8 CPIC genes are included; "do not use it as a service KPI or a marketing number" `[high]` |
| 3.5-3.9 actionable genes per person; 24.4-40 % actionable-phenotype-with-exposure | **T-B** | The metrics that discriminate. Must be recomputed for *our* callable gene set and modality, not inherited |
| 19.4 % of diplotypes outdated under definition drift, changing a statin recommendation | **T-B** | "a report is valid only against a printed PharmVar/PharmCAT data version" `[high: EVIDENCE.md B1.8 citing PMID 40487404]` |
| Phenoconversion: 5-fold increase in predicted poor-metaboliser frequency under co-medication | **T-B** | A standing caveat on every genotype-derived phenotype: genotype predicts, co-medication converts `[high: EVIDENCE.md B2.5 citing PMID 30191366]` |
| ClinPGx licence is CC BY-SA 4.0 plus a no-sale clause | **T-X, first-hand** | `[high: EVIDENCE.md B4.3, licence text read from the bulk files]` — a hard constraint, not an evidence claim |
| US regulatory position (RUO/LDT/CLIA) | **unsourced** | EVIDENCE.md marks it `[guess]` and a `[MATERIAL GAP]`. No claim of any kind may rest on it |

### 5.2 Eight claims the service must not make

1. **"We report 7,037 pharmacogenomic variants / 605 star alleles."** The counts are curated records at all evidence levels; the interpretable germline core at level 1A/1B is 131 entities in 17 genes. Quoting the inventory as scope misrepresents the product by a factor of ~50.
2. **"99 % of people have an actionable pharmacogenomic result"** (or any variant of the ≥1-actionable-variant figure) **as a value claim.** It saturates above ~99 % once about eight CPIC genes are included and therefore cannot distinguish this service from any other, from any panel size, or from an array `[high: EVIDENCE.md B2.1]`.
3. **"You are a poor metaboliser of X."** The genotype predicts a phenotype; co-medication shifted predicted poor-metaboliser frequency five-fold in a real cohort `[high: EVIDENCE.md B2.5]`. Permitted form: "predicted poor metaboliser based on genotype, before accounting for co-medication".
4. **Any implicit normality from absent data** — a metaboliser phenotype, activity score or drug row for a gene with a missing phenotype-determining position; or use of `--absent-to-ref`/`--missing-to-ref` anywhere in the pipeline. The CYP3A5 and VKORC1 geometry in section 3.3 turns this into a positive false statement, not a gap.
5. **Any individual prescribing, dosing or drug-avoidance instruction**, and any phrasing that reads as one ("avoid codeine", "reduce the dose by 50 %"). A research-use report may state the genotype, the predicted phenotype, the evidence level and the existence of a CPIC/DPWG recommendation, with the recommendation attributed and dated; the therapeutic decision belongs to a clinician with the clinical context, and EVIDENCE.md B5 records that the regulatory boundary "is a function of claims, labelling and actual use rather than of technology".
6. **"CYP2D6 phenotype"** from WES, or from WGS with a single caller and no copy-number resolution. PharmCAT's own documentation strongly discourages WES for CYP2D6, and both leading WES/WGS PharmCAT precedents excluded the gene outright `[high: TECHNICAL.md 2.2 item 3; EVIDENCE.md B1.6]`.
7. **"HLA-B\*57:01 negative"** (or \*15:02, \*58:01, \*31:01 negative) **before local per-allele validation.** No per-locus accuracy benchmark for these alleles from WES/WGS was retrievable, and this is a `[MATERIAL GAP]` on the critical path `[high: EVIDENCE.md B1.7]`. A false negative on a hypersensitivity-risk allele is the worst failure this service can produce.
8. **Any somatic-oncology claim from a germline specimen** — EGFR, KRAS, BRAF, ERBB2 status for targeted-therapy selection. Different specimen, different test. Reporting them "not detected" from blood DNA is technically true and clinically misleading.

Two more worth adding to the same list `[guess]`: **"validated"** without held-out truth-set data and a printed data version — and specifically never "concordant with clinical typing" when the comparator was a single computational caller; and **"G6PD normal"** for a heterozygous female from genotype alone, where the reference standard is the enzyme-activity assay.

---

## 6. Task 6 — what would falsify the value proposition

The proposition I am testing: *a short-read WES/WGS germline pipeline plus PharmCAT and a pinned ClinPGx/CPIC copy produces a research-use PGx report whose content is accurate, materially larger than what an array or a legacy panel delivers, equitable across ancestries, and durable enough to be worth paying for.* Each test below has a stated falsifier `[guess for the thresholds; the designs follow TECHNICAL.md 2.4 and EVIDENCE.md]`.

**T1. Paired WES/WGS on the same people, phenotype-level, per gene.** ~100 GeT-RM individuals through the full pipeline twice: NYGC 30x WGS re-aligned from FASTQ, and the 1000 Genomes phase 3 exomes of the same individuals. Primary endpoint is **phenotype-category concordance per gene**, not position concordance, plus the no-call rate at the 9 non-coding positions. *Falsifier:* if WES phenotype concordance across the 17 core genes falls below 95 %, or if the honest "not assessed" list on WES covers genes carrying more than about a third of the 131 core entities, then WES is not a sellable product at any price and the offering is WGS-only.

**T2. Absent-to-reference ablation.** Run an identical call set twice, once with `--absent-to-ref` and once without, and count (a) how many samples change phenotype category, (b) how many change with no missing-position entry surviving into the rendered report. This also settles the "silently reads as `*1/*1`" claim empirically rather than from documentation. *Falsifier:* if more than a handful of samples change category *and* the rendered report does not surface the missing-position field, the product risk lies in the report template rather than the pipeline — which means the reporting layer needs the same validation rigour as the caller, and the cost model must absorb it.

**T3. Ancestry stratification.** Run the pipeline across 1000 Genomes superpopulations and compare per-gene call rate, no-call rate and allele frequencies against the published PharmCAT UK Biobank frequencies for the matching biogeographic groups `[high that those frequencies exist: EVIDENCE.md B2.3 citing PMID 37757824]`. *Falsifier:* if call rate or concordance differs by more than about two percentage points between African- or East-Asian-ancestry and European-ancestry samples, the service cannot be marketed as validated for a general population; it must publish per-stratum performance, and the marketing claim narrows accordingly.

**T4. Actionable-with-exposure yield on the callable set.** Against a real prescribing dataset, compute the fraction of individuals who have **both** an actionable predicted phenotype **and** exposure to the affected drug — restricted to what *our* pipeline can call on the offered modality, not to the full CPIC list. Published anchors are 24.4 % and ~40 % on broader gene sets `[high: EVIDENCE.md B2.2]`. *Falsifier:* if the restricted figure falls below roughly 10-15 %, the per-report value proposition fails on its own terms, because most customers receive nothing that bears on a drug they actually take — and the business must pivot to the pre-emptive-panel argument (14,656 reactive single-gene tests avoided) rather than the per-person-benefit argument.

**T5. Version-drift replay.** Freeze one call set and re-interpret it under two PharmCAT/PharmVar data versions about 12 months apart; count phenotype-category changes. The published anchor is 19.4 % of diplotypes outdated across 20 genes, with a changed statin recommendation `[high: EVIDENCE.md B1.8]`. *Falsifier:* if more than ~5 % of phenotype categories change over a year, a one-off PDF is a depreciating asset and the only honest product is a subscription with scheduled re-interpretation and a change-notification duty. That changes the business model, not the science.

A sixth test I would run before any customer sample, as a gate rather than an experiment `[guess]`: **HLA per-allele validation** against the GeT-RM HLA reference materials (108 samples, 11 loci), reporting sensitivity for \*57:01, \*15:02, \*58:01 and \*31:01 individually with confidence intervals. Until it passes, HLA stays out of the deliverable — not caveated in it.

---

## 7. What I did not check, and where I could be wrong

- I did not open the ClinPGx bulk files, so every count here is inherited from piece 1's tables. My only arithmetic is the 290 decomposition in 2.1, which reconciles with H8.
- The somatic assignment of EGFR `rs121434568` as p.L858R is `[med]`: the rsID-to-protein mapping is model knowledge and I did not open `variants.tsv` to confirm it. The structural conclusion — that EGFR-inhibitor response variants are tumour markers and out of scope for a germline test — does not depend on which specific codon it is.
- Allele-frequency geography in section 4.1 is `[med]` except where EVIDENCE.md is cited. These are the standard associations but I verified none against a source in this session, and section 4.2's point is precisely that frequencies must be measured in the validation cohort rather than assumed.
- The phase traps in 3.2 (TPMT \*3A, CYP2C19 \*4B) are `[med]` model knowledge. They should be confirmed against the PharmVar allele definitions in the pinned release before they go into a report template, because the exact position pairs matter.
- Therapeutic-obsolescence judgements (IFNL3/IFNL4, ITPA) are `[guess]`.
- I did not assess regulatory or licence questions; EVIDENCE.md B5 and B4.3 own those, and B5 is explicitly marked as the weakest section of the study.
