#!/usr/bin/env python3
"""Load a ClinPGx bulk release (+ the PharmCAT bundled definitions) into a release schema of the PGx database.

Prerequisite: `psql -v ref_schema=<schema> -f schema.sql <db>` has been run (it creates the empty release schema).
Needs: Python 3.9+, psycopg 3  (the micromamba env 'variantdb-postgres' has it).

    python load_clinpgx.py --dsn "host=127.0.0.1 port=55433 dbname=pgx user=pgxadmin" \
        --schema ref_20261105 --clinpgx /path/work/clinpgx --pharmcat /path/PharmCAT \
        [--label "ClinPGx 2026-11-05"] [--activate] [--skip relationships,automated]

What it does (all inside ONE transaction, so a failed load leaves nothing behind except the prov rows of the failed batch):
  1. registers prov.source / reference_release / load_batch; hashes every input file into prov.source_file
  2. loads reference tables in FK order with COPY
  3. refreshes the annotation_search materialised view, ANALYZEs
  4. writes prov.load_check rows (row counts, FK coverage, clinicalVariants == summary annotations ...)
  5. marks the release 'validated' (and 'active' with --activate)
Standard library + psycopg only.
"""
import argparse, collections, csv, datetime as dt, hashlib, json, os, re, socket, subprocess, sys, time
import psycopg

csv.field_size_limit(10**9)
LOADER_NAME = "load_clinpgx.py"
LOADER_VERSION = "1.0.0"
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


# ------------------------------------------------------------------ parsing helpers
def tsv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        r = csv.reader(fh, delimiter="\t")
        h = next(r)
        out = []
        for row in r:
            if len(row) != len(h):
                raise ValueError(f"{path}: row width {len(row)} != header {len(h)}")
            out.append(dict(zip(h, row)))
    return out


def s(v):                       # '' -> None, strip
    v = v.strip()
    return v or None


def yn(v, col=""):
    v = v.strip()
    if v == "Yes": return True
    if v == "No": return False
    if v == "": return None
    raise ValueError(f"unexpected Yes/No value {v!r} in {col}")


def flag(v):                    # presence-style flag columns ("Dosing Info" or empty)
    return v.strip() != ""


def to_int(v):
    v = v.strip().replace(",", "")
    if v == "": return None
    try: return int(float(v)) if re.fullmatch(r"-?[0-9]+(\.0+)?", v) else None
    except ValueError: return None


def to_float(v):
    v = v.strip().replace(",", "")
    if v == "": return None
    try: return float(v)
    except ValueError: return None


def semi(v):
    return [x.strip() for x in v.split(";") if x.strip()]


def comma(v):
    return [x.strip().strip('"') for x in v.split(",") if x.strip().strip('"')]


XREF_SPLIT = re.compile(r", (?=[A-Za-z][A-Za-z0-9 .\-/_]*:)")


def xrefs(v):
    """'Ensembl:ENSG1, HGNC:HGNC:5, MeSH:D1(Abnormalities, Drug-Induced)' -> {'Ensembl':[..],'HGNC':['HGNC:5'],'MeSH':[..]}"""
    out = collections.defaultdict(list)
    v = v.replace('"', "").strip()
    if not v: return {}
    for tok in XREF_SPLIT.split(v):
        if ":" in tok:
            k, i = tok.split(":", 1)
            out[k.strip()].append(i.strip())
    return dict(out)


def jd(d):
    return json.dumps(d, ensure_ascii=False)


def date_or_none(v):
    v = v.strip()
    if not v: return None
    return dt.date.fromisoformat(v[:10])


RSID = re.compile(r"^rs[0-9]+$")
STAR = re.compile(r"^[A-Za-z0-9_\-]+\s?\*[0-9A-Za-z:.\-_]+")


def norm_token(t):
    t = t.strip()
    return re.sub(r"\s+\*", "*", t) if STAR.match(t) else t


def token_kind(t):
    if RSID.match(t): return "rsid"
    if STAR.match(t): return "star_allele"
    return "other"


def split_commas_known(raw, known_lower, delim=", "):
    """Split a ', '-delimited list whose members may themselves contain ', ' (e.g. 'Antiinflammatory agents, non-steroids').
    Greedy longest match against the known name set; returns (resolved_names, unresolved_tokens)."""
    toks = [t for t in raw.split(delim) if t != ""]
    i, found, unresolved = 0, [], []
    n = len(toks)
    while i < n:
        for j in range(min(n, i + 6), i, -1):
            cand = delim.join(toks[i:j])
            if cand.strip().lower() in known_lower:
                found.append(cand.strip()); i = j; break
        else:
            unresolved.append(toks[i]); i += 1
    return found, unresolved


NC_GRCH38 = {  # RefSeq accession -> (chrom, version that is GRCh38)
    **{f"NC_{n:06d}": (f"chr{n}", v) for n, v in zip(range(1, 23), [11, 12, 12, 12, 10, 12, 14, 11, 12, 11, 10, 12, 11, 9, 10, 10, 11, 10, 10, 11, 9, 11])},
    "NC_000023": ("chrX", 11), "NC_000024": ("chrY", 10), "NC_012920": ("chrM", 1),
}


def parse_location(loc):
    """'NC_000009.12:96023994' or 'NC_000012.12:21178615_21178616' -> (acc, chrom, start, end, build)"""
    m = re.fullmatch(r"(NC_[0-9]+)\.([0-9]+):([0-9]+)(?:_([0-9]+))?", loc.strip())
    if not m: return None, None, None, None, None
    base, ver, a, b = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
    chrom, v38 = NC_GRCH38.get(base, (None, None))
    build = "GRCh38" if v38 == ver else ("unknown" if chrom else "unknown")
    return f"{base}.{ver}", chrom, a, int(b) if b else a, build


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ loader
class Loader:
    def __init__(self, conn, schema, clinpgx, pharmcat, label):
        self.conn, self.schema, self.root, self.pc, self.label = conn, schema, clinpgx, pharmcat, label
        self.cur = conn.cursor()
        self.counts = collections.OrderedDict()
        self.checks = []
        self.files = []        # (source_code, relpath, abspath, rows, created, version, tables)

    # -- provenance
    def check(self, name, passed, expected, observed):
        self.checks.append((name, bool(passed), str(expected), str(observed)))
        log(f"  check {'OK  ' if passed else 'FAIL'} {name}: expected {expected} observed {observed}")

    def register_file(self, source, rel, base, rows=None, created=None, version=None, tables=()):
        p = os.path.join(base, rel)
        self.files.append((source, rel, p, rows, created, version, list(tables)))

    def created_date(self, folder):
        for f in os.listdir(os.path.join(self.root, folder)):
            m = re.match(r"CREATED_(\d{4}-\d{2}-\d{2})\.txt", f)
            if m: return dt.date.fromisoformat(m.group(1))
        return None

    # -- bulk helper
    def copy(self, table, cols, rows):
        rows = list(rows)
        with self.cur.copy(f"COPY {table} ({', '.join(cols)}) FROM STDIN") as cp:
            for r in rows:
                cp.write_row(r)
        self.counts[table] = self.counts.get(table, 0) + len(rows)
        log(f"  {table}: {len(rows)} rows")

    def run(self, skip):
        c = self.cur
        c.execute(f'SET LOCAL search_path = "{self.schema}", public')
        self.load_genes()
        self.load_chemicals()
        self.load_conditions()
        self.load_variants()
        self.load_pharmcat_definitions()
        self.load_clinical_annotations()
        self.load_variant_annotations()
        self.load_guidelines()
        self.load_cpic_pairs()
        self.load_drug_labels()
        self.load_pathways()
        if "relationships" not in skip: self.load_relationships()
        if "automated" not in skip: self.load_automated()
        self.load_frequencies()
        self.post_checks()
        log("refresh annotation_search + analyze")
        c.execute("REFRESH MATERIALIZED VIEW annotation_search")
        c.execute("SELECT count(*) FROM annotation_search"); self.counts["annotation_search"] = c.fetchone()[0]
        c.execute("ANALYZE")

    def post_checks(self):
        q = {"guideline": ("Clinical Guideline Annotation", "guideline", "guideline_id"), "label": ("Drug Label Annotation", "drug_label", "drug_label_id")}
        for k, (etype, tbl, col) in q.items():
            self.cur.execute(f"SELECT count(*) FROM clinical_annotation_evidence e WHERE e.evidence_type = %s AND NOT EXISTS (SELECT 1 FROM {tbl} t WHERE t.{col} = e.evidence_id)", (etype,))
            n = self.cur.fetchone()[0]
            self.check(f"clinical_annotation_evidence ({k} type) -> {tbl} (<= 1 orphan tolerated)", n <= 1, "<= 1", n)

    # ---------------- genes
    def load_genes(self):
        log("genes")
        rel = "genes/genes.tsv"
        rows = tsv(os.path.join(self.root, rel))
        out = []
        for r in rows:
            out.append((r["PharmGKB Accession Id"], r["Symbol"], s(r["Name"]), comma(r["HGNC ID"]), [int(x) for x in comma(r["NCBI Gene ID"])], comma(r["Ensembl Id"]),
                        comma(r["Alternate Symbols"]), s(r["Alternate Names"]), yn(r["Is VIP"], "Is VIP"),
                        yn(r["Has Variant Annotation"], "Has Variant Annotation"), yn(r["Has CPIC Dosing Guideline"], "Has CPIC"),
                        s(r["Chromosome"]), to_int(r["Chromosomal Start - GRCh37"]), to_int(r["Chromosomal Stop - GRCh37"]),
                        to_int(r["Chromosomal Start - GRCh38"]), to_int(r["Chromosomal Stop - GRCh38"]), jd(xrefs(r["Cross-references"]))))
        self.copy("gene", "gene_id symbol name hgnc_ids ncbi_gene_ids ensembl_ids alt_symbols alt_names_raw is_vip has_variant_annotation has_cpic_guideline chromosome grch37_start grch37_stop grch38_start grch38_stop xrefs".split(), out)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), self.created_date("genes"), None, ["gene"])
        self.check("gene rows == file rows", self.counts["gene"] == len(rows), len(rows), self.counts["gene"])
        self.gene_sym = {r["Symbol"]: r["PharmGKB Accession Id"] for r in rows}
        self.gene_ids = set(self.gene_sym.values())

    # ---------------- chemicals + drugs flag
    def load_chemicals(self):
        log("chemicals / drugs")
        rel_c, rel_d = "chemicals/chemicals.tsv", "drugs/drugs.tsv"
        chem = tsv(os.path.join(self.root, rel_c))
        drug_ids = {r["PharmGKB Accession Id"] for r in tsv(os.path.join(self.root, rel_d))}
        ids = {r["PharmGKB Accession Id"] for r in chem}
        self.check("every drugs.tsv id is in chemicals.tsv", drug_ids <= ids, "0 missing", f"{len(drug_ids - ids)} missing")
        out = []
        for r in chem:
            ev = r["External Vocabulary"]
            out.append((r["PharmGKB Accession Id"], r["Name"], [t.strip() for t in r["Type"].split(",") if t.strip()],
                        r["PharmGKB Accession Id"] in drug_ids, s(r["Generic Names"]), s(r["Trade Names"]), s(r["Brand Mixtures"]),
                        s(r["SMILES"]), s(r["InChI"]), jd(xrefs(r["Cross-references"])), jd(xrefs(ev)),
                        comma(r["RxNorm Identifiers"]), comma(r["ATC Identifiers"]), comma(r["PubChem Compound Identifiers"]),
                        yn(r["Dosing Guideline"], "Dosing Guideline"), s(r["Dosing Guideline Sources"]),
                        to_int(r["Clinical Annotation Count"]), to_int(r["Variant Annotation Count"]), to_int(r["Pathway Count"]), to_int(r["VIP Count"]),
                        s(r["Top Clinical Annotation Level"]), s(r["Top FDA Label Testing Level"]), s(r["Top Any Drug Label Testing Level"]),
                        flag(r["Label Has Dosing Info"]), s(r["Top CPIC Pairs Level"]), yn(r["FDA Label has Prescribing Info"], "FDA Label has Prescribing Info"),
                        s(r["In FDA PGx Association Sections"])))
        self.copy("chemical", "chemical_id name types is_drug generic_names_raw trade_names_raw brand_mixtures_raw smiles inchi xrefs external_vocab rxnorm_ids atc_ids pubchem_cids has_dosing_guideline dosing_guideline_sources clinical_annotation_count variant_annotation_count pathway_count vip_count top_clinical_annotation_level top_fda_label_testing_level top_any_label_testing_level label_has_dosing_info top_cpic_pair_level fda_label_has_prescribing_info in_fda_pgx_association_sections".split(), out)
        self.register_file("clinpgx_bulk", rel_c, self.root, len(chem), self.created_date("chemicals"), None, ["chemical"])
        self.register_file("clinpgx_bulk", rel_d, self.root, len(drug_ids), self.created_date("drugs"), None, ["chemical.is_drug"])
        self.check("chemical rows == file rows", self.counts["chemical"] == len(chem), len(chem), self.counts["chemical"])
        self.chem_by_name = {r["Name"].lower(): r["PharmGKB Accession Id"] for r in chem}
        self.chem_ids = ids

    def load_conditions(self):
        log("conditions (phenotypes.tsv)")
        rel = "phenotypes/phenotypes.tsv"
        rows = tsv(os.path.join(self.root, rel))
        out = [(r["PharmGKB Accession Id"], r["Name"], s(r["Alternate Names"]), jd(xrefs(r["Cross-references"])), jd(xrefs(r["External Vocabulary"]))) for r in rows]
        self.copy("condition", "condition_id name alt_names_raw xrefs external_vocab".split(), out)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), self.created_date("phenotypes"), None, ["condition"])
        self.cond_by_name = {r["Name"].lower(): r["PharmGKB Accession Id"] for r in rows}
        self.cond_ids = {r["PharmGKB Accession Id"] for r in rows}

    # ---------------- variants
    def load_variants(self):
        log("variants")
        rel = "variants/variants.tsv"
        rows = tsv(os.path.join(self.root, rel))
        v_out, g_out, s_out = [], [], []
        builds = collections.Counter(); span = 0; unmapped_gene = 0
        for r in rows:
            vid = r["Variant ID"]
            acc, chrom, a, b, build = parse_location(r["Location"])
            builds[build] += 1
            if build != "GRCh38": chrom, a, b = None, None, None      # never let a non-GRCh38 coordinate into position lookups
            if b and a and b - a > 1000: span += 1
            v_out.append((vid, r["Variant Name"], s(r["Location"]), acc, chrom, a, b, build,
                          to_int(r["Variant Annotation count"]), to_int(r["Clinical Annotation count"]), to_int(r["Level 1/2 Clinical Annotation count"]),
                          to_int(r["Guideline Annotation count"]), to_int(r["Label Annotation count"])))
            for gid in comma(r["Gene IDs"]):
                if gid in self.gene_ids: g_out.append((vid, gid))
                else: unmapped_gene += 1
            seen = set()
            for syn in comma(r["Synonyms"]):
                if syn in seen: continue
                seen.add(syn)
                kind = "rsid" if RSID.match(syn) else ("hgvs" if re.match(r"^(N[CGMRPW]_|X[MRP]_|c\.|g\.|p\.)", syn) else "other")
                s_out.append((vid, syn, kind))
        self.copy("variant", "variant_id rsid location_raw refseq_acc chrom pos_start pos_end genome_build variant_annotation_count clinical_annotation_count level12_clinical_annotation_count guideline_annotation_count label_annotation_count".split(), v_out)
        self.copy("variant_gene", ["variant_id", "gene_id"], sorted(set(g_out)))
        self.copy("variant_synonym", ["variant_id", "synonym", "kind"], s_out)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), self.created_date("variants"), None, ["variant", "variant_gene", "variant_synonym"])
        self.check("variant locations are GRCh38 RefSeq accessions (non-GRCh38 / empty kept without coordinates)", builds.get("GRCh38", 0) >= len(rows) - 15, f">= {len(rows) - 15}", dict(builds))
        self.check("variant ranges <= 1000 bp (position lookup window)", span == 0, 0, span)
        self.check("variants.Gene IDs all resolve to gene", unmapped_gene == 0, 0, unmapped_gene)
        self.variant_by_rsid = {r["Variant Name"]: r["Variant ID"] for r in rows}

    # ---------------- PharmCAT definitions
    def load_pharmcat_definitions(self):
        log("PharmCAT allele definitions / phenotypes")
        base = os.path.join(self.pc, "src/main/resources/org/pharmgkb/pharmcat")
        ddir, pdir = os.path.join(base, "definition/alleles"), os.path.join(base, "phenotype")
        files = sorted(f for f in os.listdir(ddir) if f.endswith("_translation.json"))
        c = self.cur
        n_sets = n_loci = n_alleles = n_cells = 0
        for f in files:
            d = json.load(open(os.path.join(ddir, f), encoding="utf-8"))
            gene = d["gene"]
            c.execute("INSERT INTO allele_definition_set (gene_symbol, gene_id, source, definition_version, modification_date, genome_build, chromosome, refseq_chromosome) "
                      "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING def_set_id",
                      (gene, self.gene_sym.get(gene), d.get("source", "unknown"), d["version"], d.get("modificationDate"), d["genomeBuild"], d["chromosome"], d.get("refSeqChromosomeId")))
            sid = c.fetchone()[0]; n_sets += 1
            pos_by_idx = {}
            loci = []
            for i, v in enumerate(d["variants"]):
                pos_by_idx[i] = v["position"]
                loci.append((sid, i, v["chromosome"], v["position"], v.get("rsid"), v["ref"], v.get("alts") or [], v.get("chromosomeHgvsName")))
            self.copy("allele_locus", "def_set_id locus_idx chrom pos rsid ref alts hgvs_g".split(), loci); n_loci += len(loci)
            for na in d["namedAlleles"]:
                c.execute("INSERT INTO named_allele (def_set_id, clinpgx_allele_id, name, is_reference, is_structural) VALUES (%s,%s,%s,%s,%s) RETURNING named_allele_id",
                          (sid, na.get("id"), na["name"], bool(na.get("reference")), bool(na.get("structuralVariant"))))
                nid = c.fetchone()[0]; n_alleles += 1
                core = set(na.get("corePositions") or [])
                cells = [(nid, sid, i, b, pos_by_idx[i] in core) for i, b in enumerate(na["alleles"]) if b is not None]
                self.copy("named_allele_base", "named_allele_id def_set_id locus_idx base is_core".split(), cells); n_cells += len(cells)
            self.register_file("pharmcat_bundle", f"src/main/resources/org/pharmgkb/pharmcat/definition/alleles/{f}", self.pc,
                               len(d["namedAlleles"]), None, d["version"], ["allele_definition_set", "allele_locus", "named_allele", "named_allele_base"])
        # counts accumulate across genes in self.copy for locus/base; these two went through plain INSERT
        self.counts["allele_definition_set"] = n_sets; self.counts["named_allele"] = n_alleles
        log(f"  allele_definition_set {n_sets}, named_allele {n_alleles}")
        # function + diplotype -> phenotype
        af, dp = [], []
        for f in sorted(os.listdir(pdir)):
            if not f.endswith(".json"): continue
            d = json.load(open(os.path.join(pdir, f), encoding="utf-8"))
            gene, ver = d["gene"], d["version"]
            seen = set()
            for na in d["namedAlleles"]:
                if na["name"] in seen: continue
                seen.add(na["name"])
                af.append((gene, na["name"], na.get("functionValue"), na.get("activityValue"), na.get("lookupKey"), "CPIC", ver))
            seen = set()
            for x in d["diplotypes"]:
                if x["diplotype"] in seen: continue
                seen.add(x["diplotype"])
                dp.append((gene, x["diplotype"], x["phenotype"] or x.get("generesult") or "n/a", x.get("activityScore"), x.get("lookupkey"), "CPIC", ver))
            self.register_file("pharmcat_bundle", f"src/main/resources/org/pharmgkb/pharmcat/phenotype/{f}", self.pc, len(d["diplotypes"]), None, ver, ["allele_function", "diplotype_phenotype"])
        self.copy("allele_function", "gene_symbol allele_name function_term activity_value lookup_key source source_version".split(), af)
        self.copy("diplotype_phenotype", "gene_symbol diplotype phenotype activity_score lookup_key source source_version".split(), dp)

    # ---------------- clinical annotations (+ clinicalVariants.tsv)
    def gene_tokens(self, raw):
        return [t for t in re.split(r"\s*[;,]\s*", raw.strip()) if t]

    def load_clinical_annotations(self):
        log("clinical annotations")
        sd = os.path.join(self.root, "summaryAnnotations")
        sa = tsv(os.path.join(sd, "summary_annotations.tsv"))
        ca, cg, cc, cn, cv = [], [], [], [], []
        unresolved_drug = unresolved_cond = unresolved_gene = rs_missing = 0
        for r in sa:
            i = int(r["Summary Annotation ID"])
            ca.append((i, r["Variant/Haplotypes"], s(r["Gene"]), r["Level of Evidence"], s(r["Level Override"]), semi(r["Level Modifiers"]),
                       to_float(r["Score"]), semi(r["Phenotype Category"]), to_int(r["PMID Count"]), to_int(r["Evidence Count"]),
                       r["Drug(s)"], s(r["Phenotype(s)"]), date_or_none(r["Latest History Date (YYYY-MM-DD)"]), s(r["URL"]), s(r["Specialty Population"])))
            for g in sorted(set(self.gene_tokens(r["Gene"]))):
                gid = self.gene_sym.get(g)
                if gid is None: unresolved_gene += 1
                cg.append((i, g, gid))
            for name in sorted(set(semi(r["Drug(s)"]))):
                cid = self.chem_by_name.get(name.lower())
                if cid is None: unresolved_drug += 1
                else: cc.append((i, cid))
            for name in sorted(set(semi(r["Phenotype(s)"]))):
                cond = self.cond_by_name.get(name.lower())
                if cond is None: unresolved_cond += 1
                cn.append((i, name, cond))
            for o, t in enumerate(x for x in (norm_token(t) for t in r["Variant/Haplotypes"].split(", ")) if x):
                k = token_kind(t)
                vid = self.variant_by_rsid.get(t) if k == "rsid" else None
                if k == "rsid" and vid is None: rs_missing += 1
                cv.append((i, o, t, k, t.split("*")[0].strip() if k == "star_allele" else None, vid))
        self.copy("clinical_annotation", "clinical_annotation_id variant_text gene_text level_of_evidence level_override level_modifiers score phenotype_categories pmid_count evidence_count drugs_text phenotypes_text latest_history_date url specialty_population".split(), ca)
        self.copy("clinical_annotation_gene", "clinical_annotation_id gene_symbol gene_id".split(), cg)
        self.copy("clinical_annotation_chemical", "clinical_annotation_id chemical_id".split(), cc)
        self.copy("clinical_annotation_condition", "clinical_annotation_id name_text condition_id".split(), cn)
        self.copy("clinical_annotation_variant", "clinical_annotation_id ord token token_kind gene_symbol variant_id".split(), cv)
        self.check("annotation drug names resolve to chemical", unresolved_drug == 0, 0, unresolved_drug)
        self.check("annotation gene symbols resolve to gene", unresolved_gene == 0, 0, unresolved_gene)
        self.check("annotation rsIDs resolve to variant", rs_missing == 0, 0, rs_missing)
        self.check("annotation condition names resolve to condition (informational)", True, "n/a", f"{unresolved_cond} of {len(cn)} unresolved (kept as text)")
        ids = {int(r["Summary Annotation ID"]) for r in sa}
        # alleles
        al = tsv(os.path.join(sd, "summary_ann_alleles.tsv"))
        self.copy("clinical_annotation_allele", "clinical_annotation_id genotype_or_allele annotation_text allele_function".split(),
                  [(int(r["Summary Annotation ID"]), r["Genotype/Allele"], r["Annotation Text"], s(r["Allele Function"])) for r in al])
        ev = tsv(os.path.join(sd, "summary_ann_evidence.tsv"))
        self.copy("clinical_annotation_evidence", "clinical_annotation_id evidence_id evidence_type pmid summary score".split(),
                  [(int(r["Summary Annotation ID"]), r["Evidence ID"], r["Evidence Type"], to_int(r["PMID"]), s(r["Summary"]), to_float(r["Score"])) for r in ev])
        hi = tsv(os.path.join(sd, "summary_ann_history.tsv"))
        cnt = collections.Counter(); hrows = []
        for r in hi:
            i = int(r["Summary Annotation ID"]); cnt[i] += 1
            hrows.append((i, cnt[i], date_or_none(r["Date (YYYY-MM-DD)"]), r["Type"], s(r["Comment"])))
        self.copy("clinical_annotation_history", "clinical_annotation_id event_no event_date event_type comment".split(), hrows)
        cdate = self.created_date("summaryAnnotations")
        for fn, tb, n in [("summary_annotations.tsv", ["clinical_annotation", "clinical_annotation_gene", "clinical_annotation_chemical", "clinical_annotation_condition", "clinical_annotation_variant"], len(sa)),
                          ("summary_ann_alleles.tsv", ["clinical_annotation_allele"], len(al)), ("summary_ann_evidence.tsv", ["clinical_annotation_evidence"], len(ev)),
                          ("summary_ann_history.tsv", ["clinical_annotation_history"], len(hi))]:
            self.register_file("clinpgx_bulk", f"summaryAnnotations/{fn}", self.root, n, cdate, None, tb)
        # clinicalVariants.tsv verbatim + id resolution
        rel = "clinicalVariants/clinicalVariants.tsv"
        flat = tsv(os.path.join(self.root, rel))
        nk = collections.defaultdict(list)
        norm = lambda x: x.replace(";", ",")
        for r in sa:
            nk[(norm(r["Variant/Haplotypes"]), norm(r["Gene"]), r["Level of Evidence"], norm(r["Drug(s)"]), norm(r["Phenotype(s)"]))].append(int(r["Summary Annotation ID"]))
        out, ambiguous, nomatch = [], 0, 0
        for n, r in enumerate(flat, 1):
            m = nk.get((r["variant"], r["gene"], r["level of evidence"], r["chemicals"], r["phenotypes"]), [])
            if len(m) == 1: ca_id = m[0]
            else:
                ca_id = None
                if len(m) > 1: ambiguous += 1
                else: nomatch += 1
            out.append((n, r["variant"], s(r["gene"]), r["type"], r["level of evidence"], r["chemicals"], s(r["phenotypes"]), ca_id))
        self.copy("clinical_variant_flat", "row_no variant_text gene_text type_text level_of_evidence chemicals_text phenotypes_text clinical_annotation_id".split(), out)
        self.register_file("clinpgx_bulk", rel, self.root, len(flat), self.created_date("clinicalVariants"), None, ["clinical_variant_flat"])
        self.check("clinicalVariants.tsv rows == summary_annotations rows", len(flat) == len(sa), len(sa), len(flat))
        self.check("clinicalVariants.tsv rows without any matching annotation", nomatch == 0, 0, nomatch)
        self.check("clinicalVariants.tsv rows with ambiguous natural key (id left NULL)", True, "informational", ambiguous)
        self.ca_ids = ids

    # ---------------- variant annotations
    def load_variant_annotations(self):
        log("variant annotations")
        d = os.path.join(self.root, "variantAnnotations")
        cdate = self.created_date("variantAnnotations")
        known = set(self.chem_by_name)
        va, vg, vc, vv = [], [], [], []
        unresolved = collections.Counter(); all_ids = set()
        spec = {
            "drug": ("var_drug_ann.tsv", "PD/PK terms", None),
            "phenotype": ("var_pheno_ann.tsv", "Side effect/efficacy/other", None),
            "functional": ("var_fa_ann.tsv", "Functional terms", None),
        }
        for kind, (fn, term_col, _) in spec.items():
            rows = tsv(os.path.join(d, fn))
            for r in rows:
                i = int(r["Variant Annotation ID"]); all_ids.add(i)
                assoc = r["Is/Is Not associated"].strip().lower()
                is_assoc = True if assoc.startswith("associated") else (False if assoc.startswith("not associated") else None)
                sig = s(r["Significance"]); sig = sig.lower() if sig else None
                dirn = s(r["Direction of effect"]); dirn = dirn.lower() if dirn else None
                mda = s(r["Multiple drugs And/or"]); mda = mda.lower() if mda else None
                mpa = s(r.get("Multiple phenotypes And/or", "")); mpa = mpa.lower() if mpa else None
                va.append((i, kind, r["Variant/Haplotypes"], s(r["Gene"]), s(r["Drug(s)"]), int(r["PMID"]),
                           [x.strip() for x in r["Phenotype Category"].split(",") if x.strip()], sig, s(r["Notes"]), s(r["Sentence"]), s(r["Alleles"]),
                           s(r["Specialty Population"]), s(r["Metabolizer types"]), is_assoc, dirn, s(r[term_col]),
                           s(r.get("Phenotype", "")), s(r.get("Assay type", "")), s(r.get("Gene/gene product", "")), s(r.get("Cell type", "")),
                           s(r.get("Population types", "")), s(r.get("Population Phenotypes or diseases", "")),
                           s(r["Comparison Allele(s) or Genotype(s)"]), s(r["Comparison Metabolizer types"]), mda, mpa))
                for g in sorted(set(self.gene_tokens(r["Gene"]))):
                    vg.append((i, g, self.gene_sym.get(g)))
                if r["Drug(s)"].strip():
                    found, unres = split_commas_known(r["Drug(s)"], known)
                    for name in sorted(set(found)): vc.append((i, self.chem_by_name[name.lower()]))
                    unresolved[kind] += len(unres)
                for o, t in enumerate(x for x in (norm_token(t) for t in r["Variant/Haplotypes"].split(", ")) if x):
                    k = token_kind(t)
                    vv.append((i, o, t, k, self.variant_by_rsid.get(t) if k == "rsid" else None))
            self.register_file("clinpgx_bulk", f"variantAnnotations/{fn}", self.root, len(rows), cdate, None,
                               ["variant_annotation", "variant_annotation_gene", "variant_annotation_chemical", "variant_annotation_variant"])
        self.copy("variant_annotation", "variant_annotation_id ann_kind variant_text gene_text drugs_text pmid phenotype_categories significance notes sentence alleles specialty_population metabolizer_types is_associated direction_of_effect effect_term phenotype_text assay_type gene_product cell_type population_types population_phenotypes comparison_alleles comparison_metabolizer_types multiple_drugs_andor multiple_phenotypes_andor".split(), va)
        self.copy("variant_annotation_gene", "variant_annotation_id gene_symbol gene_id".split(), vg)
        self.copy("variant_annotation_chemical", "variant_annotation_id chemical_id".split(), sorted(set(vc)))
        self.copy("variant_annotation_variant", "variant_annotation_id ord token token_kind variant_id".split(), vv)
        self.check("variant-annotation drug tokens unresolved (informational; text kept in drugs_text)", True, "informational", dict(unresolved))
        sp = tsv(os.path.join(d, "study_parameters.tsv"))
        out = []
        for r in sp:
            pv = r["P Value"].strip()
            m = re.match(r"^\s*([<>=≤≥~]+)?\s*([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)", pv)
            st = s(r["Ratio Stat Type"])
            out.append((int(r["Study Parameters ID"]), int(r["Variant Annotation ID"]), s(r["Study Type"]), to_float(r["Study Cases"]), to_float(r["Study Controls"]),
                        s(r["Characteristics"]), s(r["Characteristics Type"]), to_float(r["Frequency In Cases"]), s(r["Allele Of Frequency In Cases"]),
                        to_float(r["Frequency In Controls"]), s(r["Allele Of Frequency In Controls"]), s(pv),
                        (m.group(1) if m else None), (float(m.group(2)) if m else None), st, to_float(r["Ratio Stat"]),
                        to_float(r["Confidence Interval Start"]), to_float(r["Confidence Interval Stop"]), s(r["Biogeographical Groups"])))
        self.copy("study_parameter", "study_parameter_id variant_annotation_id study_type study_cases study_controls characteristics characteristics_type frequency_in_cases allele_of_frequency_in_cases frequency_in_controls allele_of_frequency_in_controls p_value_raw p_value_op p_value ratio_stat_type ratio_stat ci_start ci_stop biogeographical_groups".split(), out)
        self.register_file("clinpgx_bulk", "variantAnnotations/study_parameters.tsv", self.root, len(sp), cdate, None, ["study_parameter"])
        self.check("variant_annotation rows == sum of 3 files", self.counts["variant_annotation"] == len(all_ids), len(all_ids), self.counts["variant_annotation"])
        # evidence pointers must resolve
        self.cur.execute("SELECT count(*) FROM clinical_annotation_evidence e WHERE e.evidence_type LIKE 'Variant%' AND NOT EXISTS (SELECT 1 FROM variant_annotation v WHERE v.variant_annotation_id::text = e.evidence_id)")
        n = self.cur.fetchone()[0]
        self.check("clinical_annotation_evidence (variant types) -> variant_annotation", n == 0, 0, n)

    # ---------------- guidelines
    def load_guidelines(self):
        log("guidelines (ClinPGx JSON + PharmCAT recommendations)")
        gdir = os.path.join(self.root, "guidelineAnnotations.json")
        cdate = self.created_date("guidelineAnnotations.json")
        g_rows, gg, gc, gl = [], [], [], []
        miss_chem = miss_gene = 0
        files = sorted(f for f in os.listdir(gdir) if f.endswith(".json"))
        for f in files:
            obj = json.load(open(os.path.join(gdir, f), encoding="utf-8"))["guideline"]
            gid = obj["id"]
            hist = [h["date"][:10] for h in obj.get("history", []) if h.get("date")]
            g_rows.append((gid, obj["name"], obj["source"], "clinpgx_bulk", obj.get("version"), obj.get("recommendation"), obj.get("dosingInformation"),
                           obj.get("alternateDrugAvailable"), obj.get("otherPrescribingGuidance"), obj.get("cancerGenome"), obj.get("pediatric"),
                           (obj.get("summaryMarkdown") or {}).get("html"), (obj.get("textMarkdown") or {}).get("html"), max(hist) if hist else None))
            for g in obj.get("relatedGenes", []):
                gg.append((gid, g["id"] if g["id"] in self.gene_ids else None, g["symbol"]))
            for ch in obj.get("relatedChemicals", []):
                if ch["id"] in self.chem_ids: gc.append((gid, ch["id"]))
                else: miss_chem += 1
            seen = set()
            for lit in obj.get("literature", []):
                for x in lit.get("crossReferences", []):
                    if x.get("resource") == "PubMed" and x["resourceId"].isdigit() and (gid, int(x["resourceId"])) not in seen:
                        seen.add((gid, int(x["resourceId"]))); gl.append((gid, int(x["resourceId"]), lit.get("title")))
            self.register_file("clinpgx_bulk", f"guidelineAnnotations.json/{f}", self.root, 1, cdate, None, ["guideline", "guideline_gene", "guideline_chemical", "guideline_literature"])
        have = {r[0] for r in g_rows}
        # PharmCAT prescribing guidance: adds guidelines (mainly FDA table entries) that are not in the bulk JSON + all recommendations
        rel = "src/main/resources/org/pharmgkb/pharmcat/reporter/prescribing_guidance.json"
        pg = json.load(open(os.path.join(self.pc, rel), encoding="utf-8"))["guidelines"]
        rec, lk, added = [], [], 0
        for item in pg:
            g = item["guideline"]
            if g["id"] not in have:
                added += 1; have.add(g["id"])
                g_rows.append((g["id"], g["name"], g["source"], "pharmcat_bundle", g.get("version"), g.get("recommendation"), None, None, None, None, None, None, None, None))
                for x in g.get("relatedGenes", []): gg.append((g["id"], x["id"] if x["id"] in self.gene_ids else None, x["symbol"]))
                for x in g.get("relatedChemicals", []):
                    if x["id"] in self.chem_ids: gc.append((g["id"], x["id"]))
                    else: miss_chem += 1
            for r in item["recommendations"]:
                cl = (r.get("classification") or {}).get("term")
                rec.append((r["id"], g["id"], r.get("population"), cl, (r.get("text") or {}).get("html"), r.get("implications") or [],
                            r.get("dosingInformation"), r.get("alternateDrugAvailable"), r.get("otherPrescribingGuidance")))
                for a, group in enumerate(r.get("lookupKey") or []):
                    for gene, val in group.items():
                        lk.append((r["id"], a, gene, val if isinstance(val, str) else json.dumps(val)))
        self.register_file("pharmcat_bundle", rel, self.pc, len(rec), None, None, ["guideline", "guideline_recommendation", "recommendation_lookup"])
        self.copy("guideline", "guideline_id name source origin version has_recommendation dosing_information alternate_drug_available other_prescribing_guidance cancer_genome pediatric summary_html text_html latest_history_date".split(), g_rows)
        self.copy("guideline_gene", "guideline_id gene_id gene_symbol".split(), sorted(set(gg), key=lambda x: (x[0], x[2])))
        self.copy("guideline_chemical", "guideline_id chemical_id".split(), sorted(set(gc)))
        self.copy("guideline_literature", "guideline_id pmid title".split(), gl)
        self.copy("guideline_recommendation", "recommendation_id guideline_id population classification text_html implications dosing_information alternate_drug_available other_prescribing_guidance".split(), rec)
        self.copy("recommendation_lookup", "recommendation_id alt_no gene_symbol lookup_value".split(), lk)
        self.check("guideline JSON files loaded == files", len(files) + added == self.counts["guideline"], len(files) + added, self.counts["guideline"])
        self.check("guideline chemicals missing from chemical table (informational)", True, "informational", miss_chem)

    def load_cpic_pairs(self):
        log("CPIC gene-drug pairs")
        rel = "cpic-genes-drugs.tsv"
        rows = tsv(os.path.join(self.root, rel))
        out, nochem, nogene = [], 0, 0
        for r in rows:
            cid = self.chem_by_name.get(r["Drug"].lower()); gid = self.gene_sym.get(r["Gene"])
            nochem += cid is None; nogene += gid is None
            url = r["Guideline"].strip()
            out.append((r["Drug"], r["Gene"], cid, gid, url.rsplit("/", 1)[-1] if url else None, s(url), s(r["CPIC Level"]), s(r["ClinPGx Level of Evidence"]), s(r["PGx on FDA Label"]), comma(r["CPIC Publications (PMID)"])))
        cols = "drug_name gene_symbol chemical_id gene_id guideline_page_id guideline_url cpic_level clinpgx_level pgx_on_fda_label pmids".split()
        self.copy("cpic_gene_drug_pair", cols, out)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), None, None, ["cpic_gene_drug_pair"])
        self.check("CPIC pairs: drug name resolves to chemical (informational: mepacrine, nitrofural, sulfadimidine are INN synonyms)", nochem <= 3, "<= 3", nochem)
        self.check("CPIC pairs: gene symbol resolves to gene", nogene == 0, 0, nogene)

    # ---------------- drug labels
    def load_drug_labels(self):
        log("drug labels")
        rel = "drugLabels/drugLabels.tsv"
        rows = tsv(os.path.join(self.root, rel))
        known = set(self.chem_by_name)
        dl, dg, dc, dv = [], [], [], []
        unres_c = 0
        for r in rows:
            i = r["PharmGKB ID"]
            dl.append((i, r["Name"], r["Source"], s(r["Biomarker Flag"]), s(r["Testing Level"]), flag(r["Has Prescribing Info"]), flag(r["Has Dosing Info"]),
                       flag(r["Has Alternate Drug"]), flag(r["Has Other Prescribing Guidance"]), flag(r["Cancer Genome"]), date_or_none(r["Latest History Date (YYYY-MM-DD)"])))
            for g in sorted(set(semi(r["Genes"]))):
                dg.append((i, g, self.gene_sym.get(g)))
            chems = semi(r["Chemicals"])
            for name in chems:
                cid = self.chem_by_name.get(name.lower())
                if cid: dc.append((i, cid))
                else: unres_c += 1
            for t in sorted(set(norm_token(x) for x in semi(r["Variants/Haplotypes"]))):
                dv.append((i, t))
        self.copy("drug_label", "drug_label_id name source biomarker_flag testing_level has_prescribing_info has_dosing_info has_alternate_drug has_other_prescribing_guidance cancer_genome latest_history_date".split(), dl)
        self.copy("drug_label_gene", "drug_label_id gene_symbol gene_id".split(), dg)
        self.copy("drug_label_chemical", "drug_label_id chemical_id".split(), sorted(set(dc)))
        self.copy("drug_label_variant", "drug_label_id token".split(), dv)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), self.created_date("drugLabels"), None, ["drug_label", "drug_label_gene", "drug_label_chemical", "drug_label_variant"])
        self.register_file("clinpgx_bulk", "drugLabels/drugLabels.byGene.tsv", self.root, None, self.created_date("drugLabels"), None, [])
        self.check("drug label chemicals unresolved (informational)", True, "informational", unres_c)

    # ---------------- pathways
    def load_pathways(self):
        log("pathways")
        rel = "pathways.json/pathways.json"
        pw = json.load(open(os.path.join(self.root, rel), encoding="utf-8"))
        p, pg, pc, pd = [], [], [], []
        for x in pw:
            hist = [h["date"][:10] for h in x.get("history", []) if h.get("date")]
            p.append((x["id"], x["name"], s(x.get("authors") or ""), x.get("pharmacokinetic"), x.get("pharmacodynamic"), x.get("pediatric"),
                      (x.get("summary") or {}).get("html"), (x.get("description") or {}).get("html"), len(x.get("interactions", [])), max(hist) if hist else None))
            for g in x.get("genes", []):
                if g["id"] in self.gene_ids: pg.append((x["id"], g["id"]))
            for ch in x.get("chemicals", []):
                if ch["id"] in self.chem_ids: pc.append((x["id"], ch["id"]))
            for dz in x.get("diseases", []):
                if dz["id"] in self.cond_ids: pd.append((x["id"], dz["id"]))
        self.copy("pathway", "pathway_id name authors is_pharmacokinetic is_pharmacodynamic is_pediatric summary_html description_html interaction_count latest_history_date".split(), p)
        self.copy("pathway_gene", "pathway_id gene_id".split(), sorted(set(pg)))
        self.copy("pathway_chemical", "pathway_id chemical_id".split(), sorted(set(pc)))
        self.copy("pathway_condition", "pathway_id condition_id".split(), sorted(set(pd)))
        self.register_file("clinpgx_bulk", rel, self.root, len(pw), self.created_date("pathways.json"), None, ["pathway", "pathway_gene", "pathway_chemical", "pathway_condition"])

    # ---------------- relationships
    def load_relationships(self):
        log("relationships")
        rel = "relationships/relationships.tsv"
        rows = tsv(os.path.join(self.root, rel))
        out = []
        for r in rows:
            a, b = (r["Entity1_id"], r["Entity1_type"]), (r["Entity2_id"], r["Entity2_type"])
            if a > b: continue            # the file lists every edge in both directions
            out.append((r["Entity1_type"], r["Entity1_id"], r["Entity2_type"], r["Entity2_id"], s(r["Entity1_name"]), s(r["Entity2_name"]),
                        [x.strip() for x in r["Evidence"].split(",") if x.strip()], r["Association"], r["PK"].strip() == "PK", r["PD"].strip() == "PD",
                        [x.strip() for x in r["PMIDs"].split(";") if x.strip()]))
        self.copy("relationship", "entity1_type entity1_id entity2_type entity2_id entity1_name entity2_name evidence association is_pk is_pd pmids".split(), out)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), self.created_date("relationships"), None, ["relationship"])
        self.check("relationship canonical rows == file rows / 2 (+ self edges)", abs(len(out) * 2 - len(rows)) <= 2, f"~{len(rows)//2}", len(out))

    def load_automated(self):
        log("text-mined annotations")
        rel = "automated_annotations/automated_annotations.tsv"
        rows = tsv(os.path.join(self.root, rel))
        out, skipped = [], 0
        for r in rows:
            cid = r["Chemical ID"] if r["Chemical ID"] in self.chem_ids else None
            skipped += cid is None
            out.append((cid, r["Chemical ID"], s(r["Chemical Name"]), s(r["Variation ID"]), s(r["Variation Name"]), s(r["Variation Type"]), semi(r["Gene Symbols"]) if ";" in r["Gene Symbols"] else comma(r["Gene Symbols"]),
                        int(r["PMID"]), s(r["Literature Title"]), to_int(r["Publication Year"]), s(r["Journal"]), r["Sentence"], s(r["Source"])))
        self.copy("text_mined_annotation", "chemical_id chemical_ref_raw chemical_name variation_id variation_name variation_type gene_symbols pmid literature_title publication_year journal sentence miner".split(), out)
        self.register_file("clinpgx_bulk", rel, self.root, len(rows), self.created_date("automated_annotations"), None, ["text_mined_annotation"])
        self.check("text-mined rows whose chemical id is not a ClinPGx chemical (loaded with chemical_id NULL)", True, "informational", skipped)

    # ---------------- frequencies
    def load_frequencies(self):
        log("haplotype frequencies")
        uk = os.path.join(self.root, "pharmgkb_haplotype_frequencies_UKBB")
        ucd = self.created_date("pharmgkb_haplotype_frequencies_UKBB")
        af = []
        for f in sorted(os.listdir(uk)):
            m = re.match(r"(.+)_UKBB_frequencies\.tsv$", f)
            if not m: continue
            gene = m.group(1)
            rows = tsv(os.path.join(uk, f))
            for r in rows:
                af.append(("UKBB", gene, r["Allele"], r["Population"], to_int(r["Alleles Observed"]), to_int(r["Alleles Total"]), float(r["Frequency"]), None, None, None))
            self.register_file("clinpgx_bulk", f"pharmgkb_haplotype_frequencies_UKBB/{f}", self.root, len(rows), ucd, None, ["allele_frequency"])
        ao = os.path.join(self.root, "pharmgkb_haplotype_frequencies_AllOfUs", "AllOfUs_Frequencies_v7")
        pf = []
        for sub, col, ncol in [("allele", "allele", "n_haplotype"), ("phenotype", "phenotype", "n_phenotype"), ("activity_score", "activity_score", "n_activity_score")]:
            for f in sorted(x for x in os.listdir(os.path.join(ao, sub)) if x.endswith(".tsv")):
                gene = re.match(r"(.+?)_(allele|phenotype|activity_score)\.tsv$", f).group(1)
                rows = tsv(os.path.join(ao, sub, f))
                for r in rows:
                    inc = {"": None, "True": True, "False": False, "TRUE": True, "FALSE": False}.get(r["in_cpic"].strip(), None)
                    if sub == "allele":
                        af.append(("AllOfUs", gene, r[col], r["biogeographic_group"], to_int(r[ncol]), None, float(r["frequencies"]), to_int(r["n_subjects_genotyped"]), inc, s(r["notes"])))
                    else:
                        pf.append(("AllOfUs", gene, "phenotype" if sub == "phenotype" else "activity_score", r[col], r["biogeographic_group"], to_int(r[ncol]),
                                   float(r["frequencies"]), to_int(r["n_subjects_genotyped"]), inc, s(r["notes"])))
                self.register_file("clinpgx_bulk", f"pharmgkb_haplotype_frequencies_AllOfUs/AllOfUs_Frequencies_v7/{sub}/{f}", self.root, len(rows), None, "AllOfUs v7",
                                   ["allele_frequency" if sub == "allele" else "phenotype_frequency"])
        self.copy("allele_frequency", "cohort gene_symbol allele_name population n_observed n_total frequency n_subjects_genotyped in_cpic notes".split(), af)
        self.copy("phenotype_frequency", "cohort gene_symbol kind label population n frequency n_subjects_genotyped in_cpic notes".split(), pf)


SOURCES = [
    ("clinpgx_bulk", "ClinPGx bulk downloads (genes, chemicals, variants, annotations, guidelines, labels, pathways, frequencies)", "https://www.clinpgx.org/downloads",
     "CC-BY-SA-4.0", "https://creativecommons.org/licenses/by-sa/4.0/",
     "Data from ClinPGx (https://www.clinpgx.org), licensed CC BY-SA 4.0. Changes were made (re-structured into a relational database; fields split and normalised).",
     True, "https://www.clinpgx.org/page/dataUsagePolicy"),
    ("pharmcat_bundle", "PharmCAT bundled allele definitions, phenotype tables and prescribing guidance (v3.4.0 source tree)", "https://github.com/PharmGKB/PharmCAT",
     "MPL-2.0", "https://www.mozilla.org/en-US/MPL/2.0/",
     "Allele definitions and guidance from PharmCAT (PharmGKB/ClinPGx, CPIC, PharmVar, DPWG); code licensed MPL-2.0. Underlying data licences to be confirmed per file.",
     False, None),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", required=True)
    ap.add_argument("--schema", required=True, help="release schema created by schema.sql, e.g. ref_20261105")
    ap.add_argument("--clinpgx", required=True)
    ap.add_argument("--pharmcat", required=True)
    ap.add_argument("--label", default=None)
    ap.add_argument("--activate", action="store_true")
    ap.add_argument("--skip", default="", help="comma list: relationships,automated")
    a = ap.parse_args()
    if not re.fullmatch(r"ref_[a-z0-9_]+", a.schema):
        sys.exit("schema must look like ref_20261105")
    skip = {x for x in a.skip.split(",") if x}
    label = a.label or f"ClinPGx release {a.schema[4:]}"

    conn = psycopg.connect(a.dsn, autocommit=False)
    cur = conn.cursor()
    # --- prov rows are written in their own transaction so a failed load stays on record
    cur.execute("SELECT release_id FROM prov.reference_release WHERE schema_name = %s", (a.schema,))
    row = cur.fetchone()
    if row:
        release_id = row[0]
    else:
        cur.execute("INSERT INTO prov.reference_release (schema_name, label) VALUES (%s,%s) RETURNING release_id", (a.schema, label))
        release_id = cur.fetchone()[0]
    cur.execute("INSERT INTO prov.load_batch (release_id, loader_name, loader_version, host, command_line) VALUES (%s,%s,%s,%s,%s) RETURNING batch_id",
                (release_id, LOADER_NAME, LOADER_VERSION, socket.gethostname(), " ".join(sys.argv[1:]).replace(a.dsn, "<dsn>")))
    batch_id = cur.fetchone()[0]
    src_ids = {}
    for code, name, url, spdx, lurl, attr, sa, pol in SOURCES:
        cur.execute("INSERT INTO prov.source (code, name, url, licence_spdx, licence_url, attribution_text, share_alike, usage_policy_url) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
                    "ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name RETURNING source_id", (code, name, url, spdx, lurl, attr, sa, pol))
        src_ids[code] = cur.fetchone()[0]
    conn.commit()

    ld = Loader(conn, a.schema, a.clinpgx, a.pharmcat, label)
    try:
        ld.run(skip)
        # provenance of inputs (hash all files that were read)
        log(f"hashing {len(ld.files)} input files")
        for source, rel, path, rows, created, version, tables in ld.files:
            cur.execute("INSERT INTO prov.source_file (batch_id, source_id, relative_path, sha256, size_bytes, row_count, source_created, source_version, loaded_into) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (batch_id, relative_path) DO NOTHING",
                        (batch_id, src_ids[source], rel, sha256_file(path), os.path.getsize(path), rows, created, version, tables))
        for name, ok, exp, obs in ld.checks:
            cur.execute("INSERT INTO prov.load_check (batch_id, check_name, passed, expected, observed) VALUES (%s,%s,%s,%s,%s)", (batch_id, name, ok, exp, obs))
        failed = [c for c in ld.checks if not c[1]]
        if failed:
            raise RuntimeError("failed checks: " + "; ".join(f[0] for f in failed))
        cur.execute("UPDATE prov.load_batch SET status='succeeded', finished_at=now(), row_counts=%s WHERE batch_id=%s", (json.dumps(ld.counts), batch_id))
        cur.execute("UPDATE prov.reference_release SET status='validated', validated_at=now() WHERE release_id=%s", (release_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        cur = conn.cursor()
        cur.execute("UPDATE prov.load_batch SET status='failed', finished_at=now(), notes=%s WHERE batch_id=%s", (str(e)[:2000], batch_id))
        cur.execute("UPDATE prov.reference_release SET status='failed' WHERE release_id=%s", (release_id,))
        for name, ok, exp, obs in ld.checks:
            cur.execute("INSERT INTO prov.load_check (batch_id, check_name, passed, expected, observed) VALUES (%s,%s,%s,%s,%s)", (batch_id, name, ok, exp, obs))
        conn.commit()
        log(f"FAILED: {e}")
        raise
    if a.activate:
        cur.execute("SELECT prov.activate_release(%s)", (release_id,))
        conn.commit()
        log(f"release {release_id} ({a.schema}) is now ACTIVE")
    log("done; row counts:")
    for k, v in ld.counts.items():
        print(f"    {k:40s} {v:>9d}")


if __name__ == "__main__":
    main()
