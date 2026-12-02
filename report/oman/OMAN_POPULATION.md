# OMAN: the population case for a national pharmacogenomics service

Generated 2026-12-02. Companion file: `oman_pgx_literature.csv` (41 studies).
Upstream data (read-only, not recomputed here): `../population/*.csv`, `gnomad_mid_frequencies.csv`.

**Tags.** **[sourced]** = published figure with PMID, DOI or URL. **[med]** = modelled: arithmetic I performed from inputs stated alongside, or a secondary source. **[guess]** = judgement, no source. An untagged quantitative claim is an error; report it.

---

## 1. Why Oman specifically

Oman is not a generic "Middle Eastern" population, and the difference is arithmetically consequential.

The best-powered measurement of Omani population structure remains Rajab and Patton's survey of 60,635 couples — about 20.8% of the national population of childbearing age — plus 500 reconstructed pedigrees: 24.1% of marriages between first cousins, 11.8% between second cousins, **a further 20.4% within a specific tribal grouping**, and a mean coefficient of inbreeding **α = 0.0204** (pedigrees; 0.0198 survey). [sourced] (PMID 10834296) The 2000 Oman National Health Survey put total consanguinity at **52% of marriages**, first-cousin unions at 39%, with no appreciable change across four decades of rapid development. [sourced] (PMID 22317781) A later national adult survey gave 49%, declining slowly. [sourced] (PMID 27546449)

Two features compound. Close-kin marriage raises autozygosity directly; and Omani tribal groups are **strictly endogamous**, so even the "unrelated" 20.4% carry relatedness beyond the second-cousin threshold (F ≤ 0.0156) the survey could detect — making α = 0.0204 a **floor**. [sourced] (PMID 10834296) Measured genomic homozygosity in a clinical Omani cohort averaged 4.6% [sourced] (PMID 40657467), and 61% of the variants implicated in 104 Omani autism trios were homozygous [sourced] (PMID 39769462).

### The genetic argument, stated precisely

Under random mating, the frequency of a genotype homozygous for a reduced-function allele at frequency *q* is *q²*. Under inbreeding at coefficient *F* it is

> P(aa) = q²(1 − F) + qF

so the **relative excess of homozygotes** over the Hardy-Weinberg prediction is (1 − F) + F/q. At F = 0.0204: [med]

| Allele frequency *q* | Excess homozygotes vs Hardy-Weinberg |
|---|---|
| 0.005 | **5.1×** |
| 0.01 | **3.0×** |
| 0.02 | 2.0× |
| 0.05 | 1.4× |
| 0.10 | 1.18× |
| 0.20 | 1.08× |
| 0.45 | 1.02× |

**The effect is concentrated exactly where the clinical consequence is most severe.** Common pharmacogenes — CYP3A5 (Near Eastern actionable allele frequency 0.878), CYP4F2 (0.562), CYP2D6 (0.483), VKORC1 (0.454) — gain almost nothing from inbreeding, because *q²* is already large. But the genes whose poor-metaboliser states kill people are rare-allele genes: **TPMT** (Near Eastern 0.0344), **DPYD** (no Near Eastern data; gnomAD "mid" actionable alleles sum to roughly 0.017), **NUDT15** (gnomAD "mid" *3 = 0.0116). For these the multiplier is 2–3×. Worked example: the upstream Hardy-Weinberg model puts the TPMT two-reduced-allele frequency at 0.00118, about 1 in 846; applying F = 0.0204 gives 0.00186, about **1 in 538**. [med] (inputs: `../population/gene_burden_by_population.csv`, `../population/phenotype_frequency_by_population.csv`, PMID 10834296)

Therefore **every poor-metaboliser frequency in `phenotype_frequency_by_population.csv` is a lower bound for Oman, and the understatement is largest for TPMT, DPYD and NUDT15** — the genes where a missed call causes life-threatening myelosuppression or fluoropyrimidine toxicity. One honest caveat: the two-allele lumped model mixes autozygous homozygotes with compound heterozygotes, which inbreeding does *not* inflate, so the table overstates the effect for allelically heterogeneous genes such as DPYD. [med]

---

## 2. The representation gap, quantified

CPIC's Near Eastern group is the closest available proxy for Oman and no more than that: it pools Middle Eastern studies of differing design, and it is not Omani.

Median CPIC subject count per gene: **368,783 for European, 4,876 for Near Eastern — a 76-fold gap.** [med] (recomputed from `../population/gene_burden_by_population.csv` and `allele_frequency_by_population.csv`; both agree) *The internally circulated brief quoted ~290,000 for European; that does not reproduce from these files and should be corrected.* Per gene it is worse than the median suggests: the Near Eastern SLCO1B1 estimate of 0.200 rests on **162 subjects**, CYP2B6 on 206, UGT1A1 on 866, CYP3A5 on 1,958. Equal-looking frequencies are not equally certain.

And then the hole. **CPIC holds no Near Eastern frequency data at all for DPYD, G6PD or NUDT15.** [sourced] (`../population/focus_group_data_gaps.csv`) With TPMT, these are the four genes `oman_priority.csv` places in "tier 1, implement first" on severity rather than frequency. Three of the four have no regional denominator.

That is the strongest single argument for a local programme, and the reason is decision theory, not sentiment. For common genes you can borrow: whether CYP3A5 *3 sits at 0.878 (CPIC) or 0.904 (gnomAD "mid") changes no decision, because nearly everyone is a non-expresser either way. For DPYD, G6PD and NUDT15 **the entire clinical question is the frequency of rare alleles, and that is exactly what no one has measured here** — so you cannot size a service, cost a panel, choose genotyping versus sequencing, or decide whether to test pre-emptively. Borrowing European frequencies is not conservative: gnomAD "mid" puts DPYD c.557A>G at 53× the European frequency and c.2846A>T at 0.05× [sourced] (`mid_crosscheck.csv`), so a European-optimised DPYD panel would over-test one variant and miss another. The Saudi exome study shows the same empirically — only 26% of class 1A/1B PharmGKB variants were found locally, yet 99.57% of the population carries at least one, and 71% of pharmacogenes without a common local variant had a potentially deleterious rare one. [sourced] (PMID 38159139)

---

## 3. G6PD in Oman

G6PD deficiency is the highest-prevalence actionable pharmacogenetic trait in Oman by a wide margin, and CPIC has no Near Eastern frequency for it.

**Prevalence.** A community-based national survey (6,103 households, 6,342 children) found G6PD deficiency in **27% of Omani males and 11% of females**, varying significantly by region [sourced] (PMID 15332742); an independent 1,000-person series gave 0.27 and 0.11 [sourced] (PMID 8320702); a 1986 three-state survey gave 0.328 for Oman against 0.087 for the UAE and 0.062 for Yemen [sourced] (PMID 3723553); routine newborn screening at SQUH found **21.0% of 3,679 newborns** partially or completely deficient [sourced] (PMID 38225994).

**Variant.** The common variant is **G6PD Mediterranean, c.563C>T (S188F, rs5030868)**, in **89.0%** of 145 genotyped deficient Omani newborns; A- 5.5%, Chatham (c.1003G>A) 2.1%, Cosenza 0.7%, an exon 11 variant 0.7%, and **two subjects with no detectable mutation on the assay used**. [sourced] (PMID 38225994) The 1996 series agrees: 15 of 20 deficient men Mediterranean, 2 Chatham, 1 A-. [sourced] (PMID 8860013) gnomAD "mid" matches: Mediterranean **0.042, 221× the non-Finnish European frequency**, with the A- variants c.202G>A at 59× and c.376A>G at 29× — the African gene flow that PMID 8860013 inferred from genotypes alone. [sourced] (`mid_crosscheck.csv`)

**Clinical consequences.** CPIC's expanded 2023 guideline classifies implicated medicines as high, medium or low-to-no risk and replaces the 2014 rasburicase document. [sourced] (PMID 36049896) In Oman: rasburicase is contraindicated [sourced] (PMID 24787449); primaquine and tafenoquine radical cure for *P. vivax* is a live question given Oman's malaria history; dapsone, nitrofurantoin and methylene blue need caution; fava beans remain a community-level exposure. Neonatal jaundice is the dominant local harm — a six-year Omani series found **71% of kernicterus cases were G6PD-deficient**. [sourced] (PMID 12729287)

**Why genotype complements but does not replace the enzyme assay.** G6PD is X-linked. Hemizygous males are unambiguous. Heterozygous females are **somatic mosaics** of normal and deficient red cells in proportions set by random X-inactivation, then modified by selection and reticulocytosis; two women with identical genotypes can have enzyme activities spanning normal to clearly deficient. Genotype therefore does not predict phenotype in heterozygotes — and roughly half of Omani carriers are women. CPIC's own position is that unless pre-emptive genotyping has already established a positive diagnosis, **quantitative enzyme assay remains the mainstay of screening** before rasburicase. [sourced] (PMID 24787449) Two Omani-specific cautions compound this: the fluorescent spot test in routine use detected 5.1% prevalence against 17.8% by quantitative biosensor in 455 neonates, with sensitivity collapsing to 29% at a 60%-activity cut-off [sourced] (PMID 37724319); and genotyping missed a causal variant in 2 of 145 deficient newborns [sourced] (PMID 38225994). **Neither test alone suffices. The correct local design is quantitative enzyme assay plus targeted genotyping, with genotype used to explain and counsel rather than to clear.**

**National screening status.** Oman's premarital screening and counselling programme, running in government primary care since 1999, includes G6PD alongside sickle cell and thalassaemia. [sourced] (PMID 33222096) The Ministry of Health launched an **expanded newborn screening programme in February 2025**, covering 62 conditions via 22 tandem-mass-spectrometry markers, rolling out from Muscat; the published announcement lists PKU, MSUD, fatty-acid oxidation disorders, congenital hypothyroidism and congenital adrenal hyperplasia, and **does not list G6PD**. [sourced] (<https://moh.gov.om/en/media-center/news/moh-announces-expansion-of-newborn-screening-enhancement-of-pre-marital-medical-examination/>; <https://www.emro.who.int/omn/oman-news/expansion-of-newborn-screening-in-oman.html>) G6PD screening of newborns is documented as routine at SQUH [sourced] (PMID 38225994), but **whether G6PD neonatal screening is universal and national is not verified** — the evidence supports "national in premarital screening, routine at least at SQUH in newborns", not more.

---

## 4. Sickle cell disease and β-thalassaemia

Cord-blood screening of 7,837 Omani neonates found sickle-cell trait 4.8%, β-thalassaemia trait 2.6%, **sickle cell disease 0.3%**, homozygous β-thalassaemia 0.08%, and α-thalassaemia (Hb Bart's) in **48.5%**. [sourced] (PMID 20353348) The review literature gives trait 4.8–6% and disease ~0.2% — the highest among the Arab Gulf states [sourced] (PMID 36043956) — and national figures of SCD 0.2–0.3% with homozygous β-thal 0.07–0.08%. [sourced] (PMID 33222096)

Four PGx intersections follow, and only the last is well served by guidelines.

**Hydroxyurea.** The only approved HbF-inducing drug for SCD. Variants at BCL11A, HBS1L-MYB and HBG2 are significantly associated with HbF response, but **there is no CPIC-level guideline** — a research opportunity, not an implementable test. [sourced] (PMID 34490838)

**Iron chelation and transfusion.** Omani blood banks have published local transfusion recommendations including extended phenotype matching [sourced] (PMID 29666675), and a 100-Omani whole-genome plus serology study found genetic prediction of blood group phenotype 98.7% accurate while identifying alleles — several most common in African populations — that standard genotyping panels omit [sourced] (PMID 40916454). **No CPIC guideline covers deferasirox or deferiprone dosing**; UGT1A1-mediated glucuronidation of deferasirox is pharmacologically relevant but not guideline-actionable. [guess]

**G6PD co-inheritance.** The sharpest intersection: with deficiency at ~27% of males and sickle trait at ~5%, co-inheritance is common and the haemolytic baseline and oxidative-drug risk compound. Omani SCD runs unusually mild thanks to high co-inherited α-thalassaemia trait and HbF [sourced] (PMID 36043956), which makes drug-induced haemolysis a proportionally larger share of acute events.

**Oncology overlap.** Rasburicase for tumour lysis syndrome is contraindicated in G6PD deficiency [sourced] (PMID 24787449) and is used in the same paediatric haematology-oncology population.

---

## 5. Omani genomic infrastructure — what is verified

**National Centre for Genome and Human Data ("Oman Genome").** Foundation stone laid 7 October 2026 in Al Seeb, Muscat, under the Ministry of Health; construction cost over RO 4.2 million on more than 10,000 m²; nine months' construction plus 45 days' equipment installation. The **Oman Genome Programme phase 1 (2025–2030) targets whole genomes of 20,000 Omani citizens**, expanding to **100,000 by 2040**. [sourced] (<https://www.omanobserver.om/article/1197372/oman/health/foundation-stone-laid-for-omans-national-genome-centre>) Whether PGx star-allele calling is in scope is **not verified**.

**National Genetic Centre, Royal Hospital, Muscat.** A national clinical genetics and genomics laboratory: karyotyping, FISH, microarray, haemoglobinopathy and thalassaemia screening, BRCA1/2, KRAS/NRAS, cardio- and nephro-genetic testing, and NGS panels for intellectual disability and metabolic disease. **Pharmacogenomic testing is not listed.** [sourced] (<https://royalhospital.med.om/eng/national-genetic-center.php>) Clinical and biochemical genetics services date from 2010 and genetic counselling from 2011; three counselling teams serve the country and **no licensing body exists**. [sourced] (PMID 39712961, 23821042)

**Published Omani cohorts**, all small: 100 whole genomes with blood-group serology [sourced] (PMID 40916454); 104 autism trios by genome sequencing [sourced] (PMID 39769462); 98 healthy adults on a 36-gene targeted NGS panel, recruited at the Sultan Qaboos Comprehensive Cancer Care and Research Centre [sourced] (PMID 40428413); 870 transplant-workup patients with low-resolution HLA typing [sourced] (PMID 28937058). SQUH runs the newborn G6PD screening and genotyping series cited above [sourced] (PMID 38225994, 37724319). For scale: 5.4 million residents in 2025, about 3.04 million of them Omani nationals. [sourced] (NCSI via <https://www.omanobserver.om/article/1189082/oman/community/oman-population-reaches-54-million-in-2025>)

**Not verified:** any national PGx policy, formulary-linked genotyping, or CPIC-aligned clinical decision support in Omani hospitals. No evidence was found either way.

---

## 6. Literature: what agrees, and what contradicts

`oman_pgx_literature.csv` holds 41 studies. The honest summary is that **exactly one published study reports pharmacogenetic allele frequencies in a healthy Omani sample** (n = 98, PMID 40428413) and one reports CYP2C9 in Omani warfarin patients (PMID 17167248). Everything else is Gulf, Arab or Iranian proxy data, or Omani non-PGx genetics.

Three genuine contradictions with the figures in `../population/` must be carried forward, **not averaged away**:

1. **CYP2C9 — the Omani figure is about half the regional one.** Omani warfarin patients gave *2 = 0.074 and *3 = 0.029, summing to 0.103 [sourced] (PMID 17167248); gnomAD "mid" gives 0.121 and 0.073, summing to 0.194, and CPIC Near Eastern actionable is 0.218. The Omani study is a small PCR-RFLP convenience sample from a warfarin clinic with n not stated in the abstract, so it is the weaker evidence — but it is the *only Omani* evidence, and the gap is large enough to move a warfarin dosing algorithm. **Unresolved.**

2. **VKORC1 — the regional estimates disagree with each other.** gnomAD "mid" gives −1639G>A at 0.534 on only **292 typed alleles**, flagged unusable in `mid_crosscheck.csv`. CPIC Near Eastern gives 0.454 from 2,332 subjects. A Saudi warfarin series (n = 100) reports GG 54% / GA 30% / AA 16%, implying an A-allele frequency of **0.31** [sourced, genotype counts] (PMID 41155858) — a distribution with a marked heterozygote deficit against Hardy-Weinberg, which is what inbreeding predicts but is equally consistent with a genotyping artefact at n = 100. [med] The estimates span 0.31 to 0.53, and **no Omani VKORC1 data exists at all.**

3. **DPYD — the only Omani data runs higher than the proxy, and is not directly comparable.** The 98-person Omani panel reported four "functionally significant" DPYD variants at 1–8.2% [sourced] (PMID 40428413); gnomAD "mid" puts the CPIC-actionable alleles far lower (*2A 0.0028, HapB3 c.1236G>A 0.0130). The abstract does not name the four variants, "functionally significant" is not CPIC no-function, and at n = 98 one heterozygote moves the estimate by 0.5 points. **Do not reconcile these; resolve them by measurement.**

Corroborating rather than contradicting: Qatari whole genomes (n = 6,045) found 99.5% carry at least one actionable genotype and ~32% at increased SLCO1B1 simvastatin-myopathy risk — consistent with *5 at 0.205 in gnomAD "mid" — plus fewer Qataris needing tacrolimus adjustment on CYP3A5 than other world populations, consistent with very high *3 [sourced] (PMID 35169154); Emirati exomes gave 29.8% decreased- plus 5.4% poor-function SLCO1B1 [sourced] (PMID 38284696); Kuwaiti data independently flags CYP4F2 rs2108622 as locally distinctive [sourced] (PMID 28592190), matching the Near Eastern 0.562; and a 2026 systematic review (295 studies, 94,346 individuals, 19 Arab countries) finds broadly similar Arab profiles with locus-specific divergences for anticoagulants, statins, thiopurines, antidepressants and fluoropyrimidines [sourced] (PMID 41890978).

One caution on the headline numbers: CPIC's "actionable allele frequency" bundles **increased**-function alleles with reduced-function ones. The Near Eastern CYP2C19 figure of 0.328 is 0.191 *17 (increased) plus 0.136 no-function; CYP2D6's 0.483 includes 0.065 increased-function. [sourced] (`../population/gene_burden_by_population.csv`) Never read these as "one third are poor metabolisers".

---

## 7. What we do not know, and what it would take

**The gaps, in priority order.** (i) No population-representative Omani frequency for DPYD, NUDT15, TPMT, or G6PD variants outside the already-deficient subset. (ii) No Omani CYP2D6 data at all, in a gene needing copy-number and hybrid-allele calling that standard variant callers cannot do (`oman_priority.csv` tier 3). (iii) No high-resolution Omani HLA-B typing — the 870-subject series is serological and cannot read B*57:01 or B*15:02. (iv) No Omani VKORC1 or CYP2C19 data. (v) No direct measurement of the inbreeding inflation itself.

**Sample sizes.** For an allele at frequency *p* estimated from *n* diploid individuals, the 95% CI half-width is *w* = 1.96 √(*p*(1−*p*)(1+F)/2*n*), with the (1+F) term allowing for inbreeding. At F = 0.0204: [med]

| Target | Half-width | Individuals needed |
|---|---|---|
| p = 0.01 | ±0.5% | **~780** |
| p = 0.005 | ±0.25% | ~1,560 |
| p = 0.042 (G6PD Med) | ±0.5% | ~3,200 |
| p = 0.20 (SLCO1B1 *5) | ±0.5% | ~12,600 |

So the headline answer to the brief's question: **to pin an allele at 1% to ±0.5%, about 780 individuals — call it 800.** To merely be 95% confident of *observing* an allele at frequency *p* you need about 3/*p* alleles, i.e. n ≈ 1.5/*p*: 1,500 people for a 0.1% allele. [med] For X-linked G6PD, hemizygous males contribute one allele each, so a male-only or sex-stratified design changes these numbers and must be computed separately. [med]

**Realistic designs.**

- **Study A — the one that matters.** Piggyback PGx star-allele calling onto the Oman Genome Programme. Phase 1's 20,000 genomes would estimate a 0.1% allele to ±0.03% [med], closing every frequency gap above and costing nothing beyond analysis. Highest return available; it needs an agreement, not a grant.
- **Study B — bridge study, ~1,000 adults, regionally stratified.** Omani G6PD, sickle and β-thal frequencies all vary significantly by region [sourced] (PMID 15332742), so a single-site Muscat sample will not generalise. Targeted NGS or a PGx array across tier-1 and tier-2 genes, powered for ±0.5% at 1%; ~18 months. [guess, on timing]
- **Study C — G6PD, ~3,000 newborns, paired quantitative enzyme assay and genotyping.** Resolves the assay discordance (PMID 37724319) and the ~1.4% genotype-negative rate (PMID 38225994), and gives the female heterozygote activity distribution that genotype alone cannot.
- **Study D — CYP2D6 and HLA-B, ~500 individuals.** Long-read or dedicated CYP2D6 assay plus high-resolution HLA typing. Small, because these are method problems, not power problems.
- **Study E — the autozygosity measurement.** From any of the above, report observed versus Hardy-Weinberg-expected homozygote counts per pharmacogene with genome-wide F_ROH as covariate. Converts the 2–3× multiplier in section 1 from model to measurement; near-free once A or B exists.

**What would change the conclusions.** If CYP2C9 *2+*3 came back near 0.10 (the Omani warfarin figure) rather than 0.19–0.22, the warfarin case weakens materially. If DPYD actionable alleles came back near 8% rather than 1.7%, pre-emptive DPYD testing becomes urgent rather than optional. Both are live on current evidence, and that is the point: **the question is not whether Omani PGx differs from the reference populations, but by how much — and nobody has measured it.**

---

*Sources were retrieved using the `pubmed_database` and `literature_search_europepmc` skills (NCBI E-utilities and Europe PMC). Per-paper URLs are in `oman_pgx_literature.csv`. Check the licence of any retrieved paper before redistribution; see <https://pubmed.ncbi.nlm.nih.gov/disclaimer/> and <https://europepmc.org/>.*
