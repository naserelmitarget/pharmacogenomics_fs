#!/usr/bin/env python3
"""
fetch_gnomad_mid.py
===================
Fetch per-ancestry allele frequencies from the gnomAD v4 GraphQL API for a list
of pharmacogenomic variants, with the Middle Eastern ("mid") genetic-ancestry
group broken out alongside the others.

Why this exists
---------------
A PGx interpretation service for Oman has no Omani reference allele
frequencies. gnomAD v4's "mid" group is the closest proxy available in a
public, uniformly-processed callset. It is NOT Omani -- see the caveat below --
but it is better than silently defaulting to European (nfe) frequencies, which
is what most off-the-shelf PGx tooling effectively does.

!!! CAVEAT -- READ BEFORE USING THESE NUMBERS !!!
    gnomAD "mid" is a *broad* Middle Eastern genetic-ancestry grouping. It is
    small (a few thousand individuals, vs ~600k nfe), it is dominated by
    whichever Middle Eastern cohorts happened to be contributed to gnomAD, and
    it contains NO documented Omani sampling frame. Confidence intervals on
    "mid" frequencies are wide; for rare alleles the point estimate can be
    based on a handful of chromosomes. Treat every "mid" AF here as a
    hypothesis to be tested against local Omani data, not as a local frequency.

Usage
-----
    # run the built-in PGx variant panel
    python3 fetch_gnomad_mid.py

    # run an explicit list of rsIDs
    python3 fetch_gnomad_mid.py --rsids rs4244285 rs1057910 rs9923231

    # take rsIDs from a file (one per line, '#' comments allowed)
    python3 fetch_gnomad_mid.py --rsid-file my_rsids.txt

    # pull every rsID for a gene out of the PharmCAT positions VCF
    python3 fetch_gnomad_mid.py --from-pharmcat CYP2C19 CYP2C9

Options of note
---------------
    --out PATH        output CSV (default: gnomad_mid_frequencies.csv
                      next to this script)
    --sleep SECONDS   delay between API calls (default 1.5, be polite)
    --dataset NAME    gnomAD dataset enum (default gnomad_r4)

Output
------
CSV, one row per variant, with columns:
    gene, allele_label, rsid, variant_id, chrom, pos, ref, alt,
    source (exome/genome/joint/mito/not found),
    af_<pop> and an_<pop> for each of:
        afr amr asj eas fin mid nfe sas remaining ami  + overall
    plus notes.

Never guesses. If a variant cannot be resolved or has no data, every frequency
cell is written as "not found".

Requires: python3 stdlib only (urllib). No API key needed.
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://gnomad.broadinstitute.org/api"
DEFAULT_DATASET = "gnomad_r4"

# gnomAD v4 genetic-ancestry group IDs we report, in a stable column order.
# 'ami' (Amish) is included for completeness; 'remaining' is gnomAD's catch-all
# for individuals who did not fall into a labelled group.
POPS = ["afr", "amr", "asj", "eas", "fin", "mid", "nfe", "sas", "remaining", "ami"]

PHARMCAT_VCF = os.path.join(os.environ.get("PGX_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[2]),
                            "PharmCAT", "pharmcat_positions.vcf")

# ---------------------------------------------------------------------------
# The built-in panel. (gene, rsid_or_variant_id, human-readable allele label)
# Star-allele labels are the defining/tag variant for that allele -- a single
# SNV is NOT the same thing as a diplotype call. See NOTES in the report.
# ---------------------------------------------------------------------------
PANEL = [
    # --- CYP2C19: clopidogrel, PPIs, voriconazole, SSRIs ---
    ("CYP2C19", "rs4244285",   "*2 (c.681G>A, splice)"),
    ("CYP2C19", "rs4986893",   "*3 (c.636G>A, W212X)"),
    ("CYP2C19", "rs12248560",  "*17 (c.-806C>T, increased function)"),
    ("CYP2C19", "rs28399504",  "*4 (c.1A>G)"),
    ("CYP2C19", "rs41291556",  "*8 (W120R)"),
    ("CYP2C19", "rs12769205",  "*35 / *2-linked intronic"),
    # --- CYP2C9: warfarin, phenytoin, NSAIDs ---
    ("CYP2C9",  "rs1799853",   "*2 (R144C)"),
    ("CYP2C9",  "rs1057910",   "*3 (I359L)"),
    ("CYP2C9",  "rs28371686",  "*5 (D360E)"),
    ("CYP2C9",  "rs7900194",   "*8 (R150H)"),
    ("CYP2C9",  "rs28371685",  "*11 (R335W)"),
    ("CYP2C9",  "rs9332131",   "*6 (c.818delA)"),
    # --- CYP2D6: codeine/tramadol, tamoxifen, antidepressants, antipsychotics ---
    ("CYP2D6",  "rs3892097",   "*4 (c.506-1G>A, splice; main EUR null)"),
    ("CYP2D6",  "rs1065852",   "*10 / *4 tag (P34S)"),
    ("CYP2D6",  "rs28371725",  "*41 (c.985+39G>A, decreased function)"),
    ("CYP2D6",  "rs35742686",  "*3 (c.775delA)"),
    ("CYP2D6",  "rs5030655",   "*6 (c.454delT)"),
    ("CYP2D6",  "rs5030656",   "*9 (c.841_843delAAG)"),
    ("CYP2D6",  "rs16947",     "*2 tag (R296C)"),
    ("CYP2D6",  "rs1135840",   "S486T"),
    # --- CYP3A5: tacrolimus ---
    ("CYP3A5",  "rs776746",    "*3 (c.219-237A>G, loss of function)"),
    ("CYP3A5",  "rs10264272",  "*6 (c.624G>A)"),
    ("CYP3A5",  "rs41303343",  "*7 (c.1035dupT)"),
    # --- Warfarin dosing ---
    ("VKORC1",  "rs9923231",   "-1639G>A (c.-1639G>A)"),
    ("CYP4F2",  "rs2108622",   "*3 (V433M)"),
    ("CYP2C-cluster", "rs12777823", "CYP2C cluster warfarin variant"),
    # --- DPYD: 5-FU / capecitabine. Severe toxicity if missed. ---
    ("DPYD",    "rs3918290",   "*2A (c.1905+1G>A)"),
    ("DPYD",    "rs55886062",  "*13 (c.1679T>G, I560S)"),
    ("DPYD",    "rs67376798",  "c.2846A>T (D949V)"),
    ("DPYD",    "rs56038477",  "HapB3 (c.1236G>A, E412E)"),
    ("DPYD",    "rs75017182",  "HapB3 intronic tag (c.1129-5923C>G)"),
    ("DPYD",    "rs115232898", "c.557A>G (Y186C)"),
    # --- Thiopurines: azathioprine, 6-MP ---
    ("TPMT",    "rs1800462",   "*2 (A80P)"),
    ("TPMT",    "rs1800460",   "*3B (A154T)"),
    ("TPMT",    "rs1142345",   "*3C (Y240C)"),
    ("NUDT15",  "rs116855232", "*3 (R139C)"),
    ("NUDT15",  "rs186364861", "*2/*9-region variant"),
    # --- UGT1A1: irinotecan, atazanavir ---
    ("UGT1A1",  "rs4148323",   "*6 (G71R)"),
    ("UGT1A1",  "rs887829",    "*80 (tags *28)"),
    ("UGT1A1",  "rs3064744",   "*28 (TA repeat -- indel, often absent)"),
    # --- SLCO1B1: statin myopathy ---
    ("SLCO1B1", "rs4149056",   "*5 (c.521T>C, V174A)"),
    ("SLCO1B1", "rs2306283",   "c.388A>G (N130D)"),
    # --- G6PD (X-linked): rasburicase, primaquine, dapsone, nitrofurantoin ---
    ("G6PD",    "rs5030868",   "Mediterranean (c.563C>T, S188F)"),
    ("G6PD",    "rs1050828",   "A- defining (c.202G>A, V68M)"),
    ("G6PD",    "rs1050829",   "A (c.376A>G, N126D)"),
    ("G6PD",    "rs137852328", "Chatham (c.1003G>A, A335T)"),
    # --- CYP2B6: efavirenz ---
    ("CYP2B6",  "rs3745274",   "*6 tag (c.516G>T, Q172H)"),
    ("CYP2B6",  "rs2279343",   "c.785A>G (K262R)"),
    ("CYP2B6",  "rs28399499",  "*18 (I328T)"),
    # --- NAT2: isoniazid (TB) ---
    ("NAT2",    "rs1801280",   "*5 (c.341T>C, I114T)"),
    ("NAT2",    "rs1799930",   "*6 (c.590G>A, R197Q)"),
    ("NAT2",    "rs1799931",   "*7 (c.857G>A, G286E)"),
    ("NAT2",    "rs1801279",   "*14 (c.191G>A, R64Q)"),
    ("NAT2",    "rs1041983",   "c.282C>T (tag)"),
    # --- Other CPIC level A ---
    ("ABCG2",   "rs2231142",   "Q141K (rosuvastatin, allopurinol)"),
    ("IFNL3",   "rs12979860",  "IL28B C/T (peginterferon)"),
    ("F5",      "rs6025",      "Factor V Leiden (hormonal contraceptives)"),
    # --- HLA: SNV tag only. NOT a substitute for HLA typing. ---
    ("HCP5 (HLA-B*57:01 tag)", "rs2395029", "HCP5 G>C, tags HLA-B*57:01 in EUR only"),
    # --- Mitochondrial: aminoglycoside ototoxicity ---
    ("MT-RNR1", "M-1555-A-G",  "m.1555A>G"),
    ("MT-RNR1", "M-1494-C-T",  "m.1494C>T"),
]


# ---------------------------------------------------------------------------
# API plumbing
# ---------------------------------------------------------------------------

def gql(query, retries=3, backoff=4.0):
    """POST a GraphQL query. Returns the parsed JSON dict (may contain errors)."""
    body = json.dumps({"query": query}).encode("utf-8")
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            API,
            data=body,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "oman-pgx-feasibility/1.0 (research; contact via repo)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
            # 429 / 5xx -> back off and retry
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(backoff * (attempt + 1))
                continue
            return {"errors": [{"message": last}]}
        except Exception as e:  # noqa: BLE001 - network layer, report and move on
            last = str(e)
            if attempt < retries - 1:
                time.sleep(backoff * (attempt + 1))
                continue
            return {"errors": [{"message": last}]}
    return {"errors": [{"message": last or "unknown"}]}


def resolve_rsid(rsid, dataset, pharmcat_map):
    """rsID -> gnomAD variant_id. PharmCAT VCF first (free, exact), then API."""
    if rsid in pharmcat_map:
        return pharmcat_map[rsid], "pharmcat_positions.vcf"

    res = gql('{variant_search(query:"%s",dataset:%s){variant_id}}' % (rsid, dataset))
    hits = (res.get("data") or {}).get("variant_search") or []
    if not hits:
        return None, "unresolved"
    if len(hits) == 1:
        return hits[0]["variant_id"], "variant_search"
    # Multi-allelic site: ask each candidate which rsIDs it carries and keep the
    # one that actually reports our rsID. Never silently take the first hit.
    for h in hits:
        time.sleep(0.4)
        chk = gql('{variant(variantId:"%s",dataset:%s){variant_id rsids}}'
                  % (h["variant_id"], dataset))
        v = (chk.get("data") or {}).get("variant")
        if v and rsid in (v.get("rsids") or []):
            return v["variant_id"], "variant_search(rsid-matched)"
    return None, "ambiguous(%d candidates, none carried %s)" % (len(hits), rsid)


def fetch_autosomal(variant_id, dataset):
    """Return (pop_dict, source_label, overall, notes). pop_dict: id -> (ac, an)."""
    q = ('{variant(variantId:"%s",dataset:%s){variant_id rsids chrom pos ref alt '
         'joint{ac an populations{id ac an}} '
         'exome{ac an populations{id ac an}} '
         'genome{ac an populations{id ac an}}}}' % (variant_id, dataset))
    res = gql(q)
    if "errors" in res and not (res.get("data") or {}).get("variant"):
        return None, "not found", None, "; ".join(
            e.get("message", "") for e in res["errors"])
    v = (res.get("data") or {}).get("variant")
    if not v:
        return None, "not found", None, "variant absent from %s" % dataset

    # Prefer joint (exomes+genomes), fall back to whichever callset has data.
    for key in ("joint", "exome", "genome"):
        blk = v.get(key)
        if blk and blk.get("populations"):
            pops = {}
            for p in blk["populations"]:
                pid = p.get("id") or ""
                # Skip the sex-stratified (_XX/_XY), subcontinental (hgdp:/1kg:)
                # and blank overall entries; we want top-level ancestry groups.
                if not pid or "_" in pid or ":" in pid:
                    continue
                pops[pid] = (p.get("ac"), p.get("an"))
            overall = (blk.get("ac"), blk.get("an"))
            return pops, key, overall, v
    return None, "not found", None, "no population data in any callset"


def fetch_mito(variant_id, dataset):
    """chrM variants use a different endpoint and are reported as homoplasmy."""
    q = ('{mitochondrial_variant(variant_id:"%s",dataset:%s){variant_id rsids '
         'an ac_hom ac_het populations{id an ac_hom ac_het}}}' % (variant_id, dataset))
    res = gql(q)
    v = (res.get("data") or {}).get("mitochondrial_variant")
    if not v:
        msg = "; ".join(e.get("message", "") for e in res.get("errors", [])) \
            or "variant absent"
        return None, "not found", None, msg
    pops = {}
    for p in v.get("populations") or []:
        pid = p.get("id") or ""
        if pid == "oth":
            pid = "remaining"  # align mito's legacy label with v4 naming
        # Homoplasmic carriers / total called individuals.
        pops[pid] = (p.get("ac_hom"), p.get("an"))
    overall = (v.get("ac_hom"), v.get("an"))
    return pops, "mito(homoplasmic)", overall, v


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_pharmcat_map(path=PHARMCAT_VCF):
    """rsID -> gnomAD-style variant_id, read from PharmCAT's positions VCF."""
    m = {}
    if not os.path.exists(path):
        sys.stderr.write("note: PharmCAT VCF not readable at %s; "
                         "falling back to API resolution only\n" % path)
        return m
    with open(path) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) < 5:
                continue
            chrom, pos, ids, ref, alt = f[0], f[1], f[2], f[3], f[4]
            chrom = chrom.replace("chr", "")
            if not ids or ids == ".":
                continue
            for rsid in ids.split(";"):
                if not rsid.startswith("rs"):
                    continue
                # Only use single-ALT rows -- a multi-ALT row is ambiguous and
                # we must not guess which ALT the rsID's PGx allele refers to.
                if "," in alt:
                    continue
                m.setdefault(rsid, "%s-%s-%s-%s" % (chrom, pos, ref, alt))
    return m


def pharmcat_rsids_for_genes(genes, path=PHARMCAT_VCF):
    """Pull every rsID annotated to the given PX= genes in PharmCAT's VCF."""
    want = {g.upper() for g in genes}
    out = []
    seen = set()
    with open(path) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) < 8:
                continue
            m = re.search(r"PX=([A-Za-z0-9_,]+)", f[7])
            if not m:
                continue
            gs = {x.upper() for x in m.group(1).split(",")}
            if not (gs & want):
                continue
            for rsid in f[2].split(";"):
                if rsid.startswith("rs") and rsid not in seen:
                    seen.add(rsid)
                    out.append((",".join(sorted(gs & want)), rsid, "from PharmCAT VCF"))
    return out


def af(ac, an):
    """Allele frequency, or 'not found' / 'no coverage'. Never invents a value."""
    if ac is None or an is None:
        return "not found"
    if an == 0:
        return "no coverage (AN=0)"
    return "%.6g" % (ac / an)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rsids", nargs="+", help="explicit rsIDs (or M-pos-ref-alt)")
    ap.add_argument("--rsid-file", help="file with one rsID per line")
    ap.add_argument("--from-pharmcat", nargs="+", metavar="GENE",
                    help="take all rsIDs for these genes from PharmCAT's VCF")
    ap.add_argument("--out", default=os.path.join(here, "gnomad_mid_frequencies.csv"))
    ap.add_argument("--sleep", type=float, default=1.5,
                    help="seconds between API calls (default 1.5)")
    ap.add_argument("--dataset", default=DEFAULT_DATASET)
    args = ap.parse_args()

    # Build the work list as (gene, rsid, allele_label)
    targets = []
    if args.from_pharmcat:
        targets += pharmcat_rsids_for_genes(args.from_pharmcat)
    if args.rsid_file:
        with open(args.rsid_file) as fh:
            for line in fh:
                s = line.split("#")[0].strip()
                if s:
                    targets.append(("", s, ""))
    if args.rsids:
        targets += [("", r, "") for r in args.rsids]
    if not targets:
        targets = list(PANEL)

    pharmcat_map = load_pharmcat_map()
    sys.stderr.write("loaded %d rsID->variant_id mappings from PharmCAT VCF\n"
                     % len(pharmcat_map))
    sys.stderr.write("querying %d variants against %s (sleep %.1fs)\n"
                     % (len(targets), args.dataset, args.sleep))

    header = (["gene", "allele_label", "rsid", "variant_id",
               "chrom", "pos", "ref", "alt", "source"]
              + ["af_%s" % p for p in POPS] + ["af_overall"]
              + ["an_%s" % p for p in POPS] + ["an_overall", "notes"])

    rows = []
    for i, (gene, rsid, label) in enumerate(targets, 1):
        notes = []
        is_mito = rsid.startswith("M-") or rsid.upper().startswith("MT-")

        if is_mito:
            variant_id = rsid
            resolved_via = "direct variant_id"
            pops, source, overall, payload = fetch_mito(variant_id, args.dataset)
            notes.append("chrM: AF = homoplasmic carriers / individuals called, "
                         "NOT an allele frequency")
        else:
            variant_id, resolved_via = resolve_rsid(rsid, args.dataset, pharmcat_map)
            if variant_id is None:
                pops, source, overall, payload = None, "not found", None, resolved_via
            else:
                time.sleep(args.sleep)
                pops, source, overall, payload = fetch_autosomal(variant_id, args.dataset)

        chrom = pos = ref = alt = "not found"
        if isinstance(payload, dict):
            chrom = payload.get("chrom", "not found")
            pos = payload.get("pos", "not found")
            ref = payload.get("ref", "not found")
            alt = payload.get("alt", "not found")
            got = payload.get("rsids") or []
            if rsid.startswith("rs") and got and rsid not in got:
                notes.append("rsID mismatch: gnomAD reports %s" % ",".join(got))
        elif isinstance(payload, str):
            notes.append(payload)
        if variant_id and chrom == "not found" and "-" in variant_id:
            parts = variant_id.split("-")
            if len(parts) == 4:
                chrom, pos, ref, alt = parts

        notes.append("resolved via %s" % resolved_via)
        if chrom in ("X", "chrX"):
            notes.append("X-linked: AN includes hemizygous males (1 allele each); "
                         "AF is not directly comparable to autosomes")

        row = {
            "gene": gene or "not found",
            "allele_label": label or "not found",
            "rsid": rsid,
            "variant_id": variant_id or "not found",
            "chrom": chrom, "pos": pos, "ref": ref, "alt": alt,
            "source": source,
            "notes": "; ".join(n for n in notes if n),
        }
        for p in POPS:
            ac, an = (pops or {}).get(p, (None, None))
            row["af_%s" % p] = af(ac, an)
            row["an_%s" % p] = an if an is not None else "not found"
        oac, oan = overall if overall else (None, None)
        row["af_overall"] = af(oac, oan)
        row["an_overall"] = oan if oan is not None else "not found"

        rows.append(row)
        sys.stderr.write("[%3d/%3d] %-10s %-14s %-22s %-18s mid_af=%s (mid AN=%s)\n"
                         % (i, len(targets), gene[:10], rsid,
                            (variant_id or "unresolved")[:22], source[:18],
                            row["af_mid"], row["an_mid"]))
        sys.stderr.flush()
        time.sleep(args.sleep)

    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)

    found = sum(1 for r in rows if r["source"] != "not found")
    sys.stderr.write("\nwrote %s\n%d/%d variants returned data; %d 'not found'\n"
                     % (args.out, found, len(rows), len(rows) - found))
    sys.stderr.write("REMINDER: gnomAD 'mid' is a broad Middle Eastern grouping, "
                     "is small, and is NOT Omani.\n")


if __name__ == "__main__":
    main()
