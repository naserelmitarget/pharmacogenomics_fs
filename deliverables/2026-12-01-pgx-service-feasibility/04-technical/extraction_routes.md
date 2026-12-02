# Getting data out of the PGx knowledge bases: three routes compared

Piece 4 of the PGx service feasibility study, 2026-12-01. Tags: [high] = verified here by a file or a live response; [med] = documented by a source I did not fully verify; [guess] = my estimate.
Licences are covered in detail by another agent. This file only notes the terms I came across.

## What was checked live (polite, single requests, research User-Agent, nothing larger than 5 MB)

| Host | Request | Result |
|---|---|---|
| www.clinpgx.org | `GET /robots.txt` (fetched twice by mistake) | `User-agent: * Allow: /`, `Content-Signal: search=yes, ai-train=no`. 36 named AI or crawler agents get `Disallow: /`, including `anthropic-ai`, `ClaudeBot` and `Claude-Web`. The sitemap is served by the API (`api.clinpgx.org/v1/site/sitemap.xml`). [high] |
| api.clinpgx.org | `GET /v1/data/gene?symbol=CYP2C19&view=min` | 200, 135 bytes, `{"data":[{"objCls":"Gene","id":"PA124",...}],"status":"success"}`. Headers: `cache-control: public, s-maxage=120, max-age=5` and `last-modified`, but **no ETag**. [high] |
| api.clinpgx.org (docs, WebFetch) | `/` | "please limit requests to 2 per second. Too frequent requests will result in a 429 response". "All data accessed through this API is subject to ClinPGx's Data Usage Policy". For non-trivial use, contact api@clinpgx.org. The API "may change at any time while we are developing it". [high] |
| api.cpicpgx.org | `GET /v1/gene?symbol=eq.CYP2C19&select=...` (plus robots.txt and one GET from the PoC) | 200: `[{"symbol":"CYP2C19","hgncid":"HGNC:2621",...,"version":463}]`. PostgREST, `content-range: 0-0/*`, `cache-control: no-cache`, **no ETag or Last-Modified**. Every row carries a `version` column, which can drive incremental sync. [high] |
| pgx-db.org | `GET /robots.txt` | 404 rendered as a **Django DEBUG page** that lists every URL pattern: `api/`, `rest-api/`, `swagger/`, `redoc/`, `serve_*_data_json_file/` and others. DEBUG=True in production is a security smell, and it also tells us the platform is fragile. [high] |
| pgx-db.org | `GET /swagger/` | 200, drf-yasg Swagger UI shell with a "Django Login" link. The schema is at `swagger<format>/`, which I did not fetch. [high] |
| pgx-db.org | `GET /rest-api/atc/description/N06AB/` | 200, `{"ATC description for N06AB":"Selective serotonin reuptake inhibitors"}`, `cache-control: private`, no validators, no auth needed. [high] |

Local evidence:
- ClinPGx bulk files: `ClinPGX/*.zip` total about 18 MB. Every unpacked folder in `work/clinpgx/` has `CREATED_2026-11-05.txt`, except `automated_annotations` (`CREATED_2025-07-05.txt`). Each folder also has `LICENSE.txt`: CC BY-SA 4.0 plus "Under no circumstances can ClinPGx data be sold for other's private or commercial use". [high]
- PGxDB source: `PGxDB/pgx-db/restapi/urls.py` has 15 REST routes. `README.md` points to a Google Drive data dump for self-hosting. The paper (`paper/gkae1127.pdf`) says the code is Apache-2.0 and the data inherit source licences, including DrugBank 5.1.12 for academic users. [high]

## Route comparison

| Criterion | (a) Bulk download | (b) Official API | (c) Crawling / scraping HTML |
|---|---|---|---|
| Completeness | **Full**. Every curated table in one consistent snapshot: ClinPGx 16 archives, CPIC `cpic_db_export.sql.gz`, PharmVar per-gene downloads [high for ClinPGx/CPIC; med for PharmVar] | Endpoint-shaped. ClinPGx has `data/*` objects; CPIC has every table through PostgREST; PGxDB has 15 narrow endpoints. Rebuilding a whole DB takes thousands of calls [high] | Only what the page renders. ClinPGx is a JS single-page app (WebFetch got just the title from `/page/dataUsagePolicy`), so the HTML holds almost no data without a headless browser [high] |
| Freshness | Snapshot. ClinPGx about monthly (`CREATED_` dates). CPIC releases follow guideline publication with no fixed cadence (cpic-data v1.61.0, 2026-10-26) [high] | Live. ClinPGx `last-modified` is today; CPIC rows carry `version` [high] | Live, same as the API |
| Effort | Low. Download, checksum, unzip, load. Schema is stable between releases but must be diffed [med] | Medium. Client, pagination, retry, cache, schema drift ("may change at any time") [high] | High. Headless browser, DOM parsing, constant repair [guess] |
| Fragility | Low. Columns change rarely, and a profile diff catches it [med] | Medium for ClinPGx (in development), low for CPIC (PostgREST maps the DB 1:1), high for PGxDB (DEBUG server, no versioning) [high] | Very high. Any front-end change breaks it [high] |
| Reproducibility | Best. Pin file checksum and `CREATED_` date in the provenance sidecar [high] | Needs a frozen cache plus request log. No ETags at ClinPGx or CPIC, so revalidation falls back to Last-Modified or TTL [high] | Poor |
| Terms seen | ClinPGx CC BY-SA 4.0 with no sale of data. CPIC: licensing pointed to ClinPGx [med]. PGxDB data inherit DrugBank academic terms [high] | ClinPGx: Data Usage Policy, 2 req/s, contact for heavy use. CPIC: none stated. PGxDB: none stated [high] | **ClinPGx robots.txt says `ai-train=no` and disallows Anthropic/Claude agents entirely.** Scraping by an AI agent is against the stated wishes [high] |
| Load on the provider | One download per release | Bounded if rate-limited and cached | Highest |

## Recommendation per source

| Source | Route | Why |
|---|---|---|
| ClinPGx (PharmGKB) annotations, DPWG and FDA-label annotations, allele frequencies | **(a) bulk**, refreshed monthly. Use **(b) API** only for small, targeted look-ups through `poc/polite_fetch.py` (≤1 req/s, cached) | The bulk files are complete, dated and licensed in-file. The API is "in development" and asks for contact before non-trivial use. **Never (c).** |
| CPIC | **(a) DB export** (`cpic_db_export.sql.gz` from GitHub releases) loaded into local PostgreSQL. **(b) PostgREST API** for a nightly change check on `version` columns | The dump reproduces exactly what the API serves, and the API is a thin, stable PostgREST layer |
| PharmCAT's internal definitions | **Neither**. Take them from the pinned PharmCAT release (`src/main/resources/.../definition/alleles/*_translation.json`, `version 2026-07-13-11-40`) | The service must interpret with the data shipped inside the PharmCAT version it runs. Mixing in a newer CPIC or PharmVar breaks the contract [high] |
| PharmVar | **(a) gene downloads** per release. The NLM Clinical Tables star-allele API works for single checks [med] | Allele definitions are small, and versioned downloads are the auditable form |
| PGxDB | **(b) API** for occasional context queries, or self-host from the published dump (README Google Drive link) for analysis. Not on the critical path | No versioned bulk release, DEBUG server, and DrugBank-derived content with academic-only terms |
| dbSNP, ClinVar, gnomAD | **(a) bulk** (NCBI FTP; gnomAD cloud buckets) | Public-domain (NCBI) or ODbL [med]. APIs are rate-limited and unnecessary at this scale |
| DGIdb, Open Targets | **(a) bulk** (TSV/Parquet) if needed at all | Context only |

## Proof-of-concept

`poc/polite_fetch.py` is standard library only. It does the following:
- sends a research User-Agent, with the contact taken from the `PGX_CONTACT` environment variable (never hard-coded)
- applies a per-host minimum interval of 1 s for ClinPGx and CPIC and 2 s for PGxDB
- caps a run at 10 requests
- checks robots.txt
- caches responses on disk with a TTL
- sends conditional GET with If-None-Match / If-Modified-Since
- backs off on 429/503 using Retry-After
- enforces a 5 MB body cap

Test results:
- `--selftest` passed all five checks against a local server: 429 retry, ETag 304, robots disallow, fresh cache, request budget.
- One live CPIC call returned 200 from the network. The repeat was served from cache with 0 network requests.

The PoC is not meant to be looped. Bulk needs go through route (a).
