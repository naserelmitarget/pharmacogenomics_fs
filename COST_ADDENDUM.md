# COST ADDENDUM: what the three cost tables contain, and what they rest on

Companion to `COST.md`. Covers `drug_costs.csv`, `adr_costs.csv` and `cost_effectiveness_studies.csv`.
Compiled 2026-12-02. Read `COST.md` first for scope, the HTA threshold and the Oman denominators; this file does not repeat them.

## 0. Currency

The peg was verified independently of `COST.md`: **1 OMR = 2.600801 USD** on 2026-12-02 (er-api.com, base OMR), matching the 2.6008 used throughout `COST.md`. Every `price_omr` column is `price_usd / 2.600801`.

Other currencies were converted at **2026-12-02 spot** (1 GBP = 1.303078, 1 EUR = 1.087724 USD, and so on; Saudi riyals at the 3.75 peg), with each rate recorded in the row's `notes`. **This mixes price years**: converting a 2015 euro at a 2026 rate is not the same as inflating it. Every such row carries its original currency, amount and year, so treat the USD column as an order-of-magnitude comparator, not a model input.

## 1. Oman-specific prices: what was and was not found

**41 of the 167 rows in `drug_costs.csv` carry a real Omani price**, read line by line from the Ministry of Health's official *Registered Pharmaceutical Products List With Prices*, dated **28 October 2026** (1,046 pages, OMR, column "Appr. RP"). A further 20 rows are Saudi FDA register prices. Oman's list is published but JavaScript-gated — the file URLs are injected client-side — which is why it is routinely reported as unobtainable.

**Every Omani figure here is a RETAIL CEILING PRICE, not a tender price.** Prices are set by the **Gulf Pricing Committee** against a basket of 30-plus comparable markets. But Oman's public system procures centrally and through GCC group purchasing, and **those tender prices are not published** — MOH advertises "Price Lists for Medical Supplies 2022-2026" but they sit behind the same JavaScript gate. **Treat every Omani row as an upper bound on MOH acquisition cost.**

The gap is visible in the table. The closest proxy for a tender price is **NHS eMIT**, which reports what NHS hospitals actually paid under generic framework contracts; it is included deliberately alongside the UK Drug Tariff list price. Voriconazole 200 mg is GBP 39.38 per tablet on the Tariff and GBP 0.79 in eMIT — **a 50-fold difference for the same tablet**. A year of generic clopidogrel is **USD 318 at Omani retail** but **USD 11 at NHS procurement**, a 29-fold gap. Within the Omani list, originator-versus-generic spreads are also large: clopidogrel is OMR 0.335 per tablet as DEPLATT and OMR 1.090 as PLAVIX.

**Not found in Oman: fluorouracil, irinotecan, rasburicase, oral tacrolimus and single-agent abacavir.** Both the main and supplementary lists were searched in full. The absence is structural — this is a *retail* list, and clinician-administered hospital-only products are tender-procured and never appear in it. They are recorded as explicit `not found` rows. The irony is sharp: **the drugs with the highest pharmacogenomic harm cost are precisely the ones Oman does not price publicly.**

Also noteworthy: **primaquine is registered and priced in Oman** (OMR 0.0070 per 7.5 mg tablet) but is **not registered in Saudi Arabia at all** — consistent with Oman's far higher G6PD burden.

For context on the precedent: the **UNDP/WHO costing of Omani primary care** states that *"no primary data collection was performed to estimate the drugs and supply costs"*, using international proxies instead. That gap is now partly closed for retail prices and remains open for tender.

## 2. The three findings that should drive an Omani decision

**(a) The drugs are cheap; the harm is not. This is the entire business case.**
A full 8-cycle capecitabine course costs **USD 813 at Omani retail** for the cheapest generic and **USD 167** at NHS hospital procurement, so the true Omani tender cost sits below USD 813. A year of generic clopidogrel is **USD 318 at Omani retail, USD 11 at NHS procurement**. Against that, a single DPYD*2A carrier incurred **GBP 21,720 (USD 28,303) in incremental hospital cost** in the Oxford ToxNav cohort, and in the Italian PREPARE arm toxicity management cost **USD 4,159** per control-arm carrier versus **USD 26** with genotype-guided dosing. Deenen (PMID 26573078) found grade ≥3 toxicity in **73%** of DPYD*2A carriers at full dose, falling to **28%** with dose reduction, and **drug-induced death falling from 10% to 0%**. Even at the worst Omani retail price, one averted severe toxicity pays for about 35 capecitabine courses. PGx cannot pay for itself out of the drug budget. It pays out of avoided harm, or not at all.

**(b) G6PD is Oman's strongest indication, and the one with real local data.**
**25–27% of Omani males and 10–11% of females are G6PD deficient** (PMIDs 12934793, 15332742, 8320702), among the highest documented anywhere. **89% of deficient Omani infants carry the severe Mediterranean c.563C>T variant**, not the milder African A− — a caller validated only against A− would badly under-serve Oman. One Omani hospital recorded **236 acute haemolytic episodes in 3 years**. Rasburicase, absolutely contraindicated in G6PD deficiency, is **not priced in Oman's retail list**; at the Saudi ceiling it costs **USD 813 per 14 mg defined daily dose** and at the US Part B limit **USD 10,826** — a 13-fold spread that must not be collapsed into one number. Yet **no cost per rasburicase-induced haemolysis exists anywhere**, and no cost per haemolytic admission exists in Oman or the Gulf. Costing the existing Omani cohort is the highest-value local study to commission.

**(c) ICERs do not transfer, and the literature proves it three times.**
Malaysia's HLA-B*15:02 verdict flipped from **dominated** (PMID 28346659) to **dominant** (PMID 37294011) when the same group replaced modelled inputs with real-world data. Indonesia has two contradictory verdicts (PMIDs 33824430, 38657484). The ToxNav DPYD model stayed cost-effective in the UK, Netherlands and Hungary but **flipped its budget impact from saving to cost in Hungary** (PMID 37577962). Two papers name the test price at which the verdict flips — **USD 118** for Iranian warfarin genotyping (PMID 39108643), **CAD 595** for Ontario's GeneSight (PMID 34484487). That is precisely the question a reuse-existing-WGS model answers.

The closest precedents are Gulf: **Qatar's DPYD analysis** (PMID 39885055, QAR 21,107/QALY, dominant short-term) and **Qatar's antidepressant panel** (PMID 39469318) are the only full PGx economic evaluations from the GCC, both using local Hamad Medical Corporation costs. **No Omani, Saudi, Emirati, Kuwaiti or Bahraini PGx economic evaluation exists.**

## 3. How much of this rests on non-Omani proxies

Honestly: **most of it, though less than when this work started.**

- **Drug prices: 41 of 167 rows are now genuinely Omani**, plus 20 Saudi. But all 41 are **retail ceiling prices**; **not one Omani tender price was obtained**, and tender is what the public system actually pays. The five molecules with the highest PGx harm cost — fluorouracil, irinotecan, rasburicase, oral tacrolimus, single-agent abacavir — have **no Omani price at all** and fall back on US, UK or Saudi proxies.
- **Cost per ADR event: 0 of 60 rows is Omani, and no GCC country publishes a cost per ADR admission at all.** A USD 1,733 Saudi figure circulates from a 2017 ISPOR abstract; it is not peer-reviewed and should not be modelled. The only Middle Eastern event costs found are **Lebanon** (USD 1,450 per G6PD haemolytic crisis, 1999–2004) and **Jordan** (USD 2,565 per febrile neutropenia admission).
- **Cost-effectiveness: 0 of 78 rows is Omani.** Five are Middle Eastern — two Qatari, two Iranian, one Lebanese.
- **The Omani cost anchors** are **OMR 71 (USD 184.60) per hospital bed-day** (PMID 24941946, 2010 prices) and OMR 3,823 per CABG admission with surgical site infection (PMID 36856585). Sanity-check every imported event cost against these.

The cost-transport risk is not theoretical. The same SJS/TEN admission costs **USD 1,004 in Gabon**, **USD 1,064 in Thailand** and **USD 102,243** in the paediatric US series — roughly **100-fold**. Picking the US figure would make almost any screening programme look cost-effective; the Thai one would sink most. Neither is Oman.

Oman's 2025 HTA guidelines mandate a **healthcare perspective**, so the Danish intracranial-haemorrhage cost (USD 30,051) and the US lifetime deafness cost (USD 297,000) — both **societal** — would not be admissible as they stand.

Finally, the genotype gap compounds the cost gap. Omani allele data exist for **CYP2C9, VKORC1, CYP4F2, DPYD (98 subjects) and G6PD**, and nothing usable for **CYP2C19, CYP2D6, TPMT, NUDT15, SLCO1B1, MT-RNR1** or high-resolution **HLA-B**. One Omani study found the HLA-B*58 serological group in 28.8% of controls, which would make **allopurinol** a higher-yield severe-cutaneous-reaction indication than carbamazepine — HLA-B*15:02 is not among the top ten Omani HLA-B alleles. Untested, and a priority data gap.
