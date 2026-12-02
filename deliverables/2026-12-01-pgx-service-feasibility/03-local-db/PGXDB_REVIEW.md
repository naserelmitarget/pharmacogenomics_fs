# PGxDB code review and recommendation (task 4)

Date: 2026-12-01. Reviewed: `PGxDB/pgx-db/` (Django + PostgreSQL), the paper `paper/gkae1127.pdf` (Nucleic Acids Research 2024) and `links.txt`. Tags: `[high]` read in a file; `[med]` inferred; `[guess]` recollection or estimate.

Limits of this review: nothing was run (the data is not in the folder, see below). `static/` and `staticfiles/` were not opened; I only read their sizes and git file counts. A broad `grep -l` for the word "licen" that I ran over the repository root did recurse into those two folders (it printed file names only; no asset was opened or modified). I did **not** read `newrelic.ini` or `.env.example` contents (a read of them was blocked by the permission layer), so whether a New Relic key is committed is **unverified**; run a secret scanner (gitleaks/trufflehog) on the repository and its 2.5 GB history before using it.

## 1. What PGxDB is and what it models

PGxDB ("pgx-db.org") is a web resource that joins **drugs (DrugBank), protein targets (UniProt, AlphaFold), ATC classes, variant effect predictions (41 scores from dbNSFP/AlphaMissense/VEP), UK Biobank exome association statistics (Genebass) and ClinPGx/PharmGKB annotations** for ~6,500 drug-like molecules and ~2,970 genes. [high: paper, models]

| Area | Django models (596 lines in total) | Notes |
|---|---|---|
| Gene | `Gene(gene_id pk, genename, primary_transcript)` | 3 columns. No coordinates, no HGNC/Ensembl ids. |
| Drug | `Drug` (DrugBank id pk; ~25 columns: description, indication, moa, toxicity, half-life ... as `TextField`), ATC 5-level tables, `DrugGroup/Class/Subclass/Superclass/Parent/Category/Chembl/PubChem*` (one table per attribute), `DrugAtcAssociation`, `AdverseDrugReaction`, `SideEffect`, `PreCachedDrugNetwork` (JSON blobs as text) | DrugBank-centred; each classification is a table with a single text column; every FK is `on_delete=CASCADE`. |
| Protein / interaction | `Protein` (UniProt), `Structure`, `Interaction(drug, protein, actions, pubmed_ids text)` | `pubmed_ids` and `actions` as delimited text. |
| Disease | `Disease`, `DrugDiseaseStudy` | |
| Variant | `Variant(VariantMarker pk = Ensembl style chr_pos_ref/alt)`, `VepVariant` (45 float score columns), `GenebassVariant/GenebassPGx/GenebassVariantPGx`, `VariantPhenocode`, `DrugPhenocode`, **`Pharmgkb`** | the only ClinPGx content is one flat table of **variant-annotation (study-level) rows**: sentence, PMID, p-value text and numeric, study type, cases/controls, biogeographic group, direction, PD/PK term, metabolizer type, FK to Drug and Gene. |
| Chromosome | `Chromosome`, `VariantMapper` (Ensembl/UCSC/NCBI/RefSeq/GENCODE name map) | |

**What it does not model** (grep of models, views and build commands found nothing): clinical-annotation **level of evidence**, guideline annotations (CPIC/DPWG), drug-label annotations, **star alleles / haplotypes / allele function / diplotype->phenotype**, population allele frequencies from biobanks, pathways, data provenance or release versioning, sample or genotype data, audit. The paper text mentions "clinical guideline and drug label annotations", but no model or build command in this checkout stores them [high for the checkout; the live site may hold more]. The PharmGKB build reads a pre-processed `pharmgkb_variant_data.csv` from the Drive archive, not the raw ClinPGx bulk files, and the script that makes that CSV is not in the repository [high: `build_pharmgkb_variant.py` line 83].

## 2. Data and reproducibility

- The README says the data is a Google Drive archive; **it is not in the folder**, so the database cannot be rebuilt from this checkout [high]. 55 `build_*` management commands (5,593 lines) load it; orchestration is `scripts/run_many_builds.py` with most calls commented out and a `run_build_data_scripts.sh` that runs a single command; `order_of_builds_to_run.md` lists 10 build names [high]. Builds purge and re-insert (`Pharmgkb.objects.all().delete()` first), print "checkpoint" lines, and swallow exceptions into a log [high]. There is no release/version table, no checksum, no load log.
- Source versions are recorded only in the paper (DrugBank 5.1.12 "for academic users", ChEMBL 33, Ensembl release 112 / 2024-02-20) [high]. The ClinPGx part is whatever was in the CSV in 2024; the paper says ~5,200 clinical annotations [high], which is the same scale as the 5,192 in the 2026-11-05 bulk file; it may be a join of ClinPGx clinical and variant annotations, but the script that built the CSV is not in the repository, so this cannot be verified.

## 3. Reusable and not reusable

| Piece | Reuse? | Why |
|---|---|---|
| ATC hierarchy tables and drug-class idea | Maybe later | Useful if the service wants "drug class" browsing; ClinPGx chemicals already carry ATC ids (`chemical.atc_ids`), so the 5 ATC tables can be built from the WHO file without PGxDB code. |
| Variant key convention `chr_pos_ref/alt` | Idea only | Compatible with VCF; needs normalisation (left-align, split multi-allelic) which PGxDB does not document. |
| `VepVariant` 41-score table, Genebass tables | Optional side data | Not needed for a PGx report; large; separate licences; belongs in a columnar side store if ever used. |
| `Pharmgkb` flat table | No | ClinPGx raw files give the same content with proper ids (`variant_annotation`, `study_parameter`) and the clinical-annotation layer that ranks evidence. |
| Django app structure, templates, D3/DataTables front end | No for the DB; maybe for a UI | Heavy (see maintainability). A thin API on the lean schema is smaller. |
| REST API patterns (`restapi/`, DRF + drf-yasg) | Reference only | ~400 lines of views; trivial to reproduce. |
| Build scripts | No | Tied to the Drive CSV layout. |

## 4. Licence

| Item | Finding |
|---|---|
| Repository licence file | **None.** No `LICENSE`/`COPYING` at the repository root [high: directory listing]. The README is silent. |
| Declared licence | The paper's data-availability statement says the open-source code is under **Apache 2.0** (figshare 10.6084/m9.figshare.26538574 and GitHub) [high]. The article itself is CC BY 4.0 [high]. `conf/urls.py` line 35 declares `BSD License` in the swagger metadata, which contradicts the paper (probably a template leftover) [high]. Net: Apache 2.0 is the credible statement, but an unlicensed repository is legally "all rights reserved" until a LICENSE file is added; ask the authors or use the figshare copy for the licence text. [med] |
| Data licences | Aggregated from other resources, each with its own licence; the paper points to its Supplementary Table S6 (not in the folder, not read). DrugBank 5.1.12 "academic" release is non-commercial in my recollection [guess: CC BY-NC 4.0 for academic downloads]; ChEMBL is CC BY-SA 3.0 [guess]; ClinPGx is CC BY-SA 4.0 (section 5 of `DESIGN.md`) [high]. Because the Drive archive merges them, **a copy of the PGxDB database inherits the strictest term (non-commercial) and share-alike obligations** [med]. |
| Third-party assets | `static/` includes admin, bootstrap, d3, flowplayer, drf-yasg, libs (own licences, not reviewed). |

Consequence: using PGxDB *code* is allowed if the Apache-2.0 statement holds; using PGxDB *data* is not needed and not available here.

## 5. Maintainability and risk findings

Ordered by severity.

1. **Repository weight**: `static/` = 3.3 GB and `staticfiles/` = 3.1 GB, both **tracked in git** (11,903 + 11,990 files), `.git` = 2.5 GB, i.e. ~9 GB for a code base whose code is ~600 lines of models and ~5,600 lines of build scripts; also tracked: `nohup.out`, a Word lock file (`~$ile example .docx`), two `.docx` and one 5 MB `.pptx` [high]. `staticfiles/` is the `collectstatic` output duplicated from `static/`. Cloning needs gigabytes and bandwidth; history cannot be cleaned without a rewrite. 728 commits, last commit 2026-02-12, first 2023-11-22 [high].
2. **Dependency age and mismatch**: `Django==4.0.10` (Django 4.0 reached end of life in April 2023, no security fixes) [med from Django's release policy]; `psycopg2-binary==2.9.3` and `django-allauth==0.50.0` are 2022 releases [med]; `django-jsonapi` and `drf-yasg` unpinned and, in my recollection, little maintained [guess]; `pandas` unpinned. Python is stated three ways: README "3.8++", `Dockerfile` `python:3.10.4-slim-bullseye` (Debian 11, past regular support [med]), `.python-version`/`runtime.txt` 3.12.12 [high]. Django 4.0 officially supports Python 3.8-3.10, not 3.12, and `psycopg2-binary` 2.9.3 has no Python 3.12 wheel [med]; so the pinned set probably does not install on the Python it declares. Not tested.
3. **Security defaults** (`conf/settings.py`): `DEBUG = True`, `ALLOWED_HOSTS = ["*"]`, a hard-coded `django-insecure-...` fallback `SECRET_KEY`, default DB user `ljw303` [high]; `django-debug-toolbar` in requirements [high]. Do not deploy as is.
4. **New Relic**: `newrelic==9.1.0` is a runtime dependency, `newrelic.ini` and `.env.example` are tracked, and settings read `NEW_RELIC_LICENSE_KEY` from the environment [high]. Contents not read (see top): scan before reuse; a committed ini may carry an account key. Telemetry from a clinical-adjacent service to a third party would also need a data-protection review [med].
5. **Schema quality**: only about 10 explicit secondary indexes across the models (several more are commented out); all FKs `CASCADE` (deleting a Drug deletes its interactions, annotations, ATC links) [high]; floats for p-values, counts and frequencies; long text columns for lists (`actions`, `pubmed_ids`, `aliases`); a table per single-text-column attribute; `Variant.Gene_ID` default `"None"` string; no uniqueness constraints on natural keys; commented-out indexes in `GenebassPGx`/`GenebassVariant` [high]. Genebass tables are the volume driver (millions of rows [guess]) with no partitioning.
6. **Tests and docs**: every `tests.py` is a 60-byte stub; no CI file; docs live in Word/PowerPoint files and a ReadTheDocs site [high].
7. **Operational**: builds are manual, non-idempotent and partly commented out; no migrations for `build`; four migrations for `variant`; a 2.3k-line `drug/views.py` containing query logic; precomputed network JSON stored as text rows [high].

## 6. Comparison: reuse PGxDB vs lean schema from ClinPGx bulk

| Criterion | Reuse PGxDB code | Lean schema from ClinPGx bulk (this folder) |
|---|---|---|
| Data needed for the service (levels, guidelines, labels, star alleles, frequencies) | Missing from models; would have to be added | Present and loaded (46 relations) |
| Data availability | Drive archive, not in folder, builds unreproducible | Files in `work/clinpgx`, one command reproduces |
| Time to a working local DB | Weeks (rebuild environment, obtain data, extend models) [guess] | Done: 8-15 s load, 33 tests green |
| Provenance, versioning, refresh | None | Release schemas, sha256, checks, diff, rollback |
| Sample side, RLS, audit | None | Implemented and tested |
| Licence clarity | No LICENSE file; mixed data licences | One source licence (CC BY-SA 4.0) + MPL-2.0 for PharmCAT files |
| Dependencies | Django 4.0, 2022-era pins, Python mismatch | Python 3 + psycopg; PostgreSQL 16+ |
| Footprint | ~9 GB checkout | 214 MB database, 4 scripts |
| Extra capabilities | Drug-target, ATC browsing, VEP scores, Genebass, web UI, network views | None (can be added later as separate modules) |
| Team knowledge | Needs Django | SQL and Python |

## 7. Recommendation

**Do not build on PGxDB. Build and keep the lean PostgreSQL schema from the ClinPGx bulk files plus the PharmCAT bundle** (this folder). Reasons in order: (1) PGxDB lacks the very tables the service ranks on (level of evidence, guidelines, labels, star alleles); (2) its data cannot be reproduced from the repository; (3) the repository is a maintenance liability (9 GB of tracked assets, EOL Django, insecure defaults, unverified secrets); (4) the licence situation is unclear, while the lean path has one well-understood licence.

If drug-target or ATC browsing is wanted later: take only ideas and ATC from WHO/ClinPGx, or run PGxDB as an **isolated, read-only external reference** (the public site, or a container built from a clean clone without `static/`), never as the system of record. If code is ever copied, ask the authors for a LICENSE file in writing first, clone with `--depth 1` and a sparse checkout that excludes `static*`, rotate any key found by the secret scan, and pin a supported Python/Django.
