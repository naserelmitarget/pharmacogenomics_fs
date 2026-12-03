# Pharmacogenomics service feasibility study

Can we offer a pharmacogenomics (PGx) service built on short-read WES/WGS data,
and should Oman? This folder holds the answer, the evidence, and a working
pipeline.

Last updated 2026-12-02.

---

## Start here

| If you want | Read |
|---|---|
| **The five questions answered** | [report/ANSWERS.md](report/ANSWERS.md) |
| **How to install and run it on your VCF** | [report/technical/RUNBOOK.md](report/technical/RUNBOOK.md) |
| **Install and run on gVCF files, step by step** | [report/technical/INSTALL_RUN_GVCF.md](report/technical/INSTALL_RUN_GVCF.md) |
| **A review of your 33 papers** | [report/review/REVIEW.md](report/review/REVIEW.md) |
| The slides | [presentation/PGx_Oman_Feasibility.pptx](presentation/PGx_Oman_Feasibility.pptx) |
| The master data table | [report/actionable/](report/actionable/) |
| What long-read sequencing adds | [report/technical/LONGREAD.md](report/technical/LONGREAD.md) |
| The recommended workflow and its limits | [report/technical/WORKFLOW.md](report/technical/WORKFLOW.md) |
| Why Oman | [report/oman/OMAN_POPULATION.md](report/oman/OMAN_POPULATION.md) |
| Cancer application | [report/cancer/CANCER.md](report/cancer/CANCER.md) |
| Costs | [report/cost/COST.md](report/cost/COST.md) |

## The five questions, in brief

| Question | Answer |
|---|---|
| Which genes and variants are actionable? | **135 gene-drug pairs, 31 genes, 103 drugs** at CPIC level A/B. 95 require a dose change or drug switch. The genuine pharmacogene core is 21 genes; 10 others are Mendelian disease genes where the deliverable is a variant classification, not a phenotype. |
| How do they classify by disease? | **17 areas.** Nervous system leads with 46 pairs, then anaesthesia 14, cardiovascular 12, gastrointestinal 11, oncology 11. Psychiatry and neurology dominate by prescribing volume, which is usually overlooked. |
| What are the drugs and what do they cost? | **103 drugs**, mostly cheap generics. An 8-cycle capecitabine course is about USD 813 at Omani retail; one severe toxicity admission is USD 28,303. Testing pays out of avoided harm, not out of the drug budget. |
| How many are detectable by modality? | Two questions in one. **Can the diplotype be determined:** exome 51 of 135 fully resolved with **35 not callable at all**, short-read genome 54 with none uncallable, long-read genome 114. **Does the decision change:** mostly not. Measured phenotype concordance between short and long reads is above 99%, and only **36 pairs across 4 genes** genuinely change. The real cliff is exome to genome. |
| What would it mean for Oman? | Three of the four highest-consequence genes have **no Middle Eastern frequency data at all**, and a review of 33 population studies found **no Omani study whatsoever**: six Omanis inside one UAE pilot. The nearest Gulf datasets disagree with each other by two to four fold. Consanguinity at 52% of marriages amplifies risk precisely in the genes that matter most. G6PD deficiency affects 27% of Omani men. The national genome programme's 20,000 genomes already contain the answers. |

## The answer, in six lines

1. **It works.** A complete pipeline was built and run on this server. One
   genome goes from sequencing data to a prescribing report in about 80 seconds.
   Run on 99 genomes: 12 of the 21 attemptable genes were cleanly called in at
   least 90% of them, and allele frequencies agreed with CPIC in 38 of 39
   ancestry comparisons. The four hard genes still need outside callers.
2. **The marginal cost is low** when the sequencing already exists. The
   interpretation software is free and open.
3. **The honest scope is about 131 variants**, not the 7,000 a catalogue count
   suggests. Quoting the larger number is the main credibility risk.
4. **Genomes are the product.** Exome data loses nine defining positions and
   makes three genes uncallable, including CYP3A5 where the failure is silent
   and points the wrong way.
5. **Four genes need dedicated callers** that are not yet installed: CYP2D6,
   HLA-A, HLA-B and MT-RNR1.
6. **Oman has a real and specific case.** Three of the four highest-consequence
   genes have no Middle Eastern frequency data at all, and consanguinity
   amplifies risk exactly where the harm is worst.

---

## Your questions, answered

**How many variants have targeted drugs?**
7,037 distinct variants carry at least one curated drug association in ClinPGx,
but most rest on a single study. 290 reach the top two evidence levels; 131 of
those sit in germline genes a blood or saliva sample can address; about 118
survive on exome data. Counts and exact filters in
`deliverables/2026-12-01-pgx-service-feasibility/01-quantification/`.

**How are they distributed between populations?**
Very unevenly. CPIC publishes frequencies across nine population groups,
including "Near Eastern". Computed tables are in `report/population/`. The
headline: CYP3A5 actionable alleles reach 0.88 in the Near Eastern group,
CYP4F2 is 2.9 times the median of other groups, and the evidence behind a
Middle Eastern estimate is 76 times thinner than behind a European one.

**Can they be classified by disease type?**
Yes, and it was done, but with a caveat worth heeding: a single disease label
cannot carry indication, affected organ and claim type at once. The prior
grouping mislabels about 28% of rows, and the fix is three columns rather than
better regular expressions. See
`deliverables/2026-12-01-pgx-service-feasibility/05-biology/grouping_corrections.md`.

**What do the drugs cost?**
167 sourced prices in `report/cost/drug_costs.csv`, of which 41 are genuine
Omani prices taken from the Ministry of Health's registered products list dated
28 October 2026. Plus 60 adverse-event rows in `adr_costs.csv`, 78 economic
evaluations in `cost_effectiveness_studies.csv`, and what they all rest on in
`COST_ADDENDUM.md`.

The headline comparison, in Omani money: a full eight-cycle capecitabine course
costs about USD 813 at the Omani retail ceiling for the cheapest generic, while
one severe toxicity admission in a DPYD carrier cost USD 28,303. One averted
toxicity pays for roughly 35 courses even at the worst Omani price. Testing
cannot pay for itself out of the drug budget, because these are cheap generics.
It pays out of avoided harm. The clearest evidence is prospective:
genotype-guided dosing cut severe toxicity from 73% to 28% and drug-induced
death from 10% to zero.

**What is the technical part?**
`report/technical/WORKFLOW.md`. Short version: genotype the 1,226 known
positions including reference calls, gate on depth and quality, interpret with
a version-pinned PharmCAT release, add dedicated callers for the four genes it
cannot handle, and report what was not assessed as prominently as what was.

**Which tools and databases?**
PharmCAT 3.4.0 for interpretation, pinned by container digest. ClinPGx, CPIC,
PharmVar and gnomAD for reference data. All verified reachable and scripted in
`pgx/download/`.

**Can I make my local version of the database?**
Yes. `pgx/db/build_local_db.py` builds one in 9 seconds: 92 tables, 1.1 million
rows, 70 MB, as a single DuckDB file with no server to administer. Worked
queries in `pgx/db/queries.sql`. A PostgreSQL schema for the multi-user,
audited case already exists in
`deliverables/2026-12-01-pgx-service-feasibility/03-local-db/schema.sql`.

**Do we need to crawl these databases?**
No. Every source has a documented bulk download or public API, all verified
working from this host. Crawling would be slower, more fragile, and in
ClinPGx's case contrary to its robots directives. Details in
`report/technical/WORKFLOW.md` section 9.

---

## What is in this folder

```
README.md                  this file
STATUS.md                  build state and environment facts
pgx/                       the service: environment, downloads, pipeline, database, analysis
report/
  technical/WORKFLOW.md    the recommended workflow and what was verified
  population/              allele frequencies by population group, priority tiers
  oman/                    the Omani population case, with sourced local data
  cancer/                  oncology application and the build order
  cost/                    drug costs and economics
presentation/              the deck, its charts, and the scripts that build them
work/
  clinpgx/  refs/          downloaded reference data
  pgx.duckdb               the local database
  out/                     per-sample results
deliverables/2026-12-01-pgx-service-feasibility/
                           the earlier study: quantification, evidence, local DB,
                           technical constraints, biology review, market view
ClinPGX/ PharmCAT/ PGxDB/ paper/
                           your original downloads, untouched
```

---

## Reproducing everything

```bash
cd /home/NASER/PHARMACOGENOMICS

bash pgx/env/00_create_env.sh && bash pgx/env/01_pull_containers.sh
bash pgx/env/02_check_toolchain.sh

bash pgx/download/00_download_all.sh

./pgx/envs/pgx/bin/python pgx/db/build_local_db.py --out work/pgx.duckdb
./pgx/envs/pgx/bin/python pgx/analysis/population_frequencies.py \
    --cpic-dir work/refs/cpic --outdir report/population
./pgx/envs/pgx/bin/python pgx/analysis/crosscheck_sources.py \
    --cpic-burden report/population/gene_burden_by_population.csv \
    --gnomad report/oman/gnomad_mid_frequencies.csv \
    --gaps report/population/focus_group_data_gaps.csv \
    --outdir report/population

./pgx/envs/pgx/bin/python presentation/src/make_charts.py
./pgx/envs/pgx/bin/python presentation/src/build_deck.py
```

---

## One caution worth reading before the business case

The largest outcome study in this literature, 486,956 people with linked
records, is more cautionary than the field's usual framing. Relative risks are
real but modest: 85.9% of CYP2C19 loss-of-function carriers tolerated
clopidogrel without an event, over 98% of statin users flagged as high risk had
no adverse event, and TPMT showed no significant effect at all in that cohort.

That does not undercut the strongest cases. The fluoropyrimidine evidence is
prospective and the effect is large. But it does mean the case should be led
with the genes where harm is severe and evidence is prospective, rather than
sold as population-wide screening. Detail in
[report/review/REVIEW.md](report/review/REVIEW.md) section 4.

## Known gaps

- **CYP2D6, HLA-A, HLA-B and MT-RNR1 callers** are not installed. Until they
  are, those genes must be reported as not assessed. HLA-B carries two of the
  highest-consequence associations in the field, so this is a priority.
- **No local validation** against reference materials has been run, so there
  are no per-gene call rates or concordance figures for your own data.
- **A cohort run** across the 99 available 1000 Genomes samples was prepared
  but not executed; the permission system declined it. The manifest and batch
  runner are ready.
- **Clinical report wording** needs review by a pharmacist or clinical
  geneticist before any result reaches a prescriber.
- **Oman drug prices could not be obtained.** The 101 prices in
  `report/cost/drug_costs.csv` are US and UK figures, and Oman procures
  centrally through tender, so they are upper bounds and the wrong country.
  Getting real Omani figures needs the Ministry of Health tender schedule.
- **No Gulf or Omani cost per adverse-event admission exists** for any of the
  nine events costed. Harm costs therefore rest on Western figures that
  transfer badly: the same severe cutaneous reaction costs USD 1,004 in Gabon
  and USD 102,243 in the United States. The nearest Omani anchor is a hospital
  bed-day at OMR 71, about USD 185. Sanity-check every imported event cost
  against it.
- **Omani drug prices are retail ceilings, not tender prices.** Oman procures
  centrally and through GCC group purchasing and does not publish those tender
  prices, so every Omani figure is an upper bound on what the Ministry pays.
  The gap is large: Omani retail clopidogrel is about 29 times the NHS hospital
  procurement price.
- **Five molecules have no Omani price at all:** fluorouracil, irinotecan,
  rasburicase, oral tacrolimus and single-agent abacavir. This is structural,
  since a retail list excludes hospital-only tender-procured drugs. The drugs
  carrying the highest pharmacogenomic harm cost are exactly the ones Oman does
  not price publicly.
- **No Oman-specific treatment utilisation rate exists** for chemotherapy,
  endocrine therapy or fluoropyrimidines. Every patient count in the cancer
  chapter applies international benchmarks to Omani incidence, so they are
  ceilings rather than actuals. A pharmacy dispensing extract from the Sultan
  Qaboos Comprehensive Cancer Care and Research Centre would replace about half
  of those estimates with real numbers, and is the cheapest high-value next
  step available.
- **Scope decision outstanding.** Oman's cancer incidence is 4,076 cases a year
  across all residents but 2,318 among Omani nationals. Whether the service
  covers expatriates moves every patient number by nearly a factor of two, and
  that is a policy decision, not an analytical one.

---

## Licence and use

Research use. ClinPGx data is CC BY-SA 4.0: attribution required, changes must
be stated, and it may not be sold. PharmCAT is MPL-2.0. Nothing here is a
clinical diagnostic claim, and no result should reach a prescriber without the
validation described above.
