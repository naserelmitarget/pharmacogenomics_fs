# Task A — Extraction table for the 14 specified PubMed records

Project: research-use pharmacogenomics (PGx) service from short-read WES/WGS (stack candidate: PharmCAT + local ClinPGx/CPIC data).  
Compiled 2026-12-01. Machine-readable twin: `articles_extracted.csv`.

## Resolution and access audit

All 14 requested PMIDs **resolved** in PubMed (`efetch`, 14/14 `PubmedArticle` records returned; no missing and no unexpected IDs).
Access actually obtained in this session:

| Access level | N | PMIDs |
|---|---|---|
| Full text opened (Europe PMC JATS XML) | 3 | 41847134, 42938391, 39334333 |
| Abstract only — no PMC record | 6 | 43013680, 38837390, 38775021, 30191366, 40247430, 41311006 |
| Abstract only — PMC record exists but Europe PMC served an HTML landing page instead of full-text XML | 3 | 35089958 (PMC8797234), 38853370 (PMC11163017), 31038729 (PMC6771671) |
| Abstract only — Europe PMC returned HTTP 503 on two attempts | 2 | 41664142 (PMC12997735), 41524197 (PMC12915869) |

Totals: 3 + 6 + 3 + 2 = 14. **Full texts opened = 3; abstract-only = 11.**

Consequence for trust: every quantitative value attributed to the 11 abstract-only records comes from its abstract, which is why method fields (read length, depth, tool versions) are so often *not stated in accessed text*. For the three opened papers those fields are populated from the Methods section. No claim in this table is attributed to a paper whose text I did not open or whose abstract did not state it.

**Scope warning — 6 of the 14 records are not WES/WGS studies.** The brief anticipated this. Specifically:

| PMID | Actual data type | Consequence |
|---|---|---|
| 42938391 | Real-time PCR SNP panel (Syntol SNP-Screen, CFX96) | No sequencing; frequency priors only |
| 38775021 | VA PGx program panel testing | Outcome/prescribing study, not a calling study |
| 30191366 | Targeted DNAdose commercial panel | Frequencies + phenoconversion only |
| 41524197 | Agena MassARRAY + Illumina Global Screening Array | Array genotyping, not sequencing |
| 41664142 | Public 1000 Genomes data via Ensembl REST API | No new sequencing at all |
| 40247430 | Targeted 69-gene NGS panel | Sequencing, but panel not WES/WGS |

Only **5** records are genuinely WES/WGS cohorts (43013680 WGS; 38837390 low-pass WGS; 41847134 WES; 38853370 WGS; 39334333 WES), plus **1** short-vs-long-read benchmark (41311006) and **1** panel-design paper with no cohort (31038729). One record (35089958) says only "NGS" without specifying WES or WGS.

No number in this table was inferred. Where a field was not present in the text actually accessed, it reads *not stated in accessed text*.

---

## PMID 43013680 — 2026

**Citation.** Haddad NS, et al. Frequency of pharmacogenomic variation and medication exposures among participants in the All of Us Research Program. Sci Transl Med. 2026. doi:10.1126/scitranslmed.adt8040

**Access.** Abstract only (no PMC open access)

**Design.** Cross-sectional population PGx frequency study with EHR medication-exposure linkage

**Cohort / data.** WGS; N = nearly 100,000 All of Us participants; read length not stated in accessed text; depth not stated in accessed text

**Tools (callers, annotators, databases, versions).** Not stated in abstract (caller/annotator/versions not stated in accessed text)

**Genes / drugs covered.** 16 pharmacogenes: ABCG2, CACNA1S, CYP2D6, CYP2C cluster, CYP2C19, CYP2C9, CYP3A5, CYP4F2, DPYD, G6PD, NUDT15, RYR1, SLCO1B1, TPMT, UGT1A1, VKORC1

**Headline quantitative results.** 100% of participants carried >=1 PGx variant; 99.5% had a predicted phenotype with prescribing recommendations; 24.4% had BOTH an actionable phenotype AND prior exposure to an impacted medication; thousands of previously unrecognised pharmacogene variants, especially Americas and African ancestry groups

**Stated limitations.** Abstract frames prior lack of diversity as the problem; study-specific limitations not available in abstract

**Relevance to our service.** Primary denominator benchmark for '% of individuals with an actionable result' from WGS, and the model for linking results to actual drug exposure (24.4% is the actionable+exposed figure, not the 100%)

---

## PMID 42938391 — 2026

**Citation.** Mirzaev KB, et al. From Frequencies to Priorities: Interethnic Distribution of Pharmacogenetic Phenotypes ... in Russia's Multiethnic Population. Genes (Basel). 2026. doi:10.3390/genes17101275

**Access.** Full text (PMC13704235)

**Design.** Cross-sectional interethnic genotyping study (NOT sequencing)

**Cohort / data.** Targeted real-time PCR, not WES/WGS: SNP-Screen kits (Syntol LLC) on Bio-Rad CFX96 Touch, each sample assayed in triplicate; N = 2,304 unrelated healthy volunteers across 15 ethnic groups of Russia

**Tools (callers, annotators, databases, versions).** No star-allele caller used. Wilson 95% CIs, Fisher exact (omnibus + pairwise vs Russian reference), Benjamini-Hochberg FDR; warfarin dose ranges assigned from CYP2C9+VKORC1 per FDA-approved prescribing information

**Genes / drugs covered.** CYP2C9*2/*3; CYP2C19*2/*3/*17; CYP3A5*3; SLCO1B1*5 (rs4149056); VKORC1 c.-1639G>A (rs9923231); CYP4F2*3; ABCB1 c.3435C>T (exploratory). Drugs discussed: NSAIDs, clopidogrel, PPIs, antidepressants, statins, warfarin

**Headline quantitative results.** Interethnic variability minimal for CYP3A5, pronounced for VKORC1; significant differences from the Russian reference group in up to 8 of 14 groups per gene; lowest warfarin dose range (0.5-2 mg/day) expected in 21.1% of Lezgins vs 8.8% overall; 3-4 mg/day range predominating in Buryats (69.3%) and Nanais (73.9%)

**Stated limitations.** Ethnicity by self-identification rather than genetic ancestry; unrelatedness self-reported; authors state frequency data alone cannot set testing priorities without prescribing, outcome, cost-effectiveness and infrastructure data

**Relevance to our service.** OUTSIDE our WES/WGS scope (PCR panel) - use only as interethnic frequency priors and as evidence that panel-based allele frequencies cannot be read across to sequencing-based diplotype calls

---

## PMID 35089958 — 2022

**Citation.** Goljan E, et al. Identification of pharmacogenetic variants from large scale next generation sequencing data in the Saudi population. PLoS One. 2022. doi:10.1371/journal.pone.0263137

**Access.** Abstract only (Europe PMC full-text XML not served)

**Design.** Retrospective secondary analysis of a large national NGS dataset

**Cohort / data.** NGS data from 11,889 unrelated Saudi nationals; WES vs WGS not specified in abstract; read length and depth not stated in accessed text

**Tools (callers, annotators, databases, versions).** Not stated in abstract; CPIC used for gene selection (caller/annotator/versions not stated in accessed text)

**Genes / drugs covered.** 8 CPIC genes: CYP2C9, CYP2C19, CYP3A5, CYP4F2, VKORC1, DPYD, TPMT, NUDT15; 82 star alleles identified

**Headline quantitative results.** 99.2% of individuals carry >=1 actionable PGx variant; CYP3A5 inactive alleles 87.5%; VKORC1 53.7% decreased-activity and 31.3% increased-activity; variants affecting activity in only 1.8% NUDT15, 0.7% TPMT, 0.7% DPYD; 10-44.4% of variants inactive/decreased in CYP genes (excluding CYP3A5); 6 rare variants at aggregate frequency 1.1% found uniquely in Saudis; 46 novel predicted-deleterious variants

**Stated limitations.** Not available in abstract; note that sequencing modality is unspecified, so coverage of non-coding positions cannot be assessed

**Relevance to our service.** Second ~99% actionable denominator; shows that an 8-gene scope already saturates the '>=1 actionable variant' metric, so that metric alone cannot justify a wider gene panel

---

## PMID 41664142 — 2026

**Citation.** Ukpe IS, et al. Clinically actionable pharmacogenomic variants for anticancer therapy in Nigeria. BMC Med Genomics. 2026. doi:10.1186/s12920-026-02324-7

**Access.** Abstract only (Europe PMC returned 503 on two attempts)

**Design.** In silico secondary analysis of public reference data; NO new sequencing

**Cohort / data.** 1000 Genomes Project Phase 3 via Ensembl REST API and genome browser; N = 207 Nigerians (Yoruba 108, Esan 99); comparators British, Han Chinese, Peruvian

**Tools (callers, annotators, databases, versions).** ClinPGx (Clinical Pharmacogenetics) database for variant selection at PharmGKB/ClinPGx Level 1A; Ensembl REST API; Hardy-Weinberg equilibrium testing

**Genes / drugs covered.** Level 1A anticancer pairs: CYP2D6*4 (tamoxifen); CYP3A5*3/*6/*7 (tacrolimus); DPYD rs115232898, rs17376848, rs1801159, rs1801265 (5-fluorouracil, capecitabine); TPMT*3C (thiopurines: 6-MP, azathioprine)

**Headline quantitative results.** CYP2D6*4 poor-metaboliser 1.0% (95% CI 0.2-5.5) in Esan, absent in Yoruba; CYP3A5 nonfunctional homozygosity ~3% Esan and nearly twice that in Yoruba; DPYD rs115232898 MAF 1.0% (0.3-3.6) Esan vs 4.2% (2.2-7.7) Yoruba; TPMT*3C nonfunctional diplotypes absent in Esan, 0.9% in Yoruba; CYP3A5*6 and *7 enriched in Nigerians vs British, Peruvian, Han Chinese; DPYD rs115232898 ~3% in Nigerians and absent in all three comparator populations

**Stated limitations.** Not available in abstract; inherent limits are small N (207), reference-panel rather than patient data, and single-variant rather than diplotype resolution

**Relevance to our service.** Demonstrates the ClinPGx-evidence-level-driven variant selection workflow we would reuse, and quantifies African alleles (CYP3A5*6/*7, DPYD rs115232898) that European-centric panels and reference sets miss

---

## PMID 38837390 — 2024

**Citation.** Samarasinghe SR, et al. Mapping the Pharmacogenetic Landscape in a Ugandan Population. Clin Pharmacol Ther. 2024. doi:10.1002/cpt.3309

**Access.** Abstract only (no PMC open access)

**Design.** Cross-sectional population PGx profiling

**Cohort / data.** LOW-PASS whole genome sequencing; N = 1,998 rural Ugandans; read length not stated in accessed text; exact depth not stated in accessed text (low-pass by design)

**Tools (callers, annotators, databases, versions).** PyPGx for star-allele calling (version not stated in accessed text); PharmGKB for cross-population allele frequency comparison; interpretation per established dosing guidelines

**Genes / drugs covered.** 18 clinically actionable pharmacogenes; named alleles include CYP3A5*1, CYP2B6*9, CYP3A5*6, CYP2D6*17, CYP2D6*29, TPMT*3C; genes with impaired response: CFTR, IFNL3, CYP2B6, CYP2C19, CYP2D6, CYP2C9, SLCO1B1, TPMT, DPYD

**Headline quantitative results.** >99% of participants had actionable phenotypes across the 18 genes, averaging 3.5 actionable genotypes per individual; >half of the cohort had predicted impaired drug response for CFTR, IFNL3, CYP2B6 and CYP2C19; ~31% predicted altered CYP2D6 metabolism; CYP2C9, SLCO1B1, TPMT and DPYD impaired phenotypes enriched vs other African populations

**Stated limitations.** Not available in abstract; low-pass WGS depth is a material caveat for star-allele and structural-variant calling that the abstract does not quantify

**Relevance to our service.** Evidence that PyPGx runs on low-pass WGS at population scale, and the key per-person metric (3.5 actionable genotypes/person) for our report-volume estimates

---

## PMID 41847134 — 2026

**Citation.** Schuch AP, et al. Prevalence of actionable pharmacogenomic variants in Brazilian patients with cancer. Front Pharmacol. 2026. doi:10.3389/fphar.2026.1736887

**Access.** Full text (PMC12989591)

**Design.** Cross-sectional secondary analysis of a multicentre prospective cohort (Onco-Genomas Brasil, 19 sites, 5 macro-regions)

**Cohort / data.** WES (exome). Illumina NovaSeq 6000; Twist Library Preparation EF 2.0 Kit; Twist Target Enrichment Standard Hybridization v2; NovaSeq 6000 S4 reagent kit; library 375-450 bp; minimum sequenced target fragment 100-150 bp; >=50X mean coverage per sample; 98.7% +/- 0.08% of bases at >20X; Q30 >=85% required, achieved 91.2% +/- 1.4%; contamination <2%. N = 452 (259 HER2+ breast cancer, 193 metastatic prostate cancer)

**Tools (callers, annotators, databases, versions).** DRAGEN v3.10.4 for alignment and variant calling with hard-filtering, GRCh38; DRAGEN Joint Genotyping to a multi-sample VCF of ~488,000 variants (PASS only retained); ShapeIT5 (phase_common, cohort-based phasing WITHOUT an external reference panel, b38 genetic maps); PharmCAT for extraction, diplotype inference and phenotype prediction per CPIC (PharmCAT version not stated in accessed text)

**Genes / drugs covered.** 15 genes: ABCG2, IFNL3/4, VKORC1, SLCO1B1, CYP2B6, CYP2C19, CYP2C9, CYP3A4, CYP3A5, CYP4F2, NUDT15, TPMT, UGT1A1, DPYD, RYR1. CYP2D6 EXPLICITLY EXCLUDED

**Headline quantitative results.** Actionable PGx phenotypes in 99.33% of participants; ABCG2 rs2231142 T allele 8.96%; VKORC1 rs9923231 T allele 32.63%; SLCO1B1 normal function 63.11% and decreased function 21.11%; normal metaboliser CYP2C19 45.35%, CYP2C9 70.51%, CYP3A4 94.62%; CYP2B6 intermediate metabolisers 43.02%; CYP3A5 poor/intermediate 93.79%; NUDT15 normal diplotypes 92.92%; TPMT 88.72%; UGT1A1 decreased-function alleles ~37%; clinically relevant DPYD and RYR1 variants <2.0%

**Stated limitations.** Authors state: CYP2D6 not assessed due to technical difficulty detecting copy number and structural variants with exome sequencing, and that per PharmCAT recommendations CYP2D6 genotyping from WES is not supported in the standard pipeline; more broadly 'exome sequencing primarily targets coding regions and does not reliably capture promoter, intronic, or other structural variants'; novel missense functional impact not inferable from sequence alone; cancer-only population; predominance of European ancestry

**Relevance to our service.** THE closest published analogue to our proposed stack (short-read WES + PharmCAT + CPIC). Adopt its QC thresholds and phasing approach; treat its CYP2D6 exclusion and its non-coding-coverage caveat as the default limitation text for our own WES reports

---

## PMID 31038729 — 2019

**Citation.** van der Wouden CH, et al. Development of the PGx-Passport: A Panel of Actionable Germline Genetic Variants for Pre-Emptive Pharmacogenetic Testing. Clin Pharmacol Ther. 2019. doi:10.1002/cpt.1489

**Access.** Abstract only (Europe PMC full-text XML not served; PMC6771671)

**Design.** Panel-design / consensus methodology study; no patient cohort

**Cohort / data.** No sequencing cohort. Variant alleles selected systematically using predefined criteria on population frequency, effect on protein functionality, and association with drug response

**Tools (callers, annotators, databases, versions).** Actionable DPWG (Dutch Pharmacogenetics Working Group) guidelines as the selection substrate

**Genes / drugs covered.** 58 germline variant alleles across 14 genes: CYP2B6, CYP2C9, CYP2C19, CYP2D6, CYP3A5, DPYD, F5, HLA-A, HLA-B, NUDT15, SLCO1B1, TPMT, UGT1A1, VKORC1; supports 49 commonly prescribed drugs

**Headline quantitative results.** A standardised 58-allele / 14-gene panel (the PGx-Passport) usable with DPWG guidelines to optimise prescribing for 49 drugs; no accuracy or frequency statistics (not that kind of study)

**Stated limitations.** Not available in abstract; by construction DPWG-specific rather than CPIC-specific, and a 2019 allele set that will have drifted from current PharmVar definitions

**Relevance to our service.** A defensible minimum gene/variant scope for a research-use report and the DPWG counterpart to CPIC; note it includes HLA-A and HLA-B, which short-read pipelines must type with a dedicated HLA caller, not a star-allele caller

---

## PMID 38775021 — 2024

**Citation.** Krulikas LJ, et al. Association of Pharmacogenomic Phenotypes in CYP2D6, CYP2C9, CYP2C19, and CYP3A5 on Polypharmacy in Veterans. Clin Pharmacol Ther. 2024. doi:10.1002/cpt.3297

**Access.** Abstract only (no PMC open access)

**Design.** Retrospective cohort study (US Department of Veterans Affairs PGx program)

**Cohort / data.** Not WES/WGS: patients tested through the VA PGx program (platform, read length, depth not applicable/not stated). N = 15,144 screened, 13,116 met eligibility criteria; polypharmacy defined as >=10 medications

**Tools (callers, annotators, databases, versions).** VA PGx program phenotype assignment; actionable phenotypes defined as poor and ultrarapid metabolisers for CYP2D6, CYP2C9, CYP2C19 and intermediate/normal metabolisers for CYP3A5

**Genes / drugs covered.** CYP2D6, CYP2C9, CYP2C19, CYP3A5

**Headline quantitative results.** No significant association with polypharmacy using all medications, total medication count, or count of phenotype-affected medications. However, among patients with polypharmacy prescribed >=1 PGx-impacted medication, proportions differed across phenotype groups: 2,514/4,949 (51%), 1,349/2,595 (52%), 204/350 (58%), P = 0.03, OR 1.31 (95% CI 1.02-1.67); median PGx-affected medications 0 (IQR 0,0), 0 (IQR 0,0), 1 (IQR 0,1), P < 0.001

**Stated limitations.** Not available in abstract; retrospective single-health-system design and a narrow 4-gene actionable-phenotype definition

**Relevance to our service.** OUTSIDE our sequencing scope, but the cleanest evidence that counting actionable phenotypes only matters once prescriptions are linked - supports making drug-exposure linkage an explicit (optional) feature rather than reporting genotypes alone

---

## PMID 38853370 — 2024

**Citation.** John A, et al. A comprehensive Thai pharmacogenomics database (TPGxD-1): Phenotype prediction and variants identification in 942 whole-genome sequencing data. Clin Transl Sci. 2024. doi:10.1111/cts.13830

**Access.** Abstract only (Europe PMC full-text XML not served; PMC11163017)

**Design.** Population PGx database construction from WGS

**Cohort / data.** WGS; N = 942 (Electricity Generating Authority of Thailand, EGAT cohort); read length not stated in accessed text; depth not stated in accessed text

**Tools (callers, annotators, databases, versions).** Sentieon version 201808.08 implementing the GATK best-practices workflow for variant calling; Golden Helix VarSeq 2.5.0 for VCF annotation; Stargazer v2.0.2 for star-allele analysis

**Genes / drugs covered.** 63 very important pharmacogenes (VIPGx); phenotype prediction for 15; functional prediction for a further 10 (SULT1A1, NAT2, G6PD, SLCO1B1, PTGIS, TPMT among them)

**Headline quantitative results.** 85,566 variants including 13,532 novel; 464 known PGx variants; 275 clinically relevant novel variants. Intermediate metabolisers: CYP2C9 9%, CYP3A5 45.2%, CYP2B6 9.4%, NUDT15 15%, CYP2D6 47%, CYP2C19 43%. Poor metabolisers: CYP3A5 41%, CYP2C19 9.9%. Ultrarapid: CYP1A2 52.7%, CYP2B6 7.6%. Decreased-function alleles: SULT1A1 12%, NAT2 84%, G6PD 12%; SLCO1B1 20% poor function; increased function PTGIS 42%, SLCO1B1 4%, TPMT 5.96%

**Stated limitations.** Authors state explicitly that 'further validation is needed using other computational and genotyping methods' - i.e. no orthogonal confirmation of the novel variants or the star-allele calls

**Relevance to our service.** A fully version-pinned WGS + Stargazer precedent (useful for our pipeline provenance), and a cautionary case: a 63-gene claim with no orthogonal validation is exactly what our validation plan must avoid

---

## PMID 30191366 — 2019

**Citation.** Mostafa S, et al. An analysis of allele, genotype and phenotype frequencies, actionable pharmacogenomic (PGx) variants and phenoconversion in 5408 Australian patients. J Neural Transm (Vienna). 2019. doi:10.1007/s00702-018-1922-0

**Access.** Abstract only (no PMC open access)

**Design.** Retrospective analysis of commercial testing records plus phenoconversion modelling

**Cohort / data.** Not WES/WGS: targeted DNAdose PGx test records from the myDNA proprietary database; N = 5,408 patients; N = 2,509 with listed medications at testing used for phenoconversion analysis

**Tools (callers, annotators, databases, versions).** DNAdose PGx test (targeted genotyping); phenoconversion assessment from concurrent medication lists

**Genes / drugs covered.** CYP2D6, CYP2C19, CYP2C9, VKORC1

**Headline quantitative results.** Allele, genotype and phenotype frequencies correlated with a Caucasian population; ~96% of patients had >=1 actionable PGx variant; phenoconversion predicted a FIVE-FOLD increase in the frequency of poor metabolisers for both CYP2D6 and CYP2C19

**Stated limitations.** Not available in abstract; proprietary commercial database, pan-ethnic but unquantified ancestry mix, 4-gene scope

**Relevance to our service.** OUTSIDE our sequencing scope, but the five-fold phenoconversion effect is the strongest argument for a standing caveat in our report: a genotype-derived phenotype is not the patient's in-vivo phenotype under co-medication

---

## PMID 40247430 — 2025

**Citation.** Bagci B, et al. Pharmacogenomic analysis and clinical annotation of 635 patients. Per Med. 2025. doi:10.1080/17410541.2025.2493606

**Access.** Abstract only (no PMC open access)

**Design.** Cross-sectional clinical cohort sequencing study with variant-level clinical annotation

**Cohort / data.** Targeted NGS panel of 69 pharmacogenes from peripheral-blood genomic DNA; N = 635 patients; platform, read length and depth not stated in accessed text

**Tools (callers, annotators, databases, versions).** 'Next-Generation Sequence analysis and bioinformatic analysis' - specific aligner/caller/annotator and versions not stated in accessed text; PharmGKB used as the clinical annotation reference. No star-allele caller reported

**Genes / drugs covered.** 69 pharmacogenes; most frequently variant genes DPYD, CYP2C19, VKORC1, UGT1A1, RYR1, MTHFR

**Headline quantitative results.** 9,485 variants identified in total; 1,409 distinct variants; only 126 of those 1,409 registered in PharmGKB; of those 126, 26 had a direct clinical annotation linked to drug efficacy or toxicity; those 26 clinically annotated variants occurred in 327 of 635 individuals (51%)

**Stated limitations.** Not available in abstract; critically, no diplotype/star-allele phenotype assignment is reported, and the pipeline is unspecified

**Relevance to our service.** Key CONTRADICTION case: a variant-annotation-only approach yields 51% of individuals 'affected' versus ~99% in star-allele/phenotype studies. The headline actionable-% is an artefact of method, so our reports must define the metric precisely

---

## PMID 41311006 — 2026

**Citation.** Samarasinghe SR, et al. Long-Read Sequencing Enhances Pharmacogenomic Profiling by Resolving Complex Haplotypes, Novel Star Alleles, and Structural Variants. Clin Pharmacol Ther. 2026. doi:10.1002/cpt.70115

**Access.** Abstract only (no PMC open access)

**Design.** Methods comparison / benchmarking of long-read versus short-read PGx profiling

**Cohort / data.** Oxford Nanopore or PacBio long-read data from 100 healthy 1000 Genomes Project individuals plus 159 Genomics England cancer and rare-disease participants, alongside Illumina short-read sequencing data; read length and depth not stated in accessed text

**Tools (callers, annotators, databases, versions).** Not named in abstract (diplotype and phenotype calling tools, versions not stated in accessed text); novel alleles submitted to PharmVar

**Genes / drugs covered.** 20 clinically actionable pharmacogenes; novel alleles in 9 genes including CYP2D6, CYP2B6, CYP2C9, CYP2C19, CYP4F2, SLCO1B1; plus UGT1A1 TA-repeat findings

**Headline quantitative results.** Phasing accuracy >98% (Oxford Nanopore) and 96.5% (PacBio), most genes in a single phased haploblock; variant detection precision, recall and F1 all >0.92; genotype AND phenotype concordance between short- and long-read predictions exceeded 99%; short-read predictions contributed nearly TWICE as much to overall discordant cases as long reads; 19 novel star alleles and 106 novel suballeles identified; 13 ambiguous CYP2D6 structural variants resolved including a potentially novel structure; a homozygous TA repeat (UGT1A1*80+*28) associated with poor metaboliser phenotype identified; 77 genotypes reassigned across 9 genes for 58 of the 100 1000 Genomes subjects

**Stated limitations.** Not available in abstract; the comparison is against short-read calls rather than an orthogonal gold standard for every gene, and tool versions are unstated

**Relevance to our service.** The single most important accuracy citation for us: short-read is >99% concordant with long-read at the headline level, yet contributes 2x the discordance and misses CYP2D6 structural variants and UGT1A1 TA repeats. The 58/100 reassignment rate warns that short-read-derived truth sets drift as allele definitions change

---

## PMID 41524197 — 2025

**Citation.** Pilon MO, et al. Clinically actionable genetic variation in patients with or at high-risk of cardiovascular diseases from the Montreal Heart Institute. Pharmacogenomics. 2025. doi:10.1080/14622416.2025.2609367

**Access.** Abstract only (Europe PMC returned 503 on two attempts; PMC12915869)

**Design.** Cross-sectional prevalence study in a hospital cohort

**Cohort / data.** Not WES/WGS: genotyping with Agena MassARRAY and Illumina Global Screening Array at the MHI Beaulieu-Saucier Pharmacogenomics Center; N = 10,082 participants

**Tools (callers, annotators, databases, versions).** Agena MassARRAY; Illumina Global Screening Array; CPIC gene-drug pair evidence levels (A and B treated as actionable)

**Genes / drugs covered.** 14 genes: ABCG2, CYP2B6, CYP2C9, CYP2C19, CYP2D6, CYP3A5, CYP4F2, DPYD, HLA-A, HLA-B, SLCO1B1, TPMT, UGT1A1, VKORC1

**Headline quantitative results.** Participants had an average of 3.9 genes with actionable variants; 99.7% carried >=1 actionable variant; of 65 CPIC level A or B gene-drug pairs evaluated, 57 involved medications used by at least one participant; nearly 40% of participants had at least one actionable gene-drug pair, i.e. were taking a medication for which they carried an actionable variant

**Stated limitations.** Not available in abstract; array/MassARRAY genotyping cannot detect novel or structural alleles, so actionable counts are a floor; cardiovascular-enriched population

**Relevance to our service.** Best per-person anchors for service sizing: 3.9 actionable genes per person, and ~40% with a LIVE actionable gene-drug pair - the realistic 'useful report' rate versus the ~99% 'carries something' rate

---

## PMID 39334333 — 2024

**Citation.** Ranasinghe P, et al. Frequency of pharmacogenomic variants affecting safety and efficacy of immunomodulators and biologics in a South Asian population from Sri Lanka. Hum Genomics. 2024. doi:10.1186/s40246-024-00674-w

**Access.** Full text (PMC11438298)

**Design.** Retrospective secondary analysis of an existing WES variant database

**Cohort / data.** WES (whole exome sequencing) on Illumina next-generation sequencer platforms, samples accrued January 2015 - December 2023 for rare-disease and inherited-cancer diagnostics; N = 670 Sri Lankans (Sinhalese 82.4%, n = 552); read length and depth not stated in accessed text

**Tools (callers, annotators, databases, versions).** In-house bioinformatics pipeline for variant analysis; variants interpreted per ACMG guidelines; PharmGKB for variant/clinical annotation and evidence levels (1A/1B/2A/2B included); gnomAD for comparator population MAFs (abstract cites PharmGKB, methods cite gnomAD). No star-allele caller

**Genes / drugs covered.** Variant-level: SLC19A1 rs1051266, FCGR3A rs396991, MTHFR rs1801133, ITPA rs1127354, CYP2C9*3 rs1057910, NUDT15*3 rs116855232, CYP2C9*2 rs1799853, TPMT*3C rs1142345, TPMT*3B rs1800460, CYP3A5*6 rs10264272, CYP3A4*18 rs28371759. Drugs: methotrexate, azathioprine, 6-MP, rituximab, tacrolimus, siponimod, peginterferon alfa-2b

**Headline quantitative results.** MAF (95% CI): SLC19A1 rs1051266 63.3% (60.7-65.9); FCGR3A rs396991 35.3% (32.7-37.9); MTHFR rs1801133 12.2% (10.4-13.9); ITPA rs1127354 10.9% (9.2-12.6); CYP2C9*3 9.8% (8.2-11.4); NUDT15*3 8.3% (6.8-9.8); CYP2C9*2 2.5% (1.7-3.4); TPMT*3C 1.9% (1.1-2.6); TPMT*3B 0.2% (0-0.5); CYP3A5*6 0.2% (0-0.4); CYP3A4*18 0.1% (0-0.2). NUDT15 genotypes: 15.1% CT and 0.8% TT

**Stated limitations.** Authors note Sinhalese over-representation (82.4% of the sample vs 74.9% of the national population) with lesser representation of other ethnicities; analysis is variant-level only, with no diplotype or phenotype assignment; data derive from a diagnostic (not population) cohort

**Relevance to our service.** Direct precedent for secondary use of diagnostic WES for PGx, and a reminder that several actionable immunomodulator genes (SLC19A1, FCGR3A, ITPA, MTHFR) sit OUTSIDE the CPIC core gene set that PharmCAT reports

---

## Cross-record reading of the actionable-% figures

Six records report a "% of individuals with at least one actionable result" and they cluster tightly: 100% (43013680, WGS, 16 genes), 99.7% (41524197, array, 14 genes), 99.33% (41847134, WES, 15 genes), 99.2% (35089958, NGS, 8 genes), >99% (38837390, low-pass WGS, 18 genes), ~96% (30191366, panel, 4 genes). The metric saturates above ~99% once roughly 8 or more CPIC genes are included, so it does **not** discriminate between gene-panel sizes, sequencing modalities or callers, and it is not a useful service KPI.

The discriminating numbers are instead:

- **Actionable genes per person:** 3.9 (41524197, 14 genes) and 3.5 (38837390, 18 genes).
- **Actionable phenotype AND an actual exposure to the affected drug:** 24.4% (43013680) and nearly 40% (41524197).
- **One outlier, explained by method:** 51% (40247430) counted only individuals carrying one of 26 *variant-level* clinically annotated variants, with no diplotype or phenotype assignment. The gap between 51% and ~99% is a methodological artefact, not a population difference.
