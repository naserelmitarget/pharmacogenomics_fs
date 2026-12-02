# 08 MARKET: research-use PGx interpretation from existing WES/WGS data

As of 2026-12-01. Public sources only, read-only web. Labels: [sourced] URL given; [single-source]; [modelled] arithmetic from stated assumptions; [guess] my judgement, no source. Confidence tags: [high] [med] [guess]. No primary research was done.

## Assumptions stated up front (could not ask)
1. Decision: go/no-go on building a research-use (RUO) service; owner is the venture lead. Precision needed: order of magnitude.
2. Scope: interpretation of already-generated short-read WES/WGS (VCF/CRAM), not new wet-lab testing.
3. Geography: global, English-language buyers first.

## Executive summary
- The headline PGx market is large but is the wrong denominator. Published 2025 global PGx market estimates span USD 5.7B to 19.24B [sourced, vendor range, definitions differ, attribution of each figure to a vendor not verified; e.g. https://www.gminsights.com/industry-analysis/pharmacogenomics-market, https://www.imarcgroup.com/pharmacogenomics-market]. It is dominated by clinical wet-lab testing. [med]
- The serviceable niche is small: modelled TAM about USD 20M/yr base (range 2M to 75M) bottom-up; 28.5M base (5.7M to 192M) top-down [modelled; factors are guesses]. SAM base about 3M/yr; SOM base about 0.15M/yr over 3 years. As a standalone product this is not venture-scale. [guess]
- The core capability is already free or bundled: PharmCAT (MPL-2.0, 28 genes, 197 drugs), PyPGx, Aldy, Stargazer, Cyrius are open; Illumina DRAGEN ships RUO star-allele (21 genes) and CYP2D6 callers; the biggest cohorts (UK Biobank 490,524 WGS, All of Us) already ran their own calling. [sourced]
- The gap is not calling but a validated, harmonised, auditable multi-caller layer (CYP2D6 SVs, HLA, population-specific alleles, CPIC/DPWG versioning, QC, cohort-scale reporting) for groups without a bioinformatics team. This is plausible but unproven demand. [guess]
- Commercial PGx has weak unit economics: OneOme closed operations 7 Nov 2025 and its PGx assets went to Tempus [sourced]. Treat PGx as a feature or an entry point, not the whole business. [med]

## 1. Market size

### Top-down
| Step | Value | Label |
|---|---|---|
| Global PGx market 2025 | USD 5.7B (low) to 19.24B (high); CAGR 7.25% to 11.9% | sourced, range; vendors differ in scope |
| Fraction that is research-use interpretation of existing WES/WGS | 0.1% / 0.5% / 1% | guess |
| TAM | 5.7M / 28.5M / 192.4M per yr | modelled |

Fallacy flag: "one percent of a big number". The published totals are mostly clinical testing and drug-development services, so the fraction is a judgement, not data.

### Bottom-up (samples x price x fractions)
| Scenario | Samples/yr | Price/sample | TAM | Serviceable fraction | SAM | 3-yr capture | SOM |
|---|---|---|---|---|---|---|---|
| Low | 1.0M | $2 | $2M | 5% | $0.10M | 2% | $2k |
| Base | 2.0M | $10 | $20M | 15% | $3.0M | 5% | $150k |
| High | 3.0M | $25 | $75M | 30% | $22.5M | 10% | $2.25M |

All inputs are [guess]; no source gives annual research WES/WGS volume. Anchors that are sourced: UK Biobank WGS of 490,524 participants with DRAGEN CYP2D6 calls (https://medrxiv.org/content/10.1101/2024.07.23.24310892v1, 2024 preprint); All of Us roughly 250,000 WGS as of winter 2024 and 535,000 genomes linked to records per June 2026 news (https://www.bostonglobe.com/2026/06/30/nation/nih-announces-worlds-largest-integrated-health-database/, summary only); Genomics England target of 500,000 genomes; Our Future Health target of 5 million participants (genotyping-led, not all WGS). 52M genomes analysed cumulatively by 2025 across all methods (https://www.genomicseducation.hee.nhs.uk/blog/global-genomes-sequenced-in-new-study/) is a stock including arrays, not the annual WES/WGS flow. [sourced anchors, modelled flow]

### Triangulation
Base top-down 28.5M vs bottom-up 20M: divergence 42%, same order of magnitude. Not averaged. Both rest on guessed factors, so the real confidence is order of magnitude only: low tens of millions USD per year TAM, single-digit millions SAM. [guess]

Sunk-stock note: the large cohorts above already have PGx calls, so the stock of existing samples is mostly not addressable; addressable demand is new cohorts and smaller programmes.

## 2. Competitor profiles
Full table with sources: competitors.csv. Key points:
- PharmCAT: open, MPL-2.0, CPIC-based, 28 genes and 197 drugs [sourced: https://pharmcat.clinpgx.org/Genes-Drugs]; needs an outside caller for CYP2D6; v3.2.0 per search snippet [single-source]. Used on exome data in the Brazilian oncology cohort (PMID 41847134, 452 patients).
- PyPGx, Aldy 4, Stargazer, Cyrius: open research callers. Benchmarks find PyPGx and Aldy more performant than PharmCAT and others, and Aldy best on CYP2D6 SVs (https://pmc.ncbi.nlm.nih.gov/articles/PMC9977157; Research Square preprint https://sciety.org/articles/activity/10.21203/rs.3.rs-7924414/v2) [sourced, preprint for the latter].
- Illumina DRAGEN: star-allele caller for 21 genes plus a CYP2D6 caller; takes FASTQ/BAM/gVCF/VCF; RUO; outputs metabolism status using a PharmCAT mapping (https://support-docs.illumina.com/SW/dragen_v42/Content/SW/DRAGEN/StarAlleleCaller.htm) [sourced, verified]. Priced per Gb or per sample inside DRAGEN licensing [sourced snippet].
- Sentieon: DNAscope plus CypCall short-read PGx workflow [single-source]; commercial. Velsera, DNAnexus, Genoox Franklin: platforms or variant interpretation; no PGx module found, marked NOT VERIFIED.
- SOPHiA DDM for Pharmacogenomics: panel-based workflow, not WES/WGS reuse [sourced].
- Wet-lab and clinical players (Genomind $599 self-pay, GeneSight about $330, ClarityX $399-499, Color, Invitae/Labcorp, Genelex/YouScript now Aranscia, Pillcheck/GeneYouIn): different product; they sell tests to patients or clinicians. OneOme defunct Nov 2025. Fulgent PGx: could not verify.

## 3. Positioning gap, pricing, trends, regulation

Not well served (inference from the table) [guess]:
- Multi-caller reconciliation with an audit trail (PharmCAT plus a CYP2D6 SV caller plus population-specific alleles) with concordance reports.
- Cohort-scale batch interpretation as a service for groups without in-house pipelines, with CPIC/DPWG version pinning and reproducibility.
- Under-represented ancestries: All of Us found "thousands of previously unrecognized pharmacogene variants", especially in American and African ancestry groups (PMID 43013680); UK Biobank found 95 CYP2D6 star alleles of which 48 had unknown effects (medRxiv 2024). Novel-allele flagging is a differentiator. [sourced]
- Short-read limits: CYP2D6 and other paralogous genes; Sentieon benchmarking notes poor performance in UGT1A1 and SLCO1B1 on MGI data (PMC12554564) [single-source].

Positioning draft: for research cohorts that already hold WES/WGS and lack a PGx bioinformatics team, the service is a research-use interpretation layer that returns reproducible, CPIC-versioned star alleles and phenotypes with QC; unlike running PharmCAT yourself or vendor RUO callers, it reconciles multiple callers and flags novel alleles.

Pricing evidence per sample: no public per-sample price for interpretation-only PGx found. Evidence points: clinical wet-lab PGx USD 330-599 retail [sourced, 2025, not comparable]; DRAGEN 0.10 BIC/Gb (BIC to USD not found) [sourced snippet]; open-source alternatives at USD 0. Willingness to pay: no evidence found. A conjoint or MaxDiff study with 15-20 cohort leaders is recommended before committing. My USD 2-25 range is [guess].

Trends (dated):
- Large cohorts report PGx at scale: All of Us (Sci Transl Med, 11 Nov 2026): 100% carry at least one PGx variant, 99.5% have a predicted phenotype, 24.4% have an actionable phenotype plus prior exposure, about 100,000 participants (PMID 43013680) [sourced, high].
- Actionable-variant prevalence is near-universal in other cohorts: Saudi 99.2% (PMID 35089958), Brazil 99.33% (PMID 41847134), Uganda over 99% (PMID 38837390) [sourced].
- Pre-emptive testing and data-driven prioritisation continue (PGx-Passport PMID 31038729 context; Russia 2026 PMID 42938391). [med]
- Consumer and clinical PGx consolidating (OneOme closure, Invitae assets to Labcorp, YouScript to Aranscia 2023). [sourced]
- Hype vs evidence: the 99% "actionable" figure counts any variant with a guideline; clinical utility is a separate claim. [med]

Regulatory (a few lines):
- US: FDA's LDT rule was vacated on 31 Mar 2025 (E.D. Tex.), so FDA does not currently regulate LDTs as devices [sourced: https://www.venable.com/insights/publications/2025/04/federal-district-court-vacates-fdas-ldt-final-rule]. Research-use software outside patient care is unregulated as a device; labelling must stay RUO, no diagnostic claims. CLIA applies if results go to patient care. [med]
- EU: IVDR applies to in-house devices used for medical purposes, with a 2028 justification requirement for in-house assays (sources: ThermoFisher IVDR FAQ and others in search). RUO-labelled products avoid CE-IVD if no medical purpose. [med, not legal advice]
- CPIC and DPWG guidelines are the interpretation standard; PharmCAT is CPIC-based. Licence and update terms of guideline content should be checked before commercial redistribution. [guess]

## 4. Data reality check (14 PMIDs)
Only 7 of the 14 abstracts were read (the other 7 truncated): 43013680, 42938391, 35089958, 41664142, 38837390, 41847134, 31038729. They give prevalence of actionable PGx variation (99% range), tool use (PharmCAT on exome in 41847134; PyPGx on low-pass WGS in 38837390), but no cost or uptake numbers. In-depth extraction is left to the other agent.

## 5. Go/no-go considerations (market view)
1. Niche too small to stand alone: SAM base about USD 3M/yr, SOM about 150k/yr [modelled]. Needs to be a feature of a larger bioinformatics offer. No-go as a standalone; conditional go as a module.
2. Free substitutes set the price floor: PharmCAT, PyPGx, Aldy and DRAGEN RUO callers. Value must come from validation, reconciliation and support, not calling.
3. Biggest cohorts self-serve (UKB, All of Us, Genomics England), leaving smaller hospital and biobank programmes and CROs as the buyers; reachability unproven.
4. Commercial PGx shows fragility (OneOme closure), so avoid wet-lab and consumer exposure; stay RUO.
5. Evidence of need is real (near-universal actionable variants, novel alleles in under-represented ancestries); a research-grade ancestry-aware annotation niche is defensible. Proceed only if 5 to 10 customer discovery calls confirm budget.

## 3 assumptions that would change the answer
1. Annual research WES/WGS volume and price: if volume is 10x higher or willingness to pay is 10x (USD 100/sample for audited, ancestry-aware reports), SAM moves to tens of millions.
2. Pharma/CRO demand: if trial sponsors need PGx re-analysis of trial WES/WGS with audit trails (not researched here), price per sample could be far higher.
3. Regulatory path: if a CLIA/IVDR-grade tier is feasible, the addressable market shifts toward hospital sequencing programmes; if RUO only, ceiling stays low.

## Refresh cadence
Quarterly, plus triggers: DRAGEN or PharmCAT major releases, CPIC guideline updates, a new FDA LDT rule, All of Us/UKB data releases, competitor funding or closures.

## Limits
Vendor-to-figure mapping for market sizes not verified; competitor gene counts for PyPGx, Stargazer, Cyrius licences not verified; All of Us support page returned 403; Fulgent, Genoox PGx, Velsera PGx, DNAnexus PGx app not verified. Files: competitors.csv, sizing.csv.
