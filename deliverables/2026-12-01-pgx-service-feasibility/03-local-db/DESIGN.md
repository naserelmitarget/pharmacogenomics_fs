# 03 - Local reference database for the research-use PGx service

Date: 2026-12-01. Scope: reference data (ClinPGx bulk + PharmCAT bundle) and the sample-side tables of the service.
Tags: `[high]` checked in a file or a run in this folder; `[med]` reasoned or partly checked; `[guess]` estimate or recollection, verify before relying on it.

## 1. Answer first

**Can you make your local version of the database? Yes.** The ClinPGx bulk files are plain TSV/JSON with clean keys. I built and loaded a normalised PostgreSQL schema from them and tested it. [high]

| Question | Answer |
|---|---|
| Did the design load for real? | Yes: 45 tables + 1 search view, **~750,000 rows**, from 329 input files (ClinPGx TSV/JSON + PharmCAT definitions), into PostgreSQL 18.6, in **8-15 s** wall time (Python loader RSS 431 MB). 25 load checks and 33 behavioural tests pass; a mutation run proves the tests can fail. [high] `load/proof_run.log` |
| How big? | Reference release = **214 MB with all indexes** (database 225 MB). Source files 119 MB. [high] |
| Main query | rsIDs + GRCh38 positions + genes + called star alleles -> drugs ranked by evidence: **0.05 ms** per index probe, **~5 ms** for the whole function with two broad genes (pgbench, warm cache, 1 client, 190 calls/s). [high] |
| Reuse PGxDB code? | **No.** Build lean from ClinPGx bulk. PGxDB models neither clinical-annotation levels, guidelines, labels nor star alleles, its data is not in the folder, and it carries 6+ GB of committed assets (see `PGXDB_REVIEW.md`). Reuse ideas only (ATC hierarchy, DrugBank-style drug classes, Genebass/VEP side data) if needed later. [high] |
| Licence | ClinPGx data is **CC BY-SA 4.0**. Research use: give attribution, state changes, keep ShareAlike in mind for anything you *distribute*. No ClinPGx data may be sold. Details in section 10. [high that this is what the LICENSE.txt files say; the ClinPGx data-usage-policy page was not readable offline] |

What was *not* tested: PostgreSQL 16/17 (only 18.6 was available; no 18-only DDL is used, so 16+ should work [med]), `squawk` lint (not installed), concurrency under load, connection pooling, backup/restore, real VCF/PharmCAT output ingestion (no sample data exists yet; the sample side is proven with synthetic rows only).

## 2. What is in this folder

| File | Purpose |
|---|---|
| `schema.sql` | Whole DDL: `prov`, `smp`, `audit`, `ref` (views) and one immutable `ref_<yyyymmdd>` schema per release. Run with `psql -v ref_schema=ref_20261105 -f schema.sql <db>` |
| `load/load_clinpgx.py` | Loader (Python 3 + psycopg 3, COPY based, one transaction, writes provenance and checks) |
| `load/profile_clinpgx.py`, `load/profile_output.md` | Read-only profiler of the 18 TSV files and the JSON files (output of the run is stored) |
| `load/verify.sql`, `load/tests.sql`, `load/diff_releases.sql`, `load/bench_query.sql` | Verification, behaviour tests, release diff tool, benchmark query |
| `load/run_proof.sh`, `load/proof_run.log` | One-command reproduction: private temp cluster -> schema -> load -> verify -> pgbench -> tests -> second release, diff, activate, roll back. The log is the output of the last run |
| `PGXDB_REVIEW.md` | Review of the PGxDB code base and the reuse-vs-lean recommendation |

Reproduce: `cd load && WORK=$(mktemp -d) PGX_PORT=55434 ./run_proof.sh` (needs a PostgreSQL 16+ `bin` dir and a Python with psycopg 3; the defaults point at the micromamba env `variantdb-postgres`). It starts and stops only its own server on 127.0.0.1.

## 3. Profile of the ClinPGx files (task 1)

All 18 TSVs are one record per line, tab-delimited, no embedded newlines or tabs, every row has the header width [high]. Release stamp is **2026-11-05** for everything except `automated_annotations` (2025-07-05) and the All of Us frequencies (v7, no date file) [high]. Full output: `load/profile_output.md`.

### 3.1 Files, keys, null rates

| File (rows) | Primary key | Key null % | Foreign keys (checked coverage) | Multi-valued fields and delimiter |
|---|---|---|---|---|
| genes.tsv (25,041) | PharmGKB Accession Id (`PA..`), unique | 0 | - | Alternate Symbols `", "`; Alternate Names `", "` (names contain commas -> raw); Cross-references `", "` of `resource:id` (ids may contain `:`); **HGNC ID / NCBI Gene ID / Ensembl Id can hold several ids** (7 / 6 / 270 genes) |
| chemicals.tsv (5,329) / drugs.tsv (3,770) | Accession Id, unique | 0 | drugs is a strict subset of chemicals (3770/3770) | Type `", "` (80 drugs have 2+); Generic/Trade Names: `", "`, **quoted only sometimes** (1,040 unquoted lists contain commas); RxNorm/ATC/PubChem `", "`; External Vocabulary `", "` |
| variants.tsv (7,706) | Variant ID (`PA..`), unique; all names are rsIDs | 0 | Gene IDs -> genes 100% (7,998 links) | Gene IDs / Gene Symbols `","` (629 rows, 9.6% empty); Synonyms `", "` (142k, incl. HGVS and retired rsIDs); Location = RefSeq `NC_..:pos` or `pos_pos` range |
| clinicalVariants.tsv (5,192) | **none** (21 groups of duplicate rows) | variant 0, gene 4.9 | gene -> genes.Symbol 97.3% (rest are multi-gene strings) | variant/chemicals/phenotypes use `","`, type `","` |
| summary_annotations.tsv (5,192) | Summary Annotation ID, unique | 0 | Gene -> genes.Symbol 97.3% (multi-gene `;`); Drug(s) tokens -> chemicals.Name 7,024/7,024 | Drug(s), Phenotype(s), Level Modifiers, Phenotype Category: `;` (but Variant/Haplotypes `", "`) |
| summary_ann_alleles (16,122) | (id, Genotype/Allele), unique | 0 | id -> annotations 100% | Allele Function empty in **91.3%** |
| summary_ann_evidence (15,542) | (id, Evidence ID), unique | 0 | id 100%; Evidence ID -> variant annotations 15,030/15,030; -> guidelines 437/438; -> drug labels 74/74 | polymorphic Evidence ID by Evidence Type (5 types) |
| summary_ann_history (14,057) | none natural (6 exact duplicate rows) | 0 | id 100% | - |
| var_drug_ann (13,057) / var_pheno_ann (14,579) / var_fa_ann (2,198) | Variant Annotation ID, unique **across the three files** (29,834) | 0 | Gene -> genes 98.2-99.3% (rest multi-gene); Drug(s) 6.4% / 30.3% empty in pheno / fa | Variant/Haplotypes, Drug(s), Phenotype Category: `", "` (**drug names contain `", "`**) |
| study_parameters (36,133) | Study Parameters ID, unique | 0 | Variant Annotation ID -> var_*_ann 100% | Study Type 102 distinct (combinations), Biogeographical Groups 1,229 distinct (free text) |
| drugLabels.tsv (1,447) / byGene (240) | PharmGKB ID / Gene ID | 0 | byGene Gene ID -> genes 100% | Genes, Chemicals, Variants/Haplotypes `;`; Label IDs `;`; flag columns hold their own label text or empty |
| phenotypes.tsv (1,622) | Accession Id, unique | 0 | - | Alternate Names `", "` (quoted), External Vocabulary `", "` (**values contain `", "`**) |
| relationships.tsv (258,083) | none; **every edge appears twice** (A-B and B-A) -> 129,042 edges | 0 | Gene/Chemical/Phenotype ids resolve 100%; **SNV ids only 35%** resolve to variants.tsv | Evidence `","`, PMIDs `;`; the `PK` column is empty on all rows |
| automated_annotations (20,223) | none | Chemical ID 0, Variation ID 30.3, Gene IDs 36.4 | 354 rows use a MeSH supplementary id (`C0xxxxx`), not a ClinPGx chemical | - |
| guidelineAnnotations.json (219 files) | `guideline.id` (`PA166104..`) | 0 | relatedGenes/relatedChemicals ids resolve 100% | nested lists |
| pathways.json (286) | `id` | 0 | genes/chemicals/diseases resolve | nested lists; 4,025 interactions (diagram data, not modelled) |
| cpic-genes-drugs.tsv (319) | (Drug, Gene) | 0 | Gene 100%; Drug 316/319 | PMIDs `", "`; Guideline URL carries a **page id (`PA166251..`) that is not a guideline-annotation id** |
| UKBB frequencies (16 genes), All of Us v7 (allele 14 / phenotype 15 / activity-score 2 files) | (cohort, gene, allele/label, population) | 0 | - | population labels differ (UKBB names, AoU codes `afr, amr, eas, eur, mid, sas`) |

### 3.2 Things the profile found that shape the design

1. **`clinicalVariants.tsv` is a lossy twin of `summary_annotations.tsv`**: same 5,192 rows (multiset identical on variant, gene, level, drugs, phenotypes after `;`->`,`), but no id, comma delimiters that collide with names containing commas, and 158 rows whose natural key is ambiguous. The design loads `summary_annotations` as `clinical_annotation` and keeps `clinicalVariants` verbatim only in `clinical_variant_flat` for traceability. [high]
2. The READMEs do not match the files: column 2 of clinicalVariants is a symbol not an HGNC id; drugLabels has 15 columns not 8; drugs has 26 not 27 (no "Has Rx Annotation"). The loader reads **by header name**, never by position. [high]
3. ClinPGx has **no star-allele definitions, no allele function (91% empty), no diplotype->phenotype table, no recommendation text per phenotype**. These come from the PharmCAT bundle (allele definitions with GRCh38 positions for 22 genes, 1,294 allele function rows, 112,868 diplotype->phenotype rows, 3,808 recommendations). [high]
4. PharmCAT's `prescribing_guidance.json` lists 356 guidelines but only 124 are among the 219 ClinPGx guideline files (the other 231 are FDA table entries). `guideline` therefore has an `origin` column and is the union (451). [high]
5. **86% of clinical annotations are level 3** (4,479 of 5,192); 1A is 314. A ranking by level is only a ranking of literature support, not of clinical actionability. [high]
6. Names are the only join to drugs and guidelines in some places (CPIC pairs, annotation drug lists): `chemicals.Name` is unique case-insensitively (0 duplicates), but 3 CPIC drugs use INN synonyms (mepacrine, nitrofural, sulfadimidine) and stay unlinked. [high]
7. `variants.tsv` coordinates are GRCh38 RefSeq accessions (7,696 of 7,706; chrX is `NC_000023.11`). The other 10 (9 empty, 1 older-build accession `NC_000004.10`) are stored **without coordinates** so they cannot pollute position lookups. My first parser mislabelled 92 chrX variants as non-GRCh38; the load check caught it and the mapping is fixed. [high]
8. Several constraints in the first draft of the schema were rejected by real data (multi-valued HGNC ids, `Unknown` as a statistic type, text-mined chemical ids outside ClinPGx, a 104 bp variant range): that is the purpose of constraints, and each is now modelled (arrays, wider CHECK, nullable FK with the raw id kept, 1,000 bp lookup window). [high]

## 4. Entity model

```mermaid
erDiagram
  gene ||--o{ variant_gene : has
  variant ||--o{ variant_gene : in
  variant ||--o{ variant_synonym : "retired rsIDs, HGVS"
  gene ||--o{ allele_definition_set : "PharmCAT definitions"
  allele_definition_set ||--o{ allele_locus : positions
  allele_definition_set ||--o{ named_allele : "star alleles"
  named_allele ||--o{ named_allele_base : "allele x locus"
  allele_locus ||--o{ named_allele_base : ""
  chemical ||--o{ clinical_annotation_chemical : ""
  clinical_annotation ||--o{ clinical_annotation_chemical : ""
  clinical_annotation ||--o{ clinical_annotation_gene : ""
  gene ||--o{ clinical_annotation_gene : ""
  clinical_annotation ||--o{ clinical_annotation_variant : "tokens rsID / star allele"
  variant ||--o{ clinical_annotation_variant : ""
  clinical_annotation ||--o{ clinical_annotation_allele : "genotype text + function"
  clinical_annotation ||--o{ clinical_annotation_evidence : "polymorphic pointer"
  clinical_annotation ||--o{ clinical_annotation_history : ""
  clinical_annotation ||--o{ clinical_annotation_condition : ""
  condition ||--o{ clinical_annotation_condition : ""
  variant_annotation ||--o{ study_parameter : "study evidence"
  variant_annotation ||--o{ variant_annotation_gene : ""
  variant_annotation ||--o{ variant_annotation_chemical : ""
  variant_annotation ||--o{ variant_annotation_variant : ""
  clinical_annotation_evidence }o--|| variant_annotation : "evidence_id (3 types)"
  clinical_annotation_evidence }o--|| guideline : "evidence_id (guideline type)"
  clinical_annotation_evidence }o--|| drug_label : "evidence_id (label type)"
  guideline ||--o{ guideline_recommendation : ""
  guideline_recommendation ||--o{ recommendation_lookup : "gene + phenotype key"
  guideline ||--o{ guideline_gene : ""
  guideline ||--o{ guideline_chemical : ""
  cpic_gene_drug_pair }o--|| chemical : ""
  cpic_gene_drug_pair }o--|| gene : ""
  drug_label ||--o{ drug_label_gene : ""
  drug_label ||--o{ drug_label_chemical : ""
  pathway ||--o{ pathway_gene : ""
  pathway ||--o{ pathway_chemical : ""
  gene ||--o{ allele_frequency : "by symbol, cohort"
```

Second diagram: provenance, sample side, audit.

```mermaid
erDiagram
  source ||--o{ source_file : ""
  reference_release ||--o{ load_batch : ""
  load_batch ||--o{ source_file : "sha256, rows, source date"
  load_batch ||--o{ load_check : ""
  project ||--o{ subject : ""
  subject ||--o{ sample : ""
  sample ||--o{ vcf_file : "sha256, uri"
  vcf_file ||--o{ pipeline_run : ""
  reference_release ||--o{ pipeline_run : "ref_release_id"
  pipeline_run ||--o{ genotype_call : "targeted PGx positions"
  pipeline_run ||--o{ gene_call : "diplotype, phenotype"
  pipeline_run ||--o{ report : "same sample AND release (composite FK)"
  report ||--o{ report_item : "frozen snapshot"
  report ||--o| report : supersedes
  audit_event }o..o{ report : "trigger log (hash chain)"
```

Reference tables are in a release schema; sample tables point at the release by `ref_release_id` (FK to `prov`) and by natural keys, not by FK into a release, so retiring a release never breaks a report.

## 5. Schema design (task 2)

### 5.1 Layout

| Schema | Content | Written by |
|---|---|---|
| `prov` | `source` (licence, attribution text, share-alike flag), `reference_release` (schema name, status building/validated/active/retired/failed), `load_batch`, `source_file` (path, **sha256**, bytes, rows, **source created date**, target tables), `load_check` | loader |
| `ref_<yyyymmdd>` | all reference tables, **immutable once validated**, one schema per release | loader |
| `ref` | views over the *active* release + `ref.find_annotations()`; repointed atomically by `prov.activate_release(id)` | activation |
| `smp` | `project, subject, sample, vcf_file, pipeline_run, genotype_call, gene_call, report, report_item` | service role |
| `audit` | `event` (append-only, hash-chained), `log_event()`, `verify_chain()` | triggers / app |

Roles (NOLOGIN groups): `pgx_loader` (writes reference), `pgx_reader` (reads `ref`, nothing in `smp`), `pgx_service` (reads reference, writes `smp`, no DELETE anywhere, no UPDATE on calls), `pgx_auditor` (reads `audit`). Reference data and sample data share one cluster here but nothing in the design prevents two databases or two clusters; for human-subject data **use a separate, encrypted instance** (section 7).

### 5.2 Conventions

ClinPGx accessions `PA<digits>` are text PKs with a CHECK; ClinPGx numeric annotation ids are bigint; surrogate keys are `GENERATED ALWAYS AS IDENTITY`; `timestamptz` only; lists that are really sets of simple codes become `text[]` (alt symbols, ATC ids, categories) and lists of references become child tables with FKs; free-text names containing the delimiter are kept raw; `jsonb` only for cross-reference maps; FK `ON DELETE RESTRICT` except pure children inside a release (cascade); every FK column is indexed or leads an index; ClinPGx text is kept verbatim next to the parsed form (`variant_text`, `drugs_text`) so a parsing mistake never loses information.

### 5.3 Reference tables (45 tables + the `annotation_search` materialised view per release)

| Group | Tables | Source |
|---|---|---|
| Genes | `gene` (+ `xrefs` jsonb) | genes.tsv |
| Chemicals / drugs | `chemical` (`is_drug` from drugs.tsv, ATC/RxNorm arrays) | chemicals.tsv, drugs.tsv |
| Conditions | `condition` (ClinPGx "phenotype" = disease term, MeSH/SNOMED/UMLS in `external_vocab`) | phenotypes.tsv |
| Variants | `variant`, `variant_gene`, `variant_synonym` | variants.tsv |
| Haplotype / star allele | `allele_definition_set`, `allele_locus`, `named_allele`, `named_allele_base` | PharmCAT definition JSON (GRCh38.p14) |
| Allele function and phenotype | `allele_function`, `diplotype_phenotype` | PharmCAT phenotype JSON (CPIC) |
| Clinical annotation | `clinical_annotation` (+ `level_rank` generated), `_gene`, `_chemical`, `_condition`, `_variant`, `_allele`, `_evidence`, `_history`, `clinical_variant_flat` | summary_annotations*, clinicalVariants |
| Variant annotation (study evidence) | `variant_annotation` (3 kinds in one table), `_gene`, `_chemical`, `_variant`, `study_parameter` | var_*_ann, study_parameters |
| Guideline | `guideline`, `_gene`, `_chemical`, `_literature`, `guideline_recommendation`, `recommendation_lookup`, `cpic_gene_drug_pair` | guidelineAnnotations.json, PharmCAT prescribing_guidance.json, cpic-genes-drugs.tsv |
| Drug label | `drug_label`, `_gene`, `_chemical`, `_variant` | drugLabels.tsv |
| Pathway | `pathway`, `_gene`, `_chemical`, `_condition` | pathways.json (interaction graph not modelled) |
| Other evidence | `relationship` (canonical direction), `text_mined_annotation` (low trust, never ranked) | relationships.tsv, automated_annotations |
| Population frequency | `allele_frequency`, `phenotype_frequency` | UKBB and All of Us v7 files |

### 5.4 The main query

`ref.find_annotations(p_rsids, p_chroms, p_positions, p_genes, p_alleles, p_max_level)` returns drugs ranked by evidence. Five ways in, each one index probe, unioned and de-duplicated per (annotation, drug):

| Input | Path | Index |
|---|---|---|
| rsIDs | `annotation_search.rsid` (materialised view of annotation x drug x locus); retired rsIDs through `variant_synonym` | `annotation_search_rsid_idx`, `variant_synonym_lookup_idx` |
| GRCh38 positions | variant ranges and, for star-allele annotations, the allele's defining positions from PharmCAT (`star_allele_locus`, *candidate only*, the caller must confirm the allele) | `annotation_search_locus_idx (chrom, pos_start)` |
| called star alleles (`CYP2C19*2`) | token in `clinical_annotation_variant` | `clinical_annotation_variant_token_idx` |
| gene symbols | `clinical_annotation_gene` (broad) | `clinical_annotation_gene_sym_idx` |

**Ranking** (documented, deterministic): drug by its best level (1A..4), then best score, then name; inside a drug, level then score; the row carries `match_basis`, `matched_on`, `best_cpic_level`, `has_guideline`, `has_label` so the UI can show *why* a row matched. Text-mined and relationship data never influence rank.

Proof (from `load/proof_run.log`) [high]:

```
rs9923231 (VKORC1)  -> warfarin 1A  score 484.4   basis {rsid}
chr10:94781859      -> clopidogrel 1A 482.6       basis {star_allele_locus}   (position defines CYP2C19*2 in the PharmCAT definition)
rsID probe  : Bitmap Index Scan annotation_search_rsid_idx   0.049 ms, 89 rows
position    : Bitmap Index Scan annotation_search_locus_idx  0.046 ms, 112 rows
whole function (3 rsIDs, 1 position, CYP2C19 + CYP2D6): 5.2 ms, 308 rows;  pgbench 190 calls/s
```

Note that `rs4244285` (the defining SNP of CYP2C19\*2) has **no rsID-token clinical annotation** in ClinPGx: its evidence hangs on the star-allele token. The position -> allele-definition path is what makes a VCF position find clopidogrel. This is the main reason the PharmCAT definitions are in the reference DB.

### 5.5 Indexes (reason for each; PK/unique indexes omitted)

| Index | Reason |
|---|---|
| `annotation_search_rsid_idx` (partial, rsid) | rsID -> drugs |
| `annotation_search_locus_idx (chrom, pos_start)` | position -> drugs |
| `annotation_search_token_idx`, `_variant_idx`, `_ca_idx` | allele token, variant, annotation back-references |
| `clinical_annotation_variant_token_idx` | star-allele token -> annotations |
| `clinical_annotation_gene_sym_idx`, `_gene_id_idx` | gene -> annotations; FK |
| `clinical_annotation_chemical_chem_idx` | drug -> annotations (reverse view) |
| `clinical_annotation_rank_idx (level_rank, score DESC)` | "top annotations" listing |
| `variant_synonym_lookup_idx (synonym)` | retired rsIDs / HGVS lookup |
| `variant_locus_idx (chrom, pos_start) INCLUDE (pos_end)` | position -> variant |
| `gene_locus_idx (chromosome, grch38_start, grch38_stop)` partial | position -> gene |
| `gene_annotated_idx` partial (`has_variant_annotation OR has_cpic_guideline`) | the hot ~2k of 25k genes |
| `gene_hgnc_idx`, `gene_ensembl_idx` (GIN on arrays) | identifier lookups from other tools |
| `allele_locus_pos_idx (chrom, pos)` | position -> allele definition |
| `recommendation_lookup_idx (gene_symbol, lookup_value)` | called phenotype -> recommendation |
| `diplotype_phenotype_lookup_idx`, `cpic_pair_*`, `guideline_*_idx`, `drug_label_*_idx`, `variant_annotation_*_idx`, `study_parameter_va_idx` | FK columns and the lookups the report builder needs |
| `chemical_atc_idx`, `chemical_rxnorm_idx` (GIN) | drug lookup by ATC / RxNorm |
| smp: `report_one_final_per_run` (partial unique), `*_sample_idx`, `genotype_call_locus_idx (project_id, chrom, pos)` | integrity, FK, "who carries X" |

No speculative indexes on text-mined or relationship tables beyond the FK/reverse key. Unused indexes should be dropped after a month of `pg_stat_user_indexes` data.

### 5.6 Sample side (separate from reference)

- Tenant key `project_id` on every table, parents unique on `(project_id, id)` and children reference the pair, so **cross-project links are impossible** (test T6). RLS is enabled and forced on all nine tables, policy `project_id = smp.current_project()`, tenant read from `pgx.project_id` set with `SET LOCAL` inside each transaction (pooler-safe); **no setting means zero rows** (T3). [high]
- `pipeline_run` records tool, version, container digest, code git sha, parameters and **`ref_release_id`**. `report` carries a composite FK to `(run, sample, release)` so a report cannot claim another sample or release than its run (T25, T26), plus a frozen `attribution_text`, `intended_use = research use only`, status draft/final/superseded/withdrawn, one final per run, final needs reviewer.
- `report_item.snapshot` stores the exact ClinPGx/PharmCAT content that was rendered, so a report stays self-contained after the reference release is retired.
- `genotype_call` holds only **targeted PGx positions** (PharmCAT lists 1,226 positions), immutable (no UPDATE/DELETE grant, T11/T12). Whole-exome/genome genotypes stay outside (section 9).
- Column classification is stored as `COMMENT ON COLUMN ... 'class: ...'`: pseudonym = quasi-identifier, ancestry = quasi-identifier and special-category, genotype_call = genetic data, collected date = year only.

### 5.7 Audit trail for report generation

`audit.event`: actor (DB session user), application role and user (`pgx.app_role`, `pgx.app_user`), timestamp, action (`INSERT/UPDATE/DELETE/READ/EXPORT/GENERATE_REPORT/BREAK_GLASS`), table, row key, old and new values (jsonb), reason, request id, source system, project, `prev_hash`, `row_hash` (SHA-256 chain). Row triggers write it for project, subject, sample, vcf_file, pipeline_run, report, report_item; the app calls `audit.log_event()` for reads, exports and report generation; **`BREAK_GLASS` requires a reason** (CHECK). The table is append-only (trigger denies UPDATE/DELETE/TRUNCATE even for the owner; service roles have no privilege) and `audit.verify_chain()` returns the first tampered event. Tests T14-T19 including a tamper-then-detect run. [high]
Limits: the global advisory lock makes audited writes serial (fine at research volume); writers must use READ COMMITTED; the owner/superuser can still disable the trigger, so ship the log off-box (WAL archive or periodic hash anchor) for real tamper evidence; partition by month when it passes ~50 M rows and keep >= 6 years if the sponsor or regulation requires it [med].

## 6. Provenance, versioning and refresh (task 2)

**Model: one immutable schema per release, one active pointer.** Rows are not versioned individually; the whole release is. This makes any report reproducible (it names its release), rollback a one-line call, and a diff a plain SQL query. Costs ~0.2 GB per retained release.

Refresh when ClinPGx re-releases (rehearsed in `run_proof.sh`, all steps passed [high]):

1. Download the new zips; keep them with their `CREATED_*.txt`; do not edit.
2. `psql -v ref_schema=ref_<yyyymmdd> -f schema.sql` (creates a new schema; re-running the same name fails by design).
3. `load_clinpgx.py --schema ref_<yyyymmdd>`: one transaction, hashes every input file into `prov.source_file`, writes `prov.load_check` rows, any failed check aborts and marks the batch `failed`.
4. `psql -v old=... -v new=... -f diff_releases.sql`: rows added / removed / changed per core table. Review before go-live (in the rehearsal it found exactly the 1 level change, 1 gene removed, 1 gene added that were planted).
5. `SELECT prov.activate_release(<id>)`: drops and recreates the `ref` views and `ref.find_annotations` in one transaction, retires the old release. No downtime for readers (they see old or new).
6. **Rollback**: `activate_release(<old id>)` (retired releases may be re-activated). Drop a schema only after the retention window, after `pg_dump -Fc` of it.
7. Re-run affected samples **only on request**; reports already issued keep their `ref_release_id`. A re-issue creates a new report that `supersedes` the old.

Provenance per release: source, licence (SPDX) and attribution text (`prov.source`), file path + sha256 + size + row count + source created date (`prov.source_file`), loader version and command line, host, start/finish and per-table row counts (`prov.load_batch`), pass/fail checks (`prov.load_check`). Row-level provenance is deliberately not stored: each table maps to known files (`source_file.loaded_into`). If you later add a second source for the same table (e.g. a local curation layer), add a `source_id` column to that table.
Release cadence: ClinPGx bulk is dated per export (2026-11-05 here); the page for update frequency was not readable offline, so assume irregular and monitor `CREATED_*.txt`. [guess]

## 7. If it ever holds human-subject data (research use)

The reference database contains **no personal data**. The sample side does as soon as real VCFs are processed; genetic data is identifying in aggregate even when pseudonymised. Before the first real sample [med: principles are standard; the exact legal basis depends on the jurisdiction, which is not stated in the brief]:

1. **Ethics approval and consent scope** that covers genomic analysis and the intended secondary use; `project.ethics_approval_ref`, `consent_scope`, `data_use_limitations` are required by a CHECK for human-subject projects. Consent withdrawal -> `subject.consent_status = 'withdrawn'`, excluded from all cohort queries; define in the protocol whether withdrawal deletes data (the audit log keeps pseudonyms only, which is a documented exception to erasure) .
2. **Legal framework** for the data location and participants: e.g. GDPR (genetic data is special-category, DPIA), HIPAA (de-identification or limited data set), local law. A data processing agreement with any cloud host. Assign a data controller and a named data steward.
3. **Pseudonymisation**: random pseudonyms, the key table outside this database, no names/MRNs/dates of birth in `sample_label`; year-only dates; no free-text clinical notes.
4. **Technical controls**: separate encrypted instance (disk or volume encryption, TLS), no superuser use by applications, `pgx_service` without DELETE, RLS forced, access logged through `audit.event`, backups encrypted with the same retention and withdrawal rules, no copies on laptops.
5. **Results policy**: reports are labelled research use only; they must not drive prescribing without an accredited clinical pipeline and validated report (CLIA/ISO 15189 or IVDR depending on region). Decide beforehand whether and how actionable findings are returned (PGx genes include RYR1/CACNA1S malignant-hyperthermia susceptibility, DPYD, G6PD and HLA alleles with family implications).
6. **Aggregates**: frequency tables or counts below a small-cell threshold are not released; model the threshold in the export layer.
7. **Retention** per protocol (`project.retention_until`), with a disposal job that is itself audited.

## 8. Loader plan (task 3)

Implemented and run: `load/load_clinpgx.py`. Steps and results [high]:

| Order | Step | Notes |
|---|---|---|
| 0 | `schema.sql` creates the empty release schema | psql, one transaction |
| 1 | register release, batch, sources | committed first so failures stay on record |
| 2 | genes, chemicals (+drug flag), conditions, variants (+gene links, synonyms) | by header name; Yes/No strict (an unexpected value aborts); xref strings split with a regex that does not split on commas inside `MeSH:D1(Abnormalities, Drug-Induced)` |
| 3 | PharmCAT allele definitions, allele function, diplotype->phenotype | 22 genes, 1,346 named alleles, 1,225 loci, 3,217 allele-locus cells |
| 4 | clinical annotations + 7 child tables, `clinical_variant_flat` | drug names matched case-insensitively (7,024/7,024); gene tokens split on `[;,]` |
| 5 | variant annotations (3 files -> 1 table), links, study parameters | drug lists split greedily against known names because names contain `", "`; 459 unresolved tokens are kept in `drugs_text` and reported |
| 6 | guidelines (JSON + PharmCAT union), recommendations, CPIC pairs, drug labels, pathways | |
| 7 | relationships (one direction), text-mined annotations, UKBB + All of Us frequencies | |
| 8 | post checks, `REFRESH MATERIALIZED VIEW annotation_search`, `ANALYZE`, hash 329 files, write checks, mark `validated`, optionally `activate` | |

Results of the run: 46 relations, 750,536 rows (incl. the 12,325-row search view); 25 recorded checks (no failures); examples: `clinicalVariants.tsv rows == summary_annotations rows` (5,192), no unresolved annotation gene/drug/rsID, every variant-annotation evidence pointer resolves (15,030/15,030), guideline evidence 437/438 (1 orphan tolerated and reported), labels 74/74. Not loaded on purpose: pathway nodes/interactions and images, ClinPGx guideline *text* beyond the HTML columns, DPWG phenotype tables (absent from the PharmCAT tree provided), VEP/Genebass data (PGxDB territory).

Known loader limits: unquoted `Generic Names`/`Trade Names` are stored raw (not split) because commas are ambiguous; condition names are matched by name (all 5,427 matched); study-type and biogeographic fields stay free text.

## 9. Size, time, cost (task 5)

Measured on this machine (12 cores, 15 GB RAM, NVMe, PostgreSQL 18.6 with default settings) [high]:

| Item | Value |
|---|---|
| Source files (extracted) | 119 MB (relationships 31 MB, pathways 21 MB, genes 11 MB) |
| Reference release, tables + indexes | **214 MB** (largest: relationship 38 MB, variant_synonym 30 MB, diplotype_phenotype 26 MB, gene 21 MB, variant_annotation 20 MB). Without `relationship` and `text_mined_annotation` about 165 MB |
| Whole database incl. prov, smp, audit (test rows) | 225 MB |
| Cluster directory with two releases, WAL and test data | 1.2 GB (not a sizing figure; WAL files dominate) |
| Load time | 8.4 to 15 s wall for the loader (variance from machine load); schema 1-2 s; verification < 1 s; an `ANALYZE` is included |
| RAM | loader RSS 431 MB; PostgreSQL ran with the default 128 MB `shared_buffers`; the hot query set (annotation_search, clinical_annotation*, chemical, gene) is a few tens of MB. A 2 GB VM is enough [med] |
| Growth | ~0.2 GB per retained release; four releases < 1 GB; `pg_dump -Fc` of one release is smaller (text-heavy) |
| Cost | no licence fees. Self-hosted: a laptop is enough. Managed PostgreSQL smallest tier (2 vCPU, 4 GB, 20 GB) roughly 50-100 USD/month [guess] |

**Sample genotypes.** PharmCAT needs 1,226 positions per sample [high]; a row in `genotype_call` is roughly 120-150 B with its PK and locus index [guess], so 10,000 samples ~ 12 M rows ~ 1.5-2 GB and 100,000 samples ~ 120 M rows ~ 15-20 GB (partition by project or hash on `run_id` beyond ~100 M rows [med]). Keep **only targeted calls in PostgreSQL**. Whole-exome/genome genotypes, gVCFs and joint-called matrices do not belong in a row store: write them as **Parquet** (ZSTD, sorted by chrom,pos, one file per chromosome per batch, partitioned by project), keep the VCF path + sha256 in `smp.vcf_file`, and query with DuckDB or PyArrow (both are installed here: DuckDB 1.5.6, pyarrow 21 [high]). Expect low single-digit bytes per genotype after compression and run-length of reference calls [guess]. Feed Parquet from the same VCF at ingestion, never by dual writes from the app.

## 10. Licence obligations for research use (task 5)

What the files say [high]: every ClinPGx folder carries `LICENSE.txt` = **Creative Commons Attribution-ShareAlike 4.0** (13 identical copies; the older `automated_annotations` copy names PharmGKB instead of ClinPGx, same terms). The All of Us frequency folder has **no** LICENSE file, only a README; treat it as ClinPGx-derived and check the All of Us data-use terms [med]. The text adds ClinPGx-specific wording: credit ClinPGx and link the licence and *indicate if changes were made*; do not suggest endorsement; "if you alter, amend, reuse or otherwise change ClinPGx data you agree that **if you distribute such product, all recipients shall first agree to be subject to this license** (proof available to ClinPGx)"; "**under no circumstances can ClinPGx data be sold for others' private or commercial use**"; read the ClinPGx Data Usage Policy (not accessible offline, so not summarised here).

Plain-language consequences:

| Situation | Obligation |
|---|---|
| Local copy on your own server, used in your own research | Attribution when you publish or show results. ShareAlike is not triggered by private use [med]. |
| Internal reports and dashboards | Put the attribution string on every page/report/export (it is in `prov.source.attribution_text` and frozen into `smp.report.attribution_text`). Say that data were restructured (changes made). |
| Giving collaborators or the public a **dump of your database, derived tables, supplementary files, or reports that contain ClinPGx text** | This is distributing adapted material: it must be under CC BY-SA 4.0, recipients must agree, keep the notices. Avoid by sharing IDs and URLs, or accept CC BY-SA for the artefact. |
| A **paid or commercial service** that includes ClinPGx content | The licence says ClinPGx data cannot be sold; get written confirmation from ClinPGx before going beyond free research use. [med; not legal advice] |
| Your own code (loader, UI) | Not covered by ClinPGx's licence; the **database content** is. Keep code and data in separate repos/artifacts so ShareAlike does not creep into code. [med] |
| PharmCAT definitions | PharmCAT is **MPL-2.0** [high, LICENSE file]: file-level copyleft; unmodified use is fine, modified PharmCAT files you distribute stay MPL. The data inside the JSON comes from ClinPGx/CPIC/PharmVar/DPWG with their own terms (CPIC data is usually CC0 [guess]; PharmVar terms unverified [guess]); confirm per file before redistribution. |
| Reports with ClinPGx sentences given to participants/clinicians | Same as "distribute": either cite IDs/URLs or license the report CC BY-SA. Mark as research use only. |

## 11. Risks, trade-offs, alternatives

| Choice | Alternative | Why this one |
|---|---|---|
| PostgreSQL | SQLite / DuckDB | The ref DB (214 MB) would fit SQLite, but RLS, roles, audit triggers and concurrent service writes need PostgreSQL. DuckDB is the right tool for the Parquet genotype side. |
| One schema per release | row-level SCD2 | Simple, reproducible, trivial rollback; costs disk per release and a copy on every refresh. SCD2 pays off only if you need "when did this row change" across many releases; `diff_releases.sql` answers it between any two. |
| Normalised child tables for lists | keep delimited text | Needed for joins and indexes; raw text is kept beside it, so parser mistakes are visible. |
| Union of ClinPGx bulk + PharmCAT for guidelines/alleles | ClinPGx only | ClinPGx bulk has no allele definitions and no phenotype->recommendation mapping. The PharmCAT files are the only source here; they must be refreshed with each PharmCAT release (version 3.4.0 in this tree). |
| Materialised view for search | views over joins | 12,325 rows; refreshed after each load; no concurrent refresh needed because releases are immutable. |
| No FK from `smp` into a release | FK | Releases are replaced; natural keys + frozen snapshot keep reports valid. |

Open items: test on PostgreSQL 16 and 17; lint with squawk; load-test `audit` with concurrent writers; define the real ingestion of PharmCAT JSON results into `gene_call`/`report_item` (belongs to piece 4); add a population-code map between UKBB and All of Us labels; decide DPWG phenotype source; legal review of the commercial scenario; confirm ClinPGx update cadence; inspect `static`-free PGxDB data if it is ever obtained.
