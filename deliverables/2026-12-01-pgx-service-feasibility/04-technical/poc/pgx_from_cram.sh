#!/usr/bin/env bash
# pgx_from_cram.sh - TEMPLATE, NOT RUN in the feasibility study (no BAM/CRAM, tools not installed here).
# One sample: aligned CRAM (GRCh38) -> PharmCAT-ready VCF -> PharmCAT JSON/HTML/TSV + provenance.
# Every step is one tool so it maps 1:1 onto a Nextflow process (see ../pipeline_sketch.md).
#
# Why force-calling: PharmCAT treats any position absent from the VCF as "no call", never as reference
# (PharmCAT/docs/using/VCF-Requirements.md, requirement 2), and the preprocessor rejects gVCF input
# (PharmCAT/preprocessor/pharmcat_vcf_preprocessor lines 176-184). So we emit an explicit genotype with
# DP/GQ at every one of the 1,226 positions, and set low-quality genotypes to missing ourselves because
# PharmCAT does not read QUAL/FILTER (VCF-Requirements.md lines 16-18).
set -euo pipefail

SAMPLE=${1:?sample id}
CRAM=${2:?aligned CRAM/BAM (GRCh38, same reference as REF)}
SEX=${3:?XX|XY (from a sex check, not from the manifest alone)}
REF=${REF:?GRCh38 FASTA used for alignment, e.g. GCA_000001405.15_GRCh38_no_alt_plus_hs38d1_analysis_set.fna}
PCAT_REF=${PCAT_REF:?PharmCAT reference.fna.bgz (Zenodo 7288118), same GRCh38 coordinates}
POS=${POS:?pharmcat_positions.vcf.bgz of the pinned PharmCAT release (3.4.0)}
MIN_DP=${MIN_DP:-20}
MIN_GQ=${MIN_GQ:-20}
OUT=${OUT:-results/$SAMPLE}
mkdir -p "$OUT"

# 1. Force-genotype every PharmCAT position (command from VCF-Requirements.md lines 96-102).
#    Males: non-PAR chrX (G6PD) is called haploid so the matcher sees one allele.
if [ "$SEX" = "XY" ]; then
  gatk HaplotypeCaller -R "$REF" -I "$CRAM" --alleles "$POS" -L "$POS" -XL chrX -ip 20 \
       --max-mnp-distance 1 --output-mode EMIT_ALL_ACTIVE_SITES -O "$OUT/auto.vcf.gz"
  gatk HaplotypeCaller -R "$REF" -I "$CRAM" --alleles "$POS" -L "$POS" -L chrX:2781480-155701382 \
       --interval-set-rule INTERSECTION -ip 20 \
       --sample-ploidy 1 --max-mnp-distance 1 --output-mode EMIT_ALL_ACTIVE_SITES -O "$OUT/chrX.vcf.gz"
  bcftools concat -a -Oz -o "$OUT/forced.vcf.gz" "$OUT/auto.vcf.gz" "$OUT/chrX.vcf.gz"
else
  gatk HaplotypeCaller -R "$REF" -I "$CRAM" --alleles "$POS" -L "$POS" -ip 20 \
       --max-mnp-distance 1 --output-mode EMIT_ALL_ACTIVE_SITES -O "$OUT/forced.vcf.gz"
fi
bcftools index -f "$OUT/forced.vcf.gz"

# 2. Genotype-level QC gate: failing genotypes become missing ("./."), never reference.
#    (The perl one-liner in VCF-Requirements.md lines 256-260 sets non-PASS to 0|0; we do NOT do that.)
bcftools +setGT "$OUT/forced.vcf.gz" -Oz -o "$OUT/qc.vcf.gz" -- -t q -n . \
         -i "FMT/DP<${MIN_DP} | FMT/GQ<${MIN_GQ}"
bcftools index -f "$OUT/qc.vcf.gz"

# 3. Per-position coverage table for the QC report (positions = the contract, not the BED).
samtools depth -a -b <(bcftools query -f '%CHROM\t%POS0\t%END\n' "$POS") --reference "$REF" "$CRAM" \
  > "$OUT/pgx_positions.depth.tsv"

# 4. Optional read-backed phasing; PharmCAT reads FORMAT/PS (VCF-Requirements.md line 13).
whatshap phase --reference "$REF" -o "$OUT/phased.vcf.gz" "$OUT/qc.vcf.gz" "$CRAM"
bcftools index -f "$OUT/phased.vcf.gz"

# 5. PharmCAT preprocessor. NEVER -0 / --absent-to-ref in production (docs call it DANGEROUS).
pharmcat_vcf_preprocessor -vcf "$OUT/phased.vcf.gz" -refVcf "$POS" -refFna "$PCAT_REF" \
  -o "$OUT" -bf "$SAMPLE"

# 6. Outside calls, produced by separate processes and concatenated here (Outside-Call-Format.md):
#    CYP2D6 (WGS only: Cyrius / StellarPGx / Aldy / PyPGx), HLA-A, HLA-B (OptiType, 2-field), MT-RNR1.
cat "$OUT"/outside/*.tsv > "$OUT/$SAMPLE.outside.tsv" 2>/dev/null || : > "$OUT/$SAMPLE.outside.tsv"

# 7. PharmCAT matcher -> phenotyper -> reporter.
java -Xmx4g -jar pharmcat.jar -vcf "$OUT/$SAMPLE.preprocessed.vcf.bgz" -po "$OUT/$SAMPLE.outside.tsv" \
  -o "$OUT" -bf "$SAMPLE" -matcher -phenotyper -reporter \
  -reporterJson -reporterHtml -reporterCallsOnlyTsv

# 8. Provenance sidecar.
python3 - "$OUT/$SAMPLE.provenance.json" <<EOF
import hashlib, json, os, subprocess, sys
def sha(p):
    h = hashlib.sha256(); h.update(open(p, 'rb').read()); return h.hexdigest()
def v(cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()[0]
    except Exception: return None
json.dump({
  "sample": "$SAMPLE", "sex_used_for_ploidy": "$SEX", "min_dp": $MIN_DP, "min_gq": $MIN_GQ,
  "pharmcat_positions_sha256": sha("$POS"),
  "reference_fai_sha256": sha("$REF" + ".fai"),
  "bcftools": v(["bcftools", "--version"]), "gatk": v(["gatk", "--version"]),
  "pharmcat": v(["java", "-jar", "pharmcat.jar", "-version"]),
  "container_digests": os.environ.get("CONTAINER_DIGESTS", "set by workflow engine"),
}, open(sys.argv[1], "w"), indent=1)
EOF
