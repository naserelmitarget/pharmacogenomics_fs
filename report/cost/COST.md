# COST: the health-economics case for a pharmacogenomics service in Oman built on existing WES/WGS

Status: DRAFT IN PROGRESS — sections 1-5 are being populated from four parallel evidence sweeps.
Generated 2026-12-01.

## How to read the tags

Every factual claim carries one of:

- **[sourced]** — a real published figure with a URL, PMID or DOI. The figure is not mine.
- **[modelled]** — arithmetic I performed, from assumptions that are stated in the same place. The inputs carry their own tags.
- **[guess]** — my judgement, with no source. Treat as a placeholder to be replaced by measurement.

A claim with no tag is an error; report it.

Confidence on sourced figures: **[high]** primary source read directly; **[med]** secondary source or a snippet; **[low]** single uncorroborated source.

---

## 0. Scope, currency and the yardstick

### 0.1 What is being costed

Two different products, costed separately throughout:

| Tier | What it is | Regulatory posture |
|---|---|---|
| **A. Marginal / reuse** | PGx reinterpretation of WES/WGS **that already exists** and was paid for by someone else (national genome programme, rare-disease diagnostics, tumour-normal oncology, research cohorts). No wet lab. | Research use (RUO) first; designed so that a clinical tier is a validation exercise, not a rebuild |
| **B. Standalone** | Sequencing commissioned **for PGx alone** — reagents, capture, instrument time, labour | Only makes sense as a clinical/accredited product |

The whole commercial argument rests on the gap between A and B. Section 4 quantifies it.

### 0.2 Currency

The Omani Rial is pegged to the US dollar at **1 OMR = 2.6008 USD** (USD 1 = 0.3845 OMR), unchanged since **1986**, and the Central Bank of Oman reaffirms the peg. [sourced] [high]
Sources: Central Bank of Oman fixed-peg page <https://cbo.gov.om/Pages/FixedPeg.aspx> (the page failed TLS verification from this host on 2026-12-01; the rate was corroborated against the IMF 2025 Article IV staff report for Oman <https://meetings.imf.org/-/media/Files/Publications/CR/2025/English/1omnea2025003-print-pdf.ashx> and CBO statements reported at <https://www.omanobserver.om/ampArticle/71773>).

**Every USD figure in this report is converted at 2.6008.** Because the peg is fixed, USD/OMR conversion introduces no exchange-rate risk — but it does *not* remove inflation risk, and it does *not* make a US or UK cost figure applicable to Oman (see 0.4).

A convenience table:

| USD | OMR |
|---|---|
| 1 | 0.385 |
| 10 | 3.85 |
| 100 | 38.45 |
| 1,000 | 384.50 |
| 10,000 | 3,845 |
| 100,000 | 38,450 |

### 0.3 The yardstick: what counts as cost-effective in Oman

Oman published **national HTA methodological guidelines in December 2025**. This matters more than any single price in this report, because it tells you exactly what test a business case has to pass. [sourced] [high]

- Baseline cost-effectiveness threshold (CET) = **1× GDP per capita**, with modifiers: up to **3×** for significant health gains, **2×** for health-policy priorities, **2×** for rare diseases.
- **Healthcare perspective is mandatory**; societal perspective optional. (This is restrictive: productivity losses from a death or a disability do *not* count towards the case.)
- **3% discount rate** on both costs and outcomes.
- Budget-impact analysis horizon: **4 years, undiscounted**.
- Time horizon: lifetime where there is a mortality or chronic-disease impact.

Source: Wani S, Alsabti H, et al. *Methodological guidelines for Health Technology Assessment in Oman.* J Pharm Policy Pract, 9 Dec 2025. **PMID 41384030**; DOI 10.1080/20523211.2025.2596523. <https://pmc.ncbi.nlm.nih.gov/articles/PMC12690758/>
A companion ISPOR Europe 2024 abstract describes a continuous 1–3× multiplier by QALY gain, a fixed 2× for orphan drugs and cancer medicines, and up to 12× for curative medicines in rare cancers: <https://www.ispor.org/heor-resources/presentations-database/presentation/euro2024-4016/145229> [sourced] [med]

Converting the threshold [modelled, from World Bank GDP per capita 2024 of USD 20,285.23, indicator NY.GDP.PCAP.CD]:

| Threshold | USD per QALY | OMR per QALY |
|---|---|---|
| 1× GDP/capita (baseline) | 20,285 | 7,800 |
| 2× (cancer, orphan, policy priority) | 40,570 | 15,604 |
| 3× (significant health gain) | 60,856 | 23,406 |

**This is a permissive threshold by international standards.** NICE in England uses GBP 20,000–30,000 per QALY (roughly USD 25,000–38,000). A PGx intervention that is cost-effective in the NHS is, on threshold grounds alone, very likely cost-effective in Oman — *provided* the local costs and local variant frequencies behave like the modelled ones. Both of those are open questions, and section 2 is explicit about where they break.

### 0.4 The honest caveat that governs the whole report

Oman's own HTA roadmap found, in a survey of decision makers, that **52% reported no formal role for HTA** in decisions and **81% reported the absence of a cost-effectiveness threshold**; there is currently **no mandatory cost-effectiveness requirement** for listing or reimbursement, and the identified barriers include **limited local data availability**. [sourced] [high]
Source: Al Rashdi I, et al. *A roadmap towards implementing health technology assessment in Oman.* J Health Organ Manag 2024. **PMID 39308088**; DOI 10.1108/JHOM-01-2024-0012. <https://pmc.ncbi.nlm.nih.gov/articles/PMC11346210/>

Two consequences:

1. **Nobody in Oman will reject this on ICER grounds, because almost nobody is computing ICERs yet.** The decision will be made on budget impact and on whether the service is credible, not on a cost-utility model.
2. **The absence of local cost data is itself the opportunity.** Almost every cost-per-event figure in section 2 comes from the Netherlands, the UK, the US or East Asia. Producing the first Omani cost-of-ADR dataset is a deliverable in its own right, and it is cheap compared with the sequencing.

---

## 0.5 Oman in numbers (the denominators everything else is divided by)

All figures retrieved 2026-12-01.

| Quantity | Value | Year | Source | Tag |
|---|---|---|---|---|
| Population | 5,281,538 | 2024 | World Bank SP.POP.TOTL | [sourced] [high] |
| GDP per capita | USD 20,285.23 | 2024 | World Bank NY.GDP.PCAP.CD | [sourced] [high] |
| Current health expenditure per capita | USD 732.04 | 2023 | World Bank SH.XPD.CHEX.PC.CD | [sourced] [high] |
| Current health expenditure, % GDP | 3.49% | 2023 | World Bank SH.XPD.CHEX.GD.ZS | [sourced] [high] |
| Total current health expenditure | ≈ USD 3.70 bn (OMR 1.42 bn) | 2023 | 732.04 × 5,049,269 | [modelled] |
| MOH budget | ≈ OMR 1 bn (USD 2.60 bn) | 2026 | Oman Observer / Muscat Daily reporting | [sourced] [med] |
| Largest single 2026 government tender award: pharmaceuticals, vaccines, serums | > OMR 200 m (USD 520 m); OMR 201.8 m reported | 2026 | <https://www.omanobserver.om/article/1193787/business/oman-awards-ro-734-million-in-projects> | [sourced] [med] |

World Bank API queries used: `https://api.worldbank.org/v2/country/OMN/indicator/<CODE>?format=json`.

**Procurement structure.** Oman buys medicines centrally. A national committee coordinates **unified procurement of medicines across government medical institutions, civil and military** <https://www.omanobserver.om/article/1139126/oman/health/purchase-of-joint-medicines-discussed> [sourced] [med], and the Ministry has been cutting prices administratively — **290 medicines cut by an average 22.4%** in one round, with earlier rounds covering 227 medicines and 591 products since 2021 at an average 27% cut <https://www.omanobserver.om/ampArticle/1199155> [sourced] [med].

**This is the single most important thing to understand about drug prices in Oman: the number a patient or a pharmacy sees is not the number the health system pays.** Public-sector acquisition cost comes from central/GCC tender, and tender prices for mature generics are routinely an order of magnitude below retail ceiling prices. Every retail price in `drug_costs.csv` is therefore an **upper bound** on what Oman's public system actually pays, and is labelled as such.

### The sequencing that already exists

| Quantity | Value | Source | Tag |
|---|---|---|---|
| Oman National Centre for Genomics and Human Data ("Omani Genome"), Al Seeb, Muscat — construction cost | > OMR 4.2 m (USD 10.9 m) | <https://www.omanobserver.om/article/1197372/oman/health/foundation-stone-laid-for-omans-national-genome-centre> | [sourced] [high] |
| Foundation stone laid | 7 October 2026 | same | [sourced] [high] |
| Build timeline | 9 months construction + 45 days equipment | same | [sourced] [high] |
| Facility size | > 10,000 m² | same | [sourced] [high] |
| **Phase 1 target (2025–2030): whole genomes of Omani citizens** | **20,000** | same | [sourced] [high] |
| Target by 2040 | 100,000 participants | same | [sourced] [high] |
| Biobank capacity | > 1,000,000 samples | <https://www.muscatdaily.com/2026/10/07/ro4-2mn-genome-centre-project-launched/> | [sourced] [med] |

**20,000 genomes over 2025–2030 is roughly 4,000 WGS per year.** [modelled] That is the volume on which the marginal-cost argument in section 4 runs, and it is the single most defensible demand number in this report, because it is a published government commitment rather than a market estimate.

### Clinical denominators

| Quantity | Value | Year | Source | Tag |
|---|---|---|---|---|
| Total cancer cases registered, Oman | 2,510 (Omanis 2,318: M 994, F 1,324; non-Omanis 163) | 2021 | Oman National Cancer Registry, reported <https://www.omanobserver.om/ampArticle/1181570>; primary PDF <https://moh.gov.om/media/veahqntc/cancer-incidence-in-oman-2021-updated-on-27-octobar2025.pdf> | [sourced] [high] |
| Colorectal cancer | 214/yr (M 121, F 93) | 2021 | same | [sourced] [high] |
| Breast cancer (F) | 393/yr | 2021 | same | [sourced] [high] |
| Age-standardised incidence rate, all cancers | 122.2 per 100,000 | 2021 | same | [sourced] [high] |
| PCI procedures, Royal Hospital (National Heart Center), Muscat | > 1,000/yr, of which > 600 primary PCI | — | European Society of Cardiology interventional training directory <https://www.escardio.org/Research/Research-and-training-directory-in-interventional-cardiology/royal-hospital> | [sourced] [med] |
| Mean stents per PCI patient | 1.6 ± 0.9 | — | same | [sourced] [med] |

Royal Hospital is one of only two public hospitals in Oman with catheterisation facilities [sourced] [med], so > 1,000 PCI/yr is a large fraction of the national total but **not** the national total. The true national PCI volume was **not found**; obtaining it requires the MOH Annual Health Report cardiac-services tables or a direct request to the National Heart Center.

### Fraction of people with something actionable

From the largest published WGS PGx cohort: in ~100,000 *All of Us* participants, **100%** carried at least one PGx variant, **99.5%** had a predicted phenotype with a prescribing recommendation, and — the number that actually matters — **24.4% had both an actionable phenotype and a prior exposure to an affected medication**. [sourced] [high]
Haddad NS, et al. Sci Transl Med 2026. **PMID 43013680**; doi:10.1126/scitranslmed.adt8040.

Use **24.4%**, not 99.5%, in any benefit model. The 99.5% figure counts anyone with a guideline-covered genotype whether or not they will ever take the drug; it is the number that makes PGx marketing dishonest. There is **no Omani equivalent of the 24.4% figure** and producing one would require linking genome data to the national prescribing record.

---

## Where the rest of the analysis lives

This document covers scope, currency, the cost-effectiveness threshold and
Oman's denominators. The evidence that was planned as sections 1 to 5 was
compiled into companion files instead, and is not missing:

| What | Where |
|---|---|
| Drug prices, 167 rows, 29 drugs, including 46 Omani and 20 Saudi | `drug_costs.csv` |
| Adverse-event incidence and cost per event, 60 rows | `adr_costs.csv` |
| Economic evaluations of PGx-guided prescribing, 78 studies | `cost_effectiveness_studies.csv` |
| Compute, storage and on-premises costs | `sequencing_costs.csv` |
| What those tables rest on, and what could not be sourced | `COST_ADDENDUM.md` |

Read `COST_ADDENDUM.md` next. It states how non-USD sources were converted and
why mixing price bases would be an error.

**Omani prices were obtained.** The Ministry of Health's registered
pharmaceutical products list with prices, dated 28 October 2026, carries
approved retail prices in OMR. It is published but gated behind JavaScript,
which is why it is often reported as unobtainable. 46 rows in `drug_costs.csv`
come from it.

Two limits on those prices, both important:

- **They are retail ceiling prices, not tender prices.** Oman procures
  centrally and through GCC group purchasing, and those tender prices are not
  published. Every Omani row is therefore an upper bound on what the Ministry
  actually pays. The gap is large: Omani retail clopidogrel is about 29 times
  the NHS hospital procurement price.
- **Five molecules have no Omani price at all:** fluorouracil, irinotecan,
  rasburicase, oral tacrolimus and single-agent abacavir. This is structural
  rather than an oversight. A retail list does not contain hospital-only,
  clinician-administered drugs, which are tender-procured. The irony is worth
  stating: the drugs carrying the highest pharmacogenomic harm cost are exactly
  the ones Oman does not price publicly.

**The finding that matters most**, now stated in Omani money. A full
eight-cycle capecitabine course costs about USD 813 at the Omani retail ceiling
for the cheapest generic, against USD 167 at NHS hospital procurement. A year of
generic clopidogrel is USD 318 at Omani retail against USD 11 at NHS
procurement. A single DPYD\*2A carrier incurred USD 28,303 in incremental
hospital cost in the Oxford cohort.

So one averted severe toxicity pays for roughly 35 capecitabine courses even at
the worst Omani price. Pharmacogenomic testing cannot pay for itself out of the
drug budget. It pays out of avoided harm, or not at all.

**A caution on rasburicase.** Prices for it span more than thirteen fold: about
USD 813 per 14 mg defined daily dose at the Saudi ceiling against USD 10,826 at
the US Medicare limit. Quote the Gulf figure for a Gulf audience, and never the
US one alone.
