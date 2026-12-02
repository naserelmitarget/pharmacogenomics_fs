# Research-use PGx service on short-read WES/WGS: technical stack and data extraction

Piece 4 of the feasibility study. Date 2026-12-01. Author: bioinformatician agent.

Tags:
- [high] = verified here against a file path or a live response
- [med] = documented by a source I read but did not test
- [guess] = my estimate

All `PharmCAT/...` paths are relative to `/home/naser/Documents/claude/HUVYA/Pharmacogenomics/`.

Companion files in this folder:
- `tools_table.csv`: 32 tools and databases
- `extraction_routes.md`: bulk vs API vs scraping, per source
- `pipeline_sketch.md`: Nextflow DAG, gates, CI
- `poc/` scripts:
  - `polite_fetch.py`
  - `classify_pgx_positions.py` and its output `pharmcat_positions_classified.tsv`
  - `check_toolchain.sh`
  - `pgx_from_cram.sh` (a template that has not been run)

---

## 0. Bottom line

1. **Stack.**
   - Backbone: nf-core/sarek 3.12.0 (bwa-mem2, GRCh38 no-ALT + decoy, HaplotypeCaller or DeepVariant).
   - PGx genotyping: a dedicated force-genotyping step at the 1,226 PharmCAT positions.
   - Interpretation: PharmCAT 3.4.0 (preprocessor → matcher → phenotyper → reporter).
   - Outside calls:
     - CYP2D6 from Cyrius or StellarPGx (WGS only)
     - HLA-A/B from OptiType
     - MT-RNR1 from the chrM genotype
   - Everything runs in digest-pinned containers under Nextflow, with a provenance sidecar per sample.
2. **WGS 30x is the product. WES is a degraded product.**
   - 9 of the 1,226 PharmCAT positions sit more than 100 bp from any exon of the canonical transcript, or between genes, so capture kits normally miss them.
   - These 9 include the defining variants of CYP2C19\*17, CYP3A5\*3, CYP3A4\*22, VKORC1 −1639G>A, UGT1A1\*80, DPYD HapB3 (intronic SNP), IFNL3 rs12979860 and the CYP2C rs12777823 POI.
   - That makes VKORC1, IFNL3 and CYP3A5 effectively uncallable from WES. CYP2C19 loses \*17.
   - PharmCAT itself advises against CYP2D6 from WES. [high]
3. **Data extraction.**
   - ClinPGx: bulk downloads (CC BY-SA 4.0, monthly).
   - CPIC: database dump plus PostgREST change checks.
   - PharmVar: versioned downloads.
   - PGxDB: API only for context.
   - **No scraping.** ClinPGx robots.txt disallows Anthropic/Claude agents and declares `ai-train=no`.
   - The interpretation itself must use the definitions bundled in the pinned PharmCAT release, not live databases. [high]
4. **Local toolchain.**
   - PharmCAT could not be run end to end on this host:
     - bcftools 1.13 and samtools 1.13 are below the 1.18 minimum
     - bgzip is missing
     - Docker is not usable by this user (daemon permission)
     - there is no PharmCAT jar
     - my request to download the release jar was denied by the permission system
   - 9 offline preprocessor unit tests pass on a scratch copy. [high]

---

## 1. End-to-end pipeline

```
FASTQ ─► fastp ─► bwa-mem2 (GRCh38 no-ALT + hs38d1) ─► markdup ─► BQSR ─► CRAM
  CRAM ─► genome-wide HC gVCF or DeepVariant (archive, research)                 [not PharmCAT input]
  CRAM ─► HC --alleles pharmcat_positions -L positions (force-call, sex-aware ploidy)
       ─► bcftools +setGT (DP<20 | GQ<20 → ./.) ─► WhatsHap (PS) ─► pharmcat_vcf_preprocessor
       ─► PharmCAT: Named Allele Matcher ─► Phenotyper (+ outside calls) ─► Reporter
  CRAM ─► Cyrius / StellarPGx (CYP2D6, WGS)      ┐
  CRAM ─► OptiType (HLA-A, HLA-B)                 ├─► <sample>.outside.tsv ─► Phenotyper
  CRAM ─► chrM genotype (MT-RNR1)                 ┘
```

### 1.1 What PharmCAT requires of the input VCF

| Property | What PharmCAT says | Source |
|---|---|---|
| Columns | Only `CHROM, POS, REF, ALT, FORMAT/GT` are required. `FORMAT/PS` is supported since 3.0. `FORMAT/AD` and `INFO/END` are used for simple checks | `PharmCAT/docs/using/VCF-Requirements.md` l.12-14 [high] |
| Quality | "VCF should only contain high-quality genotypes". **QUAL and FILTER are not interpreted**: failing variants are still used | same file l.16-18, l.252-254 [high] |
| Build | **GRCh38 only**. LiftOver is discouraged; the preprocessor cannot fix the build | same file l.22, l.52-62 [high] |
| Reference calls | **Every allele-defining position must be present, including 0/0 and ./.**. "Any position not in the input VCF is assumed to be a 'no call'. Missing positions will not be interpreted as reference" | same file l.23-25, l.84-87 [high] |
| gVCF | **Not supported**. The preprocessor detects gVCF (`##GVCFBlock` header or `<NON_REF>`/`<*>` blocks with END > POS+1) and aborts unless `-G` is given | `PharmCAT/preprocessor/pharmcat_vcf_preprocessor` l.176-184; `PharmCAT/preprocessor/pcat/utilities.py` l.356-412 [high] |
| How to get 0/0 at every site | GATK `HaplotypeCaller --alleles pharmcat_positions.vcf -L pharmcat_positions.vcf -ip 20 --max-mnp-distance 1 --output-mode EMIT_ALL_ACTIVE_SITES`. Alternatives: DeepVariant force-calling, or `bcftools merge -m both` with the positions VCF | `VCF-Requirements.md` l.96-102, l.222-230 [high] |
| Indel caveat | Consecutive 0/0 SNV sites are **not** evidence of a homozygous-reference indel | same file l.196-213 [high] |
| Representation | Parsimonious, left-aligned, normalised; multiallelic records merged (`bcftools norm -m+ -c ws`) | same file l.26-27, l.138-156 [high] |
| CHROM | `chr` prefix required (the preprocessor fixes it) | same file l.28, l.237-241 [high] |
| Multi-sample | Single or multi-sample VCF or BCF, bgzipped. A list of VCFs split by region must share the same sample set and be sorted. `-ss` writes one VCF per sample | `PharmCAT/docs/using/VCF-Preprocessor.md` l.49-55, l.93; `Running-PharmCAT-Pipeline.md` l.143-150 [high] |
| Reference FASTA | GRCh38.p13 analysis set (`GCA_000001405.15_GRCh38_full_plus_hs38d1_analysis_set`) with `chr*_` contigs stripped; Zenodo 7288118 (about 0.9 GB, downloaded automatically if absent) | `VCF-Preprocessor.md` l.144, l.314-327 [high] |

### 1.2 What the preprocessor does

It does five things (`VCF-Preprocessor.md` l.14-25) [high]:
1. Strips out non-PGx positions.
2. Gets the reference FASTA.
3. Runs bcftools normalisation.
4. Puts multiallelic records into PharmCAT's representation.
5. Optionally subsets samples.

Outputs:
- `<base>.preprocessed.vcf.bgz`
- `<base>.missing_pgx_var.vcf`, listing positions absent or unspecified in *all* samples (l.171-177)

It flags `PCATxREF`, `PCATxALT` and `PCATxINDEL` on records that need a human look (l.302-310).

The flags `-0`/`--missing-to-ref`, `--absent-to-ref` and `--unspecified-to-ref` exist, and the docs label them "DANGEROUS" (l.96-118). **The service must never use them.** On WES they would turn uncaptured CYP2C19\*17 or VKORC1 sites into confident reference calls.

### 1.3 How missing positions are treated downstream

- A position missing from the sample is dropped from consideration. The diplotype score changes. An allele whose only defining position is missing "could never be matched" (`PharmCAT/docs/methods/NamedAlleleMatcher-101.md` l.81-149). [high]
  - Example: without rs12248560, CYP2C19\*17 cannot be called. A \*1/\*17 carrier is reported \*1/\*1, with the position listed in the "Missing positions" column (TSV column 13, `Running-PharmCAT.md` l.296).
  - The service report must turn that into "*17 not assessed". It must not leave a silent normal-metabolizer call. [high for the mechanism; the report wording is my recommendation]
- Undocumented variants at a defining position give "Not called", except for CACNA1S, DPYD, G6PD, NUDT15, RYR1 and TPMT, where they are set to reference (`NamedAlleleMatcher-101.md` l.163-175). [high]
- DPYD HapB3: the intronic rs75017182 is used when present. If it is missing, the exonic proxy rs56038477 is used with a warning (`PharmCAT/docs/methods/Gene-Definition-Exceptions.md` l.85-97). On WES this proxy is what saves HapB3. [high]

### 1.4 Phasing

- **Phased data** (`|` genotypes, `PS`): each strand is matched directly (`NamedAlleleMatcher-101.md` l.20-22).
- **Unphased data**: all genotype combinations are enumerated, and only the top-scoring diplotype(s) are returned. Ties are reported as several equally possible diplotypes, joined with " OR " in the TSV and treated as unknown (`NamedAlleleMatcher-101.md` l.23-41; `Running-PharmCAT.md` "Source Diplotype" section). "For reliable diplotype calls, phased data is best". [high]
- **DPYD, unphased and not "effectively phased"**: no diplotype is called. The matcher lists variants, and the phenotype comes from the two lowest-function variants (`Gene-Definition-Exceptions.md` l.52-82). [high]
- **NAT2, unphased**: a frequency-based priority table is used (`Gene-Definition-Exceptions.md` l.153-175). [high]
- **Structural variants and copy number** are not supported by the matcher and are ignored with a warning. Only the first two GT alleles are used. On haploid chromosomes only the first is used (`NamedAlleleMatcher-101.md` l.43-50). [high]
- **Implication for short reads**: read-backed phasing (WhatsHap) only links variants that fall within one read pair, about 300 to 500 bp [med]. Expect "OR" ambiguity to stay for some CYP2B6, CYP2C19, NAT2 and SLCO1B1 combinations. Population phasing is only an option for cohort runs [med].
- **Ploidy**: male chrX (G6PD) must be called haploid (see `poc/pgx_from_cram.sh`) [med].

### 1.5 Outputs

- `<base>.match.json` from the Named Allele Matcher
- `<base>.phenotype.json` from the Phenotyper
- `<base>.report.html` (default), plus `.report.json` with `-reporterJson` and `.report.tsv` with `-reporterCallsOnlyTsv` (16 columns, l.281-305)

Sources: `Running-PharmCAT.md` l.46-56 and l.160-185 [high]. The shipped example outputs are about 4 MB per sample (`PharmCAT/docs/examples/pharmcat.example.report.html` 1.56 MB, `.report.json` 1.59 MB, `.match.json` 0.40 MB, `.phenotype.json` 0.50 MB, `.report.tsv` 3.5 kB). `report.json` carries `pharmcatVersion` and `dataVersion`, which the provenance sidecar should record [high].

Research mode (`-research cyp2d6,combinations`) **suppresses the Reporter entirely** (`Research-Mode.md` l.16). It cannot be used for a report product. [high]

### 1.6 Genes

| Group | Genes | Source |
|---|---|---|
| Called from VCF (21) | ABCG2, CACNA1S, CFTR, CYP2B6, CYP2C19, CYP2C9, CYP3A4, CYP3A5, CYP4F2, DPYD, F2, F5, G6PD, IFNL3, NAT2, NUDT15, RYR1, SLCO1B1, TPMT, UGT1A1, VKORC1 | `PharmCAT/docs/Genes-Drugs.md` l.13-40 [high] |
| Outside callers only (4) | **CYP2D6** (research-mode VCF calling is not recommended), **HLA-A, HLA-B**, **MT-RNR1** | same file l.43-65 [high] |
| Drugs | 197 drugs with CPIC, DPWG or FDA-label recommendations | same file l.68 [high] |

Outside calls:
- **Format**: TSV with gene, diplotype, phenotype and activity score. Outside calls **override** the matcher (`Outside-Call-Format.md` l.16, l.80).
- **HLA**: must be 2-field (`Calling-HLA.md` l.124).
- **CYP2D6**: copy numbers above 3 must be binned to `≥3`, and the file must be UTF-8 (`Outside-Call-Format.md` l.130-146).
- **File naming**: `<sample>.outside.tsv` is auto-discovered by `pharmcat_pipeline` (`Running-PharmCAT-Pipeline.md` l.164-170).

Named CYP2D6 callers in the docs:
- Stargazer, StellarPGx and OptiType are named in `Genes-Drugs.md` l.45-50.
- StellarPGx gets a converter script in `Calling-CYP2D6.md`.
- Cyrius, Aldy and PyPGx are not named in the PharmCAT docs. They work through the same outside-call format. [high that they are not named; med that they work]

[high]

---

## 2. WES vs WGS

### 2.1 The PharmCAT position set (profiled by script)

Counts come from `PharmCAT/pharmcat_positions.vcf` (sha256 `63f49b90…69fc`) and `PharmCAT/pharmcat_regions.bed` (sha256 `9755c524…4e14a`), PharmCAT 3.4.0. [high]

| Metric | Value |
|---|---|
| Records / unique CHROM:POS | 1,226 / 1,226 |
| Genes (PX) | 22 + 1 position of interest (`POI`, rs12777823, chr10:94645745) |
| Variant types | 1,175 SNV, 49 indel, 2 MNV; 57 multiallelic records; 208 without rsID |
| Positions per gene | RYR1 319, G6PD 171, CYP2D6 157, CFTR 93, CYP2C9 88, DPYD 83, CYP2B6 48, NAT2 47, CYP3A4 46, TPMT 45, CYP2C19 35, SLCO1B1 35, CYP4F2 20, NUDT15 20, CYP3A5 7, UGT1A1 4, CACNA1S 2, ABCG2/F2/F5/IFNL3/VKORC1 1 each |
| Without CYP2D6 (default run) | 1,069 positions |
| BED regions | 23, total span **1,544,820 bp**. DPYD alone is 805,181 bp (52 %); CFTR 158,869; RYR1 154,296; SLCO1B1 98,383; CYP2C19 91,814 |
| Header | `fileDate=2023-02-03` and contigs labelled `GRCh38.p14`, while the docs say GRCh38.p13 and the definitions carry `version 2026-07-13-11-40`. The header date is stale: use the release tag plus sha256 as the version of record. p13 and p14 share primary-chromosome coordinates [med] |

### 2.2 Where the positions sit (Ensembl canonical transcripts, one REST lookup)

Produced by `poc/classify_pgx_positions.py`; output in `poc/pharmcat_positions_classified.tsv`. [high for the counts; the transcript choice is Ensembl canonical]

| Class | Positions |
|---|---|
| CDS | 1,196 |
| 3'UTR | 1 (F2 c.\*97G>A, rs1799963) |
| Intron ≤ 20 bp (splice region) | 15 |
| Intron 21-100 bp | 3 (CFTR rs76151804, CYP2C19 rs12769205, CYP2D6\*41 rs28371725) |
| Upstream ≤ 100 bp | 2 (UGT1A1\*28 TA repeat rs3064744, 36 bp; CYP2B6 rs34223104, 58 bp) |
| **> 100 bp from any exon, or intergenic** | **9** |

The 9 positions that a standard exome capture does not target [high for location; med for "not captured", which depends on the kit]:

| Gene | rsID | Allele / effect | Distance | Consequence for WES |
|---|---|---|---|---|
| CYP2C19 | rs12248560 | \*17 (increased function) | 781 bp upstream | \*17 not assessable; UM/RM phenotypes for clopidogrel, PPIs, SSRIs are missed |
| CYP3A5 | rs776746 | \*3 (main non-expresser allele) | intron 3, 237 bp | the gene is effectively uncallable (tacrolimus) |
| CYP3A4 | rs35599367 | \*22 | intron 6, 191 bp | \*22 not assessable |
| VKORC1 | rs9923231 | −1639G>A | about 1.6 kb upstream | the gene is uncallable (warfarin); it is the only VKORC1 position |
| IFNL3 | rs12979860 | | about 3.1 kb upstream (IFNL4 region) | the gene is uncallable |
| UGT1A1 | rs887829 | \*80 | 346 bp upstream | lost. \*28 (rs3064744, 36 bp) is near the exon, but a TA-repeat indel at the capture edge is unreliable [med] |
| DPYD | rs75017182 | HapB3 c.1129-5923C>G | intron, 5.9 kb | PharmCAT falls back to the exonic proxy rs56038477 with a warning (§1.3) |
| CFTR | rs75039782 | c.3718-2477C>T | intron, 2.5 kb | one ivacaftor-responsive variant lost |
| POI | rs12777823 | CYP2C cluster (warfarin, African ancestry) | intergenic | lost |

Other WES risks:
1. **Off-target reads** give scattered, low coverage at these sites. HaplotypeCaller may emit a confident-looking genotype from 3 to 8 reads. The DP/GQ gate (§1, `poc/pgx_from_cram.sh` step 2) has to turn these into `./.` [med].
2. **Kit-to-kit variation.** Some exomes add UTRs or spike-in PGx probes. Run `classify_pgx_positions.py --kit-bed <kit.bed> --pad 50` for each kit the service accepts [high that the script supports it].
3. **CYP2D6.** PharmCAT measured StellarPGx on GeT-RM WES, low-coverage WGS and 30x WGS. WES gave no-calls or wrong copy numbers in 6 of 6 samples. The docs "strongly discourage" WES for CYP2D6 (`Calling-CYP2D6.md` l.25-38). [high]
4. **HLA from WES works.** OptiType on 203 exomes from 1000 Genomes phase 3 (mean 65.7x) misassigned 3, all with low HLA read counts (`Calling-HLA.md` l.48-90). [high]
5. **Capture GC bias and duplicates** lower the effective depth at CYP2D6, CYP2B6 (CYP2B7P homology) and the UGT1A first exons [med].

**Mitigations, in order of preference** [med]:
1. Sell WGS ≥ 30x as the standard product.
2. For WES, add a PGx spike-in capture covering the intronic and upstream positions. Panels of the ClinPharmSeq or PGRNseq type cover the PharmCAT positions with ±100 bp windows.
3. Without a spike-in, report VKORC1, IFNL3, CYP3A5, CYP2C19\*17, CYP3A4\*22, UGT1A1\*80 and DPYD HapB3 (intronic) as **not assessed**.
4. Never impute them to reference.

### 2.3 Coverage requirement per position

| Assay | Requirement |
|---|---|
| WGS 30x | Mean 30x, and ≥ 98 % of the 1,226 positions at DP ≥ 20 [guess threshold; standard germline practice] |
| WES | ≥ 95 % of on-target CDS positions at DP ≥ 20 [guess], with the 9 positions above explicitly out of scope unless a spike-in is used |

Per-genotype gate for both: DP ≥ 20 and GQ ≥ 20 [med], otherwise `./.`. Indel and repeat positions (UGT1A1\*28, CYP2C9 and NUDT15 indels, CFTR poly-T) need DP ≥ 30 and allele balance 0.3-0.7 for heterozygotes [guess]. Report per gene the fraction of core positions passing.

### 2.4 Minimal validation design (no downloads now)

**Truth sets and data**:
- **GeT-RM PGx consensus genotypes** (CDC, Coriell cell lines). Pratt 2016 covers about 137 samples and 28 genes; Gaedigk 2019 is the CYP2D6 update; later updates cover CYP2C9, CYP2C19, CYP3A4/5, DPYD, NUDT15 and others [med].
- **1000 Genomes NYGC high-coverage 30x WGS, GRCh38** (3,202 samples; CRAMs on IGSR/ENA and AWS open data). Many GeT-RM cell lines are in it, so this is the WGS arm. PharmCAT's own GeT-RM runs used these data (`Multi-Sample-Analysis.md` l.37-41) [high that PharmCAT used them; med for the counts].
- **1000 Genomes phase 3 exomes** of the same individuals (65.7x mean, `Calling-HLA.md` l.48). These form the **paired WES arm**, which gives a direct WES vs WGS comparison on the same people [high].
- **GeT-RM WES and low-coverage WGS** referenced by PharmCAT (`Calling-CYP2D6.md` l.27) [high].
- **GIAB HG001-HG007**: benchmark VCF/BED v4.2.1 and the HG002 Q100 assembly, for position-level SNV/indel truth [med]. These samples are also GeT-RM members.
- **HPRC long-read assemblies** as an orthogonal truth for CYP2D6 structure and HLA [med].
- **1000 Genomes HLA types** (Abi-Rached 2018; IGSR `HLA_types`) for HLA-A/B (`Calling-HLA.md` l.42-44) [high].
- **PharmCAT-tutorial GeT-RM 30x VCFs** as a fast PharmCAT-only regression fixture (`Multi-Sample-Analysis.md` l.62-66) [high].

**Design**:
- About 100 GeT-RM samples run through the full pipeline twice: WGS (NYGC CRAMs, re-aligned from FASTQ to test our alignment) and WES (phase 3 exomes).
- Add 5 GIAB samples for the position-level benchmark.
- Add 2 replicate runs of 3 samples for determinism.

**Metrics**:
1. **Position level**, restricted to `pharmcat_positions` (hap.py or vcfeval):
   - genotype concordance
   - non-reference sensitivity and PPV
   - call rate (non-missing after the gate)
2. **Diplotype level**, per gene:
   - exact concordance
   - **phenotype-level concordance**: the actionable category matches, which is the clinically meaningful one
   - no-call rate
   - "OR"-ambiguity rate
3. **CYP2D6 and HLA**: diplotype and phenotype concordance per caller, with Cyrius vs StellarPGx agreement.
4. **Reproducibility**: identical `report.json` across replicate runs, ignoring the timestamp.
5. **Statistics**: Wilson 95 % CI per gene. Rule of three: 0 discordances in 100 samples bounds the error at ≤ 3 %.
6. **Discordance triage**, each case classed as one of:
   - missing position
   - phasing
   - allele outside GeT-RM's assay
   - nomenclature version drift (GeT-RM vs current PharmVar)
   - SV/CNV
   - true pipeline error

**Acceptance (proposal)** [guess]:
- ≥ 99.5 % position concordance on WGS
- ≥ 97 % phenotype concordance per gene where GeT-RM truth exists
- 0 discordances in high-risk toxicity genes (DPYD, TPMT, NUDT15, G6PD, HLA-B\*57:01/\*15:02/\*58:01, RYR1/CACNA1S)
- the same thresholds reported separately for WES, with the uncallable list declared

---

## 3. Tools and databases (summary; full table in `tools_table.csv`)

Release dates were checked today through the GitHub releases API or PyPI unless marked otherwise.

| Layer | Pick | Alternates | Notes |
|---|---|---|---|
| Interpretation | PharmCAT 3.4.0 (2026-07-14, MPL-2.0, Java + Python) | PyPGx 0.28.0 (2026-11-24, MIT) for second-opinion calls | Only PharmCAT links calls to CPIC, DPWG and FDA recommendations |
| CYP2D6 | Cyrius v1.1.1 (2021-05-03; stale) and StellarPGx v1.2.8 (2025-02-12, MIT) | Aldy 4.8.3 (2026-01-08; academic-only licence), PyPGx; Stargazer (UW non-commercial; superseded) | Use two callers and a consensus; WGS only |
| HLA | OptiType v1.5.0 (2026-05-20, BSD-3) via nf-core/hlatyping 2.2.0 | HLA-LA v1.0.4 (GPL-3), T1K v1.0.10 | 2-field HLA-A and HLA-B into PharmCAT |
| Backbone | nf-core/sarek 3.12.0 (2026-11-11), bwa-mem2 v2.3, GATK 4.7.0.0, DeepVariant v1.10.0, bcftools 1.25 | DRAGEN (commercial) | |
| Knowledge | ClinPGx bulk (2026-11-05), CPIC DB (cpic-data v1.61.0, 2026-10-26), PharmVar | PGxDB (context), DGIdb v5.0.13, Open Targets 26.09 (CC0) | |
| Annotation of novel variants | VEP release/116.3 (2026-10-09, Apache-2.0) with `--custom` tracks built from ClinPGx/PharmVar | SnpEff/SnpSift v5.4c; ANNOVAR (non-commercial) | No maintained "PharmGKB plugin" found [med]; build custom tracks |
| Population and clinical | gnomAD v4.1(.1) [ODbL per AWS registry, med], ClinVar (public domain), dbSNP b156 | | |

---

## 4. Data extraction (summary; detail in `extraction_routes.md`)

| Source | Route | Live evidence |
|---|---|---|
| ClinPGx | Bulk monthly. API only for small look-ups at ≤ 1 req/s (documented limit 2 req/s, then 429). **No scraping** (robots.txt `ai-train=no`; Claude/Anthropic agents disallowed) | API 200, `Last-Modified`, no ETag [high] |
| CPIC | DB dump from GitHub releases, plus PostgREST `version` checks | API 200, no validators, `version` column [high] |
| PharmVar | Versioned per-gene downloads | not fetched [med] |
| PGxDB | API for context; self-host from the dump if needed | REST 200; Django DEBUG=True 404 page exposes routes [high] |
| PharmCAT definitions | Never fetched live: use the pinned release | `definition/alleles/*_translation.json` `version 2026-07-13-11-40` [high] |

The PoC (`poc/polite_fetch.py`) includes a rate limit, request cap, robots check, TTL cache, conditional GET and Retry-After handling. Its self-test passed all 5 checks. One live CPIC call was made, and the re-run was served from cache.

---

## 5. Containers, reproducibility, compute

### 5.1 The existing PharmCAT packaging

- **`PharmCAT/Dockerfile`** has several reproducibility gaps [high]:
  - **floating** base `python:3.14`
  - `apt-get upgrade`
  - Temurin JDK 25, Google Cloud CLI and `dxpy` added
  - htslib, bcftools and samtools 1.24 compiled from source
  - the GRCh38 FASTA downloaded from Zenodo 7288118 at build time

  It is convenient, but builds are not reproducible and the image is large (cloud CLIs plus the 0.9 GB FASTA). **Use the published `pgkb/pharmcat:3.4.0` image pinned by digest. Do not rebuild it.**
- **`PharmCAT/dockstore/pipeline/PharmCAT_Pipeline.wdl`**: one task, VCF to report, image `pgkb/pharmcat:3.4.0` by tag (l.167), tested on Cromwell v53 and v87 (README). Suitable on Terra/AnVIL. It does not cover FASTQ to VCF, CYP2D6 or HLA. [high]

### 5.2 Recommendation

- Nextflow DSL2 with Apptainer.
- nf-core/sarek pinned by revision.
- Our own PGx subworkflow: one tool per process, every container pinned by `@sha256` digest.
- QC gates as processes that halt the DAG.
- A provenance sidecar per sample: pipeline revision, digests, FASTA/.fai sha256, `pharmcat_positions` sha256, PharmCAT `pharmcatVersion` and `dataVersion`, samplesheet sha256.
- CI on `PharmCAT/docs/examples/*.vcf` fixtures with snapshot comparison against the shipped reports (see `pipeline_sketch.md`).

[high that the fixtures exist; the design is my recommendation]

### 5.3 Compute and storage per sample

| Stage | WES (~100x on 35-40 Mb, 6-12 Gbp) | WGS 30x (~100 Gbp) |
|---|---|---|
| FASTQ.gz | 4-10 GB [med] | 60-100 GB [med] |
| CRAM (archive) | 2-5 GB [med] | 15-25 GB [med] |
| gVCF (genome-wide, optional) | 0.2-1 GB [med] | 3-8 GB [med] |
| PGx outputs (VCF + JSON/HTML/TSV) | ~5 MB [high from examples] | ~5 MB |
| Alignment to recalibrated CRAM, CPU | 8-25 core-h [med] | 80-200 core-h [med] |
| Variant calling, CPU | 2-8 core-h [med] | 30-100 core-h (HC scattered) or 3-6 h wall on 32-64 cores (DeepVariant) [med] |
| PGx force-call + preprocessor + PharmCAT | < 15 min; PharmCAT ~1-6 s and ~200 MB RAM (`Runtime-Cost.md`) [high for PharmCAT] | same |
| CYP2D6 (Cyrius + StellarPGx) | not offered | 15-60 min [guess] |
| HLA (OptiType) | 10-30 min [guess] | 30-90 min [guess] |
| Peak RAM | 32 GB node (bwa-mem2 human index ≈ 16-20 GB resident) [med] | 32-64 GB [med] |
| Wall-clock end to end | 2-5 h on 16-32 cores [guess] | 8-16 h CPU on 32 cores; 1-3 h GPU (Parabricks) or DRAGEN [guess] |
| Cloud compute cost (spot) | USD 1-4 [guess] | USD 5-20 [guess] |

**Turnaround**:
- From FASTQ receipt to a reviewed research report: about 1-3 business days for WES and 2-5 business days for WGS, including QC review and batching [guess].
- If the service starts from DNA, add 2-4 weeks for library preparation and sequencing [guess].
- The PharmCAT step itself is negligible.

This host (12 cores, 15 GB RAM, 28 GB free disk) can serve as a development box for VCF-level work only. It cannot align a single WGS. [high]

---

## 6. Toolchain test on this host (task 6)

`poc/check_toolchain.sh` output [high]:

| Tool | Found | Needed (`Setup-PharmCAT.md` l.18-25; `pcat/common.py` l.8-10) | Status |
|---|---|---|---|
| java | 21.0.11 | ≥ 17 (25 recommended) | OK |
| python3 | 3.10.12 | ≥ 3.10.14 | slightly old |
| bcftools | 1.13 | ≥ 1.18 (1.24 recommended) | **too old** |
| bgzip (htslib) | missing | ≥ 1.18 | **missing** |
| samtools | 1.13 | (Dockerfile 1.24) | old |
| colorama | 0.4.4 | ≥ 0.4.6 (`preprocessor/requirements.txt`) | old |
| docker | installed | | **not usable**: socket permission denied, user not in `docker` group |
| nextflow | 25.04.6 | | OK |
| snakemake | installed | | **broken** (`pulp.list_solvers` AttributeError) |
| PharmCAT jar | absent (no `PharmCAT/build/`, no Gradle cache) | | **missing** |

What was run:
- `pytest` on a **scratch copy** of `PharmCAT/preprocessor` (nothing written to `PharmCAT/`).
- **9 tests passed**: gVCF detection, VCF/BCF detection, basename, sample reading, gzip detection, Java validation.
- **2 failed** for environment reasons only: `test_validate_bcftools` (1.13 < 1.18) and `test_validate_bgzip` (not found).
- `pharmcat_vcf_preprocessor -V` prints `v3.4.0`.

What was not run, and why:
- `test_preprocess.py` needs the 0.9 GB reference FASTA.
- The Gradle build would download Gradle plus all dependencies; skipped as network-heavy.
- Downloading `pharmcat-3.4.0-all.jar` (32.3 MB GitHub release asset) was **denied by the permission system**, so the matcher, phenotyper and reporter were not executed.

To prove the toolchain, someone with the right permissions needs to do one of:
- (a) add the user to the `docker` group and `docker pull pgkb/pharmcat:3.4.0@<digest>`, then `pharmcat_pipeline docs/examples/pharmcat.example.vcf` and diff against `docs/examples/pharmcat.example.report.tsv`; or
- (b) download the release jar plus a conda env with bcftools/htslib 1.24 and run the same comparison.

**Check for that run**: the shipped `pharmcat.example.report.tsv` was produced by `v3.3.0-8-g8ff5870f` with data version `2026-07-13-11-40`, not by the 3.4.0 tag. Small differences against a 3.4.0 run are possible and must be inspected, not assumed to be failures. [high]

---

## 7. Findings ranked (for the contract and the pipeline)

1. **[contract]** WES cannot assess VKORC1, IFNL3, CYP3A5, CYP2C19\*17, CYP3A4\*22, UGT1A1\*80 or the rs12777823 POI. WGS ≥ 30x is the standard product. WES is sold with an explicit "not assessed" list or a PGx spike-in. [high]
2. **[pipeline]** The PharmCAT input must be a force-called VCF with explicit 0/0 or ./. at all 1,226 positions. gVCF is rejected. `-0`/`--absent-to-ref` are forbidden. [high]
3. **[pipeline]** PharmCAT ignores FILTER and QUAL, so the genotype QC gate is ours. Failing genotypes go to `./.`, never `0/0`. [high]
4. **[contract]** CYP2D6 is offered on WGS only, through two outside callers with a consensus. HLA-A/B goes through OptiType. MT-RNR1 needs our own chrM caller. [high]
5. **[pipeline]** Interpretation is pinned to the PharmCAT release data (`dataVersion`). ClinPGx and CPIC bulk feeds are for annotation and update monitoring, not for re-interpreting calls. [high]
6. **[contract]** No scraping of ClinPGx. Use bulk under CC BY-SA 4.0 with no resale of data. The licence implications for a paid service go to the licensing agent. [high]
7. **[pipeline]** Unphased ambiguity ("OR" diplotypes) and DPYD variant lists need report rules. Treat them as unknown, as PharmCAT advises. [high]
8. **[ops]** This host is not a production node. The local PharmCAT run is blocked until bcftools/htslib ≥ 1.18, bgzip, and Docker or the jar are available. [high]

## Network requests made for this piece

All with a research User-Agent, one at a time:
- www.clinpgx.org robots.txt, fetched 2x
- api.clinpgx.org: 1 data call, plus the docs page via WebFetch
- www.clinpgx.org data usage page via WebFetch (empty SPA shell)
- api.cpicpgx.org: 1 manual call, plus robots.txt and 1 call from the PoC
- pgx-db.org: robots.txt (404), /swagger/, 1 REST call
- rest.ensembl.org: 1 POST lookup (3.5 MB, 22 genes)
- api.github.com: about 22 release/metadata calls with 1 s spacing
- pypi.org: 1 call
- pgx-documentation.readthedocs.io: 1 WebFetch
- github.com cpic-data wiki: 1 WebFetch
- 4 web searches

The denied jar download was not retried.
