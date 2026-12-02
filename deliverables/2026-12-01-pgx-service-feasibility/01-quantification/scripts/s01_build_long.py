"""Build long (exploded) association tables used by every question.

sa_long : one row per (summary annotation, variant/haplotype token, drug)
va_long : one row per (variant annotation, token, drug)  [drug '' if none]
drug_dim: drug name (lower) -> ClinPGx id, ATC codes, vocabulary source
"""
import pandas as pd

from pgxlib import (LEVEL_RANK, DrugSplitter, core_allele, entity_type, normalise_token, read_tsv, rs_merge_map,
                    save, split, split_typed_terms, spickle, star_gene)

variants = read_tsv("variants")
genes = read_tsv("genes")
gene_symbols = set(genes["Symbol"])
rs_map = rs_merge_map(variants)
drugs = read_tsv("drugs")
chems = read_tsv("chemicals")

# ------------------------------------------------------------------ drug dimension
dd = []
for src, df in (("drugs.tsv", drugs), ("chemicals.tsv", chems)):
    for r in df.itertuples(index=False):
        dd.append({"drug": r.Name.lower(), "drug_name": r.Name, "drug_id": r[0], "type": r.Type,
                   "atc": ";".join(split(r._21, ",")), "vocab_source": src})
drug_dim = pd.DataFrame(dd).drop_duplicates("drug", keep="first")  # drugs.tsv wins over chemicals.tsv
splitter = DrugSplitter(drug_dim["drug_name"])


def ent_gene(tok, etype, row_genes):
    if etype == "star_allele":
        return star_gene(tok)
    first = tok.split(" ")[0]
    if etype in ("named_haplotype", "gene_phenotype_group", "gene_level_placeholder") and first in gene_symbols:
        return first
    return ";".join(row_genes)


# ------------------------------------------------------------------ summary (clinical) annotations
sa = read_tsv("summary_annotations")
rows = []
for r in sa.to_dict("records"):
    toks = split(r["Variant/Haplotypes"], ", ")
    g = split(r["Gene"], ";")
    ds = split(r["Drug(s)"], ";") or [""]
    for t in toks:
        et = entity_type(t)
        norm = normalise_token(t, et, rs_map)
        for d in ds:
            rows.append({"sa_id": r["Summary Annotation ID"], "level": r["Level of Evidence"],
                         "level_rank": LEVEL_RANK.get(r["Level of Evidence"], 99),
                         "token_raw": t, "etype": et, "token_norm": norm, "token_core": core_allele(norm, et),
                         "ent_gene": ent_gene(norm, et, g), "genes": ";".join(g), "drug": d.lower(),
                         "pheno_cats": r["Phenotype Category"], "phenotypes": r["Phenotype(s)"],
                         "n_tokens_in_row": len(toks), "specialty_population": r["Specialty Population"]})
sa_long = pd.DataFrame(rows)

# ------------------------------------------------------------------ variant annotations
va_rows = []
for fkey in ("var_drug_ann", "var_pheno_ann", "var_fa_ann"):
    df = read_tsv(fkey)
    for r in df.to_dict("records"):
        toks = split(r["Variant/Haplotypes"], ", ")
        g = split(r["Gene"], ", ")
        ds = splitter(r["Drug(s)"]) or [""]
        pheno = split_typed_terms(r.get("Phenotype", ""))
        pop = split_typed_terms(r.get("Population Phenotypes or diseases", ""))
        for t in toks:
            et = entity_type(t)
            norm = normalise_token(t, et, rs_map)
            for d in ds:
                va_rows.append({"va_id": r["Variant Annotation ID"], "va_file": fkey, "token_raw": t, "etype": et,
                                "token_norm": norm, "token_core": core_allele(norm, et),
                                "ent_gene": ent_gene(norm, et, g), "genes": ";".join(g), "drug": d.lower(),
                                "significance": r["Significance"], "assoc": r["Is/Is Not associated"],
                                "pheno_cats": r["Phenotype Category"],
                                "pheno_terms": "|".join(f"{a}:{b}" for a, b in pheno),
                                "pop_terms": "|".join(f"{a}:{b}" for a, b in pop)})
va_long = pd.DataFrame(va_rows)

unknown = pd.DataFrame(sorted(splitter.unknown.items(), key=lambda x: -x[1]), columns=["va_drug_token", "n"])
save(unknown, "q5_va_drug_tokens_not_in_vocabulary.csv")
sa_unknown = sorted(set(sa_long["drug"]) - set(drug_dim["drug"]) - {""})
save(pd.DataFrame({"sa_drug_not_in_vocabulary": sa_unknown}), "q5_sa_drugs_not_in_vocabulary.csv")

spickle(sa_long, "sa_long.pkl")
spickle(va_long, "va_long.pkl")
spickle(drug_dim, "drug_dim.pkl")
spickle(rs_map, "rs_map.pkl")
print("sa_long", sa_long.shape, "va_long", va_long.shape, "rs_map", len(rs_map),
      "va unknown drug tokens", len(unknown), "sa unknown drugs", len(sa_unknown))
print(sa_long.etype.value_counts().to_dict())
print(va_long.etype.value_counts().to_dict())
