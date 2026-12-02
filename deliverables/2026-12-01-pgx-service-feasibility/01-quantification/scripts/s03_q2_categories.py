"""Q2: phenotype category and derived disease/indication group; drug class (ATC) x disease-group matrices.

Rules live in config/: phenotype_category_map.tsv, disease_group_rules.tsv (ordered regex, first match wins),
atc_to_disease_group.tsv (longest ATC prefix wins), atc_level1_names.tsv.
"""
import re

import pandas as pd

from pgxlib import LEVEL_ORDER, PARAMS, load_rules, lpickle, read_tsv, save, spickle, split

V, H = PARAMS["variant_entity_types"], PARAMS["haplotype_entity_types"]
VH = V + H
sa = lpickle("sa_long.pkl")
va = lpickle("va_long.pkl")
drug_dim = lpickle("drug_dim.pkl").set_index("drug")
va = va[va.drug != ""]

cat_map = load_rules("phenotype_category_map.tsv").set_index("raw_category")["bucket"].to_dict()
rules = load_rules("disease_group_rules.tsv")
rules["order"] = rules["order"].astype(int)
rules = rules.sort_values("order")
rules["rx"] = [re.compile(p, re.I) for p in rules["pattern"]]
atc_map = load_rules("atc_to_disease_group.tsv")
atc_map = dict(zip(atc_map.atc_prefix, atc_map.disease_group))
atc1_names = load_rules("atc_level1_names.tsv").set_index("atc1")["name"].to_dict()


def classify_term(term):
    for r in rules.itertuples():
        if r.rx.search(term):
            return r.kind, r.disease_group
    return "unmapped", "Unmapped"


def atc_groups(drug):
    codes = split(drug_dim["atc"].get(drug, ""), ";") if drug in drug_dim.index else []
    out = set()
    for c in codes:
        for k in range(len(c), 0, -1):
            if c[:k] in atc_map:
                out.add(atc_map[c[:k]])
                break
    return codes, out


def ent_summary(df):
    vh = df[df.etype.isin(VH)]
    g = vh.assign(gene=vh.genes.str.split(";")).explode("gene")
    return {"n_annotations": df[idcol(df)].nunique(),
            "n_variants": vh.loc[vh.etype.isin(V), "token_norm"].nunique(),
            "n_haplotypes": vh.loc[vh.etype.isin(H), "token_norm"].nunique(),
            "n_genes": g.loc[g.gene != "", "gene"].nunique(),
            "n_drugs": vh.loc[vh.drug != "", "drug"].nunique()}


def idcol(df):
    return "sa_id" if "sa_id" in df.columns else "va_id"


# ------------------------------------------------------------------ phenotype category
def cat_table(df, sep, label):
    d = df.assign(raw_cat=df.pheno_cats.apply(lambda s: split(s, sep) or [""])).explode("raw_cat")
    d["bucket"] = d.raw_cat.map(cat_map).fillna("UNMAPPED:" + d.raw_cat)
    rows = []
    for b, sub in d.groupby("bucket"):
        rows.append({"source": label, "bucket": b, "raw_values": ";".join(sorted(sub.raw_cat.unique())), **ent_summary(sub)})
    return pd.DataFrame(rows), d


cat_sa, sa_c = cat_table(sa, ";", "SA")
cat_va, va_c = cat_table(va, ", ", "VA drug-linked")
save(pd.concat([cat_sa, cat_va]), "q2_phenotype_category.csv")
multi = sa.drop_duplicates("sa_id").pheno_cats.str.contains(";").sum()
by_level = (sa_c[sa_c.etype.isin(VH)].groupby(["bucket", "level"]).token_norm.nunique().unstack("level")
            .reindex(columns=LEVEL_ORDER).fillna(0).astype(int))
save(by_level, "q2_phenotype_category_by_level_entities.csv", index=True)

# ------------------------------------------------------------------ disease group (SA)
term_rows = []
sa_rows = sa.drop_duplicates(["sa_id", "drug"])[["sa_id", "drug", "phenotypes", "level"]].copy()
pheno_groups, pheno_kinds = [], []
for s in sa_rows.phenotypes:
    gs, ks = set(), set()
    for t in split(s, ";"):
        k, g = classify_term(t)
        term_rows.append({"term": t, "kind": k, "group": g})
        ks.add(k)
        if k == "indication":
            gs.add(g)
    pheno_groups.append(gs)
    pheno_kinds.append(ks)
sa_rows["pheno_groups"] = pheno_groups
sa_rows["pheno_kinds"] = pheno_kinds
atc = sa_rows.drug.apply(atc_groups)
sa_rows["atc_codes"] = atc.str[0]
sa_rows["atc_groups"] = atc.str[1]


def final(r):
    if r.pheno_groups:
        return sorted(r.pheno_groups), "phenotype text"
    if r.atc_groups:
        return sorted(r.atc_groups), "ATC of drug"
    return ["Unmapped"], "none"


f = sa_rows.apply(final, axis=1)
sa_rows["disease_group"] = f.str[0]
sa_rows["group_source"] = f.str[1]
sa_rows["has_adr_term"] = sa_rows.pheno_kinds.apply(lambda k: "adr" in k)
sa_rows["phenotype_blank"] = sa_rows.phenotypes == ""
spickle(sa_rows, "sa_disease_rows.pkl")

dg = sa.merge(sa_rows[["sa_id", "drug", "disease_group", "group_source", "atc_codes"]], on=["sa_id", "drug"])
dge = dg.explode("disease_group")
rows = []
for g, sub in dge.groupby("disease_group"):
    rows.append({"disease_group": g, **ent_summary(sub),
                 "n_sa_drug_rows_from_phenotype": sub[sub.group_source == "phenotype text"][["sa_id", "drug"]].drop_duplicates().shape[0],
                 "n_sa_drug_rows_from_ATC": sub[sub.group_source == "ATC of drug"][["sa_id", "drug"]].drop_duplicates().shape[0]})
dgt = pd.DataFrame(rows).sort_values("n_annotations", ascending=False)
save(dgt, "q2_disease_group_sa.csv")
lvl = (dge[dge.etype.isin(VH)].groupby(["disease_group", "level"]).token_norm.nunique().unstack("level")
       .reindex(columns=LEVEL_ORDER).fillna(0).astype(int))
save(lvl, "q2_disease_group_by_level_entities.csv", index=True)

# residue
terms = pd.DataFrame(term_rows)
unm = terms[terms.kind == "unmapped"].term.value_counts().rename_axis("phenotype_term").reset_index(name="n_sa_drug_rows")
save(unm, "q2_unmapped_phenotype_terms.csv")
term_map = terms.drop_duplicates("term").sort_values(["kind", "group", "term"])
save(term_map, "q2_phenotype_term_to_group_map.csv")
no_atc = sa_rows[sa_rows.atc_codes.apply(len) == 0].drug.value_counts().rename_axis("drug").reset_index(name="n_sa_rows")
no_atc["in_vocabulary"] = no_atc.drug.isin(drug_dim.index)
no_atc["type"] = no_atc.drug.map(drug_dim["type"])
save(no_atc, "q2_drugs_without_atc.csv")
residue = {
    "sa_drug_rows_total": len(sa_rows),
    "sa_drug_rows_blank_phenotype": int(sa_rows.phenotype_blank.sum()),
    "sa_drug_rows_with_only_adr_or_outcome_terms": int(((~sa_rows.phenotype_blank) & (sa_rows.pheno_groups.apply(len) == 0)).sum()),
    "sa_drug_rows_grouped_by_phenotype": int((sa_rows.group_source == "phenotype text").sum()),
    "sa_drug_rows_grouped_by_ATC_fallback": int((sa_rows.group_source == "ATC of drug").sum()),
    "sa_drug_rows_unmapped": int((sa_rows.group_source == "none").sum()),
    "distinct_phenotype_terms": terms.term.nunique(),
    "distinct_phenotype_terms_unmapped": unm.shape[0],
    "sa_drug_term_instances_unmapped": int(unm.n_sa_drug_rows.sum()),
    "distinct_sa_drugs": sa_rows.drug.nunique(),
    "distinct_sa_drugs_without_ATC": no_atc.shape[0],
    "sa_annotations_multi_category": int(multi),
}
save(pd.DataFrame(list(residue.items()), columns=["item", "value"]), "q2_residue_summary.csv")

# cross-check phenotype-derived vs ATC-derived groups
both = sa_rows[(sa_rows.pheno_groups.apply(len) > 0) & (sa_rows.atc_groups.apply(len) > 0)].copy()
both["agree"] = [bool(a & b) for a, b in zip(both.pheno_groups, both.atc_groups)]
conf = both.explode("pheno_groups").explode("atc_groups")
conf = pd.crosstab(conf.pheno_groups, conf.atc_groups)
save(conf, "q2_crosscheck_phenotype_vs_atc_groups.csv", index=True)
agree = {"rows_with_both": len(both), "rows_agree": int(both.agree.sum())}

# cross-check with clinicalVariants.tsv
cv = read_tsv("clinical_variants")
sa_raw = read_tsv("summary_annotations")


def norm_list(s, seps=r"[;,]"):
    return ";".join(sorted(t.strip() for t in re.split(seps, s) if t.strip()))


phen_vocab = {x.lower() for x in read_tsv("phenotypes")["Name"]} | {t.lower() for s in sa_raw["Phenotype(s)"] for t in split(s, ";")}
drug_vocab = set(drug_dim.index) | {t.lower() for s in sa_raw["Drug(s)"] for t in split(s, ";")}


def greedy(s, vocab, sep=","):
    """clinicalVariants.tsv joins list items with ',' although item names may contain ', '."""
    toks, out, i = s.split(sep), [], 0
    while i < len(toks):
        for j in range(len(toks), i, -1):
            cand = sep.join(toks[i:j]).strip()
            if cand.lower() in vocab or j == i + 1:
                out.append(cand)
                i = j
                break
    return ";".join(sorted(t for t in out if t))


k_sa = pd.DataFrame({"v": sa_raw["Variant/Haplotypes"].map(lambda s: norm_list(s, ",")), "g": sa_raw.Gene.map(norm_list),
                     "t": sa_raw["Phenotype Category"].map(norm_list), "l": sa_raw["Level of Evidence"],
                     "c": sa_raw["Drug(s)"].map(lambda s: norm_list(s, ";")), "p": sa_raw["Phenotype(s)"].map(lambda s: norm_list(s, ";"))})
k_cv = pd.DataFrame({"v": cv.variant.map(lambda s: norm_list(s, ",")), "g": cv.gene.map(norm_list), "t": cv.type.map(norm_list),
                     "l": cv["level of evidence"], "c": cv.chemicals.map(lambda s: greedy(s, drug_vocab)),
                     "p": cv.phenotypes.map(lambda s: greedy(s, phen_vocab))})
full = pd.merge(k_sa.value_counts().rename("n_sa"), k_cv.value_counts().rename("n_cv"), left_index=True, right_index=True, how="outer").fillna(0)
nophen = pd.merge(k_sa.drop(columns="p").value_counts().rename("n_sa"), k_cv.drop(columns="p").value_counts().rename("n_cv"),
                  left_index=True, right_index=True, how="outer").fillna(0)
cvx = [{"check": "SA rows", "value": len(sa_raw)}, {"check": "clinicalVariants rows", "value": len(cv)},
       {"check": "rows matched on all 6 fields (multiset)", "value": int(full[["n_sa", "n_cv"]].min(axis=1).sum())},
       {"check": "rows matched ignoring phenotype field", "value": int(nophen[["n_sa", "n_cv"]].min(axis=1).sum())},
       {"check": "phenotype-vs-ATC: SA-drug rows with both group sources", "value": agree["rows_with_both"]},
       {"check": "phenotype-vs-ATC: of which at least one group agrees", "value": agree["rows_agree"]}]
save(pd.DataFrame(cvx), "q2_crosschecks.csv")

# ------------------------------------------------------------------ drug class x disease group matrices
m = dge.copy()
m["atc1"] = m.atc_codes.apply(lambda cs: sorted({c[0] for c in cs}) or ["(no ATC)"])
m["atc2"] = m.atc_codes.apply(lambda cs: sorted({c[:3] for c in cs}) or ["(no ATC)"])
m1 = m.explode("atc1")
m1 = m1[m1.etype.isin(VH)]
m1["atc1_label"] = m1.atc1.map(lambda a: f"{a} {atc1_names.get(a, '')}".strip())
m1g = m1.assign(gene=m1.genes.str.split(";")).explode("gene")
for subset, lv in (("all", LEVEL_ORDER), ("level1A-2B", PARAMS["level12"])):
    a = m1[m1.level.isin(lv)]
    ag = m1g[m1g.level.isin(lv)]
    save(pd.crosstab(a.atc1_label, a.disease_group, values=a.token_norm, aggfunc="nunique").fillna(0).astype(int),
         f"q2_matrix_atc1_x_disease_variants_{subset}.csv", index=True)
    save(pd.crosstab(ag.atc1_label, ag.disease_group, values=ag.gene, aggfunc="nunique").fillna(0).astype(int),
         f"q2_matrix_atc1_x_disease_genes_{subset}.csv", index=True)
m2 = m.explode("atc2")
m2 = m2[m2.etype.isin(VH)]
m2g = m2.assign(gene=m2.genes.str.split(";")).explode("gene")
long2 = m2.groupby(["atc2", "disease_group"]).agg(n_entities=("token_norm", "nunique"), n_drugs=("drug", "nunique"),
                                                  n_sa=("sa_id", "nunique")).reset_index()
long2 = long2.merge(m2g.groupby(["atc2", "disease_group"]).gene.nunique().rename("n_genes").reset_index())
save(long2.sort_values("n_entities", ascending=False), "q2_atc2_x_disease_long.csv")

# ------------------------------------------------------------------ VA disease groups (secondary view)
vrows = va.drop_duplicates(["va_id", "drug"])[["va_id", "drug", "pheno_terms", "pop_terms"]].copy()
vg, vsrc = [], []
for p, q in zip(vrows.pheno_terms, vrows.pop_terms):
    gs = set()
    for item in split(q, "|") + split(p, "|"):
        typ, _, txt = item.partition(":")
        if typ in ("Disease", "Other", ""):
            k, g = classify_term(txt)
            if k == "indication":
                gs.add(g)
    vg.append(gs)
vrows["pheno_groups"] = vg
vatc = vrows.drug.apply(atc_groups)
vrows["atc_groups"] = vatc.str[1]
vrows["disease_group"] = [sorted(a) if a else (sorted(b) if b else ["Unmapped"]) for a, b in zip(vrows.pheno_groups, vrows.atc_groups)]
vrows["group_source"] = ["phenotype text" if a else ("ATC of drug" if b else "none") for a, b in zip(vrows.pheno_groups, vrows.atc_groups)]
vd = va.merge(vrows[["va_id", "drug", "disease_group", "group_source"]], on=["va_id", "drug"]).explode("disease_group")
rows = [{"disease_group": g, **ent_summary(sub)} for g, sub in vd.groupby("disease_group")]
save(pd.DataFrame(rows).sort_values("n_annotations", ascending=False), "q2_disease_group_va.csv")

print(pd.concat([cat_sa, cat_va]).to_string())
print(dgt.to_string())
print(residue, agree)
print(pd.DataFrame(cvx).to_string())
