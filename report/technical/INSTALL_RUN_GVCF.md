# Install and run: pharmacogenomics from gVCF files

A step-by-step guide for turning WES or WGS gVCF files into pharmacogenomic
(PGx) reports with PharmCAT. Every command here was run on this project's
server (Kunpeng 920, aarch64) unless the text says otherwise. Section 12 lists
what was tested and what was not.

Research use only. No result from this pipeline should reach a prescriber
without the local validation described in section 12.

---

## 1. What this does, and what it does not

**Does:** reads a gVCF, makes the reference calls explicit, rejects
low-confidence genotypes, and runs PharmCAT 3.4.0 to give star-allele
diplotypes, predicted phenotypes and CPIC/DPWG recommendations for **21 genes**.

**Does not:** call **CYP2D6, HLA-A, HLA-B or MT-RNR1**. A VCF or gVCF cannot
express these results, because they come from the sequencing reads. The
pipeline reports those four as *not assessed*. Section 9 explains how to add
them.

A gVCF alone is therefore never enough for the full 25-gene set. It does not
matter whether the sample was a genome: the DNA is sequenced either way, but the
information for those four genes has to be extracted from a BAM or CRAM.

## 2. Requirements

| Need | Notes |
|---|---|
| Linux, 64-bit | tested on aarch64; x86-64 is expected to work, untested |
| Docker | the PharmCAT image is run with `--network none` |
| conda or mamba | builds a self-contained environment inside the project |
| About 4 GB free disk per project | the environment is about 2 GB |
| A GRCh38 reference FASTA with its `.fai` index | must match the one used to make the gVCF (section 3) |
| gVCFs on **GRCh38** | PharmCAT accepts no other build; lifting over is not a safe fix |

A 30x genome gVCF is about 4 GB as input, but only the small pharmacogenomic
regions are read. Each sample leaves about 5 MB of results.

## 3. Install

From the project folder:

```bash
bash pgx/env/00_create_env.sh
```

Builds the conda environment (bcftools, samtools, Java 17+, WhatsHap, Python)
in `pgx/envs/pgx`. Nothing is installed into a shared conda.

```bash
bash pgx/env/01_pull_containers.sh
```

Pulls PharmCAT 3.4.0 and records its image digest.

```bash
bash pgx/env/02_check_toolchain.sh
```

Verifies everything and exits non-zero if something is missing. Do not continue
until it ends with `Toolchain OK.`

**On a different machine.** The scripts read their locations from
`pgx/config/config.sh`. Override them with environment variables rather than
editing the file:

```bash
export PGX_ROOT=/path/to/this/project
export CONDA_ROOT=/path/to/your/miniforge3
```

### Reference FASTA

`prepare_gvcf.sh` needs the reference to expand reference blocks, and it must be
the reference the gVCF was aligned to, with the same contig names (`chr1` or
`1`). On this server a UCSC-style hg38 with `chr` names is used:

```bash
samtools faidx /path/to/hg38.fa
```

If you need to fetch one, UCSC publishes `hg38.fa.gz` at
`https://hgdownload.soe.ucsc.edu/goldenPath/hg38/bigZips/`. Check that its
contig names match your gVCF before using it.

**Soft-masked references are handled, but know why.** The UCSC file writes
repeats in lower case. Expanding gVCF blocks copies those lower-case bases into
the REF column, and PharmCAT compares them case-sensitively. Before this was
fixed, nearly half the expanded records had a lower-case REF, and every
defining position inside a masked repeat was dropped without any error. The
effect was large: VKORC1, whose single position sits in a masked repeat, came
back as not called in 56 of 99 genomes, and DPYD, RYR1, CYP3A4 and CYP2B6 lost
many positions. `run_pgx_from_vcf.sh` now upper-cases REF and ALT and logs how
many records it changed, so this is safe, but if you build your own input
upper-case it too.

## 4. Check a gVCF before running it

Three quick checks catch most problems.

```bash
bcftools view -h sample.g.vcf.gz | grep -E "^##contig=<ID=chr1,|^#CHROM"
```

The contig should be `chr1` if your reference uses `chr` names, and the sample
name must be what you expect.

```bash
bcftools view -h sample.g.vcf.gz | grep -c GVCFBlock
```

A non-zero count confirms it is a block-style gVCF, which is what
`prepare_gvcf.sh` is for.

```bash
bcftools view -h sample.g.vcf.gz | grep -oP '(?<=^##FORMAT=<ID=)(DP|GQ)\b'
```

You want both `DP` and `GQ`. Without them the quality gate cannot work and the
run says so; the calls are then unfiltered.

## 5. Run one sample

Two steps. The first expands the gVCF's reference blocks inside the
pharmacogenomic regions:

```bash
bash pgx/run/prepare_gvcf.sh -i sample.g.vcf.gz -r /path/to/hg38.fa -o work/test/sample.pgx.vcf.gz --threads 16
```

The second runs the pipeline:

```bash
bash pgx/run/run_pgx_from_vcf.sh -i work/test/sample.pgx.vcf.gz -o work/out/sample --threads 16
```

### Why the first step cannot be skipped

PharmCAT needs a genotype at **every** allele-defining position, including
homozygous-reference ones. A position that is missing from the file is treated
as a no-call, not as reference. A gVCF holds the reference calls, but inside
blocks that PharmCAT cannot read.

Do not pass PharmCAT's `-G` flag instead. It silences the gVCF check but does
not expand the blocks, so genuinely covered positions are still treated as
missing.

### What the pipeline does for you

1. Checks the build is not GRCh37.
2. Keeps only the PharmCAT regions, for speed.
3. Turns genotypes below depth 20 or quality 20 into no-calls, because PharmCAT
   ignores `QUAL` and `FILTER` entirely.
4. Reduces `FORMAT` to `GT` (and `PS` if present) and merges with
   `pharmcat_positions.vcf.bgz` so indel-defined positions have the right
   REF/ALT.
5. Runs the PharmCAT pipeline in the pinned container.
6. Writes the *not assessed* list and a provenance file.

It refuses to start if `--missing-to-ref`, `--absent-to-ref` or
`--unspecified-to-ref` is passed. Those flags make PharmCAT treat a position
your data never covered as a confident normal result. On exome data that
silently turns a CYP2C19\*17 or VKORC1 carrier into a reported normal
metaboliser.

## 6. Run many samples

Make a tab-separated manifest with a header:

```
sample_id	path	type	population	superpop	sex
HG03683	/data/HG03683.hard-filtered.gvcf.gz	gvcf	BEB	SAS	male
NA12878	/data/NA12878.hard-filtered.gvcf.gz	gvcf	CEU	EUR	female
```

`type` is `gvcf` or `vcf`. The last three columns are optional and are carried
into the cohort tables; an `outside_calls` column is picked up if present.

```bash
bash pgx/run/run_batch.sh -m manifest.tsv -o work/out/cohort -j 12 -t 6 -r /path/to/hg38.fa
```

`-j` is how many samples run at once and `-t` the threads each uses. Twelve
samples at six threads each was comfortable on a 192-core server.

Progress is in `work/out/cohort/status.tsv`, one line per finished sample,
`OK` or `FAILED`. A failed sample's log is `work/out/cohort/logs/<sample>.log`.
The batch does not stop on a failure.

To retry only failures, make a manifest of just those samples and run the batch
again into a new output folder. The batch does not resume.

At the end it collates results into `work/out/cohort/cohort.*.tsv`:

| File | Contents |
|---|---|
| `cohort.diplotypes.tsv` | one row per sample and gene: diplotype, phenotype, call status |
| `cohort.allele_counts.tsv` | allele frequencies per gene and population group |
| `cohort.phenotype_counts.tsv` | phenotype counts per gene and population group |
| `cohort.callrate.tsv` | per gene, how often a confident call was obtained |
| `cohort.actionable.tsv` | per sample, the number of actionable phenotypes |

Allele frequencies count only samples where the gene was confidently called.
Samples with a missing-position flag are left out of the denominator, because
pooling them would inflate the frequency of reference alleles.

## 7. What you get per sample

| File | What it is |
|---|---|
| `*.report.html`, `*.report.json`, `*.report.tsv` | the PharmCAT report |
| `*.gene_calls.tsv` | one row per gene with a call status |
| `*.not_assessed.tsv` | **read this first**: genes a report must not describe as normal |
| `*.qc_gate.tsv` | how many genotypes the quality gate rejected |
| `*.provenance.json` | container digest, allele-definition version, tool versions, input checksum, gate settings |
| `*.match.json`, `*.phenotype.json` | PharmCAT intermediates |

## 8. Reading the results

| Status | Meaning | What a report should say |
|---|---|---|
| `called` | clean call | the diplotype and phenotype |
| `called_with_missing_positions` | a diplotype was returned, but some defining positions were absent or alleles could not be evaluated | the diplotype, **and** that it is conditional |
| `ambiguous` | several equally scoring diplotypes | unresolved; never take the first listed |
| `not_called` | no match, or the gene needs a dedicated caller | not assessed, and why |

Across 99 genomes, the genes most often returned as conditional or ambiguous
were CYP2B6, DPYD, RYR1, SLCO1B1, G6PD and NAT2. Treat those results as
conditional. The cause of the lowest rates is only partly understood (section 12).

The quality gate typically rejects around 1% of genotypes on a 30x genome. If
`*.qc_gate.tsv` shows much more, the sample is shallower than expected at these
positions.

## 9. Adding CYP2D6, HLA-A, HLA-B and MT-RNR1

**Status: described from PharmCAT's own documentation. Not installed or run in
this project.**

These need **reads** (BAM, CRAM or FASTQ), not a gVCF. Their results are given
to PharmCAT as an outside-call file, which overrides the matcher.

| Gene | Tool family | Notes |
|---|---|---|
| HLA-A, HLA-B | OptiType, run through the nf-core/hlatyping pipeline | from WGS or WES; PharmCAT needs **two-field** results such as `*57:01` |
| CYP2D6 | Cyrius, StellarPGx or PyPGx | genome data; PharmCAT advises against calling it from exome |
| MT-RNR1 | a heteroplasmy-aware chrM genotype | any modality |

PharmCAT's own team checked OptiType on 203 samples from the 1000 Genomes
project. It misassigned 3 of them, which had unusually low read counts in the
HLA region. The documentation advises using as high coverage as possible.

The outside-call file is tab-separated: gene, diplotype, phenotype, activity
score. The HLA-B line below has two tabs between the gene and the result:

```
CYP2D6	*1/*3
HLA-B		*57:01 positive
MT-RNR1	1555A>G
```

Save it as `<sample>.outside.tsv` and pass it:

```bash
bash pgx/run/run_pgx_from_vcf.sh -i work/test/sample.pgx.vcf.gz -o work/out/sample --outside sample.outside.tsv
```

OptiType, PyPGx and GATK all solved as aarch64 conda packages in a dependency
check on this server. Aldy did not, and its licence also forbids diagnostic use.

## 10. Settings that matter

| Option | Default | When to change it |
|---|---|---|
| `--min-dp` | 20 | raise to 30 for exome data; off-target reads at these positions are shallow |
| `--min-gq` | 20 | lower only after checking how much the gate rejects, never disable it |
| `--threads` | 16 | per sample |
| `-j` in `run_batch.sh` | 8 | samples in parallel |
| `--keep-intermediate` | off | keeps the working files for debugging |

## 11. Troubleshooting

| What you see | Cause | What to do |
|---|---|---|
| `is a gVCF file, which is not currently supported` | gVCF blocks or stale `##GVCFBlock` header lines | run `prepare_gvcf.sh`; it expands the blocks and strips the headers |
| `could not merge FORMAT tag AD` | caller-specific FORMAT fields | handled automatically |
| `index: failed to create index` | PharmCAT writes its index beside its input | handled automatically |
| Most genes report `not_called` | no reference calls in the file | use a gVCF, or force-call from the CRAM |
| `Malformed gVCF: INFO/END ... overlaps the next record` | a quirk of DRAGEN gVCFs seen on the test genome | a warning; the run continued |
| `ignore ... ALT=. ... not a valid GT format for INDELs` | reference-only records at indel positions | expected; the merge step restores those positions |
| Two reports per sample, one showing `*38/*38` for CYP2C19 | `pharmcat_positions.vcf` carries a built-in all-reference sample named `PharmCAT`; merging it in makes PharmCAT treat it as a second sample | fixed: the merge now drops it, and the collator ignores any `.PharmCAT.` report. Cohort frequency tables built before the fix are meaningless |
| Genes unexpectedly `not_called`, especially VKORC1, with no error | lower-case REF bases from a soft-masked reference | fixed in `run_pgx_from_vcf.sh`; the log line `records with a lower-case REF base` shows how many were corrected |
| Java version error | the system JDK is older than 17 | `export PATH=$PWD/pgx/envs/pgx/bin:$PATH` |
| Container network error | a docker bridge fault on this server | already handled by `--network none` |

## 12. What was tested and what was not

**Tested.**

- Install and toolchain check on aarch64.
- One DRAGEN whole-genome gVCF from the 1000 Genomes demo set, end to end: 21 of
  25 genes called, about 80 seconds.
- A batch over all 99 genomes in the demo set: no failures, 12 minutes 38
  seconds, about 470 genomes an hour at 12 samples and 6 threads each. 12 of the
  21 attemptable genes were cleanly called in at least 90% of genomes, 6 in 50
  to 89%, and 3 (CYP2B6, DPYD, RYR1) in under 50%. Allele frequencies agreed
  with CPIC's published frequencies in 38 of 39 comparisons by ancestry. This is
  a plausibility check, not validation: the cohort is small and includes related
  people.

**Not tested.**

- **Any exome.** The exome claims in this project (VKORC1, CYP3A5 and IFNL3
  uncallable; some alleles lost) come from where the allele-defining positions
  fall relative to capture, not from a run.
- **Outside callers for CYP2D6, HLA and MT-RNR1.** Section 9 is from
  PharmCAT's documentation.
- **Accuracy.** No call was checked against a truth set, so there are no
  concordance figures.
- **An x86-64 machine.**

Before any result is used clinically, run the pipeline on reference materials
(for example the GeT-RM panel) and report per-gene call rates and concordance
by ancestry, not pooled.
