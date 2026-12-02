# What long-read sequencing adds to pharmacogenomics

Written 2026-12-02. Companion to `WORKFLOW.md`, which establishes the
short-read pipeline and its limits; this document does not re-derive them.

**Claim tags.** `[sourced]` has a PMID or URL. `[med]` is mechanistic reasoning
I did not verify against a measurement. `[guess]` is a hunch, flagged so you
can discount it. Coordinates and distances marked `[measured locally]` were
computed in this session from `PharmCAT/pharmcat_positions.vcf` on GRCh38.

**The short answer.** Long reads genuinely fix **four** clinically reportable
genes — CYP2D6, HLA-A, HLA-B and UGT1A1 — and convert a phase *ambiguity* into
a phase *answer* in five more. That is 24 of 103 CPIC Level A actionable
gene-drug pairs in this project's own actionable table, about 23%. For the
other 77% long reads change nothing a clinician would act on. The best
published head-to-head found **>99% phenotype concordance between short and
long reads across 20 pharmacogenes in 259 individuals** even while
reassigning 77 genotypes in 58 of 100 subjects. `[sourced: PMID 41311006]`
Long reads change the *label* far more often than they change the *dose*.

---

## 1. The mechanistic case, locus by locus

### 1.1 Where the fix is real

**CYP2D6 — the one unambiguous win.** The problem is not read length. All 157
defining positions sit inside 4,204 bp `[measured locally]`, which a 2x150 bp
library could tile easily. The problem is *identity*: CYP2D7 and CYP2D8 are
~94% identical to CYP2D6, so short reads map ambiguously and copy number can
only be inferred from depth, never attached to a haplotype. Long reads span
the gene plus both REP flanking repeats in one molecule, so the assembly is
per-haplotype:

- **\*5 whole-gene deletion** becomes an observed absence on one haplotype
  rather than a halved depth signal, which is why a *5 hiding behind a
  duplication on the other chromosome is recoverable. One study called
  `*2x2/*5` where short reads called `*2/*2`; MLPA confirmed the deletion.
  `[sourced: PMID 38138882]`
- **Duplications vs multiplications** separate, because you count distinct
  molecules rather than divide a coverage ratio.
- **\*13 / \*36 / \*68 hybrids** have their CYP2D6-CYP2D7 breakpoints read
  directly. This is also where long reads still fail: 2 of the 3 discordances
  in a 168-call GeT-RM panel were hybrid/conversion alleles.
  `[sourced: van der Lee 2022, preprint]`

**CYP2A6 — the same disease, less medicine.** CYP2A7 is 94% identical;
`*12` is a CYP2A7/CYP2A6 hybrid (regulatory region and exons 1-2 from CYP2A7,
exons 3-9 from CYP2A6); `*4` is a whole-gene deletion; gene conversion leaves
tracts with no fixed breakpoint. Mechanistically identical to CYP2D6 `[med]`,
and long-read WGS has found novel CYP2A7/CYP2A6 hybrids that short reads
missed `[sourced: PMID 41272073]`. But there is no maintained star-allele
caller for CYP2A6 and no star-allele accuracy figure, so it stays **partial**.
CYP2A6 is also absent from the PharmCAT 1,226-position set entirely.

**HLA-A and HLA-B — yes, direct typing, well past 2-field.** CPIC needs only
2-field (`B*57:01`, `*15:02`, `*58:01`), and long reads clear that with room:

| Study | Platform | n | Result |
|---|---|---|---|
| PMID 42085485 (FuFiHLA) | HiFi, HPRC | 233 | 99.6% **full-field** (4-field) |
| PMID 32419382 | ONT MinION + HLA-LA | 28 | 100 / 98.4 / 97.5 / 95.1% at fields 1-4 |
| PMID 40200142 | ONT R10.3 | 31 | HLA-A 98.4%, HLA-B 96.8% at 2-field |
| PMID 42894298 | Nanopore + HLATyper | 49 | complete 2-field concordance with PCR-SBT |
| PMID 37714157 (SpecHLA) | mixed | 875 | 98.6% 2-field |

The result worth knowing is PMID 42894298's: ambiguous typings fell from
**63.27% (31/49) by Sanger SBT to 0%** by long read (p<0.0001). `[sourced]`
The honest counterweight, from the same ONT dataset that gave HLA-B 96.8%:
**HLA-DRB1 fell to 83.9% at 1-field and 64.5% at 2-field**
`[sourced: PMID 40200142]`. Long-read HLA typing is excellent at A/B/C, not
uniformly excellent across the locus. For PGx that is fine, because A and B
are the only ones CPIC needs.

**UGT1A1\*28 — yes, long reads size it, but nobody has measured how well.**
The allele *is* the repeat length, `(TA)6` vs `(TA)7`, and short reads size
STRs unreliably because indel alignment inside a read is ambiguous. A spanning
read counts units. rs887829 (`*80`) sits 309 bp from the TATA box
`[measured locally]`, so a single read phases `*80` with `*28` trivially — and
a homozygous `*80+*28` haplotype predicting poor metabolism has been reported
from long reads `[sourced: PMID 41311006]`. The only accuracy statement is
"total concordance" between HiFi and Illumina in **13 samples**, with no
numerator `[sourced: PMID 38138882]`. **No dedicated long-read UGT1A1\*28
repeat-sizing accuracy study exists: no published benchmark found.** The same
13-sample study also found long-read depth as low as **3x** at UGT1A1 `*60`
against 2,157x on short reads — long reads are not uniformly deeper.

### 1.2 Phase: how much read length each allele pair actually needs

This is the part usually asserted and rarely quantified. Distances below are
`[measured locally]` from the defining positions:

| Allele pair | Distance | Spanned by |
|---|---:|---|
| UGT1A1 `*80` (rs887829) ↔ TA repeat | 309 bp | anything |
| NAT2 rs1801279 ↔ rs1799931 (full haplotype) | 666 bp | any long read; **not** a 2x150 pair |
| CYP2C19 `*2` ↔ `*3` | 1,206 bp | any long read |
| CYP2B6 `*6` pair rs3745274 ↔ rs2279343 | 2,422 bp | any long read |
| TPMT `*2` rs1800462 ↔ rs1800460 | 4,727 bp | any long read |
| CYP2B6 rs3745274 ↔ `*18` rs28399499 | 5,380 bp | any long read |
| DPYD HapB3 ↔ exonic proxy rs56038477 | 6,030 bp | any long read |
| NUDT15 full gene span | 8,023 bp | HiFi or ONT |
| **TPMT `*3A` cis-pair rs1800460 ↔ rs1142345** | **8,310 bp** | HiFi or ONT |
| G6PD full defining window | 14,085 bp | HiFi (at the longer end) or ONT |
| **CYP2C19 `*2` ↔ `*17`** | **19,959 bp** | **ONT, or long-insert HiFi only** |
| CYP2C9 `*2` ↔ `*3` | 39,006 bp | neither, reliably |
| DPYD `*2A` ↔ HapB3 | 129,835 bp | ultra-long ONT only |
| DPYD `*2A` ↔ c.2846A>T | 367,667 bp | nothing |
| DPYD HapB3 ↔ c.2846A>T | 497,502 bp | nothing |

Read against routine yields — PacBio HiFi 15-25 kb, ONT N50 8-100 kb
depending on library — this table says four distinct things:

1. **NAT2, CYP2B6 and TPMT are comfortably solved.** The 8,310 bp TPMT `*3A`
   pair, the one that inverts the thiopurine answer (`*1/*3A` = one
   no-function allele; `*3B/*3C` = two), sits well inside a single HiFi read.
   `[med]` — geometry, not a measured accuracy.
2. **CYP2C19 is the platform-sensitive case.** At 19,959 bp, `*2`↔`*17` is at
   the edge of routine HiFi and comfortably inside ONT. For this one gene,
   *which* long-read platform you buy matters. `[med]`
3. **CYP2C9 is not fixed by long reads either.** 39,006 bp is beyond reliable
   HiFi. The residual `*2/*3` vs `*1/[*2+*3]` ambiguity survives. It is also
   rare enough not to matter.
4. **DPYD is not a read-length problem that read length solves.** The gene
   spans 804,381 bp. Long reads *do* remove PharmCAT's HapB3 proxy warning by
   spanning the 6,030 bp to rs56038477. They do **not** answer the question
   that matters — two decreased-function variants in cis or in trans — because
   that is 130-500 kb away. Only ultra-long ONT (N50 >130 kb) reaches the
   shortest pair; nothing reaches the longest. **DPYD stays `partial` on long
   reads.** The fallback remains trio phasing, population phasing, or CPIC's
   lowest-activity-allele rule.

The empirical counterpart to all this: long reads achieve phasing accuracy
**>98% (ONT) and 96.5% (PacBio)** with most genes in a single phased
haploblock `[sourced: PMID 41311006]`, and **73% of pharmacogenes fully
covered in one phased haploblock**, including 9 of 15 genes classed as "100%
complex" `[sourced: PMID 34741133]`.

### 1.3 G6PD and MT-RNR1 — partial wins, honestly graded

**G6PD** is X-linked. In hemizygous males phase is meaningless and short reads
already suffice; long reads add nothing. In heterozygous and compound
heterozygous females, phase across the 14,085 bp defining window decides
whether two variants sit on one X or on both, and X-inactivation skew then
modifies the expressed phenotype — long reads can measure that skew from
methylation in the same reads, which no short-read assay offers
`[sourced: Genome Res 34:1954]`. But the published figure is short of
complete: PacBio HiFi with two ~10 kb amplicons across **240 samples** fully
resolved haplotypes in only **104 of 138 females (75.4%)**; 20 had
disconnected blocks and 14 were unphased `[sourced: PMID 43102702]`. Note the
amplicon designs converge on the measured span: an independent ONT study used
~12 kb and ~14 kb amplicons with an 8.2 kb overlap to cover a 14,085 bp locus
`[sourced: PMID 41717344]`. **Graded `partial`, not `full`.**

**MT-RNR1** has two problems and long reads solve one. NUMTs — nuclear
insertions of mitochondrial sequence — are near-identical to mtDNA, so short
reads from NUMTs mis-map onto chrM and generate false heteroplasmy biased
toward the reference allele. A long read spans an entire NUMT insertion, so
its origin is settled by flanking context rather than by sequence identity;
long reads validated NUMT calls in **182 of 184 cases (99%)** across 39
individuals `[sourced: PMC6773831]`. The second problem — quantifying a
heteroplasmy *fraction* — is not solved, because per-read error sets the limit
of detection and ONT homopolymer error is worst in exactly this kind of rRNA
sequence `[med]`. **No published long-read benchmark for MT-RNR1 exists at
all**, neither star-allele nor heteroplasmy. Stays `partial`.

### 1.4 Repeat and VNTR loci

**SLC6A4 5-HTTLPR** produced the most decisive short-vs-long comparison
anywhere in PGx. The 5-HTTLPR (rs4795541), rs25531 and rs25532 sites were
undetectable or **incorrectly genotyped** in **32/32 (100%)** of 1000 Genomes
WGS samples, **60/68 (88%)** of GeT-RM WGS samples and **17/21 (81%)** of
short-read capture samples — and more coverage did not help, across a 5x to
330x range. SMRT long reads gave **100% intra- and inter-run concordance
(225/225 genotypes, 150/150 haplotypes)** and phased every compound
heterozygous diplotype across 120 Coriell samples.
`[sourced: PMID 33198140]`

That result is the cleanest demonstration in the literature that this class of
locus is genuinely broken on short reads. It is also **not actionable**:
SLC6A4 carries no CPIC Level A recommendation. It belongs in a research
report, not a clinical one.

**TYMS TSER** is the same class of problem — a 28 bp tandem repeat in the
5' UTR (2R/3R/4R) plus a G>C SNP inside the 3R repeat. By mechanism a spanning
read counts the units `[med]`. **No published benchmark found** for TYMS TSER
on long-read data; a PubMed search returns zero results, confirmed twice.
Graded `partial` precisely because the claim is mechanistic only. Also not
CPIC Level A.

### 1.5 Where long reads add nothing, stated plainly

For a simple exonic SNV, all three modalities give the same answer and the
extra cost of long reads buys nothing. In this project's gene set that covers
**ABCG2** (exactly one defining position in the whole gene), **CYP4F2**,
**RYR1** (319 positions, all coding or near-splice), **CACNA1S**, **F5**,
**F2**, **SLCO1B1** and **CYP2C9**.

There is a second, more important category: genes that look like long-read
wins but are not. **VKORC1, CYP3A5, CYP3A4, IFNL3, CFTR and the CYP2C cluster
variant rs12777823** are all `not_callable` or `partial` on exome data and
`full` on short-read WGS. They are lost on exomes because the defining
positions are non-coding, not because they are hard to read. **The fix for
these six is WGS, not long reads.** Buying long-read sequencing to recover
VKORC1 is paying a premium for the wrong thing.

And long reads can be worse. Aldy 4 on a PacBio HiFi targeted panel of 45
Coriell samples agreed with ground truth "in all genes except a few CYP2D6
calls and one CYP2C9 call" `[sourced: PMID 36657977]`; the single
phenotype-*changing* discordance in a 168-call long-read GeT-RM panel was also
a CYP2C9 call `[sourced: van der Lee 2022, preprint]`.

---

## 2. Published benchmarks

Every figure here is quoted from the source. Preprint status is flagged
because three of the most-cited numbers in this field are preprint-only.

### 2.1 Direct short-read versus long-read comparisons

| Study | n | Finding |
|---|---|---|
| **PMID 41311006** — Samarasinghe, *Clin Pharmacol Ther* 2026;119(2):536-545 | 100 × 1000G + 159 Genomics England, 20 pharmacogenes | Phasing accuracy **>98% ONT / 96.5% PacBio**; variant precision/recall/F1 **>0.92**; **genotype and phenotype concordance short-vs-long >99%**; short reads contributed ~2x more discordant cases; **19 novel star alleles, 106 novel suballeles**; 13 CYP2D6 SVs resolved; **77 genotypes reassigned across 9 genes in 58 of 100** 1000G subjects |
| **PMID 42572153** — John, *Clin Pharmacol Ther* 2026 (NAT2) | 1,828 long-read + 662 paired short-read | Long-read diplotype accuracy **>99%** (pb-StarPhase and Aldy); short-read **64%** diplotype concordance — **but affecting only 4% of phenotype calls**. A 4-SNP panel still predicted phenotype correctly for **>95%** of subjects. 4-SNP and 5-SNP panels discordant or ambiguous in **4.5%** and **25%** of non-white individuals |
| **PMID 38138882** — Barthélémy, *J Pers Med* 2023 | 13 clinical samples, PacBio HiFi vs Illumina | **Haplotype concordance 38.4% (5/13), diplotype 61.5% (8/13), phenotype/activity score 100% (13/13)**. CYP2D6 diplotype 92.3% (12/13), phenotype 100%. UGT1A1 TA repeat: total concordance. NAT2: 4 non-ambiguous + 1 ambiguous sample corrected by direct phasing |

The Barthélémy row is the single most useful number in this whole document.
Long reads disagreed with short reads about the *haplotype label* in 8 of 13
samples and about the *diplotype* in 5 of 13 — and agreed about the
*phenotype* in 13 of 13. The Samarasinghe and John rows say the same thing at
much larger n. **Long reads reliably change what you call the allele. They
rarely change what you tell the prescriber.**

### 2.2 Long-read PGx panels against reference materials

| Study | Platform | n | Result |
|---|---|---|---|
| PMID 38026945 — Deserranno 2023 | ONT adaptive sampling, 1,036 genes | 5 GIAB | **99.35% recall, 99.84% precision** for targeted variants, 3-plex on one PromethION flow cell |
| PMID 40994639 — Deserranno 2025 | ONT-AS vs Twist long-read panel | 5 GeT-RM/GIAB | **Perfect star-allele matching for all CPIC Level A genes** between the two long-read methods. CYP2D6 correct 5/5 after Dorado rebasecalling — **it had been discordant in 4/5 before**. ONT-AS phased ~90% of target vs ~70% for Twist; read N50 8,047 bp vs 4,040 (ONT-Twist) / 5,370 (PacBio-Twist) |
| PMID 41214119 — Gan 2025 | ONT TAS-LRS, 35 pharmacogenes | 17 reference + clinical | Small variants **99.9%**, SVs **>95%**, phased diplotypes **97.7%**, metaboliser phenotypes **98.0%**; improved calls in 12 genes |
| PMID 36657977 — Hari, Aldy 4, *Genome Res* 2023 | PacBio HiFi targeted panel | 45 Coriell | Agrees with ground truth in all genes except a few CYP2D6 and one CYP2C9 call. Short-read accuracy 98.42% |
| PMID 34741133 — van der Lee 2022, *Pharmacogenomics J* | PacBio HiFi | 1 well-characterised sample | **73% of pharmacogenes fully covered in one phased haploblock**; SNV recall 99.8% / precision 100%; indel precision 98.7% / recall 98.0%; 62% (DPWG) and 63% (CPIC) of gene-drug interactions fully resolved |
| **PREPRINT** — van der Lee 2022, bioRxiv 10.1101/2022.10.25.513646 | PacBio HiFi panel | 27 sequenced, 21 with GeT-RM data | **98.2% star-allele concordance (165/168)** across 8 genes; 1 CYP2C9 discordance changed phenotype; 2 CYP2D6-CYP2D7 hybrid errors; mean 94% of bases at >30x |
| **PREPRINT** — PMID 39713404, StarPhase | PacBio HiFi, 21 CPIC Level A genes | 1,452 HiFi WGS | HPRC: **2,999 of 3,057 (98.1%) exact matches, 15 of 21 genes at 100%**; 99.5% exact or minor discrepancy. GeT-RM: 189 of 256 (73.8%) exact, **26.2% of GeT-RM diplotypes updated or corrected** |

Two cautions about this table. First, the two most-quoted figures — the 98.2%
GeT-RM panel concordance and StarPhase's 26.2% GeT-RM correction rate — are
**preprint-only**, as is HLA-Resolve. Second, the Deserranno 2025 result is a
warning as much as a reassurance: the *same five samples* gave wrong CYP2D6
calls on the 2023 basecaller and right ones after rebasecalling with Dorado.
On ONT, **the basecaller version is part of the assay** and must be pinned
exactly as `WORKFLOW.md` pins the PharmCAT container digest.

### 2.3 Gene-focused benchmarks

- **NUDT15** — PMID 36057977, HiFi 10.5 kb amplicon, triplicate on 2 reference
  materials: **>99.9% non-reference genotype concordance**. Short-read genome
  sequencing of the same subset **could not phase** the defining variants and
  returned ambiguous diplotypes; a `*2/*9` diplotype had been mis-called
  `*1/*2` in 1000 Genomes v3.
- **CYP2D6** — PMID 26602992, full-gene SMRT: triplicate non-reference
  genotypes completely concordant on 10 controls; 15 CNV samples had the
  duplicated allele characterised; 14 previously unclear configurations
  resolved. No percentage stated.
- **CYP2C19** — PMID 36937863, capture-based long-read panel, 37 samples, 813
  unique variants. **Reports no concordance percentage**, and concludes
  verbatim that "the added value in clinical PGx might currently be limited."
- **G6PD** — PMID 43102702 (240 samples, 75.4% of females fully phased),
  PMID 41717344 (24 samples, Sanger-validated, no percentage),
  PMID 42602612 (63 samples, 100% concordance with PCR and Sanger, as part of
  a combined HBA/HBB/G6PD panel).
- **SLC6A4** — PMID 33198140, as in §1.4.

### 2.4 What has no benchmark at all

This absence is itself a finding, and it should go in any validation plan.

| Gene | Status |
|---|---|
| **MT-RNR1** | **No published long-read benchmark found.** Listed in the StarPhase gene set; no per-gene result anywhere |
| **TYMS TSER** | **No published long-read benchmark found.** PubMed returns zero results |
| **TPMT** | **No TPMT-specific long-read benchmark found.** Appears only inside an aggregate 8-gene 98.2% figure, itself a preprint, with no per-gene breakdown |
| **DPYD** | **No published benchmark found** for long-read compound-heterozygote phasing specifically |
| **UGT1A1 \*28** | **No dedicated repeat-sizing accuracy study found.** Only "total concordance" in n=13, with no error rate |
| **CYP2A6** | No star-allele accuracy figure. One descriptive hybrid-discovery study and one 100%-at-n=17 genotype figure |
| **CYP2B6** | No gene-specific percentage; aggregate only |

And a structural gap: **no published long-read study gives a per-gene
concordance table across a full CPIC Level A panel.** The closest is a
single-sample, 25-gene table. For a service that must state per-gene
performance, this means the per-gene numbers do not exist in the literature
and will have to be generated locally. That is the same conclusion
`WORKFLOW.md` §8 reached for short reads, and it has not changed.

---

## 3. Tools that actually run on long-read data

Checked 2026-12-02 against the GitHub, anaconda.org and PyPI APIs. aarch64
status was verified directly for the rows marked ✓/✗.

| Tool | Long-read? | Version / date | Licence | aarch64 | Verdict here |
|---|---|---|---|---|---|
| **PyPGx** | **Yes** (`run-long-read-pipeline`) | 0.28.0, 2026-11-24 | MIT | ✓ **noarch** | The default choice. Best-maintained open option |
| **PharmCAT** | VCF-agnostic; consumes long-read VCFs | 3.4.0 | MPL-2.0 | ✓ **noarch** | Already pinned and running here |
| **WhatsHap** | Yes (phasing) | 2.8 | MIT | ✓ **linux-aarch64** | Already in `lr-phase` on this host |
| **longphase** | Yes (phasing) | 2.1.1 | GPL-3.0-only | ✓ **linux-aarch64** | Already in `lr-phase` on this host |
| **pangu** (PacBio CYP2D6) | Yes, HiFi only | 0.2.8, 2024-04-09 | BSD-3-Clause-Clear | ✓ **noarch** | Installable today; low activity, superseded by StarPhase |
| **pb-StarPhase** | **Yes**, HiFi; 21 CPIC Level A genes incl. CYP2D6 + HLA-A/B | 2.3.0, 2026-10-30 | BSD-3-Clause-Clear | ✗ **linux-64 only.** Only v1.4.2 ever shipped linux-aarch64 — verified against the bioconda API | Strongest HiFi caller. Needs a `cargo` build from source on this host, or pin the stale 1.4.2 |
| **Aldy 4** | **Yes**, HiFi profiles (`pacbio-hifi-targeted`, `-twist`) | 4.8.3, 2026-01-08 | **IURTC non-commercial** | No conda package at all; PyPI sdist builds from source, deps now all have aarch64 wheels | **Licence-blocked, not arch-blocked** — see below |
| **StellarPGx** | **No** — short-read high-coverage WGS only | 1.2.8, 2025-02-12 | MIT | Nextflow + x86_64 containers | Not applicable to long reads |
| **Cyrius** | **No** — Illumina ~30x depth-based | 1.1.1, 2021; last commit 2023 | NOASSERTION | pure Python, would run | Dormant; depth-based method is the wrong paradigm for long reads |
| **PacBio HiFi-human-WGS-WDL** | Yes (bundles StarPhase + Paraphase) | 4.1.0, 2026-11-17 | BSD-3-Clause-Clear | ✗ WDL driving x86_64 Docker | Not practical on ARM |
| **ONT EPI2ME `wf-pgx`** | Yes (375 PGx targets; star alleles via PharmCAT) | no public repo found | undetermined | undetermined | Ships via EPI2ME desktop, not GitHub. Hard to pin, hard to audit |
| **HLA-LA** | **Yes** (`--longReads pacbio\|ont`) | 1.0.4, 2024 | GPL-3.0 | ✗ bioconda linux-64 only | C++ source build feasible, untested |
| **SpecHLA / SpecImmune** | **Yes**, long + short | 1.0.13, 2026-11-10 | MIT | ✗ linux-64 only | Actively maintained; would need a source build |

**The Aldy finding is the important one, and it is not about architecture.**
`WORKFLOW.md` §4 records that Aldy has no aarch64 conda build. That is true,
and it is also now surmountable — its dependencies (ortools, pysam, mappy) all
ship aarch64 wheels and this host's glibc is new enough. But reading the
licence itself (`LICENSE.rst`, Indiana University Research and Technology
Corporation) the blocker is categorical. Verbatim, the recipient agrees the
software:

> "will be used solely for non-commercial research purposes"
> "will not be used in clinical trials, or for diagnostic purposes involving
> human subjects without the written consent of IURTC"
> "will not be used to provide data processing or other services to a third
> party"

A PGx *service* is precisely data processing for a third party, for diagnostic
purposes. **Aldy cannot be used in the product at all**, on any architecture,
without a negotiated commercial licence from IURTC — and clause 4 notes IURTC
"shall have no obligation to grant such a license." This should be treated as
a decision, not a to-do. `[sourced: https://raw.githubusercontent.com/0xTCG/aldy/master/LICENSE.rst]`

**Practical stack on this aarch64 host.** Installable today with no source
build: PyPGx + WhatsHap/longphase + PharmCAT 3.4.0. Needs a Rust build:
pb-StarPhase 2.3.0 (worth doing — it is the only tool covering CYP2D6, HLA-A
and HLA-B together, and it is BSD-3-Clause-Clear, so licence-clean). Not
viable without x86 emulation: the PacBio WDL pipeline, EPI2ME `wf-pgx`,
StellarPGx.

Note also that this host already carries a long-read toolchain — minimap2,
hifiasm, longphase, whatshap, modkit, samtools — under
`/home/NASER/LONGREAD/conda_envs`. The alignment and phasing half of a
long-read PGx pipeline is already present. Only the star-allele callers are
missing.

---

## 4. The honest cost-benefit

### 4.1 What fraction of actionable PGx genuinely needs long reads

Computed from this project's own `report/actionable/actionable_gene_drug.csv`:

| Scope | Pairs | Already `full` on short-read WGS | Move to `full` on long reads | Stay short of `full` |
|---|---:|---:|---:|---:|
| All actionable gene-drug pairs | 135 | 88 | **36 (26.7%)** | 11 |
| CPIC Level A only | 103 | 68 | **24 (23.3%)** | 11 |

The 24 CPIC Level A pairs that move break down as **CYP2D6 15, HLA-B 6,
UGT1A1 2, HLA-A 1**. The 11 that remain short of `full` are all **MT-RNR1**,
which long reads improve but do not fix.

Against the 1,226 defining positions, the arithmetic is starker still. The
nine positions outside exome capture that `WORKFLOW.md` §3 identifies are an
*exome* problem with a *WGS* fix. Of the remaining difficulty, CYP2D6 accounts
for 157 positions (12.8% of the panel) and HLA-A/HLA-B for none at all,
because they are not variant-calling problems and are not in the file.

### 4.2 Which top-priority genes actually move

Taking the tiers in `report/population/oman_priority.csv`:

- **Tier 1 (G6PD, TPMT, DPYD, NUDT15)** — *none* moves from `poor` or
  `not_callable` to `full`. TPMT and NUDT15 gain correct diplotypes rather
  than correct phenotypes. DPYD and G6PD stay `partial` for the reasons in
  §1.2 and §1.3. **The four highest-consequence genes in this project are not
  the genes long reads fix.**
- **Tier 2 (CYP3A5, VKORC1, CYP2C19, CYP2C9, UGT1A1, SLCO1B1, RYR1,
  CACNA1S)** — only **UGT1A1** genuinely moves. CYP3A5 and VKORC1 look like
  long-read wins but are WGS wins.
- **Tier 3 (CYP2D6, HLA-B, HLA-A, MT-RNR1, …)** — this is where the value
  sits. **CYP2D6 moves `poor` → `full`; HLA-A and HLA-B move `partial` →
  `full`; MT-RNR1 does not.**

**Three genes move from `poor` or `partial` to `full` and matter clinically:
CYP2D6, HLA-A, HLA-B. A fourth, UGT1A1, moves on the strength of a 13-sample
study.** That is the entire clinical case.

### 4.3 Cost

Published 2026 figures, normalised per sample at comparable coverage
`[sourced: see Sources]`: short-read 30x WGS **$200-$600**; long-read WGS
**$700-$1,400**. Per 100 Gb of output the gap narrows (Revio ~$2,300, ONT
~$950, NovaSeq X Plus ~$840), but Revio's single run serves roughly one
sample and ONT's about three, where NovaSeq X Plus pools dozens — so
per-sample the gap widens again. PacBio's SPRQ-Nx chemistry is quoted at
~$345 per 20x genome in reagents, which is the most optimistic number in the
field and excludes labour, capital and analysis. Treat a **2-3x per-sample
premium** as the planning figure `[med]`.

### 4.4 The verdict

**For a PGx-only indication, long-read sequencing is not worth it.**

The reasoning, in order of weight:

1. **The phenotype barely moves.** >99% phenotype concordance between short
   and long reads across 20 genes in 259 people `[sourced: PMID 41311006]`;
   100% activity-score concordance in 13 of 13 even where the haplotype label
   disagreed in 8 of 13 `[sourced: PMID 38138882]`; NAT2 diplotype concordance
   collapsing from >99% to 64% while changing only 4% of phenotypes
   `[sourced: PMID 42572153]`. You pay 2-3x to relabel alleles.
2. **The genes that benefit are better served by targeted callers.** CYP2D6
   from short-read WGS via Cyrius/StellarPGx/PyPGx, and HLA-A/HLA-B via a
   short-read typer, close most of the gap at no marginal sequencing cost.
   `WORKFLOW.md` §4 already identifies these three as the build priority, and
   that remains the cheaper path.
3. **Three of the four most dangerous genes do not improve.** G6PD, DPYD and
   NUDT15 gain little or nothing; TPMT gains a correct diplotype label for an
   8,310 bp phase question that has no published long-read benchmark.
4. **The per-gene evidence is thinner than the headline numbers suggest.**
   Three of the most-cited results are preprints; several key genes have no
   benchmark at all; and on ONT the basecaller version flipped CYP2D6 calls in
   4 of 5 samples.

**Long-read sequencing is worth it when the same data serves another
purpose.** If a sample is being sequenced on long reads anyway — rare-disease
diagnostics, structural-variant work, repeat-expansion disorders, methylation,
phased de-novo assembly — then the PGx layer is close to free and should
absolutely be taken, because it is strictly better than the short-read layer
and the marginal analysis cost is one more caller. The defensible position is:
**PGx is a passenger on long-read sequencing, never the driver.**

One genuine exception deserves flagging for this project. The NAT2 study found
4-SNP and 5-SNP panels gave discordant or ambiguous phenotypes for non-white
individuals at **4.5% and 25%** respectively `[sourced: PMID 42572153]`. For a
Near Eastern population where, per the population analysis, CPIC holds no
frequency data for DPYD, G6PD or NUDT15, short-read and panel methods may fail
*differentially by ancestry*. That is an argument for long reads in a
**discovery or reference-building cohort** — establishing local allele
frequencies and finding novel alleles — not in routine clinical service. A few
hundred long-read genomes to build a local reference, then short-read WGS for
everyone else, is the shape that makes sense.

---

## 5. Recommendation for a service receiving VCFs from all three modalities

### 5.1 Accept

| Input | Accept? | Conditions |
|---|---|---|
| Short-read WGS VCF/gVCF/CRAM, GRCh38 | **Yes — this is the product** | As `WORKFLOW.md`: force-call all 1,226 positions, DP/GQ gate, named exclusion list |
| Long-read WGS VCF, GRCh38, **with `PS` phase tags** | **Yes, preferred** | Must carry phase sets. Must declare platform, chemistry and **basecaller version** |
| Short-read WES VCF | **Yes, degraded** | Named exclusion list on every report; per-kit BED assessment, never assume kits behave alike |
| Long-read targeted PGx panel VCF | **Yes, degraded** | Only for the genes on the panel; everything else is "not assessed" |

### 5.2 Report differently per modality

Three changes, all small, all load-bearing.

1. **Print the modality and the phase basis on the report.** Not in a
   footnote. A long-read diplotype and a short-read diplotype are different
   claims and must not look identical on the page. Record the phase source —
   read-backed, statistical, or none — alongside each diplotype.
2. **Report star-allele *and* phenotype, and say which one changed.** This is
   the direct consequence of §4.4(1): the literature's own finding is that
   diplotype concordance between modalities is 38-64% while phenotype
   concordance is 99-100%. A long-read upgrade will relabel alleles. If the
   report does not distinguish "your allele name changed" from "your dose
   changed", re-testing on a new modality will look like a contradicted
   result when it is not.
3. **Per-modality "not assessed" lists**, derived from the attached
   `longread_gene_table.csv` rather than written by hand:
   - **WES:** exclude VKORC1, CYP3A5, IFNL3, CYP2D6, HLA-A, HLA-B, the CYP2C
     cluster variant; flag CYP2C19 `*17`, CYP3A4 `*22`, UGT1A1 `*80`, DPYD
     HapB3, CFTR rs75039782 as lost.
   - **Short-read WGS:** CYP2D6, HLA-A, HLA-B, MT-RNR1 need outside calls;
     TPMT, NAT2, CYP2B6, CYP2C19, NUDT15 report phase-ambiguous ties as
     unresolved; UGT1A1 `*28` repeat length reported with a stated limitation.
   - **Long-read WGS:** DPYD, G6PD (female), MT-RNR1 remain `partial` —
     report them as such and do **not** let the modality upgrade imply they
     were resolved. State that no published benchmark exists for MT-RNR1,
     TYMS or TPMT on long reads.

### 5.3 Refuse

- **Variants-only VCFs with no reference blocks and no CRAM.** A position
  absent from the VCF is a no-call, not a reference call. `WORKFLOW.md` §2
  establishes this; it applies identically to long reads. For CYP3A5 the
  failure is silent and points the wrong way.
- **GRCh37 without a liftover and a stated liftover failure rate.** For 1,226
  positions across paralogous regions, silent liftover failure is the worst
  possible failure mode.
- **Long-read VCFs with no `PS` tags.** If phase is dropped, the single
  biggest reason to use long reads is gone and the sample should be graded as
  short-read WGS. Accepting it at long-read grade would be reporting an
  accuracy you do not have.
- **ONT data with no basecaller version recorded.** Evidenced, not
  theoretical: the same five samples gave wrong CYP2D6 calls on one basecaller
  and right ones after rebasecalling `[sourced: PMID 40994639]`. Treat the
  basecaller like the PharmCAT container digest.
- **CYP2D6, HLA-A, HLA-B or MT-RNR1 calls derived from a VCF alone**, on any
  modality. PharmCAT cannot produce them and neither can anything else from a
  VCF. They require the CRAM/BAM and a dedicated caller, or they are "not
  assessed".
- **Any pipeline containing Aldy, for the commercial service.** §3 — a licence
  decision, not a technical one.

### 5.4 The one thing to do first

Do not buy long-read capacity. Install **pb-StarPhase** (BSD-3-Clause-Clear,
needs a `cargo` build on aarch64) and **PyPGx** (MIT, noarch, installs today),
and use them to close the CYP2D6 and HLA gaps on the short-read WGS you
already have. That addresses 22 of the 24 CPIC Level A gene-drug pairs that
long reads would improve, at zero marginal sequencing cost. Revisit long reads
only when a second indication is paying for the run.

---

## Sources

Peer-reviewed, by PMID: 41311006, 42572153, 38138882, 36057977, 36657977,
34741133, 36937863, 40994639, 38026945, 41214119, 26602992, 41272073,
33198140, 43102702, 41717344, 42602612, 42085485, 32419382, 32302780,
40200142, 37714157, 42894298, 35134542, 33384440.

Preprints (flagged as such throughout): bioRxiv 10.1101/2022.10.25.513646
(van der Lee PGx panel); PMID 39713404 / bioRxiv 10.1101/2024.12.10.627527
(StarPhase); medRxiv 10.64898/2026.03.27.26349549 (HLA-Resolve).

Other: `https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6773831/` (NUMT
confounding); `https://genome.cshlp.org/content/34/11/1954` (X-inactivation
skew by adaptive nanopore sequencing);
`https://raw.githubusercontent.com/0xTCG/aldy/master/LICENSE.rst` (Aldy
licence, read directly); anaconda.org and GitHub APIs for tool versions,
licences and architectures (queried 2026-12-02).

Cost figures: `https://lifebit.ai/blog/dna-sequencing-methods-2026/`,
`https://3billion.io/blog/long-read-sequencing-compared-pacbio-revio-oxford-nanopore-and-illumina-trupath`,
`https://proteiniq.io/guides/genome-sequencing-cost`. These are vendor and
market-survey sources, not peer-reviewed; treat the ranges as indicative.

Local, computed in this session: `PharmCAT/pharmcat_positions.vcf` (1,226
positions, 22 genes — per-gene spans and all pairwise distances in §1.2);
`report/actionable/actionable_gene_drug.csv` (135 pairs, modality columns);
`report/population/oman_priority.csv` (tiers);
`/home/NASER/LONGREAD/conda_envs` (existing long-read toolchain on this host).
