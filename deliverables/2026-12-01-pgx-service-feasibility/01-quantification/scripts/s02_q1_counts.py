"""Q1: distinct variants and haplotypes with >=1 drug association, broken down by
ClinPGx level, annotation type, CPIC level, FDA label testing level and
CPIC/DPWG guideline presence. Distinct genes and drugs everywhere."""
import pandas as pd

from pgxlib import (LEVEL_ORDER, PARAMS, guideline_table, lpickle, normalise_token, entity_type, ordered,
                    read_tsv, save, spickle, split)

V, H = PARAMS["variant_entity_types"], PARAMS["haplotype_entity_types"]
sa = lpickle("sa_long.pkl")
va = lpickle("va_long.pkl")
rs_map = lpickle("rs_map.pkl")
pos = PARAMS["va_positive_filter"]
va_drug = va[va["drug"] != ""]
va_pos = va_drug[(va_drug["significance"] == pos["Significance"]) & (va_drug["assoc"] == pos["Is/Is Not associated"])]


def explode_genes(df):
    d = df.assign(gene=df["genes"].str.split(";")).explode("gene")
    return d[d["gene"].fillna("") != ""]


def ent_counts(df, key="token_norm"):
    out = {}
    for et in V + H + ["gene_phenotype_group", "gene_level_placeholder"]:
        out[f"n_{et}"] = df.loc[df["etype"] == et, key].nunique()
    out["n_variants(rsID+HGVS)"] = df.loc[df["etype"].isin(V), key].nunique()
    out["n_haplotypes(star+named)"] = df.loc[df["etype"].isin(H), key].nunique()
    vh = df[df["etype"].isin(V + H)]
    out["n_genes"] = explode_genes(vh)["gene"].nunique()
    out["n_drugs"] = vh.loc[vh["drug"] != "", "drug"].nunique()
    g = explode_genes(vh)
    out["n_gene_drug_pairs"] = g.loc[g["drug"] != "", ["gene", "drug"]].drop_duplicates().shape[0]
    return out


# ------------------------------------------------------------------ overview (raw / dedup / core)
scopes = {
    "SA (clinical/summary annotations, all levels)": sa,
    "VA drug-linked (any significance)": va_drug,
    "VA drug-linked, significant & 'Associated with'": va_pos,
    "SA or VA drug-linked": pd.concat([sa, va_drug]),
    "SA or VA drug-linked positive": pd.concat([sa, va_pos]),
}
ov = []
for name, df in scopes.items():
    for key, lab in (("token_raw", "raw"), ("token_norm", "dedup"), ("token_core", "core-collapsed")):
        ov.append({"scope": name, "count_basis": lab, **ent_counts(df, key)})
ov = save(pd.DataFrame(ov), "q1_overview_entities.csv")

# ------------------------------------------------------------------ by ClinPGx level
vh_sa = sa[sa["etype"].isin(V + H)]
best = vh_sa.groupby("token_norm")["level_rank"].min()
lv = []
for i, L in enumerate(LEVEL_ORDER):
    d = sa[sa["level"] == L]
    vh = d[d["etype"].isin(V + H)]
    excl = best[best == i].index
    lv.append({"level": L, "n_summary_annotations": d["sa_id"].nunique(),
               **ent_counts(d),
               "n_variants_best_level": vh_sa[vh_sa.token_norm.isin(excl) & vh_sa.etype.isin(V)].token_norm.nunique(),
               "n_haplotypes_best_level": vh_sa[vh_sa.token_norm.isin(excl) & vh_sa.etype.isin(H)].token_norm.nunique()})
lv = pd.DataFrame(lv)
tot = {"level": "all levels", "n_summary_annotations": sa["sa_id"].nunique(), **ent_counts(sa),
       "n_variants_best_level": vh_sa[vh_sa.etype.isin(V)].token_norm.nunique(),
       "n_haplotypes_best_level": vh_sa[vh_sa.etype.isin(H)].token_norm.nunique()}
lv = save(pd.concat([lv, pd.DataFrame([tot])]), "q1_by_clinpgx_level.csv")

# ------------------------------------------------------------------ by annotation type
sa_set = set(vh_sa.token_norm)
va_sets = {f: set(va_drug[(va_drug.va_file == f) & va_drug.etype.isin(V + H)].token_norm)
           for f in ("var_drug_ann", "var_pheno_ann", "var_fa_ann")}
va_all = set().union(*va_sets.values())
etype_of = pd.concat([sa, va_drug]).drop_duplicates("token_norm").set_index("token_norm")["etype"]
at = []
for label, s in (("clinical (SA) only", sa_set - va_all), ("variant annotation (VA) only", va_all - sa_set),
                 ("both SA and VA", sa_set & va_all), ("VA: var_drug_ann", va_sets["var_drug_ann"]),
                 ("VA: var_pheno_ann", va_sets["var_pheno_ann"]), ("VA: var_fa_ann", va_sets["var_fa_ann"])):
    et = etype_of.reindex(list(s))
    sub = pd.concat([sa, va_drug])
    sub = sub[sub.token_norm.isin(s)]
    at.append({"annotation_type": label, "n_variants(rsID+HGVS)": int(et.isin(V).sum()),
               "n_haplotypes(star+named)": int(et.isin(H).sum()),
               "n_genes": explode_genes(sub)["gene"].nunique(), "n_drugs": sub.loc[sub.drug != "", "drug"].nunique()})
save(pd.DataFrame(at), "q1_by_annotation_type.csv")

# ------------------------------------------------------------------ pair-level reference tables
sa_pairs = explode_genes(vh_sa)[["token_norm", "etype", "gene", "drug", "level", "level_rank", "sa_id"]]

cpic = read_tsv("cpic_genes_drugs")
cpic["drug"] = cpic["Drug"].str.lower()
cpic_order = PARAMS["cpic_level_order"]
cp = cpic.rename(columns={"Gene": "gene", "CPIC Level": "cpic_level"})[["gene", "drug", "cpic_level"]]

lab = read_tsv("drug_labels")
lab["testing"] = lab["Testing Level"].replace("", PARAMS["fda_testing_order"][-1])
lab_rows = []
for r in lab.to_dict("records"):
    for g in split(r["Genes"], ";"):
        for c in split(r["Chemicals"], ";"):
            lab_rows.append({"label_id": r["PharmGKB ID"], "source": r["Source"], "gene": g, "drug": c.lower(),
                             "testing": r["testing"], "cancer_genome": r["Cancer Genome"] != ""})
lab_pairs = pd.DataFrame(lab_rows)
fda_order = PARAMS["fda_testing_order"]
fda = lab_pairs[lab_pairs.source == "FDA"].copy()
fda["rank"] = fda["testing"].map({v: i for i, v in enumerate(fda_order)})
fda_best = fda.sort_values("rank").drop_duplicates(["gene", "drug"])

gl = guideline_table()
gl_pairs = gl[(gl.gene != "") & (gl.drug != "")]
src_by_pair = gl_pairs.groupby(["gene", "drug"])["source"].apply(lambda s: set(s)).reset_index()
rec_by_pair = gl_pairs[gl_pairs.recommendation == True].groupby(["gene", "drug"])["source"].apply(set).reset_index()  # noqa


def gl_cat(srcs):
    srcs = srcs if isinstance(srcs, set) else set()
    c, d = "CPIC" in srcs, "DPWG" in srcs
    if c and d:
        return "CPIC and DPWG"
    if c:
        return "CPIC only"
    if d:
        return "DPWG only"
    if srcs:
        return "other source only (" + ",".join(sorted(srcs)) + ")"
    return "no guideline annotation"


spickle({"cpic": cp, "fda_best": fda_best, "lab_pairs": lab_pairs, "gl_pairs": gl_pairs, "src_by_pair": src_by_pair},
        "pair_refs.pkl")


def entity_rollup(pair_level: pd.DataFrame, col: str, order: list, label: str):
    """pair_level: sa_pairs joined with a pair attribute `col`. Each entity gets its best value."""
    m = sa_pairs.merge(pair_level, on=["gene", "drug"], how="left")
    m[col] = m[col].fillna(f"(no {label})")
    full = order + [f"(no {label})"]
    m["rank"] = m[col].map({v: i for i, v in enumerate(full)}).fillna(len(full))
    best_e = m.sort_values("rank").drop_duplicates("token_norm")
    rows = []
    for v in ordered(m[col].unique(), full):
        e = best_e[best_e[col] == v]
        anyv = m[m[col] == v]
        rows.append({label: v,
                     "n_variants_best": e[e.etype.isin(V)].token_norm.nunique(),
                     "n_haplotypes_best": e[e.etype.isin(H)].token_norm.nunique(),
                     "n_variants_any": anyv[anyv.etype.isin(V)].token_norm.nunique(),
                     "n_haplotypes_any": anyv[anyv.etype.isin(H)].token_norm.nunique(),
                     "n_level1A_1B_entities_any": anyv[anyv.level.isin(PARAMS["level1"])].token_norm.nunique(),
                     "n_genes(SA-linked)": anyv.gene.nunique(), "n_drugs(SA-linked)": anyv.drug.nunique(),
                     "n_gene_drug_pairs(SA-linked)": anyv[["gene", "drug"]].drop_duplicates().shape[0]})
    return pd.DataFrame(rows), m


# CPIC
cpic_ent, cpic_m = entity_rollup(cp, "cpic_level", cpic_order, "CPIC level")
cpic_ref = cp.groupby("cpic_level").agg(n_cpic_pairs=("drug", "size"), n_cpic_genes=("gene", "nunique"),
                                        n_cpic_drugs=("drug", "nunique")).reset_index()
sa_pair_set = set(map(tuple, sa_pairs[["gene", "drug"]].drop_duplicates().values))
cp["has_SA_entity"] = [(g, d) in sa_pair_set for g, d in zip(cp.gene, cp.drug)]
cpic_ref = cpic_ref.merge(cp.groupby("cpic_level")["has_SA_entity"].sum().rename("n_cpic_pairs_with_SA_variant")
                          .reset_index(), on="cpic_level")
cpic_out = cpic_ref.rename(columns={"cpic_level": "CPIC level"}).merge(cpic_ent, on="CPIC level", how="outer")
cpic_out["sort"] = cpic_out["CPIC level"].map({v: i for i, v in enumerate(cpic_order + ["(no CPIC level)"])})
save(cpic_out.sort_values("sort").drop(columns="sort"), "q1_by_cpic_level.csv")
drugs = read_tsv("drugs")
d_cpic = drugs["Top CPIC Pairs Level"].replace("", "(none)").value_counts().rename_axis("Top CPIC Pairs Level (drugs.tsv, drug-level)").reset_index(name="n_drugs")
save(d_cpic, "q1_cpic_level_drug_level_drugs_tsv.csv")

# FDA testing level
fda_ent, _ = entity_rollup(fda_best[["gene", "drug", "testing"]], "testing", fda_order, "FDA testing level")
fda_ref = fda_best.groupby("testing").agg(n_fda_label_pairs=("drug", "size"), n_fda_genes=("gene", "nunique"),
                                          n_fda_drugs=("drug", "nunique")).reset_index().rename(columns={"testing": "FDA testing level"})
fda_out = fda_ref.merge(fda_ent, on="FDA testing level", how="outer")
fda_out["sort"] = fda_out["FDA testing level"].map({v: i for i, v in enumerate(fda_order + ["(no FDA testing level)"])})
save(fda_out.sort_values("sort").drop(columns="sort"), "q1_by_fda_testing_level.csv")
# direct listing of variants/haplotypes in FDA labels
dl = []
for r in lab[lab.Source == "FDA"].to_dict("records"):
    for t in split(r["Variants/Haplotypes"], ";"):
        et = entity_type(t)
        dl.append({"testing": r["testing"], "token_norm": normalise_token(t, et, rs_map), "etype": et})
dl = pd.DataFrame(dl)
dl_sum = dl.groupby("testing").agg(n_entities_named_in_FDA_label=("token_norm", "nunique")).reset_index()
dl_sum["n_of_which_in_SA"] = [len(set(dl.loc[dl.testing == t, "token_norm"]) & sa_set) for t in dl_sum.testing]
save(dl_sum, "q1_fda_label_named_variants.csv")

# Guidelines
gp = src_by_pair.copy()
gp["guideline_category"] = gp["source"].map(gl_cat)
gcat_order = ["CPIC and DPWG", "CPIC only", "DPWG only"]
gl_ent, gl_m = entity_rollup(gp[["gene", "drug", "guideline_category"]], "guideline_category",
                             gcat_order + sorted(c for c in gp.guideline_category.unique() if c.startswith("other")),
                             "guideline_category")
gref = gp.groupby("guideline_category").agg(n_guideline_pairs=("drug", "size"), n_genes=("gene", "nunique"),
                                            n_drugs=("drug", "nunique")).reset_index()
save(gref.merge(gl_ent, on="guideline_category", how="outer"), "q1_by_guideline_source.csv")
src_counts = gl.drop_duplicates("guideline_id").groupby("source").agg(
    n_guideline_annotations=("guideline_id", "size"),
    n_with_recommendation=("recommendation", lambda s: int((s == True).sum()))).reset_index()  # noqa
save(src_counts, "q1_guideline_annotations_by_source.csv")

# Guideline cited directly as evidence of the summary annotation
ev = read_tsv("summary_ann_evidence")
gsrc = gl.drop_duplicates("guideline_id").set_index("guideline_id")["source"]
evg = ev[ev["Evidence Type"] == "Clinical Guideline Annotation"].copy()
evg["source"] = evg["Evidence ID"].map(gsrc).fillna("(guideline id not in JSON dump)")
evl = ev[ev["Evidence Type"] == "Drug Label Annotation"].copy()
lab_src = lab.set_index("PharmGKB ID")["Source"]
lab_test = lab.set_index("PharmGKB ID")["testing"]
evl["source"] = evl["Evidence ID"].map(lab_src).fillna("(label id not in drugLabels.tsv)")
evl["testing"] = evl["Evidence ID"].map(lab_test)
direct = []
for name, sub in (("SA cites CPIC guideline", evg[evg.source == "CPIC"]),
                  ("SA cites DPWG guideline", evg[evg.source == "DPWG"]),
                  ("SA cites any guideline", evg),
                  ("SA cites FDA label", evl[evl.source == "FDA"]),
                  ("SA cites any drug label", evl)):
    ids = set(sub["Summary Annotation ID"])
    d = sa[sa.sa_id.isin(ids)]
    direct.append({"evidence_link": name, "n_summary_annotations": len(ids), **ent_counts(d)})
save(pd.DataFrame(direct), "q1_direct_evidence_links.csv")
unmatched_ev = int((evg.source == "(guideline id not in JSON dump)").sum()) + int((evl.source == "(label id not in drugLabels.tsv)").sum())

# ------------------------------------------------------------------ cross-checks with other ClinPGx files
var = read_tsv("variants")
for c in ("Clinical Annotation count", "Level 1/2 Clinical Annotation count"):
    var[c] = pd.to_numeric(var[c], errors="coerce").fillna(0)
sa_rs = set(sa.loc[sa.etype == "rsID", "token_norm"])
sa_rs12 = set(sa.loc[(sa.etype == "rsID") & sa.level.isin(PARAMS["level12"]), "token_norm"])
v_ca = set(var.loc[var["Clinical Annotation count"] > 0, "Variant Name"])
v_12 = set(var.loc[var["Level 1/2 Clinical Annotation count"] > 0, "Variant Name"])
rel = read_tsv("relationships", usecols=["Entity1_id", "Entity1_type", "Entity2_type", "Association"])
rel_vc = rel[(rel.Entity2_type == "Chemical") & rel.Entity1_type.isin(
    ["SNV", "Variant", "StarAllele", "HlaAllele", "Haplotype", "GeneCopyNumberVariation"])]
xc = [
    {"check": "rsIDs in SA (dedup)", "value": len(sa_rs)},
    {"check": "variants.tsv rsIDs with Clinical Annotation count > 0", "value": len(v_ca)},
    {"check": "  SA rsIDs missing from that set", "value": len(sa_rs - v_ca)},
    {"check": "  extra rsIDs in variants.tsv set (not a direct SA token)", "value": len(v_ca - sa_rs)},
    {"check": "  of which in a gene that has star-allele/named-haplotype SAs (counted via haplotype definitions) [med]",
     "value": int(var[var["Variant Name"].isin(v_ca - sa_rs)]["Gene Symbols"].apply(
         lambda g: bool(set(split(g, ",")) & set(sa.loc[sa.etype.isin(H), "ent_gene"])) ).sum())},
    {"check": "rsIDs in SA at level 1A-2B (dedup)", "value": len(sa_rs12)},
    {"check": "variants.tsv rsIDs with Level 1/2 Clinical Annotation count > 0", "value": len(v_12)},
    {"check": "  SA level 1A-2B rsIDs missing from that set", "value": len(sa_rs12 - v_12)},
    {"check": "  extra rsIDs in variants.tsv set (not a direct SA token)", "value": len(v_12 - sa_rs12)},
    {"check": "relationships.tsv distinct variant/haplotype entities linked to a Chemical (any association; "
              "SNV type is allele-level HGVS naming so not comparable 1:1 with rsIDs)",
     "value": rel_vc.Entity1_id.nunique()},
    {"check": "relationships.tsv same, Association == 'associated'",
     "value": rel_vc[rel_vc.Association == "associated"].Entity1_id.nunique()},
]
for t, n in rel_vc.drop_duplicates("Entity1_id").Entity1_type.value_counts().items():
    xc.append({"check": f"  relationships.tsv entity type {t}", "value": int(n)})
xc.append({"check": "SA/label evidence IDs not resolvable to guideline JSON or drugLabels.tsv", "value": unmatched_ev})
save(pd.DataFrame(xc), "q1_crosschecks.csv")
spickle({"sa_pairs": sa_pairs, "cpic_m": cpic_m, "gl_m": gl_m}, "q1_objs.pkl")
print(ov[ov.count_basis == "dedup"][["scope", "n_variants(rsID+HGVS)", "n_haplotypes(star+named)", "n_genes", "n_drugs"]].to_string())
print(lv.to_string())
