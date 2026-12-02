# PGx service workflow outline (Nextflow DSL2)

Status: a design outline. Nothing here has been run. The per-sample logic is in `poc/pgx_from_cram.sh`. Tags: [high] = from PharmCAT docs or verified, [med] = documented elsewhere or standard practice, [guess] = estimate.

## Engine choice

- **Nextflow DSL2**, with **nf-core/sarek 3.12.0** as the FASTQ to CRAM/VCF backbone. Sarek already runs bwa-mem2, markduplicates, BQSR, HaplotypeCaller/DeepVariant and MultiQC on GRCh38. StellarPGx and nf-core/hlatyping are Nextflow too, so the service runs on a single engine. [high]
- The PharmCAT **dockstore WDL** (`PharmCAT/dockstore/pipeline/PharmCAT_Pipeline.wdl`) is one task: VCF to report on Cromwell/Terra. Its container is set by tag (`pgkb/pharmcat:3.4.0`, line 167), not by digest. Use it only if the service runs on Terra/AnVIL. [high]
- Snakemake would also work. On this host it is broken (`pulp` API error), and it has no ready ecosystem for the upstream part. [high for the local error]

## DAG

```
samplesheet.csv (schema-validated: sample, sex_reported, assay=WES|WGS, kit_bed, fastq_1, fastq_2 | cram)
  │
  ├─ SAREK (pinned revision 3.12.0, -profile apptainer, igenomes off, custom GRCh38 no-alt + decoy)
  │    FASTQ → fastp → bwa-mem2 → markdup → BQSR → CRAM (+ MultiQC, mosdepth)
  │
  ├─ QC_IDENTITY ── sex check (chrX het rate / chrY depth), fingerprint vs expected (somalier)  ──► GATE 1
  │
  ├─ PGX_FORCE_CALL   gatk HC --alleles pharmcat_positions.vcf.bgz -L positions (ploidy by sex)  [one tool]
  ├─ PGX_GT_QC        bcftools +setGT: DP<20 | GQ<20 → ./.                                    [one tool]
  ├─ PGX_DEPTH        samtools depth -a at 1,226 positions → per-gene callable fraction        [one tool]
  ├─ PGX_PHASE        whatshap phase (adds PS)                                                  [one tool]
  ├─ PCAT_PREPROCESS  pharmcat_vcf_preprocessor (no -0, no --absent-to-ref)                     [one tool]
  │        └─ GATE 2: per gene, a core actionable position missing → gene flagged "not assessed"
  │
  ├─ CYP2D6_CALL  (assay==WGS only)  Cyrius ∥ StellarPGx ∥ (Aldy|PyPGx, licence permitting)
  │        └─ CYP2D6_CONSENSUS: agree → call; disagree → no call + review flag
  ├─ HLA_CALL     OptiType (via nf-core/hlatyping module) → 2-field HLA-A, HLA-B
  ├─ MTRNR1_CALL  chrM genotype at m.1555A>G, m.1494C>T, m.1095T>C (heteroplasmy reported)  [med]
  ├─ OUTSIDE_TSV  merge into <sample>.outside.tsv (UTF-8; Outside-Call-Format.md)
  │
  ├─ PHARMCAT     java -jar pharmcat.jar -matcher -phenotyper -reporter -reporterJson -reporterHtml
  │                -reporterCallsOnlyTsv -po <sample>.outside.tsv
  ├─ REPORT_QC    parse report.json: no-call genes, "OR" ambiguous diplotypes, missing positions,
  │                outside-call warnings → QC pass/fail table                                    ──► GATE 3
  └─ PROVENANCE   pipeline revision, container digests, FASTA + .fai sha256, pharmcat_positions sha256,
                   PharmCAT version + dataVersion (report.json), samplesheet sha256, params JSON
```

## Contracts and gates

| Gate | Blocks on | Operator override |
|---|---|---|
| 0 Samplesheet | schema fail; duplicate sample id; WES row without `kit_bed` | none |
| 1 Identity | reported sex differs from genetic sex; fingerprint mismatch; contamination > 2 % (VerifyBamID2) [med] | documented ticket only |
| 2 Coverage | **WGS**: < 98 % of the 1,226 positions with DP ≥ 20 [guess threshold]. **WES**: any gene whose core actionable positions are uncovered is reported as *not assessed* rather than failing the sample | per-gene, logged |
| 3 Report | PharmCAT version or dataVersion differs from the pinned value; outside-call parse warnings | none |

## Reference assets (locked once, checksummed)

- Alignment FASTA: GRCh38 analysis set, no ALT contigs, with hs38d1 decoy (`GCA_000001405.15_GRCh38_no_alt_plus_hs38d1_analysis_set`). The `chr` prefix matches PharmCAT requirement 5. [med]
- PharmCAT normalisation FASTA: `reference.fna.bgz` from Zenodo 7288118. PharmCAT/docs/using/VCF-Preprocessor.md says it is built from GCA_000001405.15 full_plus_hs38d1 with `chr*_` contigs removed, so primary-chromosome coordinates are the same. [high]
- `pharmcat_positions.vcf.bgz` and `pharmcat_regions.bed` from the pinned PharmCAT release (3.4.0).

## Profiles and CI

- Profiles: `apptainer` (HPC), `docker` (dev), `awsbatch` or `google` (cloud). No hard-coded paths. Resource labels: `process_single` for PharmCAT (≈200 MB RAM measured per Runtime-Cost.md) and `process_high` for alignment.
- CI on every pull request:
  - `nextflow lint` plus a `-stub` dry run
  - fixtures:
    - `PharmCAT/docs/examples/pharmcat.example.vcf` (all 1,226 positions, Sample_1)
    - `multisample.vcf` (Sample_1, Sample_2)
    - `pharmcat.example.outsideCall.tsv` (CYP2D6, HLA-B, MT-RNR1)
  - snapshot test against the shipped `pharmcat.example.report.tsv/json`, ignoring the timestamp
  - fail on checksum drift of the reference assets
- What breaks `-resume`: a changed container tag or digest, `publishDir` edits, or reference path changes. Pin by digest so none of these change silently.
