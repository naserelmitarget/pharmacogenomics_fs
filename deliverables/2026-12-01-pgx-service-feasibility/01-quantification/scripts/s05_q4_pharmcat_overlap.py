"""Q4: share of ClinPGx level 1/2 variants and haplotypes that PharmCAT covers.

Coverage tiers (each implies the previous one):
  T1 gene      : the entity's gene is a PharmCAT gene (VCF-matched, or outside-call)
  T2 entity    : rsID is a PharmCAT position (VCF ID, retired-rsID merge, or GRCh38 position match), or the
                 star/named allele is a PharmCAT named allele for that gene (docs/phenotypes.tsv)
  T3 entity+drug: T2 and at least one of the entity's level-1/2 drugs is in PharmCAT's drug list (Genes-Drugs.md)
"""
import pandas as pd

from pgxlib import (PARAMS, lpickle, nc_to_chr, pharmcat_definitions, pharmcat_genes_drugs, pharmcat_named_alleles,
                    pharmcat_positions, read_tsv, save, split)

V, H = PARAMS["variant_entity_types"], PARAMS["haplotype_entity_types"]
LV = PARAMS["pharmcat_level_for_coverage"]
sa = lpickle("sa_long.pkl")
rs_map = lpickle("rs_map.pkl")
matched, outside, pdrugs, stated_n = pharmcat_genes_drugs()
named = pharmcat_named_alleles()
pc = pharmcat_positions()
defs = pharmcat_definitions()

vcf_ids = {rs_map.get(i, i) for i in pc.id if i != "."}
def_rsids = {rs_map.get(v["rsid"], v["rsid"]) for d in defs.values() for v in d["variants"] if v.get("rsid")}
vcf_pos = set(zip(pc.chrom, pc.pos))
var = read_tsv("variants")
var["chrom"] = var.Location.str.split(":").str[0].map(nc_to_chr)
var["gpos"] = pd.to_numeric(var.Location.str.split(":").str[1].str.split("_").str[0], errors="coerce")
var["gend"] = pd.to_numeric(var.Location.str.split(":").str[1].str.split("_").str[-1], errors="coerce")
rs_pos = {n: (c, int(p), int(q)) for n, c, p, q in zip(var["Variant Name"], var.chrom, var.gpos, var.gend) if pd.notna(p)}
rs_syn = dict(zip(var["Variant Name"], var.Synonyms))
pdrug_set = set(pdrugs.drug)


def rs_defined(rs, genes):
    if rs in vcf_ids:
        return "VCF ID"
    if rs in def_rsids:
        return "allele-definition rsID"
    if rs in rs_pos:
        c, p, q = rs_pos[rs]
        span = q - p + 1  # indels: HGVS is 3'-shifted, VCF is left-aligned with an anchor base
        if any((c, x) in vcf_pos for x in range(p - span - 1, q + 1)):
            return "GRCh38 position"
    syn = set(split(rs_syn.get(rs, ""), ","))
    tails = {t.split(":", 1)[1] for t in syn if ":" in t}
    for g in genes:
        if named.get(g, set()) & tails:
            return "PharmCAT allele name equals HGVS synonym"
    return ""


def allele_defined(tok, gene):
    names = named.get(gene, set())
    if not names:
        return ""
    cand = [tok.split("*", 1)[1] if "*" in tok else tok]
    if "*" not in tok and tok.startswith(gene + " "):
        cand.append(tok[len(gene) + 1:])
    if gene.startswith("HLA-") and "*" in tok:
        cand.append(":".join(cand[0].split(":")[:2]))
    for c in cand:
        star = c if c.startswith("*") or "*" not in tok else "*" + c
        if star in names or c in names:
            return "PharmCAT named allele"
    return ""


e = sa[sa.etype.isin(V + H) & sa.level.isin(LV)].copy()
ents = []
for tok, sub in e.groupby("token_norm"):
    et = sub.etype.iloc[0]
    genes = sorted({g for s in sub.genes for g in split(s, ";")} | ({sub.ent_gene.iloc[0]} if et in H else set()))
    genes = [g for g in genes if g]
    gstat = ("VCF-matched gene" if any(g in matched for g in genes) else
             "outside-call gene" if any(g in outside for g in genes) else "not a PharmCAT gene")
    if et in V:
        how = rs_defined(tok, genes) if et == "rsID" else ""
    else:
        how = next((h for g in genes if (h := allele_defined(tok, g))), "")
    if not genes and how:  # e.g. rs12777823: SA Gene field empty, PharmCAT VCF carries it as a position of interest
        gstat = "no gene in SA; PharmCAT position"
    drugs = set(sub.drug) - {""}
    ents.append({"entity": tok, "etype": et, "genes": ";".join(genes), "best_level": LV[sub.level_rank.min()],
                 "gene_status": gstat, "entity_defined_by": how,
                 "core_allele_only_in_pharmcat": bool(not how and et == "star_allele" and sub.token_core.iloc[0] != tok
                                                      and allele_defined(sub.token_core.iloc[0], sub.ent_gene.iloc[0])), "n_level12_drugs": len(drugs),
                 "drugs_in_pharmcat": ";".join(sorted(drugs & pdrug_set)),
                 "drugs_not_in_pharmcat": ";".join(sorted(drugs - pdrug_set))})
ents = pd.DataFrame(ents)
ents["T1_gene"] = ents.gene_status != "not a PharmCAT gene"  # includes the no-gene PharmCAT position case
ents["T2_entity"] = ents.T1_gene & (ents.entity_defined_by != "")
ents["T3_entity_and_drug"] = ents.T2_entity & (ents.drugs_in_pharmcat != "")
ents["T2_from_VCF_without_outside_caller"] = ents.T2_entity & ents.gene_status.isin(
    ["VCF-matched gene", "no gene in SA; PharmCAT position"])
ents["type"] = ents.etype.map(lambda t: "variant" if t in V else "haplotype")
save(ents.sort_values(["T3_entity_and_drug", "best_level", "entity"]), "q4_level12_entities_pharmcat_coverage.csv")


def summarise(df, label):
    n = len(df)
    r = {"subset": label, "n_entities": n}
    for c in ("T1_gene", "T2_entity", "T3_entity_and_drug", "T2_from_VCF_without_outside_caller"):
        r[c] = int(df[c].sum())
        r[c + "_share"] = round(df[c].mean(), 3) if n else None
    r["T1_via_outside_call_gene"] = int((df.gene_status == "outside-call gene").sum())
    r["not_T2_but_core_allele_defined"] = int(df.core_allele_only_in_pharmcat.sum())
    return r


rows = [summarise(ents, "all level 1A-2B")]
for t in ("variant", "haplotype"):
    rows.append(summarise(ents[ents.type == t], f"level 1A-2B {t}s"))
for lv in LV:
    rows.append(summarise(ents[ents.best_level == lv], f"best level {lv}"))
rows.append(summarise(ents[ents.best_level.isin(PARAMS["level1"])], "best level 1A/1B"))
rows.append(summarise(ents[ents.best_level.isin(PARAMS["level1"]) & (ents.type == "variant")], "best level 1A/1B variants"))
rows.append(summarise(ents[ents.best_level.isin(PARAMS["level1"]) & (ents.type == "haplotype")], "best level 1A/1B haplotypes"))
save(pd.DataFrame(rows), "q4_pharmcat_coverage_summary.csv")

# gene-level view: level 1/2 genes not handled by PharmCAT
eg = ents.assign(gene=ents.genes.replace("", "(no gene in SA)").str.split(";")).explode("gene")
gsum = eg.groupby("gene").agg(n_entities=("entity", "size"), best_level=("best_level", "min"),
                              n_T2=("T2_entity", "sum"), n_T3=("T3_entity_and_drug", "sum")).reset_index()
gsum["pharmcat_gene"] = gsum.gene.map(lambda g: "VCF-matched" if g in matched else ("outside call" if g in outside else "no"))
gsum.loc[(gsum.gene == "(no gene in SA)") & (gsum.n_T2 == gsum.n_entities), "pharmcat_gene"] = "PharmCAT position (no gene)"
save(gsum.sort_values(["pharmcat_gene", "n_entities"], ascending=[True, False]), "q4_level12_genes_pharmcat.csv")

# annotation-level (SA rows) coverage
sa12 = e.merge(ents[["entity", "T2_entity"]], left_on="token_norm", right_on="entity")
row_cov = sa12.groupby("sa_id").agg(all_tokens_defined=("T2_entity", "all"),
                                    any_drug_in_pharmcat=("drug", lambda d: bool(set(d) & pdrug_set)))
ann = pd.DataFrame([{"n_level12_summary_annotations": len(row_cov),
                     "all_tokens_defined_in_PharmCAT": int(row_cov.all_tokens_defined.sum()),
                     "and_drug_in_PharmCAT_list": int((row_cov.all_tokens_defined & row_cov.any_drug_in_pharmcat).sum())}])
save(ann, "q4_level12_annotation_coverage.csv")

# PharmCAT side
sa_drugs12 = set(e.drug)
sa_drugs_all = set(sa.drug)
side = [
    {"item": "PharmCAT genes matched from VCF (Genes-Drugs.md)", "value": len(matched)},
    {"item": "PharmCAT outside-call genes (Genes-Drugs.md)", "value": len(outside)},
    {"item": "PharmCAT drugs, rows parsed from Genes-Drugs.md", "value": len(pdrugs)},
    {"item": "PharmCAT drugs, number stated in Genes-Drugs.md text", "value": stated_n},
    {"item": "PharmCAT drugs with a ClinPGx level 1A-2B summary annotation", "value": len(pdrug_set & sa_drugs12)},
    {"item": "PharmCAT drugs with any ClinPGx summary annotation", "value": len(pdrug_set & sa_drugs_all)},
    {"item": "PharmCAT VCF positions", "value": len(pc)},
    {"item": "PharmCAT VCF positions with an rsID", "value": int((pc.id != ".").sum())},
    {"item": "PharmCAT VCF rsIDs with any ClinPGx summary annotation",
     "value": len(vcf_ids & set(sa.loc[sa.etype == "rsID", "token_norm"]))},
    {"item": "PharmCAT VCF rsIDs with a level 1A-2B summary annotation",
     "value": len(vcf_ids & set(e.loc[e.etype == "rsID", "token_norm"]))},
    {"item": "positions in VCF vs allele-definition JSON (symmetric difference)",
     "value": len(vcf_pos ^ {(d["chromosome"], v["position"]) for d in defs.values() for v in d["variants"]})},
]
save(pd.DataFrame(side), "q4_pharmcat_side.csv")
print(pd.DataFrame(rows).to_string())
print(ann.to_string())
print(pd.DataFrame(side).to_string())
