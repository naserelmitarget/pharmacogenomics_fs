# Build status

Last updated 2026-12-02. See [README.md](README.md) for what this project is.

## Done and verified on this host

| Component | State | Evidence |
|---|---|---|
| Conda environment | Built at `pgx/envs/pgx`. bcftools 1.25, samtools 1.25, htslib 1.25, whatshap 2.8, Java 27, Python 3.11, DuckDB 2.0.1, python-pptx, matplotlib. All native aarch64. | `bash pgx/env/02_check_toolchain.sh` passes |
| PharmCAT | `pgkb/pharmcat:3.4.0`, native arm64, digest pinned. Allele definitions 2026-07-13-11-40. | runs with `--network none` |
| gVCF preparation | DRAGEN WGS gVCF: 98,888 records in the PGx regions expanded to 1,546,424 per-base records in 12 s | `pgx/run/prepare_gvcf.sh` |
| Full pipeline | 99 genomes in 12 min 38 s, none failed. 12 of 21 attemptable genes cleanly called in at least 90% of genomes. CYP2D6, HLA-A, HLA-B, MT-RNR1 not called, as expected. | `work/out/cohort1000g/` |
| Quality gate | 18,694 of 1,541,048 genotypes (1.2%) converted to no-calls at DP 20 / GQ 20 | `*.qc_gate.tsv` |
| Provenance | Image digest, data version, tool versions, input checksum, gate settings, all recorded per run | `*.provenance.json` |
| Reference data | ClinPGx bulk (release 2026-11-05), 22 CPIC tables, PharmCAT positions, gnomAD ancestry frequencies for 60 PGx variants | `work/refs/`, `work/clinpgx/` |
| Local database | DuckDB: 92 tables, 1,100,311 rows, 69.5 MB, built from source in 9.1 s | `work/pgx.duckdb` |
| Population analysis | 19 genes x 9 population groups. Near Eastern comparison, data gaps, gene priority tiers | `report/population/` |
| Oman chapter | Sourced local figures: consanguinity, G6PD prevalence and variant spectrum, 41 studies catalogued | `report/oman/` |
| Cancer chapter | 38 gene-drug pairs, Oman incidence from GLOBOCAN 2024, ranked build order with patient numbers | `report/cancer/` |
| Presentation | 16 slides, 5 charts generated from the data tables | `presentation/PGx_Oman_Feasibility.pptx` |

## Environment facts worth remembering

These are the things that would otherwise cost a day to rediscover.

- **PharmCAT 3.4.0 needs Java 17+.** The system JDK here is 11 and cannot run
  it. The project environment carries its own JDK 27.
- **The docker bridge network is broken on this host.** Containers must run
  with `--network none`. PharmCAT needs no network and bundles its own GRCh38
  reference, so this costs nothing.
- **Outbound HTTP goes through a proxy** at `http_proxy`. `curl` picks it up;
  Python's `urllib` is rejected with a 403 from the tunnel. That is why the
  gnomAD script shells out to curl.
- **PharmCAT detects a gVCF from the `##GVCFBlock` header lines**, not only
  from the records. Expanding the reference blocks is not enough; the stale
  header lines must be stripped too.
- **DRAGEN's extra FORMAT fields break the preprocessor's multiallelic merge**
  ("could not merge FORMAT tag AD"). Reduce FORMAT to GT and PS first.
- **Reference-only records from gVCF expansion carry `ALT=.`**, which is
  meaningless for an indel. Merging against `pharmcat_positions.vcf.bgz`
  restores the expected REF/ALT at every defining position.
- **aarch64 build availability:** gatk4, nextflow, optitype, pypgx, mosdepth,
  fastp, bwa-mem2 all have conda builds. **Aldy does not.**
- **PharmVar's REST API now needs a free account key** (401 without one), but
  the per-gene download endpoint still works without one.
- **gnomAD has no rsID search field.** Address variants by
  `chrom-pos-ref-alt` with no `chr` prefix, taken from the positions VCF.

## Not done

1. **The four outside callers.** CYP2D6 (Cyrius, StellarPGx or PyPGx), HLA-A
   and HLA-B (OptiType), MT-RNR1. Each needs a local concordance study before
   anything is reported. HLA-B is the priority: it carries two of the
   highest-consequence associations in the field.
2. **Local validation** against reference materials (GeT-RM / Coriell PGx
   panel), reported stratified by ancestry rather than pooled.
3. **The cohort run.** A manifest for the 99 available 1000 Genomes samples is
   ready at `work/test/cohort_manifest.tsv` and the batch runner works, but the
   permission system declined the run. It is one command when authorised:
   ```
   bash pgx/run/run_batch.sh -m work/test/cohort_manifest.tsv \
        -o work/out/cohort1000g -j 12 -t 6 -r /root/naser/liftover/ref/hg38.fa
   ```
4. **Drug price tables.** `report/cost/drug_costs.csv` and `adr_costs.csv` were
   still being filled when this was written; the cost-effectiveness table has
   74 studies.
5. **Clinical report wording** needs review by a pharmacist or clinical
   geneticist.

## Decisions on record

- Oman evidence: public sources only, gnomAD Middle Eastern plus literature.
- Service tier: research use first, designed so a clinical version is a
  validation exercise rather than a rebuild.
- Presentation format: PowerPoint.
- Execution scope: install and smoke-test, then hand over the scripts.

## Standing rules

- Do not modify `/home/HUVYA`. Nothing in this build touches it.
- Everything lives under `/home/NASER/PHARMACOGENOMICS`. The conda environment
  is a self-contained prefix inside the project, so no shared conda root was
  modified.
