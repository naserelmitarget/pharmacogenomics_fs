#!/usr/bin/env python3
"""
Turn PharmCAT's match.json into an auditable per-gene call summary.

The point of this script is one failure mode. When a defining position is not
covered by the data, PharmCAT drops it from consideration and still returns a
diplotype. For CYP2C19 that means a *1/*17 carrier whose rs12248560 was never
sequenced comes back as *1/*1. The position appears in a "missing positions"
field, but the diplotype string on its own reads as a confident normal result.

This script makes that explicit: every gene gets a call_status of
`called`, `called_with_missing_positions`, `ambiguous` or `not_called`, and
anything other than `called` carries wording that must reach the report.

Outputs:
  <prefix>.gene_calls.tsv    one row per gene
  <prefix>.not_assessed.tsv  the genes a report must not describe as normal
"""
import argparse
import json
import sys

# Genes whose defining positions are commonly absent from exome capture.
# Used only to annotate the reason; the detection itself is data-driven.
WES_FRAGILE = {
    "CYP2C19": "the *17 defining position rs12248560 sits ~781 bp upstream and is usually not captured",
    "CYP3A5":  "the *3 defining position rs776746 is intronic; the reference base is the FUNCTIONAL allele, so a no-call defaulted to reference reports the minority phenotype as established",
    "CYP3A4":  "the *22 defining position rs35599367 is intronic (~191 bp)",
    "VKORC1":  "its only position, rs9923231, lies ~1.6 kb upstream",
    "IFNL3":   "rs12979860 lies ~3.1 kb upstream in the IFNL4 region",
    "UGT1A1":  "*80 (rs887829) is ~346 bp upstream; *28 is a TA repeat that short reads size unreliably",
    "DPYD":    "HapB3 rs75017182 is ~5.9 kb intronic; PharmCAT falls back to the exonic proxy rs56038477 with a warning",
    "CFTR":    "rs75039782 is ~2.5 kb intronic",
}

# Genes PharmCAT will not call from a VCF at all; they need an outside caller.
OUTSIDE_ONLY = {
    "CYP2D6": "needs a copy-number-aware caller (Cyrius, StellarPGx or PyPGx) on WGS; PharmCAT advises against calling it from exome data",
    "HLA-A":  "needs an HLA typer (e.g. OptiType); supply as a 2-field outside call",
    "HLA-B":  "needs an HLA typer (e.g. OptiType); supply as a 2-field outside call",
    "MT-RNR1": "needs a heteroplasmy-aware chrM genotype",
}


def classify(gene, diplotypes, missing, uncallable):
    """Return (status, note)."""
    name = gene.get("gene", "")
    if not diplotypes:
        if name in OUTSIDE_ONLY:
            return "not_called", f"not called from the VCF: {OUTSIDE_ONLY[name]}"
        return "not_called", "no diplotype could be matched"
    if len(diplotypes) > 1:
        return ("ambiguous",
                f"{len(diplotypes)} equally scoring diplotypes; unphased data cannot distinguish them. "
                "Treat as unresolved, not as the first listed call.")
    if missing:
        note = (f"{len(missing)} defining position(s) missing from the data, so alleles defined by "
                f"them could not be matched. The diplotype shown is conditional on those positions.")
        if name in WES_FRAGILE:
            note += f" Note for exome input: {WES_FRAGILE[name]}."
        return "called_with_missing_positions", note
    if uncallable:
        return ("called_with_missing_positions",
                f"{len(uncallable)} allele(s) could not be evaluated at the positions available")
    return "called", ""


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--match-json", required=True)
    ap.add_argument("--out-prefix", required=True)
    args = ap.parse_args()

    with open(args.match_json) as fh:
        data = json.load(fh)

    results = data.get("results") or []
    rows = []
    for g in results:
        name = g.get("gene", "")
        dips = g.get("diplotypes") or []
        missing = g.get("missingPositions") or g.get("missing") or []
        uncallable = g.get("uncallableHaplotypes") or []
        status, note = classify(g, dips, missing, uncallable)

        def dipname(d):
            if isinstance(d, str):
                return d
            n = d.get("name")
            if n:
                return n
            a1 = (d.get("allele1") or {}).get("name", "?")
            a2 = (d.get("allele2") or {}).get("name", "?")
            return f"{a1}/{a2}"

        rows.append({
            "gene": name,
            "call_status": status,
            "diplotypes": " OR ".join(dipname(d) for d in dips) if dips else "",
            "n_diplotypes": len(dips),
            "n_missing_positions": len(missing),
            "missing_positions": ";".join(
                str(m.get("rsid") or f"{m.get('chromosome','')}:{m.get('position','')}")
                if isinstance(m, dict) else str(m) for m in missing)[:2000],
            "n_uncallable_alleles": len(uncallable),
            "phased": g.get("phased", ""),
            "note": note,
        })

    # Genes PharmCAT did not even attempt, so they do not silently vanish.
    seen = {r["gene"] for r in rows}
    for gene, why in OUTSIDE_ONLY.items():
        if gene not in seen:
            rows.append({"gene": gene, "call_status": "not_called", "diplotypes": "",
                         "n_diplotypes": 0, "n_missing_positions": 0, "missing_positions": "",
                         "n_uncallable_alleles": 0, "phased": "",
                         "note": f"not attempted from the VCF: {why}"})

    rows.sort(key=lambda r: (r["call_status"] != "not_called",
                             r["call_status"] != "ambiguous",
                             r["call_status"] != "called_with_missing_positions",
                             r["gene"]))

    cols = ["gene", "call_status", "diplotypes", "n_diplotypes", "n_missing_positions",
            "n_uncallable_alleles", "phased", "missing_positions", "note"]
    with open(f"{args.out_prefix}.gene_calls.tsv", "w") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")

    flagged = [r for r in rows if r["call_status"] != "called"]
    with open(f"{args.out_prefix}.not_assessed.tsv", "w") as fh:
        fh.write("gene\tcall_status\treport_wording\n")
        for r in flagged:
            if r["call_status"] == "not_called":
                wording = f"{r['gene']}: not assessed. {r['note']}"
            elif r["call_status"] == "ambiguous":
                wording = (f"{r['gene']}: unresolved. Possible diplotypes {r['diplotypes']}. {r['note']}")
            elif r["n_missing_positions"]:
                wording = (f"{r['gene']}: {r['diplotypes']} reported, but "
                           f"{r['n_missing_positions']} defining position(s) were not assessed. {r['note']}")
            else:
                wording = (f"{r['gene']}: {r['diplotypes']} reported, but "
                           f"{r['n_uncallable_alleles']} allele(s) could not be evaluated from the "
                           f"positions available, so they were never in contention. {r['note']}")
            fh.write(f"{r['gene']}\t{r['call_status']}\t{wording}\n")

    n_called = sum(1 for r in rows if r["call_status"] == "called")
    print(f"genes summarised: {len(rows)}  fully called: {n_called}  flagged: {len(flagged)}",
          file=sys.stderr)
    print(f"wrote {args.out_prefix}.gene_calls.tsv and {args.out_prefix}.not_assessed.tsv",
          file=sys.stderr)


if __name__ == "__main__":
    main()
