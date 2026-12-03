#!/usr/bin/env python3
"""
Fetch per-ancestry allele frequencies from gnomAD for a list of variants.

Route: the public GraphQL endpoint at https://gnomad.broadinstitute.org/api.
No key required. Be polite: the script sleeps between requests and retries on
transient errors.

Why this exists alongside CPIC: CPIC curates named star-allele frequencies for
nine population groups, but has no Near Eastern data for several genes.
gnomAD v4 carries a "mid" (Middle Eastern) ancestry group at the level of
individual variants, which fills some of that gap.

The two are NOT interchangeable. gnomAD counts variants; a star allele is
usually defined by several variants, and a tagging variant's frequency is only
an approximation of its allele's frequency. The output records allele NUMBER
per ancestry so a reader can see when an estimate rests on too few samples:
several PGx variants have only a few hundred alleles typed in "mid".

Usage:
  python pgx/download/05_fetch_gnomad_frequencies.py \
      --variant-ids 10-94781859-G-A --out gnomad.csv
  python pgx/download/05_fetch_gnomad_frequencies.py \
      --from-vcf PharmCAT/pharmcat_positions.vcf --out gnomad.csv
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time

API = "https://gnomad.broadinstitute.org/api"
ANCESTRIES = ["afr", "amr", "asj", "eas", "fin", "mid", "nfe", "sas", "ami", "remaining"]
# gnomAD's own label for each ancestry code, so the output is readable.
ANCESTRY_NAMES = {
    "afr": "African/African American", "amr": "Admixed American",
    "asj": "Ashkenazi Jewish", "eas": "East Asian", "fin": "Finnish",
    "mid": "Middle Eastern", "nfe": "Non-Finnish European",
    "sas": "South Asian", "ami": "Amish", "remaining": "Remaining",
}
MIN_AN_USABLE = 1000


def gql(query, variables=None, retries=4, pause=2.0):
    """POST a GraphQL query to gnomAD.

    This uses curl rather than urllib on purpose. The network here sits behind
    an HTTP proxy that rejects urllib's default request (403 from the tunnel),
    while curl inherits the proxy settings from the environment and succeeds.
    Using curl also means the script needs nothing outside the standard
    library.
    """
    if not shutil.which("curl"):
        raise RuntimeError("curl is required but not on PATH")
    body = json.dumps({"query": query, "variables": variables or {}})
    last = None
    for attempt in range(retries):
        try:
            r = subprocess.run(
                ["curl", "-sS", "-m", "60", "-X", "POST", API,
                 "-H", "Content-Type: application/json", "-d", body],
                capture_output=True, text=True, timeout=90)
            if r.returncode == 0 and r.stdout.strip():
                return json.loads(r.stdout)
            last = r.stderr.strip() or f"curl exit {r.returncode}"
        except Exception as e:
            last = str(e)
        time.sleep(pause * (attempt + 1))
    raise RuntimeError(f"gnomAD request failed after {retries} attempts: {last}")


# gnomAD v4 has no rsID search field, so variants are addressed by
# chrom-pos-ref-alt with no "chr" prefix. Those coordinates come straight from
# pharmcat_positions.vcf, which is already on GRCh38, so no lookup is needed
# and no coordinate is guessed.
VARIANT_Q = """
query($vid: String!) {
  variant(variantId: $vid, dataset: gnomad_r4) {
    variant_id rsids
    genome { ac an populations { id ac an } }
    exome  { ac an populations { id ac an } }
  }
}
"""


def fetch(variant_id):
    d = gql(VARIANT_Q, {"vid": variant_id})
    return (d.get("data") or {}).get("variant")


def combine(v):
    """Sum exome and genome counts per ancestry. gnomAD reports them
    separately; a variant may be present in one and not the other."""
    out = {}
    for src in ("genome", "exome"):
        blk = v.get(src)
        if not blk:
            continue
        for p in blk.get("populations") or []:
            pid = p["id"]
            if "_" in pid:       # skip the sex-stratified sub-entries
                continue
            a = out.setdefault(pid, {"ac": 0, "an": 0})
            a["ac"] += p.get("ac") or 0
            a["an"] += p.get("an") or 0
    return out


def variants_from_vcf(path):
    """Yield (rsid, variant_id) from a VCF. Multiallelic records give one
    entry per ALT allele. The 'chr' prefix is stripped because gnomAD does not
    use it."""
    out, seen = [], set()
    with open(path) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) < 5:
                continue
            chrom = p[0][3:] if p[0].startswith("chr") else p[0]
            pos, rsid, ref = p[1], p[2], p[3]
            for alt in p[4].split(","):
                if alt in (".", "<NON_REF>", "*"):
                    continue
                vid = f"{chrom}-{pos}-{ref}-{alt}"
                if vid in seen:
                    continue
                seen.add(vid)
                out.append((rsid if rsid.startswith("rs") else "", vid))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variant-ids", nargs="*", default=[],
                    help="gnomAD variant IDs, e.g. 10-94781859-G-A (no chr prefix)")
    ap.add_argument("--from-vcf", help="take variants from a VCF, e.g. pharmcat_positions.vcf")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sleep", type=float, default=1.5, help="seconds between requests")
    ap.add_argument("--limit", type=int, default=0, help="stop after N variants (0 = no limit)")
    args = ap.parse_args()

    # Input is a list of variant IDs, or a VCF to take them from.
    targets = [("", v) for v in args.variant_ids]
    if args.from_vcf:
        targets += variants_from_vcf(args.from_vcf)
    seen = set()
    targets = [(r, v) for r, v in targets if not (v in seen or seen.add(v))]
    if args.limit:
        targets = targets[:args.limit]
    if not targets:
        sys.exit("no variants given: pass --variant-ids or --from-vcf")

    cols = (["rsid", "variant_id", "status"] +
            [f"af_{a}" for a in ANCESTRIES] +
            [f"an_{a}" for a in ANCESTRIES] +
            ["af_overall", "an_overall", "mid_usable", "note"])

    print(f"fetching {len(targets)} variants from gnomAD v4", file=sys.stderr)
    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for i, (rs, vid) in enumerate(targets, 1):
            row = {c: "" for c in cols}
            row["rsid"], row["variant_id"] = rs, vid
            try:
                v = fetch(vid)
                if not v:
                    row["status"] = "not found"
                    row["note"] = "no gnomAD v4 record at these coordinates"
                    w.writerow(row); fh.flush()
                    print(f"  [{i}/{len(targets)}] {vid}: not found", file=sys.stderr)
                    time.sleep(args.sleep)
                    continue
                if not rs and v.get("rsids"):
                    row["rsid"] = ";".join(v["rsids"])
                pops = combine(v)
                tot_ac = tot_an = 0
                for a in ANCESTRIES:
                    d = pops.get(a)
                    if not d or not d["an"]:
                        continue
                    row[f"af_{a}"] = f'{d["ac"]/d["an"]:.6g}'
                    row[f"an_{a}"] = d["an"]
                    tot_ac += d["ac"]; tot_an += d["an"]
                if tot_an:
                    row["af_overall"] = f"{tot_ac/tot_an:.6g}"
                    row["an_overall"] = tot_an
                mid_an = pops.get("mid", {}).get("an", 0)
                row["mid_usable"] = "yes" if mid_an >= MIN_AN_USABLE else "no"
                if mid_an < MIN_AN_USABLE:
                    row["note"] = (f"only {mid_an} alleles typed in the Middle Eastern group; "
                                   "indicative only, do not quote as an estimate")
                row["status"] = "ok"
                print(f"  [{i}/{len(targets)}] {vid}  mid_an={mid_an}", file=sys.stderr)
            except Exception as e:
                row["status"] = "error"
                row["note"] = str(e)[:200]
                print(f"  [{i}/{len(targets)}] {vid}: {e}", file=sys.stderr)
            w.writerow(row); fh.flush()
            time.sleep(args.sleep)

    print(f"wrote {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
