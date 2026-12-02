#!/usr/bin/env python3
"""
classify_pgx_positions.py - where do PharmCAT allele-defining positions sit relative to
exons, and which of them would a WES capture kit miss?

Inputs
  --positions  PharmCAT/pharmcat_positions.vcf (read-only)
  --ensembl    cached JSON from ONE POST to https://rest.ensembl.org/lookup/symbol/homo_sapiens?expand=1;utr=1
               (fetched once if missing, with --fetch; ~3.5 MB for the 22 genes)
  --kit-bed    optional capture-kit target BED (GRCh38, chr-prefixed); --pad bp added on both sides
Outputs
  --out        per-position TSV: class relative to the Ensembl canonical transcript, distance to the
               nearest exon, and (if --kit-bed) whether the position falls in padded targets
  stdout       per-gene summary

Classes: CDS, 5'UTR, 3'UTR, intron (distance to nearest exon edge), upstream/downstream of the
canonical transcript, intergenic/POI.  Indels are evaluated at POS+1 (the first non-anchor base).

Caveat: the Ensembl canonical transcript is used (equals MANE Select for these genes as of Ensembl
release used; check). Capture kits differ; an empirical depth check on real WES BAMs is the truth.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

GENES = ["ABCG2", "CACNA1S", "CFTR", "CYP2B6", "CYP2C19", "CYP2C9", "CYP2D6", "CYP3A4", "CYP3A5",
         "CYP4F2", "DPYD", "F2", "F5", "G6PD", "IFNL3", "NAT2", "NUDT15", "RYR1", "SLCO1B1", "TPMT",
         "UGT1A1", "VKORC1"]


def fetch_ensembl(path: Path) -> None:
    req = urllib.request.Request(
        "https://rest.ensembl.org/lookup/symbol/homo_sapiens?expand=1;utr=1",
        data=json.dumps({"symbols": GENES}).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "HUVYA-PGx-feasibility-poc/0.1 (single request)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        path.write_bytes(r.read(20_000_000))


def load_bed(path: Path, pad: int) -> dict[str, list[tuple[int, int]]]:
    iv = collections.defaultdict(list)
    for line in open(path):
        if line.startswith(("#", "track", "browser")) or not line.strip():
            continue
        f = line.split("\t")
        iv[f[0]].append((int(f[1]) - pad, int(f[2]) + pad))  # BED 0-based half-open
    for c in iv:
        iv[c].sort()
    return iv


def in_bed(iv, chrom: str, pos1: int) -> bool:
    lst = iv.get(chrom, [])
    i = bisect.bisect_right(lst, (pos1 - 1, float("inf"))) - 1
    # scan back a little for overlapping long intervals
    for j in range(max(0, i - 50), min(len(lst), i + 2)):
        s, e = lst[j]
        if s <= pos1 - 1 < e:
            return True
    return False


def classify(t: dict, p: int) -> tuple[str, int]:
    strand = t["strand"]
    exons = sorted((e["start"], e["end"]) for e in t["Exon"])
    tl = t.get("Translation")
    cs, ce = (tl["start"], tl["end"]) if tl else (None, None)
    if p < t["start"] or p > t["end"]:
        d = t["start"] - p if p < t["start"] else p - t["end"]
        upstream = (p < t["start"]) == (strand == 1)
        return ("upstream" if upstream else "downstream"), d
    if any(s <= p <= e for s, e in exons):
        if cs and cs <= p <= ce:
            return "CDS", 0
        five = ((p < cs) == (strand == 1)) if cs else True
        return ("5'UTR" if five else "3'UTR"), 0
    return "intron", min(min(abs(p - s), abs(p - e)) for s, e in exons)


def bin_of(cls: str, d: int) -> str:
    if cls == "intron":
        return "intron<=20bp" if d <= 20 else ("intron21-100bp" if d <= 100 else "intron>100bp")
    if cls in ("upstream", "downstream"):
        return f"{cls}{'<=100bp' if d <= 100 else '>100bp'}"
    return cls


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--positions", required=True)
    ap.add_argument("--ensembl", required=True)
    ap.add_argument("--fetch", action="store_true", help="fetch the Ensembl JSON if missing (1 request)")
    ap.add_argument("--kit-bed")
    ap.add_argument("--pad", type=int, default=50)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    ens = Path(a.ensembl)
    if not ens.exists():
        if not a.fetch:
            sys.exit("Ensembl JSON missing; rerun with --fetch")
        fetch_ensembl(ens)
    E = json.loads(ens.read_text())
    canon = {g: next(t for t in d["Transcript"] if t.get("is_canonical") == 1) for g, d in E.items()}
    kit = load_bed(Path(a.kit_bed), a.pad) if a.kit_bed else None

    rows = []
    for line in open(a.positions):
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        m = re.search(r"PX=([^;]+)", f[7])
        gene = m.group(1) if m else "POI"
        pos = int(f[1])
        indel = any(len(x) != len(f[3]) for x in f[4].split(","))
        p = pos + 1 if indel else pos
        if gene in canon:
            cls, d = classify(canon[gene], p)
            tx = canon[gene]["id"]
        else:
            cls, d, tx = "intergenic/POI", -1, "NA"
        row = {"chrom": f[0], "pos": pos, "rsid": f[2], "ref": f[3], "alt": f[4], "gene": gene,
               "variant_type": "indel" if indel else ("MNV" if len(f[3]) > 1 else "SNV"),
               "ensembl_canonical_tx": tx, "class": cls, "dist_bp": d, "bin": bin_of(cls, d)}
        if kit is not None:
            row["in_kit_padded"] = in_bed(kit, f[0], p)
        rows.append(row)

    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(rows)

    cats = ["CDS", "5'UTR", "3'UTR", "intron<=20bp", "intron21-100bp", "intron>100bp",
            "upstream<=100bp", "upstream>100bp", "downstream<=100bp", "downstream>100bp", "intergenic/POI"]
    per = collections.defaultdict(collections.Counter)
    for r in rows:
        per[r["gene"]][r["bin"]] += 1
    print("gene\t" + "\t".join(cats) + "\ttotal\tlikely_uncaptured(>100bp_or_intergenic)")
    tot = collections.Counter()
    for g in sorted(per):
        c = per[g]
        tot.update(c)
        off = c["intron>100bp"] + c["upstream>100bp"] + c["downstream>100bp"] + c["intergenic/POI"]
        print(g, *[c[k] for k in cats], sum(c.values()), off, sep="\t")
    off = tot["intron>100bp"] + tot["upstream>100bp"] + tot["downstream>100bp"] + tot["intergenic/POI"]
    print("ALL", *[tot[k] for k in cats], sum(tot.values()), off, sep="\t")
    if kit is not None:
        miss = [r for r in rows if not r["in_kit_padded"]]
        print(f"\npositions outside kit targets (+/-{a.pad} bp): {len(miss)} / {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
