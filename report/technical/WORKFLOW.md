# The recommended workflow

What to build, in what order, and why. Written 2026-12-02. Every claim marked
`[verified]` was executed on this host in this project; `[documented]` comes
from a source read but not run; `[judgement]` is reasoning, not measurement.

Companion: `pgx/README.md` for how to run it, and
`deliverables/2026-12-01-pgx-service-feasibility/04-technical/TECHNICAL.md`
for the longer constraint analysis this builds on.

---

## 1. The short answer

Reuse sequencing you already have. Genotype only the pharmacogenomic
positions. Interpret with a pinned release of PharmCAT. Add dedicated callers
for the four genes PharmCAT will not call from a VCF. Report what was *not*
assessed as prominently as what was.

```
 existing CRAM / gVCF / VCF  (GRCh38)
            │
            ├─ gVCF ──► expand reference blocks ──┐
            ├─ VCF  ─────────────────────────────┤
            └─ CRAM ──► force-call at 1,226 PGx positions ──┐
                                                            │
                        ┌───────────────────────────────────┘
                        ▼
            DP/GQ gate: below threshold becomes a no-call
                        │
            reduce FORMAT to GT (+PS), merge with the positions VCF
                        │
                        ▼
            PharmCAT preprocessor → Named Allele Matcher
                        │                    ▲
                        │        outside calls from:
                        │          CYP2D6  (Cyrius / StellarPGx / PyPGx, WGS only)
                        │          HLA-A, HLA-B (OptiType or equivalent)
                        │          MT-RNR1 (heteroplasmy-aware chrM genotype)
                        ▼
                   Phenotyper → Reporter
                        │
                        ▼
      report  +  explicit "not assessed" list  +  provenance sidecar
```

## 2. Why this shape and not another

**Why PharmCAT rather than writing your own caller.** It encodes CPIC's allele
definitions and recommendation logic, it is maintained against PharmVar, and
it is MPL-2.0. Rebuilding that curation is the expensive part of PGx and
nobody pays for a second copy of it. `[judgement]`

**Why a pinned container rather than a jar.** The release image carries the
allele definitions, the preprocessor and the GRCh38 reference together, so
pinning the image pins the whole interpretation. The version of record is the
image digest plus the `dataVersion` recorded in the report JSON, not the file
date. `[verified: the image runs here and the pipeline writes both into a
provenance sidecar]`

**Why genotype only the PGx positions.** The allele-defining set is 1,226
positions across 23 regions totalling about 1.5 Mb. Everything else is
discarded by the preprocessor anyway. `[verified]`

**Why force-calling matters.** PharmCAT needs a genotype at every defining
position, including homozygous-reference ones. A position absent from the VCF
is treated as a no-call, not as reference. A variants-only VCF therefore
leaves most genes uncallable. `[documented, and consistent with what the
pipeline produced here]`

## 3. Modality: WGS is the product, WES is a reduced one

Nine of the 1,226 defining positions sit more than 100 bp from any exon or
between genes, so standard exome capture misses them. The consequences are not
evenly spread: `[documented, from the prior technical analysis]`

| Gene | What is lost on exome data | Consequence |
|---|---|---|
| VKORC1 | its only position, rs9923231 | the gene is uncallable; warfarin dosing loses its main genetic input |
| CYP3A5 | rs776746, the \*3 non-expresser | effectively uncallable; **the reference base is the functional allele**, so a no-call defaulted to reference reports the minority phenotype as established |
| IFNL3 | rs12979860 | uncallable |
| CYP2C19 | rs12248560 (\*17) | ultrarapid and rapid metaboliser states missed |
| CYP3A4 | rs35599367 (\*22) | \*22 not assessable |
| UGT1A1 | rs887829 (\*80) | lost; \*28 is a TA repeat short reads size unreliably |
| DPYD | rs75017182 (HapB3) | PharmCAT falls back to the exonic proxy rs56038477 with a warning |
| CFTR | rs75039782 | one ivacaftor-responsive variant lost |
| CYP2C cluster | rs12777823 | lost |

CYP3A5 is the sharpest hazard, because the failure is silent and points the
wrong way. `[judgement, from the mechanism]`

**Recommendation.** Offer WGS as the product. Accept exome data only with a
named exclusion list printed on every report, and run
`classify_pgx_positions.py --kit-bed <kit.bed>` for each capture kit you
accept rather than assuming kits behave alike. `[judgement]`

## 4. The four genes that need something else

PharmCAT will not call these from a VCF. They are supplied as outside calls in
a `<sample>.outside.tsv`. `[documented]`

| Gene | Why | What to use | Status here |
|---|---|---|---|
| CYP2D6 | copy number, paralogue conversion with CYP2D7/8, hybrid alleles | Cyrius or StellarPGx or PyPGx, **WGS only** | not yet installed |
| HLA-A, HLA-B | hyperpolymorphic allele typing, not variant calling | OptiType or equivalent; must be 2-field | not yet installed |
| MT-RNR1 | mitochondrial heteroplasmy, NUMT mis-mapping | heteroplasmy-aware chrM genotype with a stated limit of detection | not yet installed |

PyPGx, OptiType and GATK all have aarch64 conda builds; Aldy does not.
`[verified by dependency solve]`

Until these are validated locally, the report must say the gene was not
assessed. HLA-B carries two of the highest-consequence associations in all of
pharmacogenomics, so this gap is a priority, not a footnote. `[judgement]`

## 5. Phasing

Unphased short reads leave some diplotypes genuinely ambiguous, and in two
cases the ambiguity inverts the clinical answer. `[documented]`

- **TPMT.** \*3A is rs1800460 and rs1142345 in cis. A double heterozygote is
  either \*1/\*3A (one no-function allele) or \*3B/\*3C (two). The positions
  are too far apart for read-backed phasing from typical insert sizes.
- **DPYD.** Unphased and not effectively phased, PharmCAT returns no diplotype
  at all and derives the phenotype from the two lowest-function variants.

Read-backed phasing with WhatsHap links variants within about 300 to 500 bp,
which helps some CYP2B6 and CYP2C19 combinations and not these. Report ties as
unresolved. Never resolve them to the first listed option. `[judgement]`

## 6. What was verified on this host

`[verified]` unless stated.

| Step | Result |
|---|---|
| Environment | conda prefix inside the project: bcftools 1.25, samtools 1.25, whatshap 2.8, Java 27, Python 3.11, DuckDB 2.0.1. All native aarch64. |
| PharmCAT | `pgkb/pharmcat:3.4.0`, native arm64, runs with `--network none`. |
| gVCF preparation | 1 sample, DRAGEN WGS gVCF: 98,888 records in the PGx regions expanded to 1,546,424 per-base records in 12 s. |
| Full pipeline | VCF to report in 67 s wall time for one sample. |
| Genes attempted | 21 genes attempted from the VCF; CYP2D6, HLA-A, HLA-B and MT-RNR1 were not called, as expected. How often each of the 21 was cleanly called is measured across 99 genomes below. |
| QC gate | 18,694 of 1,541,048 genotypes (1.2%) converted to no-calls at DP 20 / GQ 20. |
| Reference data | ClinPGx bulk, 22 CPIC tables including population frequencies, PharmCAT positions. |
| Local database | DuckDB, 92 tables, 1,100,311 rows, 69.5 MB, built in 9.1 s. |

**Cohort run, 99 genomes** (1000 Genomes demo set, DRAGEN gVCFs, five ancestries).
All 99 completed with no failures, in 12 minutes 38 seconds.

| Result | Value |
|---|---|
| Genes cleanly called in at least 90% of genomes | 12 of 21 (ABCG2, CACNA1S, CYP2C19, CYP3A5, CYP4F2, F2, F5, IFNL3, NUDT15, TPMT, UGT1A1, VKORC1) |
| Cleanly called in 50 to 89% | 6 of 21 (CFTR, CYP2C9, CYP3A4, G6PD, NAT2, SLCO1B1) |
| Cleanly called in under 50% | 3 of 21 (CYP2B6, DPYD, RYR1) |
| Mean clean-call share across the 21 | 80% |
| Agreement with CPIC allele frequencies by ancestry | 38 of 39 comparisons, once CYP4F2 `*3` and `*4` are counted together (`report/population/cohort_vs_cpic_validation.csv`) |

"Cleanly called" excludes calls flagged as conditional or ambiguous. The causes
of the lowest rates are only partly understood. DPYD returns no diplotype for
unphased data by PharmCAT's design. For CYP2B6, G6PD, RYR1 and SLCO1B1 the cause
was not identified: relaxing the depth gate from 20 to 10 helped NAT2 on one
genome but not CYP2B6 or RYR1.

**Two silent failures were found only because the run was done at cohort
scale**, and both are now fixed in `run_pgx_from_vcf.sh`:

1. A soft-masked reference gave lower-case REF bases that PharmCAT silently
   dropped (VKORC1 uncalled in 56 of 99 genomes).
2. `pharmcat_positions.vcf` carries a built-in all-reference sample named
   `PharmCAT`; merging it produced a second report per genome, which the
   collator then read in place of the real one.

Neither raised an error. This is the strongest argument in the project for the
validation phase: a single-genome test passed with both bugs present.

The comparison with CPIC is a plausibility check, not validation. The cohort is
small (8 to 30 individuals per ancestry), includes related people, and CPIC
groups are pooled across studies.

## 7. Scale

One sample takes roughly 80 s end to end from a gVCF. Measured: 99 genomes in
12 minutes 38 seconds with 12 samples at 6 threads each, about 470 an hour, so
throughput is not the constraint. `[measured]`

The constraints are validation, the outside callers, and reporting.

## 8. Build order

1. **Reproducibility first.** Pin the container digest, the ClinPGx release
   and the CPIC dump. Write the provenance sidecar on every run. Done.
2. **Honest reporting second.** The "not assessed" list, the ambiguity
   wording, and the exome exclusion list. Done in skeleton; the clinical
   wording needs a pharmacist's review.
3. **The three missing callers.** CYP2D6, then HLA, then MT-RNR1, each with a
   local concordance study before anything is reported.
4. **Local validation.** Reference materials (GeT-RM / Coriell PGx panel) to
   establish per-gene call rates and concordance on your own data, reported
   stratified by ancestry rather than pooled.
5. **Local frequency data.** See the population analysis: CPIC holds no Near
   Eastern frequencies for DPYD, G6PD or NUDT15, three of the four
   highest-consequence genes.
6. **Only then, the clinical tier.** Accreditation is a validation and
   documentation exercise on top of this, not a different pipeline.

## 9. Data extraction, and whether crawling is needed

It is not. Every source has a documented bulk or API route, all verified
reachable from this host. `[verified]`

| Source | Route | Notes |
|---|---|---|
| ClinPGx | `api.clinpgx.org/v1/download/file/data/<name>.zip` | redirects to S3. CC BY-SA 4.0, may not be sold |
| CPIC | PostgREST at `api.cpicpgx.org/v1/` | no key; 40 tables including allele frequencies by population |
| PharmVar | `pharmvar.org/get-download-file?name=<GENE>&...` | works without a key. The REST API now returns 401 and needs a free account key |
| gnomAD | GraphQL at `gnomad.broadinstitute.org/api` | no key. No rsID search field, so address variants by `chrom-pos-ref-alt` |
| PharmCAT | GitHub releases, plus the container | the container is the version of record |

Scraping would be slower, more fragile, and in ClinPGx's case contrary to its
robots directives. It would only be worth considering for a source with no
bulk or API route, and none of these is in that position. `[judgement]`

## 10. The honest scope

The arc that must be shown to any commercial reader, each step labelled:

| Count | What it is |
|---|---|
| 7,037 | distinct variants with at least one curated drug association in ClinPGx, at all evidence levels. Mostly single-study candidate-gene associations |
| 290 | entities reaching ClinPGx evidence level 1A or 1B |
| 131 | of those sitting in the 17 core germline ADME and drug-response genes |
| ~118 | what survives on exome data |

Presenting 7,037 as the scope of a service is the single largest credibility
risk in this whole study. `[documented, from the prior biology review]`
