"""Q5 part 2: raw vs deduplicated counts and what changed."""
import pandas as pd

from pgxlib import PARAMS, lpickle, read_tsv, save, split

V, H = PARAMS["variant_entity_types"], PARAMS["haplotype_entity_types"]
sa = lpickle("sa_long.pkl")
va = lpickle("va_long.pkl")
drug_dim = lpickle("drug_dim.pkl")
genes = set(read_tsv("genes").Symbol)
rows = []


def add(item, raw, dedup, note):
    rows.append({"item": item, "raw": raw, "after_dedup": dedup, "change": dedup - raw if dedup is not None else None,
                 "what_changed": note})


sa_raw = read_tsv("summary_annotations")
add("SA rows (summary_annotations.tsv)", len(sa_raw), sa_raw["Summary Annotation ID"].nunique(), "primary key unique")
tok_inst = sa.drop_duplicates(["sa_id", "token_raw"])
add("SA variant/haplotype token instances (after splitting ', ' lists)", len(tok_inst), len(tok_inst),
    f"{int((sa_raw['Variant/Haplotypes'].str.contains(', ')).sum())} SA rows list >1 haplotype")
add("SA distinct 'Variant/Haplotypes' field values (unsplit) -> distinct tokens (all types)",
    sa_raw["Variant/Haplotypes"].nunique(), sa.token_raw.nunique(),
    "haplotype lists such as 'CYP2C9*1, CYP2C9*3' split into single alleles; shared alleles counted once")
per_level = sa[sa.etype.isin(V + H)].groupby("level").token_norm.nunique().sum()
add("SA variant+haplotype: sum of per-level counts -> distinct over all levels", int(per_level),
    sa[sa.etype.isin(V + H)].token_norm.nunique(), "an entity with annotations at several levels counted once")
for lab, et in (("rsID", ["rsID"]), ("star/named haplotypes", H), ("all variant+haplotype", V + H)):
    d = sa[sa.etype.isin(et)]
    add(f"SA distinct {lab}: raw string -> normalised", d.token_raw.nunique(), d.token_norm.nunique(),
        "rsID: retired rsIDs mapped to current via variants.tsv synonyms; star: whitespace around '*' removed")
    add(f"SA distinct {lab}: normalised -> core allele", d.token_norm.nunique(), d.token_core.nunique(),
        "sensitivity only: HLA to 2 fields, *4A/*45.001 to *4/*45 (headline uses normalised)")
k = ["Variant/Haplotypes", "Gene", "Drug(s)", "Level of Evidence"]
add("SA rows: distinct (variant, gene, drugs, level) combinations", len(sa_raw), int(sa_raw.drop_duplicates(k).shape[0]),
    "same variant-drug pair annotated more than once (different phenotype category/phenotype); kept as separate annotations")
add("SA distinct drug strings: as written -> lower-case", sa_raw["Drug(s)"].map(lambda s: split(s, ";")).explode().nunique(),
    sa.drug.nunique(), "case folding only")

for f in ("var_drug_ann", "var_pheno_ann", "var_fa_ann"):
    raw = read_tsv(f)
    d = va[va.va_file == f]
    add(f"VA rows {f}", len(raw), raw["Variant Annotation ID"].nunique(), "primary key unique")
    add(f"VA rows {f} with >=1 drug", int((raw["Drug(s)"] != "").sum()), int((raw["Drug(s)"] != "").sum()),
        "rows without a drug are excluded from drug-association counts")
vd = va[va.drug != ""]
for lab, et in (("rsID", ["rsID"]), ("star/named haplotypes", H), ("all variant+haplotype", V + H)):
    d = vd[vd.etype.isin(et)]
    add(f"VA (drug-linked) distinct {lab}: raw -> normalised", d.token_raw.nunique(), d.token_norm.nunique(),
        "as for SA")
both = pd.concat([sa, vd])
d = both[both.etype.isin(V + H)]
add("SA+VA distinct variant+haplotype: union of per-source counts -> distinct",
    sa[sa.etype.isin(V + H)].token_norm.nunique() + vd[vd.etype.isin(V + H)].token_norm.nunique(),
    d.token_norm.nunique(), "entities annotated in both SA and VA counted once")
excl = both[~both.etype.isin(V + H)]
add("tokens excluded from variant/haplotype counts (metabolizer groups, gene-level placeholders)",
    excl.token_raw.nunique(), excl.token_norm.nunique(),
    "e.g. 'CYP2D6 poor metabolizer', 'GSTM1 haplotype': not a defined variant or allele")
save(pd.DataFrame(rows), "q5_dedup_effects.csv")

merges = both[(both.etype == "rsID") & (both.token_raw != both.token_norm)][["token_raw", "token_norm"]].drop_duplicates()
save(merges, "q5_rsid_retired_to_current.csv")
core = both[(both.etype == "star_allele") & (both.token_norm != both.token_core)][["token_norm", "token_core"]].drop_duplicates()
save(core, "q5_core_allele_collapse.csv")
g_all = {g for s in pd.concat([sa.genes, vd.genes]) for g in split(s, ";")}
save(pd.DataFrame({"gene_symbol_not_in_genes_tsv": sorted(g_all - genes)}), "q5_genes_not_in_genes_tsv.csv")
vd_unknown = sorted(set(vd.drug) - set(drug_dim.drug))
save(pd.DataFrame({"va_drug_not_in_vocabulary": vd_unknown}), "q5_va_drugs_not_in_vocabulary.csv")
print(pd.DataFrame(rows).to_string())
print("rs merges", len(merges), "core collapses", len(core), "genes not in genes.tsv", len(g_all - genes),
      "VA drugs not in vocab", len(vd_unknown))
