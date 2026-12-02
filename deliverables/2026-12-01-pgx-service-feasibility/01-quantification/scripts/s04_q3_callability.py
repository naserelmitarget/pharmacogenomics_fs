"""Q3: where do PharmCAT-defined positions sit relative to coding/splice sequence, and which genes are hard
for short reads.

No exome capture BED and no transcript annotation (GTF) is available locally, so the transcript position of a
site is taken from evidence inside the delivered files, in this order:
  1. HGVS c. synonyms of the matching ClinPGx variant (variants.tsv; match by rsID, else by GRCh38 position)
  2. PharmCAT single-position named-allele names that are cDNA/protein names (RYR1/CACNA1S 'c.', CFTR legacy, G6PD)
  3. exon/intron inference from the anchors of step 1 on the same NM_ transcript (contiguity rule, see REPORT)
  4. gene body only (genes.tsv GRCh38 start/stop): inside -> 'intragenic_unresolved', outside -> flank
Across several NM_ transcripts the most exome-favourable class is kept (REGION_ORDER) and the disagreement is counted.
"""
import re
from collections import Counter

import pandas as pd

from pgxlib import (CONFIG, BUCKET_ORDER, PARAMS, REGION_BUCKET, REGION_ORDER, c_class, lpickle, nc_to_chr, parse_c,
                    pharmcat_definitions, pharmcat_genes_drugs, pharmcat_positions, read_tsv, save, spickle, split)

V, H = PARAMS["variant_entity_types"], PARAMS["haplotype_entity_types"]
RANK = {c: i for i, c in enumerate(REGION_ORDER)}
rs_map = lpickle("rs_map.pkl")

genes = read_tsv("genes")
gcoord = {}
for r in genes.itertuples(index=False):
    s, e = r[15], r[16]
    if s and e:
        gcoord[r.Symbol] = (r.Chromosome, int(s), int(e))

var = read_tsv("variants")
var["chrom"] = var.Location.str.split(":").str[0].map(nc_to_chr)
var["gpos"] = pd.to_numeric(var.Location.str.split(":").str[1].str.split("_").str[0], errors="coerce")
by_rs = var.set_index("Variant Name")
by_pos = {}
for r in var.dropna(subset=["gpos"]).itertuples(index=False):
    by_pos.setdefault((r.chrom, int(r.gpos)), []).append(r[1])


# primary transcript per gene: the NM_ accession that occurs on most ClinPGx variants of that gene (proxy for the
# canonical/MANE transcript, which is not in the inputs) [med]
_tx_single, _tx_all = {}, {}
for gs, syn in zip(var["Gene Symbols"], var["Synonyms"]):
    txs = {t.split(":")[0] for t in split(syn, ",") if re.match(r"^NM_\d+\.\d+:c\.", t)}
    gl = split(gs, ",")
    for g in gl:
        for t in txs:
            _tx_all.setdefault(g, Counter())[t] += 1
            if len(gl) == 1:  # variants assigned to this gene only (avoids e.g. the shared UGT1A exons)
                _tx_single.setdefault(g, Counter())[t] += 1
PRIMARY_TX = {g: sorted((_tx_single.get(g) or c).items(), key=lambda x: (-x[1], x[0]))[0][0] for g, c in _tx_all.items()}
for _g, _pref in zip(*[read_tsv(CONFIG / "primary_transcript_overrides.tsv")[c] for c in ("gene", "primary_transcript_prefix")]):
    _hit = sorted(t for t in _tx_all.get(_g, {}) if t.startswith(_pref + "."))
    if _hit:
        PRIMARY_TX[_g] = _hit[-1]


def c_entries(synonyms):
    out = []
    for t in split(synonyms, ","):
        m = re.match(r"^(NM_\d+\.\d+):c\.(.+)$", t)
        if m:
            p = parse_c(m.group(2))
            if p:
                out.append((m.group(1), *p))
    return out


def has_nr(synonyms):
    return any(re.match(r"^NR_\d+\.\d+:n\.", t) for t in split(synonyms, ","))


def has_np(synonyms):
    return any(re.match(r"^NP_\d+\.\d+:p\.", t) for t in split(synonyms, ","))


def classify_synonyms(syn, inb, gene="", policy="primary"):
    """-> (class, abs_offset, n_classes, evidence) from c., else p., else n. synonyms.
    policy 'primary': use the gene's primary NM_ transcript when the variant has a c. on it, else any transcript;
    policy 'any': most exome-favourable class over all NM_ transcripts (sensitivity)."""
    ent = c_entries(syn)
    tag = "any NM_"
    if policy == "primary" and PRIMARY_TX.get(gene) in {e[0] for e in ent}:
        ent = [e for e in ent if e[0] == PRIMARY_TX[gene]]
        tag = f"primary {PRIMARY_TX[gene]}"
    k, off, n = classify_from_c(ent, inb)
    if k:
        return k, off, n, f"1 HGVS c. (variants.tsv, {tag})"
    if has_np(syn):
        return "coding", 0, 1, "1 HGVS p. only (variants.tsv)"
    if has_nr(syn):
        return "noncoding_transcript", None, 1, "1 HGVS n. only (variants.tsv)"
    return None, None, 0, ""


def in_body(gene, chrom, pos):
    if gene not in gcoord:
        return None
    c, s, e = gcoord[gene]
    return c == chrom and s <= pos <= e


def classify_from_c(entries, inb):
    cls = {}
    for tx, pre, base, off in entries:
        k = c_class(pre, off, bool(inb))
        if k not in cls or abs(off) < cls[k]:
            cls[k] = abs(off)
    if not cls:
        return None, None, 0
    best = min(cls, key=lambda k: RANK[k])
    return best, cls[best], len(cls)


pc = pharmcat_positions()
pc["gene_body"] = [in_body(g, c, p) for g, c, p in zip(pc.gene, pc.chrom, pc.pos)]


def dist_to_gene(g, c, p):
    if g not in gcoord or gcoord[g][0] != c:
        return None
    _, s, e = gcoord[g]
    return 0 if s <= p <= e else min(abs(p - s), abs(p - e))


pc["dist_to_gene_bp"] = [dist_to_gene(g, c, p) for g, c, p in zip(pc.gene, pc.chrom, pc.pos)]

# ---------------------------------------------------------------- step 1: HGVS from variants.tsv
recs = []
for r in pc.itertuples(index=False):
    rid = rs_map.get(r.id, r.id)
    vname, how = None, ""
    if rid != "." and rid in by_rs.index:
        vname, how = rid, "rsID"
    else:
        cands = by_pos.get((r.chrom, r.pos), []) + (by_pos.get((r.chrom, r.pos + 1), []) if len(r.ref) > 1 else [])
        if cands:
            vname, how = cands[0], "position"
    rec = {"clinpgx_variant": vname or "", "match_by": how, "region_class": None, "abs_offset": None, "region_class_any_tx": None,
           "n_classes_across_transcripts": 0, "evidence": ""}
    if vname:
        syn = by_rs.loc[vname, "Synonyms"]
        k, off, n, ev = classify_synonyms(syn, r.gene_body, r.gene)
        if k:
            rec.update(region_class=k, abs_offset=off, evidence=ev)
        k2, _, n2, _ = classify_synonyms(syn, r.gene_body, r.gene, policy="any")
        rec.update(region_class_any_tx=k2, n_classes_across_transcripts=n2)
        rec["anchors"] = c_entries(syn)
    recs.append(rec)
pc = pd.concat([pc, pd.DataFrame(recs)], axis=1)

# ---------------------------------------------------------------- step 2: PharmCAT named-allele names
defs = pharmcat_definitions()


def name_to_class(name, inb):
    m = re.match(r"^c\.(.+)$", name)
    if m and parse_c(m.group(1)):
        pre, base, off = parse_c(m.group(1))
        return c_class(pre, off, inb), abs(off)
    m = re.match(r"^(\d+)([+-])(\d+)(kb)?[ACGT]", name)  # CFTR legacy e.g. 3849+10kbC->T
    if m:
        off = int(m.group(3)) * (1000 if m.group(4) else 1)
        return c_class("", off, inb), off
    if re.match(r"^\d+[ACGT]>[ACGT]", name):  # G6PD cDNA name e.g. 202G>A
        return "coding", 0
    if re.match(r"^[A-Z]\d+(?:[A-Z]|del|X|fs)", name):  # protein change e.g. G551D, F508del
        return "coding", 0
    return None, None


named = {}
for g, d in defs.items():
    for a in d["namedAlleles"]:
        idx = [i for i, x in enumerate(a["alleles"]) if x is not None]
        if len(idx) == 1:
            named.setdefault((d["chromosome"], d["variants"][idx[0]]["position"]), []).append(a["name"])
for i, r in pc[pc.region_class.isna()].iterrows():
    for nm in named.get((r.chrom, r.pos), []):
        k, off = name_to_class(nm, bool(r.gene_body))
        if k:
            pc.loc[i, ["region_class", "abs_offset", "evidence"]] = [k, off, f"2 PharmCAT allele name '{nm}'"]
            break

# ---------------------------------------------------------------- step 3: exon/intron inference on one transcript
def infer(u, xs, strand):
    """xs: sorted [(genomic_pos, transcript_index)] of known exonic bases. Returns (class, abs_offset) or None.
    Contiguity rule: if the nearest known exonic bases left and right of u are as far apart in the transcript as in
    the genome, no intron lies between them, so u is exonic. If they are adjacent in the transcript (index differs
    by 1) but apart in the genome, u is in that intron."""
    left = [x for x in xs if x[0] <= u]
    right = [x for x in xs if x[0] >= u]
    if not left or not right:
        return None
    (gl, il), (gr, ir) = left[-1], right[0]
    if gl == gr:
        return ("coding" if il >= 1 else "utr5"), 0
    if (ir - il) * strand > 0 and abs(ir - il) == gr - gl:
        iu = il + strand * (u - gl)
        return ("coding" if iu >= 1 else "utr5"), 0
    if (ir - il) * strand > 0 and abs(ir - il) == 1 and gr - gl > 1:
        off = min(u - gl, gr - u)
        return c_class("", off, True), off
    return None


def transcript_model(anchors, gene):
    txs = Counter(e[0] for _, e in anchors)
    tx = PRIMARY_TX[gene] if PRIMARY_TX.get(gene) in txs else txs.most_common(1)[0][0]
    pts = [(p, pre, base, off) for p, (t, pre, base, off) in anchors if t == tx and pre in ("", "-")]
    ex = sorted({(p, base if pre == "" else 1 - base) for p, pre, base, off in pts if off == 0})
    votes = [1 if (i2 - i1) * (p2 - p1) > 0 else -1 for (p1, i1), (p2, i2) in zip(ex, ex[1:])
             if abs(i2 - i1) == abs(p2 - p1)]
    if not votes:
        return None
    strand = 1 if sum(votes) > 0 else -1
    return tx, strand, pts


def exon_points(pts, strand, skip=None):
    d = {}
    for p, pre, base, off in pts:
        if p == skip:
            continue
        d[p - strand * off] = base if pre == "" else 1 - base
    return sorted(d.items())


inferred, loo = 0, []
for g, sub in pc.groupby("gene"):
    anchors = [(p, e) for p, es in zip(sub.pos, sub.anchors) if isinstance(es, list) for e in es]
    model = transcript_model(anchors, g) if anchors else None
    if not model:
        continue
    tx, strand, pts = model
    xs = exon_points(pts, strand)
    for i, r in sub[sub.region_class.isna() & (sub.gene_body == True)].iterrows():  # noqa
        res = infer(r.pos, xs, strand)
        if res:
            pc.loc[i, ["region_class", "abs_offset", "evidence"]] = [res[0], res[1], f"3 inferred from {tx} anchors"]
            inferred += 1
    # leave-one-out validation on the anchors themselves
    for p, pre, base, off in pts:
        truth = c_class(pre, off, True)
        res = infer(p, exon_points(pts, strand, skip=p), strand)
        loo.append({"gene": g, "transcript": tx, "pos": p, "truth": truth,
                    "inferred": res[0] if res else "unresolved"})
loo = pd.DataFrame(loo).drop_duplicates(["gene", "pos"])
loo_sum = pd.DataFrame([{"anchors_tested": len(loo), "resolved": int((loo.inferred != "unresolved").sum()),
                         "resolved_and_agree": int((loo.inferred == loo.truth).sum()),
                         "resolved_and_disagree": int(((loo.inferred != loo.truth) & (loo.inferred != "unresolved")).sum())}])
save(loo_sum, "q3_inference_leave_one_out.csv")

# ---------------------------------------------------------------- step 4: gene body fallback
miss = pc.region_class.isna()
pc.loc[miss & (pc.gene_body == True), ["region_class", "evidence"]] = ["intragenic_unresolved", "4 gene body only"]  # noqa
pc.loc[miss & (pc.gene_body != True), ["region_class", "evidence"]] = ["outside_gene_body_unresolved", "4 gene body only"]
pc["region_class_any_tx"] = pc.region_class_any_tx.fillna(pc.region_class)
pc["bucket"] = pc.region_class.map(REGION_BUCKET)
pc["bucket_any_tx"] = pc.region_class_any_tx.map(REGION_BUCKET)
tp = pd.DataFrame({"primary transcript (headline)": pc.bucket.value_counts(),
                   "most exome-favourable of any NM_ (sensitivity)": pc.bucket_any_tx.value_counts()}
                  ).reindex(BUCKET_ORDER).fillna(0).astype(int)
save(tp, "q3_transcript_policy_sensitivity.csv", index=True)
save(pc[pc.bucket != pc.bucket_any_tx][["chrom", "pos", "id", "gene", "region_class", "region_class_any_tx", "evidence"]],
     "q3_transcript_policy_changed_positions.csv")
save(pd.DataFrame(sorted((g, t) for g, t in PRIMARY_TX.items() if g in set(pc.gene)), columns=["gene", "primary_transcript_proxy"]),
     "q3_primary_transcript_per_gene.csv")
pc = pc.drop(columns=["anchors"])
save(pc, "q3_pharmcat_positions_classified.csv")


def bucket_table(df, by=None):
    if by is None:
        t = df.bucket.value_counts().reindex(BUCKET_ORDER).fillna(0).astype(int).rename("n_positions").to_frame()
        t["share"] = (t.n_positions / len(df)).round(3)
        return t
    return pd.crosstab(df[by], df.bucket).reindex(columns=BUCKET_ORDER).fillna(0).astype(int)


save(bucket_table(pc), "q3_region_bucket_summary.csv", index=True)
save(pd.crosstab(pc.region_class, pc.evidence.str[:1].map({"1": "1 HGVS", "2": "2 PharmCAT name", "3": "3 inferred", "4": "4 gene body"}))
     .reindex(REGION_ORDER).dropna(how="all").fillna(0).astype(int), "q3_region_class_by_evidence.csv", index=True)
bg = bucket_table(pc, "gene")
bg["total"] = bg.sum(axis=1)
save(bg, "q3_region_bucket_by_gene.csv", index=True)

# padding sensitivity: coding + intronic within t bp (UTR/flank/unresolved not counted)
sens = []
intr = pc.region_class.isin(["splice_canonical", "splice_region", "intronic_near_exon", "intronic_deep"])
for t in PARAMS["padding_sensitivity_bp"]:
    n = int(((pc.region_class == "coding") | (intr & (pc.abs_offset.astype(float) <= t))).sum())
    sens.append({"padding_bp": t, "n_positions_within_CDS_plus_padding": n, "share": round(n / len(pc), 3)})
sens.append({"padding_bp": "coding+UTR+50", "n_positions_within_CDS_plus_padding":
             int(((pc.region_class.isin(["coding", "utr5", "utr3"])) | (intr & (pc.abs_offset.astype(float) <= 50))).sum())})
save(pd.DataFrame(sens), "q3_padding_sensitivity.csv")

# ---------------------------------------------------------------- ClinPGx level 1/2 rsIDs, same method (step 1 only)
sa = lpickle("sa_long.pkl")
rs12 = sa[(sa.etype == "rsID") & sa.level.isin(PARAMS["level12"])]
best = rs12.groupby("token_norm").agg(level_rank=("level_rank", "min"), genes=("genes", "first")).reset_index()
rows = []
for r in best.itertuples():
    g = split(r.genes, ";")[0] if r.genes else ""
    if r.token_norm not in by_rs.index:
        rows.append({"rsid": r.token_norm, "gene": g, "region_class": "not in variants.tsv"})
        continue
    v = by_rs.loc[r.token_norm]
    inb = in_body(g, v.chrom, int(v.gpos)) if pd.notna(v.gpos) else None
    k, off, n, ev = classify_synonyms(v.Synonyms, inb, g)
    if not k:
        k = "intragenic_unresolved" if inb else "outside_gene_body_unresolved"
    rows.append({"rsid": r.token_norm, "gene": g, "best_level": PARAMS["level_order"][r.level_rank], "region_class": k,
                 "abs_offset": off, "in_pharmcat_vcf": r.token_norm in set(pc.id)})
rs12c = pd.DataFrame(rows)
rs12c["bucket"] = rs12c.region_class.map(REGION_BUCKET).fillna(rs12c.region_class)
save(rs12c, "q3_clinpgx_level12_rsids_classified.csv")
save(pd.crosstab(rs12c.bucket, rs12c.best_level.isin(PARAMS["level1"]).map({True: "level 1A/1B", False: "level 2A/2B"}),
                 margins=True), "q3_clinpgx_level12_rsid_buckets.csv", index=True)

# ---------------------------------------------------------------- gene difficulty classes
cfg = read_tsv(PARAMS.get("gene_difficulty_file", "") or (__import__("pgxlib").CONFIG / "gene_difficulty.tsv"))
refs = lpickle("pair_refs.pkl")
sa_pairs = lpickle("q1_objs.pkl")["sa_pairs"]
lab = refs["lab_pairs"]
cp = refs["cpic"]
fda_best = refs["fda_best"]
matched, outside, _, _ = pharmcat_genes_drugs()
universe = sorted(set(sa_pairs.gene) | set(cp.gene) | set(lab.gene))
cancer_only = set(lab.groupby("gene").cancer_genome.all().loc[lambda s: s].index) - set(sa_pairs.gene)


def classify_gene(g):
    for r in cfg.itertuples():
        if (r.match == "exact" and r.gene == g) or (r.match == "regex" and re.search(r.gene, g)):
            return r.difficulty_class, r.tag, r.rationale
    if g in cancer_only:
        return "C_nongermline_or_other", "[file]", "only in drug labels flagged 'Cancer Genome' and no summary annotation"
    return "A_simple_snv_indel", "[guess]", "default (not reviewed)"


gd = pd.DataFrame([(g, *classify_gene(g)) for g in universe], columns=["gene", "difficulty_class", "tag", "rationale"])
gd["pharmcat"] = gd.gene.map(lambda g: "VCF-matched" if g in matched else ("outside call" if g in outside else ""))
l1 = sa_pairs[sa_pairs.level.isin(PARAMS["level1"])]
l12 = sa_pairs[sa_pairs.level.isin(PARAMS["level12"])]


def per_gene(df, name, ent=False):
    if ent:
        return df.groupby("gene").token_norm.nunique().rename(name)
    return df[["gene", "drug"]].drop_duplicates().groupby("gene").size().rename(name)


fda_act = fda_best[fda_best.testing.isin(["Testing Required", "Testing Recommended", "Actionable PGx"])]
for s in (per_gene(sa_pairs, "sa_gene_drug_pairs_all"), per_gene(l12, "sa_gene_drug_pairs_L1A-2B"),
          per_gene(cp, "cpic_pairs_all"), per_gene(cp[cp.cpic_level.isin(["A", "B"])], "cpic_pairs_A_B"),
          per_gene(fda_act, "fda_pairs_required_recommended_actionable"), per_gene(lab, "label_pairs_any_source"),
          per_gene(l1, "L1A_1B_entities", ent=True), per_gene(l1[l1.etype.isin(V)], "L1A_1B_variants", ent=True),
          per_gene(l1[l1.etype.isin(H)], "L1A_1B_haplotypes", ent=True)):
    gd = gd.merge(s, left_on="gene", right_index=True, how="left")
gd = gd.fillna(0)
num = [c for c in gd.columns if c not in ("gene", "difficulty_class", "tag", "rationale", "pharmcat")]
gd[num] = gd[num].astype(int)
save(gd.sort_values(["difficulty_class", "L1A_1B_entities"], ascending=[True, False]), "q3_gene_difficulty_per_gene.csv")


def class_sum(df_pairs, ent=False):
    m = df_pairs.merge(gd[["gene", "difficulty_class"]], on="gene", how="left")
    if ent:
        return m.groupby("difficulty_class").token_norm.nunique()
    return m[["gene", "drug", "difficulty_class"]].drop_duplicates().groupby("difficulty_class").size()


summ = pd.DataFrame({
    "n_genes": gd.groupby("difficulty_class").size(),
    "n_genes_with_L1A_1B": gd[gd.L1A_1B_entities > 0].groupby("difficulty_class").size(),
    "sa_gene_drug_pairs_all": class_sum(sa_pairs), "sa_gene_drug_pairs_L1A-2B": class_sum(l12),
    "cpic_pairs_all": class_sum(cp), "cpic_pairs_A_B": class_sum(cp[cp.cpic_level.isin(["A", "B"])]),
    "fda_pairs_required_recommended_actionable": class_sum(fda_act),
    "  of which Cancer Genome label": class_sum(fda_act[fda_act.cancer_genome]),
    "L1A_1B_variants": class_sum(l1[l1.etype.isin(V)], ent=True),
    "L1A_1B_haplotypes": class_sum(l1[l1.etype.isin(H)], ent=True),
}).fillna(0).astype(int)
summ.loc["TOTAL (distinct)"] = [len(gd), int((gd.L1A_1B_entities > 0).sum()),
                                sa_pairs[["gene", "drug"]].drop_duplicates().shape[0],
                                l12[["gene", "drug"]].drop_duplicates().shape[0], len(cp),
                                int(cp.cpic_level.isin(["A", "B"]).sum()), fda_act[["gene", "drug"]].drop_duplicates().shape[0],
                                fda_act[fda_act.cancer_genome][["gene", "drug"]].drop_duplicates().shape[0],
                                l1[l1.etype.isin(V)].token_norm.nunique(), l1[l1.etype.isin(H)].token_norm.nunique()]
save(summ, "q3_gene_difficulty_summary.csv", index=True)
spickle(pc, "q3_positions.pkl")
print(bucket_table(pc).to_string())
print(pd.DataFrame(sens).to_string())
print("inferred", inferred); print(loo_sum.to_string())
print(summ.to_string())
