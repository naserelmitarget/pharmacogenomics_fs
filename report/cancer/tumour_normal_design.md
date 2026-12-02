# Tumour–normal design note

Companion to `CANCER.md`. Date 2026-12-02. Scope: specimen logic, workflow, economics and governance for an oncology genomics service that wants to deliver germline PGx, germline cancer predisposition and somatic tumour profiling.

**Tags.** `[sourced]` = PMID or URL given. `[med]` = standard practice I did not verify against a source in this session. `[guess]` = my judgement or assumption.

---

## 1. Two questions, two specimens

| | Germline PGx | Somatic tumour profiling |
|---|---|---|
| Question | How will this *patient* handle this drug? | Which drug should this *tumour* receive? |
| Specimen | Blood (EDTA), saliva or buccal swab | FFPE tumour block, fresh-frozen tissue, or plasma cfDNA |
| Biological object | Inherited diplotype, constitutional, identical in every nucleated cell | Acquired mutations present in a variable fraction of tumour cells |
| Stability | Lifelong — test once, use for every future prescription | Changes under treatment pressure; a result ages |
| Purpose | **Toxicity avoidance** and dose setting | **Efficacy selection** |
| Typical VAF | ~50 % (het) or ~100 % (hom) | 1–60 %, set by tumour purity, ploidy and subclonality |
| Representative targets | DPYD, TPMT, NUDT15, UGT1A1, CYP2D6, G6PD, MT-RNR1, HLA-B | EGFR, KRAS, BRAF, ERBB2, PIK3CA, ESR1, IDH2, ABL1 |
| Reporting framework | CPIC / DPWG / FDA PGx label | NCCN / ESMO / FDA companion diagnostic |

**A germline sample cannot answer the somatic question, and the failure is silent.** A blood-derived VCF will report *EGFR* p.L858R as absent in a patient whose tumour carries it. That statement is correct about the germline and wrong about the clinical decision it would be used for. This is why `oncology_pgx_pairs.csv` carries `specimen_type` on the *pair*, not on the gene: a single gene can appear on both sides of the line.

**The converse error is subtler and more common.** A tumour-only panel *can* see germline variants — every constitutional variant the patient has is also present in the tumour's DNA. A DPYD `*2A` carrier's tumour sequence contains `*2A` at ~50 % VAF. Reading PGx off a tumour-only assay is therefore technically possible and clinically unsafe: a tumour with loss of heterozygosity across the DPYD locus, or aneuploidy, or low purity, will shift or erase that allele fraction, and the pipeline has no way to distinguish "germline het at reduced VAF" from "subclonal somatic". **PGx is reported from the normal, always.** If the only available material is tumour, the correct report says "germline PGx not assessed: no constitutional specimen".

### Specimen notes

- **Blood is the preferred normal.** `[med]`
- **Saliva and buccal swabs are acceptable for PGx** and are the right choice for a pre-emptive, non-oncology-visit workflow. They are *not* acceptable as the matched normal in a haematological malignancy, where circulating tumour cells contaminate blood and saliva alike; for leukaemia and lymphoma the conventional normal is cultured skin fibroblasts or a remission-phase sample `[med]`.
- **FFPE is adequate for somatic profiling** but introduces deamination artefacts (C>T/G>A) that must be filtered or corrected before any mutation count is reported `[med]`.
- **Plasma cfDNA** is a somatic specimen with its own germline problem: clonal haematopoiesis contributes variants that are neither tumour nor constitutional `[med]`.

---

## 2. What a tumour–normal workflow adds

Sequencing tumour and matched normal from the same patient, and subtracting, delivers things that neither specimen alone can:

1. **Somatic driver calls with germline variants removed.** The matched normal is the only reliable filter for the patient's private rare variation. Population-frequency filters (gnomAD) are a poor substitute and get worse the further the patient is from the reference panels — which, for Omani patients, is far.
2. **Tumour mutational burden that means something.** Tumour-only TMB systematically over-counts because residual germline variants survive filtering, and the over-count is ancestry-dependent. A matched normal removes the term. TMB still needs a stated denominator (callable megabases), a stated variant-inclusion rule, and a documented calibration before any threshold is quoted. `[med]`
3. **Microsatellite instability** from paired read-depth/indel analysis at microsatellite loci, which is more robust than a tumour-only MSI call in a population whose germline microsatellite length distribution is not well characterised. `[med]`
4. **Homologous recombination deficiency** — loss of heterozygosity, telomeric allelic imbalance and large-scale state transitions are all allele-specific copy-number measures that *require* germline heterozygous sites to phase against. HRD scoring is meaningfully degraded without a matched normal. `[med]`
5. **Germline cancer predisposition as a secondary finding.** A universal-testing cohort of 2,984 unselected solid-tumour patients found **pathogenic germline variants in 397 (13.3 %)**, with **192 (6.4 %) carrying incremental clinically actionable findings that phenotype- or family-history-directed testing would have missed** — alongside variants of uncertain significance in 1,415 (47.4 %) (PMID 33126242). The VUS rate is the governance problem (§5), and it will be *higher* in an under-represented population, not lower.
6. **Clonality, purity and ploidy**, which make every somatic VAF interpretable rather than decorative.
7. **Sample-identity assurance.** The germline SNP fingerprint of the normal must match the tumour's. This is the cheapest and most valuable QC in the whole workflow and catches the swap errors that no downstream analysis can.

**What it does not add:** nothing in a tumour–normal workflow improves the PGx result. PGx comes entirely from the normal arm. The tumour arm is pure cost from the PGx point of view — which is exactly why the economics below have to be argued honestly.

---

## 3. One sequencing event, three products

```
  BLOOD / SALIVA (germline normal)            TUMOUR (FFPE or fresh-frozen)
          │                                              │
          ├─ fastp ─ bwa-mem2 ─ GRCh38 no-ALT+decoy ─ markdup ─ BQSR ─ CRAM
          │                                              │
   ┌──────┴───────────────┐                              │
   │                      │                              │
 (A) PGx arm          (B) Predisposition arm       (C) Somatic arm
   │                      │                              │
 force-call at 1,226   germline SNV/indel +       paired caller (tumour vs
 PharmCAT positions,   CNV over the cancer-       matched normal) ─ somatic
 sex-aware ploidy      predisposition gene        SNV/indel/CNV/SV
   │                   set, ACMG/AMP class.          │
 DP≥20 GQ≥20 gate         │                        TMB ┬ MSI ┬ HRD
   │                   clinical-geneticist           │     │    │
 WhatsHap ─ PharmCAT   review + counselling         tumour board report
 + outside calls          │                            │
 (Cyrius/StellarPGx,   separate report,            separate report,
  OptiType, chrM)      separate consent            tumour specimen
   │
 PGx report
          └──────────── identity check: germline SNP fingerprint, tumour vs normal ────┘
```

Three properties of this design matter:

- **The normal arm is sequenced once and serves A and B and acts as the filter for C.** Arm A is essentially free given that the normal was sequenced anyway: the PharmCAT step itself runs in seconds on ~200 MB of RAM (`04-technical/TECHNICAL.md` §5.3).
- **The three arms produce three reports with three governance regimes**, not one combined PDF. A PGx report, a hereditary-predisposition report and a tumour board report have different authors, different sign-off, different recipients and different retention rules.
- **The arms must be independently re-runnable.** Interpretation drifts: one published replay found 19.4 % of diplotypes outdated across 20 genes over roughly a year, with a changed statin recommendation (`05-biology/BIOLOGY.md` §5.1). Store the CRAM and the force-called VCF, and re-interpret from them rather than re-sequencing.

### Modality

- **WGS ≥30× for the normal** is what makes arm A whole (`04-technical/TECHNICAL.md` §7.1). On WES, DPYD HapB3 depends on an exonic proxy, UGT1A1 `*80` and `*28` are lost or unreliable, CYP2D6 is not offerable, and CYP3A5, VKORC1 and IFNL3 are uncallable.
- **Tumour exome or a large targeted panel** is usually sufficient for arm C, and deeper (300–500×) than the normal needs to be, because low-VAF subclones are the point `[med]`. A matched normal at 30× WGS paired with a 200–500× tumour exome is a common and defensible configuration `[guess]`.

---

## 4. What this does to the economics

The argument is **marginal cost, not total cost**.

- The normal-arm sequencing is already paid for by the somatic workflow, because the matched normal is required for credible driver calling, TMB, MSI and HRD. Arm A's incremental cost is a force-call step, PharmCAT, two CYP2D6 callers, an HLA typer and a chrM caller — minutes of compute, against hours for alignment `[sourced: 04-technical/TECHNICAL.md §5.3; guess for the ratio]`.
- Arm B's incremental *compute* is similarly small. Its incremental *cost* is not compute at all; it is variant classification and genetic counselling, which are human time and the dominant line item (§5).
- DPYD screening specifically has been shown to be cost-saving or cost-neutral from a payer perspective: expected total cost €2,599 per patient with screening versus €2,650 without, a net saving of €51 per patient, with sensitivity analysis showing cost-saving or at worst cost-neutral (PMID 30544060). An earlier analysis reached the same conclusion for `*2A` alone (€2,772 vs €2,817; PMID 26573078). These are Dutch costings and **do not transfer to Oman without re-doing the model with local drug, hospitalisation and testing prices** — but they establish that the direction of the economic argument is favourable, which is unusual for a genetic test.
- **The sequencing-once argument is strongest for the PGx arm and weakest for predisposition.** PGx costs almost nothing extra and pays back on the first avoided toxicity admission. Predisposition costs real money in counselling and classification and pays back in cascade testing of relatives and risk-reducing surveillance — a different budget, usually a different payer, and a benefit that accrues to people who are not the patient.
- **A reason not to bundle:** the PGx result is useful to a patient who will never have a tumour sequenced, and the pre-emptive case (test once, use for every future prescription) is a *population* argument, not an oncology one. Tying PGx delivery to a tumour–normal workflow restricts it to patients who already have cancer — which is precisely the wrong moment, since the fluoropyrimidine decision is made in the first weeks after diagnosis.

---

## 5. Consent and governance

A single blood tube that produces three classes of result creates obligations that a PGx consent form does not cover.

**5.1 The incidental germline finding is not incidental.** Sequencing a matched normal for somatic filtering will, in about 13 % of unselected solid-tumour patients, reveal a pathogenic germline variant in a cancer-susceptibility gene, including in about 6.4 % who would not have been tested under phenotype-directed guidelines (PMID 33126242). This is a *predictable* consequence of the workflow design, so calling it incidental is a category error. It must be consented for prospectively.

**5.2 The ACMG secondary findings list.** ACMG SF v3.3 (Genet Med 2025, PMID 40568962) is the reference list of gene–condition pairs for which ACMG recommends reporting known pathogenic and expected-pathogenic variants found incidentally on clinical exome or genome sequencing, irrespective of the indication. A service running exomes or genomes must take an explicit, written position:

- which list version is pinned, and when it is reviewed;
- whether the service analyses the SF list at all (ACMG's recommendation applies to *clinical* ES/GS; a research-use PGx report is a different claim);
- whether patients may opt out of SF return, and how that is recorded;
- how findings are returned — a PGx report template cannot carry a *BRCA1* result.

The safest defensible position for a research-use PGx service is: **do not analyse the SF list unless the service is also prepared to classify, counsel and follow up**. Pretending the data cannot show it is not available as a position; declining to look at it is.

**5.3 A written reporting policy, settled before the first sample.** It must specify, per class:

| Result class | Returned? | By whom | Consent basis |
|---|---|---|---|
| Germline PGx, actionable, guideline-backed | Yes | Pharmacist / treating clinician | PGx consent |
| Germline PGx, gene not assessed | **Yes, explicitly named** | same | PGx consent |
| Germline PGx, level 3/4 or unknown-function allele | **No** | — | out of scope |
| Germline cancer predisposition, pathogenic/likely pathogenic | Yes | Clinical geneticist, with counselling | Separate predisposition consent |
| Germline predisposition VUS | Policy decision; default **no**, with re-review | Clinical geneticist | Separate consent |
| ACMG SF list finding | Per the §5.2 position, consented in advance | Clinical geneticist | Separate consent + opt-out |
| Somatic driver / TMB / MSI / HRD | Yes | Molecular tumour board | Somatic consent |
| Somatic finding of possible germline origin (high VAF in a predisposition gene) | **Triggers germline confirmation on the normal**, never reported as germline from the tumour | Clinical geneticist | Separate consent |

**5.4 Five governance problems that need named owners.**

1. **Cascade implications.** A germline predisposition result is information about relatives who did not consent. A cascade-testing pathway, and a position on the duty to warn, must exist before the first result.
2. **Consanguinity raises the stakes.** With 24.1 % first-cousin marriage and mean F ≈ 0.020 in Oman (PMID 10834296), relatives are more closely related than a standard pedigree model assumes, and recessive findings carry more weight across a family.
3. **VUS burden will be higher in Omani patients than in the published cohorts** — 47.4 % VUS in a largely non-Omani cohort (PMID 33126242) is a floor, for the same reference-representation reasons set out in `CANCER.md` §4. A VUS-return policy that works in Rochester will not work here untested.
4. **Re-contact and re-interpretation.** If the service re-interprets stored data, it has a duty to say what triggers re-contact; if it does not re-interpret, it must say that too, in the report.
5. **Data residency and the research/clinical boundary.** Where CRAMs are stored, who may re-analyse them, and whether local allele-frequency generation (`CANCER.md` §4) constitutes research requiring separate ethical approval. The research arm of this service — generating the first Omani DPYD, G6PD and NUDT15 frequencies — is its most valuable output and also its sharpest consent question, because frequency generation is secondary use of clinical data.

**5.5 One rule that collapses most of the above.** The patient consents to three *products*, separately and visibly, and can accept some and decline others. If the consent form offers only "genomic testing", the service has acquired obligations it has not described and the patient has agreed to results they did not ask for.
