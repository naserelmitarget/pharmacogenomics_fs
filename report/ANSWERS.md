# Five questions, answered

Written 2026-12-02. Every number here comes from a file in this repository and
is reproducible by re-running the script named beside it. Where a figure rests
on an assumption, the assumption is stated next to it.

Companion documents:
- `report/review/REVIEW.md` — a review of the 33 papers in `paper/`, with 297
  individually sourced frequency extractions in `frequency_findings.csv`
- `report/technical/RUNBOOK.md` — how to install and run this on your own VCF
- `report/technical/LONGREAD.md` — what long-read sequencing adds, with benchmarks

---

## 1. Which genes and variants have an actionable, dosable drug target?

**135 gene-drug pairs, across 31 genes and 103 drugs**, where CPIC has judged
the evidence sufficient to change prescribing and has published a
recommendation. 96 of those are CPIC level A, the highest tier.

In **95 of the 135 pairs the required action is a dose change or switching
drug**. The remainder are reassurance that standard dosing applies, or advice
to monitor more closely.

Source: `report/actionable/actionable_gene_drug.csv`, built by
`pgx/analysis/build_actionable_table.py` from the CPIC database.

### What "actionable" excludes, and why the number is not larger

ClinPGx catalogues 7,037 variants with some curated drug association. That
number should never be used to describe a service. Most of those associations
rest on a single candidate-gene study. The filter applied here is CPIC level A,
A/B or B, which means a guideline body reviewed the evidence and wrote a
prescribing recommendation.

The honest chain, each step verifiable:

| Count | What it is |
|---|---|
| 7,037 | ClinPGx variants with any curated drug association, all evidence levels |
| 290 | entities reaching ClinPGx evidence level 1A or 1B |
| 135 | CPIC level A/B gene-drug pairs with a published recommendation |
| 95 | of those where the action is a dose change or drug avoidance |

### The 31 genes are not one kind of thing

This distinction matters more than the headline count, because only some of
these yield a metaboliser phenotype a prescriber can act on directly.

| Gene class | n | Genes |
|---|---|---|
| Mendelian disease gene: the deliverable is a variant classification, not a phenotype | 10 | ABL2, ASL, ASS1, CPS1, GBA, HPRT1, NAGS, OTC, POLG, SCN1A |
| ADME/response gene, straightforward to call | 8 | ABCG2, CACNA1S, CYP2C9, CYP4F2, G6PD, NUDT15, RYR1, SLCO1B1 |
| ADME/response gene, fragile on exome data | 6 | CFTR, CYP2C19, CYP3A5, DPYD, UGT1A1, VKORC1 |
| Needs a dedicated caller, not a variant caller | 4 | CYP2D6, HLA-A, HLA-B, MT-RNR1 |
| ADME/response gene, phase-sensitive | 3 | CYP2B6, NAT2, TPMT |

The ten Mendelian genes are mostly urea-cycle and mitochondrial disorders where
valproate is hazardous, plus Gaucher disease and eliglustat. They are ordinary
coding genes and easy to sequence. The hard part is deciding whether a variant
is pathogenic, which is a different problem from calling a star allele.

So the genuine pharmacogene core is **21 genes**: 17 ADME and drug-response
genes plus the four that need dedicated callers.

### The alleles

Across these genes CPIC catalogues 1,376 named alleles, of which **289 carry
reduced or absent function** and therefore drive a phenotype. Per-gene detail
in `report/actionable/alleles_by_gene.csv`.

---

## 2. How do they classify into disease categories?

| Disease area | Pairs | Genes | Drugs | Level A |
|---|---|---|---|---|
| Nervous system | 46 | 14 | 31 | 19 |
| Anaesthesia (malignant hyperthermia risk) | 14 | 2 | 7 | 14 |
| Cardiovascular | 12 | 6 | 10 | 11 |
| Gastrointestinal and metabolism | 11 | 4 | 11 | 9 |
| Oncology and immunomodulation | 11 | 7 | 9 | 9 |
| Infection, systemic | 9 | 5 | 9 | 9 |
| Musculoskeletal and analgesia (NSAIDs) | 7 | 1 | 7 | 7 |
| Blood and clotting | 6 | 3 | 3 | 3 |
| Nervous system (severe skin reaction risk) | 4 | 3 | 2 | 3 |
| Respiratory | 3 | 2 | 3 | 2 |
| Immunosuppression and autoimmune | 2 | 2 | 1 | 2 |
| Infection (haemolysis risk) | 2 | 1 | 2 | 2 |
| Antiparasitic (haemolysis risk) | 2 | 1 | 2 | 2 |
| Metabolic, inherited disease | 2 | 2 | 2 | 0 |
| Dermatology | 2 | 1 | 2 | 2 |
| Rheumatology (severe skin reaction risk) | 1 | 1 | 1 | 1 |
| Transplantation | 1 | 1 | 1 | 1 |

Source: `report/actionable/actionable_by_disease.csv`.

**Psychiatry and neurology dominate**, at 46 of 135 pairs, because CYP2D6 and
CYP2C19 between them metabolise most antidepressants and many antipsychotics
and antiepileptics. That is the largest single opportunity by volume of
prescribing, and the one most often overlooked in favour of oncology.

**Two classification warnings**, both of which would otherwise distort this table:

- Several categories here describe an **adverse reaction, not an indication**.
  Allopurinol is an antigout drug but its pharmacogenomic issue is a severe
  skin reaction. The volatile anaesthetics are listed under anaesthesia because
  the issue is malignant hyperthermia, not a nervous-system indication. Rows of
  this kind are labelled so they are not read as indications.
- **ATC codes mislead for several drugs.** Celecoxib carries an oncology code
  because it is licensed for familial adenomatous polyposis, and ibuprofen a
  cardiovascular one because of its use in patent ductus arteriosus. Both are
  corrected here to analgesia, which is the use the CYP2C9 recommendation
  concerns. Left uncorrected they inflate the oncology and cardiology rows.

---

## 3. What are the target drugs and what do they cost?

103 distinct drugs. The full list with prices is in
`report/actionable/actionable_gene_drug.csv`; the price tables are in
`report/cost/`.

**Price coverage is partial and that is a real limitation.** Of the 135 pairs,
32 carry an Omani price. The cost work priced the highest-priority drugs, not
all 103.

### Where the prices come from

167 price rows, of which **41 are genuine Omani prices** taken from the Ministry
of Health's registered pharmaceutical products list dated 28 October 2026. The
remainder are Saudi, UK NHS, US and international reference prices.

Three limits travel with every Omani figure:

1. **They are retail ceiling prices, not tender prices.** Oman procures
   centrally and through Gulf group purchasing and does not publish what it
   pays. Every Omani figure is an upper bound. Omani retail clopidogrel is
   about 29 times the UK hospital procurement price, which shows the scale of
   the gap.
2. **Five molecules have no Omani price at all:** fluorouracil, irinotecan,
   rasburicase, oral tacrolimus and single-agent abacavir. This is structural.
   A retail list excludes hospital-only drugs bought by tender. The drugs
   carrying the highest pharmacogenomic harm cost are exactly the ones Oman
   does not price publicly.
3. **Prices for the same drug vary enormously between countries.** Rasburicase
   is about USD 813 per defined daily dose at the Saudi ceiling and USD 10,826
   at the US Medicare limit, a thirteen-fold spread. Never quote a US price to
   a Gulf audience.

### The economic shape of the problem

| Item | Cost |
|---|---|
| Eight-cycle capecitabine course, cheapest Omani generic | about USD 813 |
| Same course at UK hospital procurement | about USD 167 |
| One year of generic clopidogrel, Omani retail | about USD 318 |
| One severe fluoropyrimidine toxicity admission in a DPYD carrier | USD 28,303 |
| One Omani hospital bed-day | about USD 185 |

**Most drugs with pharmacogenomic guidance are cheap generics.** Testing
therefore cannot pay for itself out of the drug budget. It pays out of avoided
harm, or it does not pay at all. One averted severe toxicity pays for roughly
35 capecitabine courses even at the worst Omani price.

The supporting evidence is prospective rather than modelled: genotype-guided
dose reduction in DPYD carriers cut severe toxicity from 73% to 28% and
drug-induced death from 10% to zero (PMID 26573078).

---

## 4. How many are detectable with exome, genome and long-read genome?

Two different questions hide inside this one, and conflating them is the
commonest error in long-read marketing.

### Can the diplotype be determined?

| Modality | Fully resolved | Partial | Poor | Cannot be called |
|---|---|---|---|---|
| Exome (WES) | 51 | 38 | 11 | 35 |
| Short-read genome (WGS) | 54 | 55 | 26 | 0 |
| Long-read genome | 114 | 21 | 0 | 0 |

Total 135 pairs. Source: `report/actionable/gene_modality_table.csv`, graded
against published benchmarks in `report/technical/longread_gene_table.csv`.

**The real cliff is exome to genome, not genome to long-read.** An exome cannot
call 35 of the 135 decisions at any confidence, because nine defining positions
sit outside what capture targets. A short-read genome can attempt all 135.

### Does the prescribing decision change?

Mostly not. Three independent benchmarks measured this directly:

| Study | Diplotype or haplotype agreement, short vs long | Phenotype agreement |
|---|---|---|
| Samarasinghe 2026, 259 samples (PMID 41311006) | 77 genotypes reassigned across 9 genes in 58 of 100 subjects | **above 99%** |
| John 2026, NAT2, 1,828 samples (PMID 42572153) | long-read above 99% against short-read **64%** | that difference changed only **4%** of calls |
| Barthélémy 2023, 13 samples (PMID 38138882) | haplotype 38.4%, diplotype 61.5% | **100%** |

A long-read upgrade therefore mostly **relabels alleles**. Of the 135 pairs,
**36 sit in the four genes where long reads change the clinical answer rather
than the allele name**: CYP2D6, HLA-A, HLA-B and UGT1A1. For the other 99, a
short-read genome reaches the same prescribing decision by a less precise
route.

**So the honest summary is:** exome loses a quarter of the decisions outright,
a short-read genome recovers all of them, and long-read adds precision that
changes the answer in about a quarter of cases, concentrated in four genes.

Notably, **no top-priority gene moves**. DPYD, G6PD and MT-RNR1 stay partial on
long reads. DPYD is a distance problem rather than a paralogue one: its
defining variants are tens to hundreds of kilobases apart, beyond the reach of
any read. G6PD is limited by X-linked mosaicism in women, which no sequencing
modality fixes.

### Why exome data loses so much

Nine of the 1,226 allele-defining positions sit outside the regions exome
capture targets. The losses are not evenly spread:

| Gene | What is lost | Consequence |
|---|---|---|
| VKORC1 | its only position, rs9923231, about 1.6 kb upstream | gene uncallable; warfarin dosing loses its main genetic input |
| CYP3A5 | rs776746, the \*3 non-expresser, intronic | gene uncallable. **The reference base is the functional allele**, so a silent no-call treated as normal reports the minority phenotype as established |
| IFNL3 | rs12979860, about 3.1 kb upstream | gene uncallable |
| CYP2C19 | rs12248560 (\*17), about 781 bp upstream | ultrarapid and rapid metaboliser states missed |
| CYP3A4 | rs35599367 (\*22), intronic | \*22 not assessable |
| UGT1A1 | rs887829 (\*80), upstream | lost; \*28 is a TA repeat short reads size unreliably |
| DPYD | rs75017182 (HapB3), about 5.9 kb intronic | falls back to an exonic proxy with a warning |
| CFTR | rs75039782, about 2.5 kb intronic | one ivacaftor-responsive variant lost |

CYP3A5 is the most dangerous of these because the failure is silent and points
the wrong way.

### What long reads add, and what they do not

They convert the structural genes from uncallable to callable: **CYP2D6** with
its paralogues, deletions, duplications and hybrid alleles; **HLA-A and
HLA-B**, where typing rather than variant calling is the task; and the
**UGT1A1 TA repeat**, which short reads size unreliably. They also resolve
phase directly, which settles TPMT \*3A against \*3B/\*3C.

They add nothing for a simple exonic SNV, which is most of the actionable core.

**Is long-read worth it for pharmacogenomics alone?** On this evidence, no. The
gain is concentrated in four genes and the phenotype barely moves. It becomes
worth it when the same data serves other purposes, or when CYP2D6 and HLA are
central to the intended use. Two practical constraints also apply: Aldy's
licence forbids diagnostic use and third-party data processing, and
pb-StarPhase 2.3.0 ships for x86 only, with aarch64 support last seen in
version 1.4.2. Detail and sourcing in `report/technical/LONGREAD.md`.

## 5. How would this affect the healthcare system in Oman?

### What is specific to Oman rather than generic

**Three of the four highest-consequence genes have no Middle Eastern frequency
data at all.** CPIC holds no Near Eastern frequencies for DPYD, G6PD or
NUDT15. For the common genes borrowing a European frequency is harmless;
whether CYP3A5 \*3 sits at 0.878 or 0.904 changes no decision because nearly
everyone is a non-expresser either way. For these three the entire clinical
question is the frequency of rare alleles, and nobody has measured it here.

Borrowing is not merely imprecise, it is directionally wrong. gnomAD shows
DPYD c.557A>G at 53 times the European frequency in Middle Eastern samples and
c.2846A>T at a twentieth of it. A European-optimised DPYD panel would
over-test one variant and miss another entirely.

**And the nearest proxies disagree with each other.** A review of 33 population
pharmacogenomic studies found no Omani study at all: Oman appears as six
participants inside a 160-person UAE pilot. The nearest usable datasets are
11,889 Saudis, 14,669 Qataris, 1,142 Iranians and those 160 Emiratis, and they
disagree on CYP2C9\*3 by about fourfold and on CYP2C19\*2 by about 2.5-fold.
None is a population-random sample. So the problem is not only that Omani data
is absent; it is that the substitutes contradict each other.

They do agree on a few things worth treating as a starting hypothesis: CYP3A5
non-expression is near-universal, CYP4F2\*3 and VKORC1 variant frequencies are
high enough to matter for warfarin, and CYP2C19 increased function is unusually
common.

**One Gulf-specific finding is directly actionable.** DPYD c.257C>T is enriched
at roughly 1 in 333 heterozygous in Saudis and present in Qataris at 0.3%, more
than 36-fold rarer in Americans and 52-fold rarer in Europeans. With high
regional consanguinity the homozygote burden should be correspondingly
elevated. This is the single most Gulf-specific actionable result in the
literature, and it is exactly the kind of variant a European-designed DPYD
panel would omit.

**The evidence base is 76 times thinner.** The median CPIC estimate rests on
368,783 European subjects and 4,876 Near Eastern ones.

**Consanguinity amplifies risk where it is most severe.** Oman's national
health survey found 52% of marriages consanguineous and 39% between first
cousins, with a mean inbreeding coefficient of about 0.0204. Inbreeding barely
changes common pharmacogenes but multiplies rare-allele homozygote frequency
two to five fold, and the rare-allele genes are precisely TPMT, DPYD and
NUDT15. Every standard poor-metaboliser prediction is therefore a floor for
Oman, and the understatement is largest where the harm is worst.

**G6PD deficiency is the clearest local case.** 27% of Omani males and 11% of
females are deficient, and 89% of deficient alleles are the severe
Mediterranean variant rather than the milder African one. In an Omani case
series 71% of kernicterus cases were G6PD deficient. One caution: G6PD is
X-linked, so a heterozygous woman is a mosaic whose genotype does not predict
her enzyme activity. The genotype should trigger the quantitative enzyme
assay, never clear the patient.

### The practical opportunity

Oman is building a national genome centre. Phase one targets whole genomes of
20,000 citizens between 2025 and 2030, expanding to 100,000 by 2040. **Every
one of those genomes already contains these answers.** Reading the
pharmacogenomic positions costs analyst time on data being generated anyway,
and at 20,000 genomes an allele present in one person per thousand can be
measured to within 0.03%. That closes every frequency gap above.

### Where the clinical impact would land

| Area | Scale in Oman | Why it matters |
|---|---|---|
| Oncology | about 4,076 cancer cases a year across all residents, 2,318 among nationals | roughly 475 to 605 patients a year start a fluoropyrimidine, with no DPD test currently standing between them and a full dose |
| Cardiology | over 1,000 percutaneous coronary interventions a year at one hospital alone | CYP2C19 determines whether clopidogrel works |
| Psychiatry and neurology | the largest prescribing volume of any area here, 46 of 135 pairs | the most overlooked opportunity |
| G6PD-related | about a quarter of Omani men | affects antimalarials, rasburicase, dapsone, nitrofurantoin and neonatal care |

A scope decision is outstanding and is a policy question, not an analytical
one: whether the service covers expatriate residents. It moves every patient
number by nearly a factor of two.

### What the outcome evidence actually shows

The case for pharmacogenomics is strong in specific places and weaker as a
general claim, and the distinction should survive into any business case.

The largest outcome study in this literature followed 486,956 people in Taiwan
with linked medical records. Its findings are more cautionary than the field's
usual framing:

- **Clopidogrel:** CYP2C19 loss-of-function carriers had more major adverse
  cardiovascular events, odds ratio 1.53, and myocardial infarction odds ratio
  3.98. But **85.9% of carriers tolerated clopidogrel without an event**, and
  there was no significant difference in cardiovascular death.
- **Azathioprine:** NUDT15 poor metabolisers had a fourfold odds of stopping
  for adverse effects, but severe events occurred in 21.4% of them against
  16.9% of normal metabolisers, a gap under five percentage points. **TPMT
  showed no significant effect at all** in this Han Chinese cohort.
- **Statins:** risk roughly doubled or tripled in the flagged groups, but
  **over 98% of "high risk" individuals had no adverse event**.

The authors' own conclusion is the most useful sentence in the literature for
anyone planning a service: the relative risk is low to moderate, most people
carrying a risk variant do not suffer the predicted effect, and a significant
fraction of people without one suffer it anyway.

This does not undercut the strongest cases. The fluoropyrimidine evidence is
prospective and the effect is large: genotype-guided dosing cut severe toxicity
from 73% to 28% and drug-induced death from 10% to zero. A separate analysis of
the 100,000 Genomes Project found DPYD carriers on capecitabine had markedly
more neutropenia and renal failure, with no such association before treatment
began, which strengthens the causal reading.

**The lesson is to lead with the genes where the harm is severe and the
evidence is prospective, and to be honest that population-wide screening buys
a modest absolute risk reduction.**

### The honest limits

- **No Gulf cost per adverse-event admission exists** for any of the nine
  events costed. The economic case rests on Western figures that transfer
  badly: the same severe skin reaction costs USD 1,004 in Gabon and USD 102,243
  in the United States.
- **No Omani pharmacogenomic economic evaluation exists** at all.
- **No Oman-specific treatment utilisation rate exists**, so every patient
  count above applies an international benchmark to Omani incidence and is a
  ceiling rather than an actual. A pharmacy dispensing extract from the Sultan
  Qaboos Comprehensive Cancer Care and Research Centre would replace about half
  of those estimates with real numbers.
