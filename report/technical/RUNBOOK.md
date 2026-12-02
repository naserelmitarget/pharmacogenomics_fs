# Runbook: from a VCF to a pharmacogenomic report

Everything needed to install the toolchain and run it, assuming you have a VCF
from exome, short-read genome or long-read genome sequencing.

Verified end to end on this server (Kunpeng 920, aarch64, Huawei Cloud EulerOS)
on 2026-12-02. One genome takes about 80 seconds.

---

## 0. Before you start: does your VCF qualify?

Four things must be true, and three of them cause silent wrong answers rather
than errors if they are not.

| Requirement | Why | How to check |
|---|---|---|
| **GRCh38** | PharmCAT accepts no other build. Lifting over from GRCh37 is not a safe fix | `bcftools view -h in.vcf.gz \| grep -i "GRCh3\|hg19\|hg38"` |
| **Reference calls present** | A position absent from the VCF is treated as a no-call, **not** as reference. A variants-only VCF leaves most genes uncallable | see section 3 |
| **Depth and quality fields** | PharmCAT ignores QUAL and FILTER entirely, so filtering must happen upstream | `bcftools view -h in.vcf.gz \| grep "^##FORMAT"` |
| **Single sample, or sample named** | multi-sample VCFs work but you must say which sample | `bcftools query -l in.vcf.gz` |

The second one is the trap. If you hand over a VCF containing only the variant
sites, PharmCAT will report most genes as uncallable, and the genes it does
call may be wrong. Section 3 covers how to fix this for each input type.

---

## 1. Install

About fifteen minutes, mostly download time.

```bash
cd /home/NASER/PHARMACOGENOMICS

# 1. Conda environment, built as a self-contained prefix inside the project.
#    Nothing is installed into a shared conda root.
bash pgx/env/00_create_env.sh

# 2. The PharmCAT container, pinned by digest.
bash pgx/env/01_pull_containers.sh

# 3. Verify. Exits non-zero if anything is missing.
bash pgx/env/02_check_toolchain.sh
```

What that gives you:

| Component | Version | Why this one |
|---|---|---|
| bcftools, samtools, htslib | 1.25 | PharmCAT needs 1.18 or newer and recommends 1.24 |
| OpenJDK | 27 | PharmCAT 3.4.0 needs Java 17+; the system JDK here is 11 and cannot run it |
| WhatsHap | 2.8 | read-backed phasing, which matters for TPMT and DPYD |
| PharmCAT | 3.4.0 | interpretation; the image carries its own GRCh38 reference |
| DuckDB | 2.0.1 | the local reference database |

### Host-specific notes that will cost you a day if you miss them

- **This machine is aarch64.** Choose `linux-aarch64` builds. Everything needed
  has one except Aldy, so use PyPGx or Cyrius for CYP2D6.
- **The docker bridge network is broken here**, so containers run with
  `--network none`. PharmCAT needs no network, so this costs nothing. If you
  move to another host, that flag is harmless.
- **Outbound HTTP goes through a proxy.** `curl` picks it up from the
  environment; Python's `urllib` is rejected with a 403, which is why the
  gnomAD download script shells out to curl.

### Reference data

```bash
bash pgx/download/00_download_all.sh        # ClinPGx, CPIC, PharmCAT, PharmVar
./pgx/envs/pgx/bin/python pgx/db/build_local_db.py --out work/pgx.duckdb
```

The database build takes about nine seconds and produces 92 tables and 1.1
million rows in a single 70 MB file. Worked queries are in `pgx/db/queries.sql`.

All sources use documented bulk downloads or public APIs. Nothing is scraped.

---

## 2. The quickest possible run

If you already have a VCF with reference calls present:

```bash
bash pgx/run/run_pgx_from_vcf.sh -i sample.vcf.gz -o work/out/sample
```

Outputs in `work/out/sample/`:

| File | What it is |
|---|---|
| `*.report.html` / `.report.json` / `.report.tsv` | the prescribing report |
| `*.gene_calls.tsv` | one row per gene with a call status |
| `*.not_assessed.tsv` | **read this one**: the genes a report must not describe as normal |
| `*.qc_gate.tsv` | how many genotypes were rejected as low quality |
| `*.provenance.json` | every version and checksum needed to reproduce the run |
| `*.match.json` / `.phenotype.json` | PharmCAT intermediates |

---

## 3. Preparing input, by sequencing type

### 3a. Short-read genome, gVCF (the usual case)

A gVCF already contains the reference calls, but hidden inside reference blocks
that PharmCAT cannot read. They must be expanded first.

```bash
bash pgx/run/prepare_gvcf.sh \
  -i sample.hard-filtered.gvcf.gz \
  -r /path/to/GRCh38.fa \
  -o work/test/sample.pgx.vcf.gz --threads 16

bash pgx/run/run_pgx_from_vcf.sh -i work/test/sample.pgx.vcf.gz -o work/out/sample
```

Measured on a DRAGEN whole-genome gVCF: 98,888 records within the
pharmacogenomic regions expanded to 1,546,424 per-base records in 12 seconds.

Do **not** instead pass PharmCAT's `-G` flag on a raw gVCF. That only silences
the gVCF check. It does not expand the blocks, so genuinely covered positions
are still treated as missing.

### 3b. Short-read genome or exome, variants-only VCF

This is the hardest case, because the information is not in the file. A
variants-only VCF cannot distinguish "reference here" from "never sequenced
here", and those mean opposite things clinically.

Options, best first:

1. **Go back for the gVCF or the CRAM.** This is the only route that gives a
   correct answer.
2. **Force-call from the CRAM** at the 1,226 positions:
   ```bash
   gatk HaplotypeCaller -R GRCh38.fa -I sample.cram \
     --alleles PharmCAT/pharmcat_positions.vcf \
     -L PharmCAT/pharmcat_positions.vcf -ip 20 \
     --max-mnp-distance 1 --output-mode EMIT_ALL_ACTIVE_SITES \
     -O sample.pgx.vcf.gz
   ```
3. **Run it as is and accept a reduced report.** Every gene without a call is
   reported as not assessed. This is honest but low yield.

**Never** use `--missing-to-ref`, `--absent-to-ref` or `--unspecified-to-ref`
to make the problem go away. They tell PharmCAT to treat a position your data
never covered as a confident reference call. On exome data that silently turns
a CYP2C19\*17 or VKORC1 carrier into a reported normal metaboliser. The main
script refuses to start if they are passed.

### 3c. Exome specifically

Exome data works, but it is a reduced product and the report must say so.
Three genes become uncallable (VKORC1, CYP3A5, IFNL3) and several alleles are
lost. See `report/ANSWERS.md` section 4 for the exact list.

Check your capture kit rather than assuming kits behave alike:

```bash
./pgx/envs/pgx/bin/python \
  deliverables/2026-12-01-pgx-service-feasibility/04-technical/poc/classify_pgx_positions.py \
  --kit-bed your_kit.bed --pad 50
```

Add `--min-dp 30` to the run for exome input. Off-target reads at these
positions are shallow and scattered, and a confident-looking genotype built
from five reads is worse than no genotype.

### 3d. Long-read genome

The same pipeline works, and the VCF is usually already phased, which the
pipeline detects and preserves.

```bash
bash pgx/run/run_pgx_from_vcf.sh -i sample.longread.vcf.gz -o work/out/sample
```

Three differences worth knowing:

- **Phase is preserved.** If the VCF carries `FORMAT/PS`, the pipeline keeps it
  and PharmCAT matches each strand directly. This settles TPMT \*3A versus
  \*3B/\*3C, which short reads cannot.
- **The quality gate may need loosening.** Long-read callers assign genotype
  quality differently. Check what fraction the gate rejects in
  `*.qc_gate.tsv`, and if it is large, lower `--min-gq` rather than disabling
  the gate.
- **The structural genes still need their own callers.** A long-read VCF of
  small variants does not by itself solve CYP2D6 or HLA. The advantage is real
  but it is realised by running a long-read-aware caller over the alignments,
  not by handing PharmCAT a VCF. See `LONGREAD.md`.

---

## 4. The four genes that need something else

PharmCAT will not call these from any VCF. They are supplied as an outside-call
file, which **overrides** the matcher.

| Gene | Tool | Modality |
|---|---|---|
| CYP2D6 | Cyrius, StellarPGx or PyPGx | genome; not recommended from exome |
| HLA-A, HLA-B | OptiType or equivalent; must be 2-field | genome |
| MT-RNR1 | heteroplasmy-aware chrM genotype | any |

Format: a TSV of gene, diplotype, phenotype, activity score. Save it as
`<sample>.outside.tsv` and pass it:

```bash
bash pgx/run/run_pgx_from_vcf.sh -i sample.vcf.gz -o work/out/sample \
     --outside sample.outside.tsv
```

Until these are installed and locally validated, those genes must be reported
as not assessed. HLA-B carries two of the highest-consequence associations in
the field, so this gap is a priority rather than a footnote.

---

## 5. Many samples

```bash
bash pgx/run/run_batch.sh -m manifest.tsv -o work/out/cohort -j 12 -t 6 -r GRCh38.fa
```

Manifest is a TSV with a header:

```
sample_id	path	type	population	superpop	sex
HG03683	/data/HG03683.g.vcf.gz	gvcf	BEB	SAS	male
NA12878	/data/NA12878.vcf.gz	vcf	CEU	EUR	female
```

`type` is `gvcf` or `vcf`. Optional columns are carried into the collated
output, and an `outside_calls` column is picked up if present.

Collated results: per-sample diplotypes, allele frequencies by population,
phenotype frequencies, per-gene call rates, and per-sample actionable counts.

On this host, 12 concurrent samples at 6 threads each is comfortable, which is
of order 500 samples an hour. Throughput is not the constraint; validation is.

---

## 6. Reading the output honestly

### Always open `*.not_assessed.tsv` first

It lists every gene that is not a clean call, with wording for the report. A
gene whose defining position was never covered must read "not assessed", never
"normal". The distinction is the whole point.

### Four call statuses

| Status | Meaning | What a report should say |
|---|---|---|
| `called` | clean | the diplotype and phenotype |
| `called_with_missing_positions` | a diplotype was returned, but some defining positions were absent | the diplotype, **and** that it is conditional on the missing positions |
| `ambiguous` | several equally scoring diplotypes | unresolved. Never resolve to the first listed option |
| `not_called` | no match, or the gene needs a dedicated caller | not assessed, and why |

### The quality gate

Genotypes below depth 20 or genotype quality 20 become explicit no-calls before
PharmCAT sees them. On a whole genome this typically rejects around 1%. If
`*.qc_gate.tsv` shows a much larger fraction, the input is shallower than
expected at these positions and the report should carry that caveat.

### Provenance

`*.provenance.json` records the container digest, the allele-definition version,
tool versions, the input checksum and the gate settings. That record, not the
file date, is the version of reference for a result.

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `is a gVCF file, which is not currently supported` | gVCF blocks, or stale `##GVCFBlock` header lines left behind after expansion | run `prepare_gvcf.sh`, which expands the blocks and strips the headers |
| `could not merge FORMAT tag AD` | caller-specific FORMAT fields breaking the multiallelic merge | handled automatically: the pipeline reduces FORMAT to GT and PS |
| `index: failed to create index` | PharmCAT indexes its input in place and the mount was read-only | handled automatically |
| Most genes report as not called | variants-only VCF with no reference calls | see section 3b |
| `WARNING: ignore ... not a valid GT format for INDELs` | reference-only records carry `ALT=.`, meaningless for an indel | handled automatically by merging against the positions VCF |
| Java version error | the system JDK is 11 | use the project environment: `export PATH=pgx/envs/pgx/bin:$PATH` |
| Container network error | the docker bridge is broken on this host | already handled by `--network none` |

---

## 8. What this pipeline will not do

- Call CYP2D6, HLA-A, HLA-B or MT-RNR1 from a VCF.
- Interpret structural variants or copy number. PharmCAT's matcher ignores them.
- Resolve phase that is not in the data. Ambiguous diplotypes stay ambiguous.
- Produce a clinical result. This is research use until a local validation
  against reference materials establishes per-gene call rates on your own data,
  reported stratified by ancestry rather than pooled.
