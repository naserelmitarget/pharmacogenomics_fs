# Oncology pharmacogenomics for an Omani service

Oncology chapter of the PGx service feasibility study. Date 2026-12-02.

**Companion data (already final; read, not rewritten by this chapter)**
- `oncology_pgx_pairs.csv` — 38 gene–drug pairs with guideline level, specimen type and WGS/WES callability.
- `cancer_incidence_oman.csv` — 106 rows, GLOBOCAN 2024 (all residents) and Oman National Cancer Registry 2021 (Omani nationals).
- `tumour_normal_design.md` — the technical design note that this chapter refers to.

**Tags.** `[sourced]` = a PMID or URL is given. `[med]` = standard clinical pharmacology or oncology practice that I did not verify against a source in this session. `[guess]` = my assumption, stated so it can be replaced with a local number.

---

## 0. The distinction this whole chapter rests on

Germline pharmacogenomics asks *how will this patient handle this drug*. It is answered from inherited DNA in blood or saliva, it is stable for life, and it is a **toxicity-avoidance** test. Somatic tumour profiling asks *which drug should this tumour receive*. It is answered from tumour tissue or plasma ctDNA, it changes as the tumour evolves, and it is an **efficacy-selection** test.

They share the word "oncology genomics" and almost nothing else. The prior biology review found that **211 of 435 FDA Testing-Required/Recommended/Actionable gene–drug pairs are "Cancer Genome" labels** — tumour tests, not germline PGx — and that of 290 ClinPGx level 1A/1B entities only **131 sit in the 17 core germline ADME genes** a short-read germline pipeline can address (`05-biology/BIOLOGY.md` §2.1–2.2). A germline blood sample will correctly report *EGFR* p.L858R as absent; that statement is true, irrelevant, and actively misleading on a report.

Everything below is germline unless the row in `oncology_pgx_pairs.csv` says `SOMATIC TUMOUR`.

---

## 1. The germline oncology PGx core

| Gene (drug) | Actionable alleles | Guideline position and evidence | Clinical action |
|---|---|---|---|
| **DPYD** (5-FU, capecitabine, tegafur) | `*2A` rs3918290; `*13` rs55886062; c.2846A>T rs67376798; HapB3 rs75017182 / exonic proxy rs56038477 | **Strongest in oncology.** CPIC A (PMID 29152729), ClinPGx 1A; FDA **Testing Required**; EMA **Testing Recommended** ([EMA 2020](https://www.ema.europa.eu/en/news/ema-recommendations-dpd-testing-prior-treatment-fluorouracil-capecitabine-tegafur-flucytosine)); DPWG, RNPGx, AIOM; prospective safety data in §5 | AS 0 → avoid. AS 0.5 → avoid or strongly reduce + early TDM. AS 1–1.5 → 50 % start. CPIC Jul-2026: het HapB3 = AS 1.75 → 75 % in cycle 1 |
| **UGT1A1** (irinotecan, sacituzumab govitecan) | `*28` TA7 rs3064744; `*6` rs4148323; `*80` rs887829 | ClinPGx 1A (neutropenia); **no CPIC guideline** — DPWG, RNPGx, AIOM; FDA Testing Recommended. Dose-conditional: OR 3.22 at medium dose, 27.8 at high dose, 1.80 (NS) at 100–125 mg/m² (PMID 17728214) | DPWG: `*28/*28` → start irinotecan at 70 %, escalate on neutrophil count |
| **TPMT** (mercaptopurine, thioguanine, azathioprine) | `*2`, `*3A`, `*3B`, `*3C`, `*9` | CPIC A (PMID 30447069), ClinPGx 1A; FDA Testing Recommended. Decades of paediatric-ALL data | IM → reduced start. PM → ~10-fold reduction or alternative |
| **NUDT15** (same drugs) | `*2`, `*3` rs116855232, `*4`–`*6`, `*9` | CPIC A, same guideline; ClinPGx 1A; FDA Testing Recommended. All defining positions exonic | IM → reduced dose. PM → e.g. 10 mg/m²/day |
| **CYP2D6** (tamoxifen) | `*3`,`*4`,`*5`,`*6`,`*10`,`*17`,`*29`,`*36`,`*41`, duplications | CPIC A (PMID 29385237), ClinPGx 1A; DPWG, CPNDS; **FDA Informative only — the label does not require testing.** The clinical literature is contested and the FDA has not moved: **weakest guideline footing of the core** | PM → aromatase inhibitor (± OFS). IM → consider the PM recommendation, or tamoxifen 40 mg/day. Avoid strong CYP2D6 inhibitors |
| **G6PD** (rasburicase) | Mediterranean c.563C>T rs5030868; A− (202A/376G); Chatham; Aures | CPIC A (PMID 36049896), ClinPGx 1A; FDA **Testing Required**; US label **Boxed Warning**. X-linked — see §3 for why the enzyme assay remains the reference standard | Deficient → **contraindicated**. Variable/indeterminate → enzyme assay before dosing |
| **MT-RNR1** (aminoglycosides, supportive care) | m.1555A>G, m.1095T>C, m.1494C>T | CPIC A (PMID 34032273), ClinPGx 1A; FDA Actionable. The deafness is permanent | Avoid unless the infection is life-threatening with no alternative; counsel, monitor audiology |
| **HLA-B\*58:01** (allopurinol, TLS prophylaxis) | `*58:01` | CPIC A (PMID 26094938), ClinPGx 1A; FDA Testing Recommended | Carrier → febuxostat or rasburicase instead (SJS/TEN, DRESS risk) |

Also in `oncology_pgx_pairs.csv` but **not** in this core: CYP3A5/tacrolimus (level A but intronic-defined, §3), CYP2C19/voriconazole and CYP2D6/ondansetron (supportive care); HLA-B\*57:01/pazopanib, HLA-DQA1/lapatinib and UGT1A1/nilotinib (level 3, informative only); the SLC28A3/RARG/UGT1A6 anthracycline set (CPNDS-only, levels 2B–4, not in PharmCAT); and MTHFR c.677C>T/methotrexate, included as a deliberate **negative control** — DPWG concluded it is not a gene–drug interaction, and it is marketed anyway.

---

## 2. Mapping Oman's cancers onto these drugs

**Denominator warning.** GLOBOCAN 2024 gives 4,076 new cases/yr for all residents of Oman; the Oman NCR 2021 gives 2,318 for Omani nationals — **56.9 % of the GLOBOCAN total**. Whether expatriate residents are in scope changes every number below by nearly a factor of two, and that is a procurement decision, not an epidemiological one. I use the GLOBOCAN all-resident figures and flag where only national-registry data exist. `[sourced: cancer_incidence_oman.csv; GLOBOCAN 2024 Oman factsheet, https://gco.iarc.who.int/today]`

### 2.1 Fluoropyrimidines (5-FU, capecitabine, S-1)

Method: incidence × an evidence-based optimal chemotherapy utilisation rate × the fluoropyrimidine share of regimens used at that site.

| Site | Cases/yr | Chemo-indicated rate | FP share | FP patients/yr |
|---|---|---|---|---|
| Colorectum | 492 | 55 % colon (PMID 19527926) – 64 % rectal (PMID 21859561) | ~100 % `[med]` | **271–315** |
| Stomach | 169 | 83 % (PMID 25883645) | ~100 % `[med]` | **140** |
| Pancreas | 74 | 35 % (PMID 25883645) | 50–100 % `[guess]` | 13–26 |
| Oesophagus | 16 (Omani nationals only) | 79 % (PMID 25883645) | ~100 % `[med]` | 13 |
| Breast | 589 | — | 5–15 % ever receive capecitabine `[guess]` | 29–88 |
| Lip / oral cavity | 93 | — | 10–25 % `[guess]` | 9–23 |
| **Total** | | | | **≈ 475–605** |

The colorectal + gastric core, **411–455 patients/yr**, rests entirely on published benchmark rates; the rest is a labelled guess that a pharmacy dispensing extract from the Sultan Qaboos Comprehensive Cancer Care and Research Centre would settle in an afternoon. **I could not source an Oman-specific fluoropyrimidine treatment rate and did not invent one.** These are benchmarks of what *should* be given; real-world utilisation runs below benchmark in most reported settings, so treat them as ceilings.

Applying European DPYD allele frequencies (CPIC summed actionable allele frequency 0.0364; `population/oman_priority.csv`) under a two-allele Hardy–Weinberg model:

- **Intermediate metabolisers: 33–42/yr**, who should start at 50–75 % dose. Cross-check: Henricks found 85/1,103 (7.7 %) heterozygous carriers (PMID 30348537) → 37–47. Consistent.
- **Poor metabolisers: 0.6–0.8/yr** — **roughly one patient every 15 to 19 months** receives a full-dose fluoropyrimidine with near-absent DPD activity.

That second number is the clinical case for the programme. It is also, as §4 explains, computed from the wrong population.

### 2.2 Irinotecan

FOLFIRI/FOLFIRINOX (colorectal, pancreatic), second-line gastric, some SCLC protocols.

- Stage IV colorectal: MENA registries report 26–45 % of known-stage CRC as stage IV, Oman's distant-metastatic proportion lower than other MENA registries but higher than Europe or the US, with the region's lowest unknown-stage fraction at 14 % (PMID 38456478). Taking 25–35 % of 492 = 123–172 stage IV, of whom 60–80 % see irinotecan at some line `[guess]` → 74–138.
- Plus relapsed stage II/III CRC 15–30, second-line gastric 15–30, FOLFIRINOX in pancreas ~13, SCLC 0–10 (all `[guess]`). **Total ≈ 120–220/yr.**

CPIC *does* hold Near Eastern data here (summed reduced-function allele frequency 0.320, n = 866) → 10.2 % poor metabolisers under HWE → **12–23 patients/yr**. But the Hoskins dose-dependence applies (PMID 17728214): real at the ~180 mg/m² of FOLFIRI, not significant at 100–125 mg/m². The test is worth less than the carrier count suggests.

### 2.3 Thiopurines

ALL maintenance dominates. Oman NCR 2021 records **18 lymphoid leukaemias/yr in children 0–14** (Omani nationals) plus 13 childhood AML; GLOBOCAN gives 210 leukaemias/yr across all ages and residents. Adult ALL and expatriate children are not separable from either table. Plausible thiopurine starts: **25–60/yr** `[guess]`, each committing the patient to ~2 years of daily mercaptopurine `[med]`.

- TPMT (CPIC Near Eastern actionable frequency 0.0344): **1.7–4.0 intermediate metabolisers/yr**; one poor metaboliser every 14–34 years.
- NUDT15: **no Near Eastern CPIC data at all.** The only Arab frequency I could find is Jordanian, `*3` at 0.6 % (95 % CI 0–2 %, n = 85; PMID 30909691) — spanning 0.3 to 2.4 carriers/yr in Oman. A Lebanese/Kurdish ALL cohort called both genes' variants "uncommon", but its single NUDT15 heterozygote tolerated only 33 % of planned dose (PMID 31507415, PMID 27577869).

Low volume, high per-patient consequence, **both genes fully exome-callable** — the cheapest clinically serious addition in this chapter.

### 2.4 Tamoxifen

Breast cancer, 589 cases/yr. Optimal endocrine therapy utilisation in invasive breast cancer is **67 %** (PMID 20223666) → ~395 patients/yr indicated for endocrine therapy. The tamoxifen share turns on menopausal status and I could not source an Omani age-at-diagnosis distribution; at 30–60 % `[guess]`, **118–237 tamoxifen patients/yr**.

CPIC's Near Eastern CYP2D6 summed reduced/no-function allele frequency is 0.483 (n = 3,254), placing roughly a quarter of patients in some reduced-function class. The split between IM (consider the PM recommendation) and PM (switch to an AI) cannot be read off a summed frequency; it needs a real diplotype with copy number, which is what short reads cannot give (§3).

### 2.5 Rasburicase and G6PD

Tumour-lysis-risk malignancies: NHL 278 + leukaemia 210 + Hodgkin 128 = 616/yr, plus bulky solid tumours. Taking 20–40 % of the NHL + leukaemia pool as high or intermediate TLS risk `[guess]` → **98–195 rasburicase candidates/yr**.

Oman's G6PD deficiency prevalence is **25 % in males and 10 % in females** (community survey, 6,342 Omani children under five; PMID 12934793). A 2023 molecular series of 145 deficient Omanis found **Mediterranean c.563C>T in 89.0 %**, A− 5.5 %, Chatham 2.1 % (Oman Med J 2023;38(5):e552, PMID 38225994); neonatal screening of 3,679 newborns found 21.0 % with complete or partial deficiency (Oman Med J 2023;38(4):e524, PMID 37724319).

Blended across a roughly even sex mix: **18–36 patients/yr** in whom rasburicase is formally contraindicated. That is more actionable patients per year than DPYD — and §5 explains why it is still not first for a *sequencing* service.

---

## 3. What short-read WES/WGS can and cannot deliver, per gene

The direction of harm matters more than the error rate. PharmCAT sets undocumented variants at defining positions to **reference** (not "no call") for CACNA1S, DPYD, G6PD, NUDT15, RYR1 and TPMT (`04-technical/TECHNICAL.md` §1.3). So in exactly the genes where the failure mode is severe toxicity, **"normal metaboliser" means "no known no-function allele was detected", not "both alleles were shown to be normal"**. That sentence belongs verbatim on every DPYD and TPMT report.

| Gene | WGS 30× | WES | The specific hazard |
|---|---|---|---|
| **DPYD** | Yes; HapB3 from intronic rs75017182 | **Partial.** rs75017182 is 5.9 kb from an exon and is lost; PharmCAT falls back to exonic proxy rs56038477 with a warning | **A false "normal metaboliser" call can kill a patient on full-dose 5-FU.** Run exome without wiring the proxy through, or suppress the warning, and a HapB3 heterozygote reads as AS 2.0 and receives 100 % dose. Unphased DPYD gets no diplotype; phenotype comes from the two lowest-function variants |
| **UGT1A1** | **Partial.** `*28` is a TA-repeat indel short reads size unreliably; `*80` is 346 bp upstream | **No.** `*80` lost, `*28` at the capture edge; only `*6` is reliably exonic | Mis-sizing TA6/TA7 flips a `*28/*28` homozygote to heterozygote — a missed dose reduction, serious but not fatal |
| **TPMT** | Yes, with a phase caveat | Yes, same caveat | **Phase trap:** rs1800460 + rs1142345 het is either `*1/*3A` (one no-function allele) or `*3B/*3C` (two), ~8 kb apart and beyond read-backed phasing. List candidate diplotypes, assign **no** phenotype |
| **NUDT15** | Yes | **Yes — exome performs as well as genome** | None specific to modality |
| **CYP2D6** | Only via a copy-number-aware outside caller (Cyrius and/or StellarPGx), two callers, consensus | **No. Do not offer.** PharmCAT strongly discourages it; StellarPGx on GeT-RM WES gave no-calls or wrong copy number in **6 of 6** samples | Needs CYP2D7/CYP2D8 paralogue resolution and `*5` deletion / duplication detection; the ultrarapid group is the one short reads call worst |
| **G6PD** | Yes | Yes | **Males must be called haploid from genetic sex.** Heterozygous females are red-cell mosaics — genotype predicts activity in neither direction |
| **MT-RNR1** | Yes, with a heteroplasmy-aware chrM caller, stated LoD, NUMT-aware mapping | **Kit-dependent.** Most exome kits do not target chrM; incidental coverage is common but must be **verified per kit** | A heteroplasmic m.1555A>G below the LoD reads as wild type, and a child keeps their gentamicin dose |
| **HLA-B** | OptiType (outside call) | OptiType; on 203 1000G exomes it misassigned 3, all with low HLA read counts | A false-negative `*58:01` is the worst single result this service can produce, and **no per-allele WES/WGS benchmark for it was retrievable** |
| **CYP3A5** (tacrolimus) | Yes | **No.** rs776746 is 237 bp into intron 3 | Sharpest false-reassurance geometry in the panel: the **reference sequence is the functional allele**, so a defaulted no-call states the minority phenotype as fact |
| **CYP2C19** (voriconazole) | Yes | Partial — `*17` (781 bp upstream) is lost | Report "`*17` not assessed"; never a silent normal-metaboliser call |

Two non-negotiable pipeline rules follow: **`--absent-to-ref` / `--missing-to-ref` must never be used** (they delete the one surviving safety signal), and any gene with a missing phenotype-determining position is printed as **"not assessed" with the diplotype string suppressed**, never with a footnote.

---

## 4. The Oman-specific argument: three genes, no data

`population/focus_group_data_gaps.csv` is the single most important file in this study:

| Gene | CPIC Near Eastern status | Highest elsewhere |
|---|---|---|
| **DPYD** | **no frequency data for this group in CPIC** | European 0.0364 |
| **G6PD** | **no frequency data for this group in CPIC** | African American/Afro-Caribbean 0.1247 |
| **NUDT15** | **no frequency data for this group in CPIC** | East Asian 0.1213 |

These are the three highest-consequence oncology PGx genes — a missed call means death, acute haemolysis, or prolonged marrow aplasia in a curable childhood cancer — and CPIC holds no Near Eastern frequency for any of them. Every patient-count in §2 that used a frequency used a *borrowed* one. (Even where CPIC does hold Near Eastern data, that group is a pooled Middle Eastern construct, not Omani.)

**Why borrowing is unsafe, concretely:**

1. **The direction of error is unknown, not conservative.** If Oman's true reduced-function DPYD burden is higher than Europe's, the service under-detects and patients die at full dose. If it is lower, the service over-reduces doses and compromises cure rates in curable colorectal cancer. There is no safe side to err on.

2. **Oman already has a worked example where borrowing fails.** The local G6PD picture matches no CPIC reference group: 25 % of males deficient, **89 % of deficient alleles Mediterranean c.563C>T** (PMID 12934793, PMID 38225994). A variant list weighted to African A− — the haplotype driving the highest CPIC frequency on record — would under-call Omani deficiency badly. The same mechanism applies to DPYD and NUDT15; we simply cannot see it yet.

3. **The four-variant DPYD panel has unmeasured sensitivity outside Europe,** where it was derived. The one exome study of Arab cancer patients I could find — 220 unselected Arab women with breast cancer, DPYD and CYP2D6 profiled from WES — found **13 (5.9 %) with clinically actionable results and 56 (25.5 %) carrying an allele of unknown functional impact** (PMID 37222147): the unknown bin more than four times the actionable bin. Where a quarter of patients carry an uncharacterised allele in one of two genes, "panel-negative" and "DPD-normal" are not the same sentence.

4. **Consanguinity makes Hardy–Weinberg a floor, not an estimate.** 24.1 % of Omani marriages are first-cousin and 11.8 % second-cousin, mean inbreeding coefficient ~0.020 (PMID 10834296). Homozygotes and compound heterozygotes — the DPYD poor metabolisers, the G6PD-deficient homozygous females — are systematically underestimated by the model used in §2. "One poor metaboliser every 15–19 months" is a lower bound.

5. **Caller accuracy itself varies by ancestry,** not only allele frequency (`05-biology/BIOLOGY.md` §4.2): divergent haplotypes align worse against GRCh38, lose depth and fail the DP/GQ gate preferentially, so no-call rates are ancestry-stratified and a pooled concordance figure is not a performance claim for Omani patients.

**Operational consequence.** Local frequency generation is not a research add-on; it is part of implementing the service, as `oman_priority.csv` states for all three genes. A first cohort of a few hundred unselected Omani samples, reported as allele frequencies with confidence intervals and submitted to CPIC, would convert the largest uncertainty in this chapter into data — and be the service's most defensible scientific claim.

---

## 5. The oncology priority list for Oman

The brief asks me to **test**, not assume, that DPYD is first. The honest test is patients/yr × consequence × guideline strength × **marginal value over the incumbent test** × callability. On raw patient count DPYD does *not* win: G6PD yields 18–36 actionable patients/yr against DPYD's 33–42 IM plus ~0.7 PM, and G6PD's harm (acute haemolysis under a boxed warning) is as severe. DPYD still ranks first, on the fourth factor.

**1. DPYD before every fluoropyrimidine.** Largest exposed population (≈ 475–605/yr, of which 411–455 is firmly sourced); the only oncology PGx gene with FDA Testing **Required** *and* an EMA pre-treatment recommendation; a 73 % → 28 % reduction in severe toxicity and 10 % → 0 % in drug-induced death in prospective use (PMID 26573078); cost-saving (PMID 30544060); callable on WGS; and — decisively — **no incumbent test in Oman**, so the drug is given at full dose by default. One Omani patient every 15–19 months is receiving a potentially lethal dose with nothing standing between them and it.

**2. G6PD before rasburicase — as a flag, not a result.** Highest actionable frequency in the chapter, a boxed warning, CPIC level A. It ranks second only because **Oman already runs a better test**: the quantitative enzyme assay, already deployed in neonatal screening (PMID 37724319). For heterozygous females the genotype is not merely redundant but *inferior* to the assay. The right product is a genotype that **triggers** the assay — reliable in hemizygous males, explicitly indeterminate in females — never a standalone "G6PD normal".

**3. TPMT + NUDT15 before every thiopurine.** Only 25–60 starts/yr, but mostly children with a curable disease, the toxicity is prolonged myelosuppression and treatment interruption, both genes are **fully exome-callable**, and NUDT15 is one of the three genes with no Near Eastern data. Cheapest serious addition on the list. Report the TPMT phase trap honestly.

**4. UGT1A1 before irinotecan.** 120–220 patients/yr, 12–23 expected poor metabolisers from *actual* Near Eastern CPIC data. Fourth, not second, because: no CPIC guideline (DPWG only); the action is a 30 % dose reduction, not avoidance; the effect is dose-conditional (PMID 17728214); and `*28` is a TA repeat short reads size unreliably and WES cannot deliver at all. Offer on WGS with an explicit repeat-sizing limitation, or offer `*6` only and say so.

**5. MT-RNR1 before aminoglycosides in paediatric oncology.** Very low frequency (CPIC Near Eastern 0.0014) but the harm is permanent deafness in a child cured of leukaemia. Needs a heteroplasmy-aware chrM caller with a published LoD, and per-kit verification of chrM coverage on WES.

**6. HLA-B\*58:01 before allopurinol for TLS prophylaxis.** Level A, severe cutaneous reactions, and a drug oncology scopes routinely overlook because it is classed as an antigout agent. **Gated behind local per-allele validation** (§3).

**7. CYP2D6 / tamoxifen — WGS only, two callers, consensus, or not at all.** Second-largest eligible group (118–237/yr) but ranked seventh: FDA Informative only, contested literature, and the worst callability score in the panel (1/5 on WGS in `oman_priority.csv`). A CYP2D6 phenotype from exome data would be the clearest technical error this service could make.

**8. Everything else: not offered.** CYP3A5/tacrolimus and CYP2C19/voriconazole are supportive-care additions if an HSCT programme exists, CYP3A5 on WGS only. The anthracycline panel, TYMS, MTHFR and all level-3 pairs stay out.

---

## 6. What must not be sold

1. **Somatic markers from a germline sample.** EGFR, KRAS, BRAF, ERBB2, PIK3CA, ESR1, IDH2, ABL1 for targeted-therapy selection. Different specimen, different biology, different test; "not detected" from blood DNA is technically true and clinically misleading. See `tumour_normal_design.md`.
2. **TMB from exome data without a validated matched-normal pipeline.** A tumour-only exome cannot separate somatic mutations from the patient's own rare germline variation, and the residual germline contamination is ancestry-dependent — it inflates most in exactly the under-represented populations this service exists to serve. TMB also needs a documented calibration before any threshold is quoted.
3. **Polygenic risk scores**, for cancer risk or drug response. Almost entirely European-derived, transferability to Middle Eastern populations unestablished, and nothing in `oncology_pgx_pairs.csv` supports them.
4. **Anything at ClinPGx level 3 or 4.** Removes UGT1A1/nilotinib and /pazopanib, HLA-B\*57:01/pazopanib, HLA-DQA1/lapatinib, G6PD/methylene blue (level 3 despite a level-A guideline), TPMT/cisplatin ototoxicity (a known credibility error — it did not replicate), RARG and UGT1A6, TYMS, and the SLCO1B1/ABCB1/SLC19A1 methotrexate set.
5. **MTHFR c.677C>T for methotrexate dosing.** DPWG concluded explicitly that this is *not* a gene–drug interaction. Selling it signals a panel assembled from marketing material rather than guidelines.
6. **"BRCA1/BRCA2 as pharmacogenomics."** Germline, callable, and genuinely determining of PARP-inhibitor eligibility — but hereditary cancer predisposition, requiring ACMG/AMP classification, a clinical geneticist, counselling and a cascade pathway, not a PGx report template. Separate report, separate governance (`tumour_normal_design.md` §5).
7. **Any implicit normality from absent data** — a metaboliser phenotype, activity score or drug row for a gene with a missing phenotype-determining position.
8. **"Validated"** without held-out truth-set data, a printed PharmCAT/PharmVar data version, and per-ancestry stratified performance.

---

## 7. What I could not verify

- **No Oman-specific chemotherapy or endocrine-therapy utilisation rate exists in any source I could reach.** Every count in §2 applies Australian/international benchmark rates (PMIDs 19527926, 21859561, 25883645, 20223666) to Omani incidence.
- **The colon:rectum split is not in `cancer_incidence_oman.csv`,** so the colorectal figure is a 55–64 % range, not a weighted point estimate.
- **The tamoxifen-versus-AI split for Oman is unsourced** (`[guess]` 30–60 %); it turns on the premenopausal fraction, which I could not obtain.
- **Fluoropyrimidine share of breast, head-and-neck and pancreatic regimens is `[guess]`** throughout.
- **DPYD, G6PD and NUDT15 allele frequencies for Oman do not exist.** Every frequency-derived count is borrowed.
- **Adult ALL incidence is not separable** from leukaemia totals in either registry, so the thiopurine denominator is a range.
- **No per-allele WES/WGS sensitivity benchmark for HLA-B\*58:01** was retrievable — a material gap on the critical path.
