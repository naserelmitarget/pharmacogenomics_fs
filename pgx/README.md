# PGx service scripts

A pharmacogenomics interpretation service built on short-read WES/WGS data.
Research use, designed so that a clinical version is a validation exercise
rather than a rebuild.

Verified working on this host (Kunpeng 920 aarch64, EulerOS) on 2026-12-02.

## Quick start

```bash
cd /home/NASER/PHARMACOGENOMICS

# 1. Environment. Builds a self-contained conda prefix inside the project.
bash pgx/env/00_create_env.sh
bash pgx/env/01_pull_containers.sh
bash pgx/env/02_check_toolchain.sh     # exits non-zero if anything is missing

# 2. Reference data. All via documented bulk downloads and public APIs.
bash pgx/download/00_download_all.sh

# 3. Local database. One DuckDB file, rebuilt from scratch each release.
./pgx/envs/pgx/bin/python pgx/db/build_local_db.py --out work/pgx.duckdb

# 4. Run a sample.
#    From a plain VCF:
bash pgx/run/run_pgx_from_vcf.sh -i sample.vcf.gz -o work/out/sample

#    From a gVCF, which must have its reference blocks expanded first:
bash pgx/run/prepare_gvcf.sh -i sample.g.vcf.gz -r GRCh38.fa -o sample.pgx.vcf.gz
bash pgx/run/run_pgx_from_vcf.sh -i sample.pgx.vcf.gz -o work/out/sample

#    Many samples:
bash pgx/run/run_batch.sh -m manifest.tsv -o work/out/cohort -j 12 -r GRCh38.fa
```

## Layout

```
pgx/
├── config/config.sh                 paths, pinned versions, QC thresholds
├── env/
│   ├── environment.yml              declared dependencies
│   ├── 00_create_env.sh             build the conda prefix + write a lock file
│   ├── 01_pull_containers.sh        pull and pin PharmCAT, record the digest
│   └── 02_check_toolchain.sh        pre-flight gate
├── download/
│   ├── 00_download_all.sh           runs the rest in order
│   ├── 01_download_clinpgx.sh       ClinPGx bulk TSV/JSON  (CC BY-SA 4.0)
│   ├── 02_download_pharmcat.sh      release positions VCF, regions BED, jar
│   ├── 03_download_cpic.sh          CPIC API dump, incl. population frequencies
│   ├── 04_download_pharmvar.sh      star-allele definitions
│   └── 05_fetch_gnomad_frequencies.py   per-ancestry frequencies incl. Middle Eastern
├── run/
│   ├── prepare_gvcf.sh              expand gVCF reference blocks
│   ├── run_pgx_from_vcf.sh          main entry point: VCF -> report
│   └── run_batch.sh                 parallel cohort runs + collation
├── lib/
│   ├── summarise_calls.py           turns missing positions into "not assessed"
│   └── collate_batch.py             cohort allele and phenotype frequencies
├── db/
│   ├── build_local_db.py            build the local DuckDB reference database
│   └── queries.sql                  worked queries
├── analysis/
│   ├── population_frequencies.py    allele burden by population group
│   └── crosscheck_sources.py        CPIC vs gnomAD, and gene prioritisation
└── envs/pgx/                        the conda environment itself
```

## Host-specific notes

- aarch64. Pick `linux-aarch64` builds; many x86 binaries fail with
  `Exec format error`. Everything needed has an aarch64 build except Aldy, so
  use PyPGx or Cyrius for CYP2D6.
- The docker bridge network is broken here, so containers run `--network none`.
  PharmCAT needs no network, and the image carries its own GRCh38 reference.
- The system JDK is Java 11 and cannot run PharmCAT 3.4.0, which needs 17+.
  The project environment supplies its own JDK.
- Outbound HTTP goes through a proxy. `curl` picks it up from the environment;
  Python's `urllib` is rejected by it, which is why the gnomAD script shells
  out to curl.

## Safety rules built into these scripts

These are not stylistic preferences. Each one prevents a specific way of
producing a confident, wrong clinical result.

1. **Genotypes below DP 20 or GQ 20 become no-calls before PharmCAT sees
   them.** PharmCAT ignores QUAL and FILTER entirely, so a variant your caller
   rejected is still used to call a star allele. On exome data, a handful of
   off-target reads can otherwise produce a confident-looking diplotype.

2. **The "missing to reference" flags are never used, and the main script
   refuses to start if they are passed.** They tell PharmCAT to treat a
   position your data never covered as a confident reference call. On exome
   data that silently converts a CYP2C19\*17 or VKORC1 carrier into a reported
   normal metaboliser. CYP3A5 is the sharpest case: the reference base is the
   functional allele, so defaulting a no-call to reference reports the
   minority phenotype as if it were established.

3. **A gVCF has its reference blocks expanded rather than being passed through
   with the gVCF check bypassed.** Bypassing the check leaves PharmCAT unable
   to see the reference calls hidden inside the blocks, so genuinely covered
   positions are treated as missing.

4. **Every run produces an explicit "not assessed" list.** A gene whose
   defining position was never covered must read "not assessed" in the report,
   never "normal". `summarise_calls.py` generates the wording.

5. **Cohort allele frequencies exclude samples with missing-position flags
   from the denominator.** Pooling them would inflate the apparent frequency
   of reference alleles.

6. **Every download and every run writes a manifest or provenance sidecar with
   SHA-256 sums and pinned versions.** That record, not the file date, is the
   version of record.

## What this stack does not do

- CYP2D6, HLA-A, HLA-B and MT-RNR1 are not called from the VCF. They need
  dedicated callers and are supplied to PharmCAT as outside calls.
- Structural variants and copy number are not interpreted by PharmCAT's
  matcher.
- Unphased data leaves some diplotypes genuinely ambiguous. These are reported
  as unresolved rather than resolved to the first listed option.

## Licence

ClinPGx bulk data is CC BY-SA 4.0: attribution required, changes must be
stated, and it may not be sold. Keep the LICENSE.txt files that ship inside
each download. PharmCAT is MPL-2.0. Check CPIC and PharmVar terms before
redistributing anything derived from them.
