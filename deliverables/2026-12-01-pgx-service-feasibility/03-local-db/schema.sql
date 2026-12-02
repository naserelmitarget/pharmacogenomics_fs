-- =====================================================================================
-- PGx research-service local database  --  PostgreSQL 16+ (proven on 18.6)
--
-- Layout
--   prov      provenance + release registry (shared, created once)
--   ref_<id>  one immutable schema PER reference release (ClinPGx + PharmCAT bundle). Created here.
--   ref       thin view layer that points at the ACTIVE release (prov.activate_release())
--   smp       sample side: subjects, samples, VCF registry, runs, calls, reports. Separate from ref.
--   audit     append-only, hash-chained audit trail
--
-- Usage (psql only, because of \if and :"var" interpolation):
--   psql -v ON_ERROR_STOP=1 -v ref_schema=ref_20261105 -f schema.sql  <dbname>
-- Re-running with an existing ref_schema fails on purpose (releases are immutable). Re-running with a
-- new ref_schema adds a new release and leaves global parts untouched (all IF NOT EXISTS).
--
-- Conventions: snake_case; ClinPGx accessions (PA123..) are text PKs; ClinPGx numeric annotation ids are bigint;
-- timestamptz only; text + CHECK instead of enum; every FK column is indexed (or leads an index);
-- ON DELETE RESTRICT everywhere except pure children (cascade) inside a release schema.
-- =====================================================================================
\if :{?ref_schema}
\else
  \set ref_schema ref_20261105
\endif

-- ---------- roles (NOLOGIN groups; login roles are granted these by ops) ---------------------------
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pgx_loader')  THEN CREATE ROLE pgx_loader  NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pgx_reader')  THEN CREATE ROLE pgx_reader  NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pgx_service') THEN CREATE ROLE pgx_service NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pgx_auditor') THEN CREATE ROLE pgx_auditor NOLOGIN; END IF;
END $$;

-- =====================================================================================
-- PART 1  PROVENANCE AND RELEASE REGISTRY
-- =====================================================================================
CREATE SCHEMA IF NOT EXISTS prov;
CREATE SCHEMA IF NOT EXISTS ref;
CREATE SCHEMA IF NOT EXISTS smp;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS prov.source (
  source_id        smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code             text NOT NULL UNIQUE,                       -- clinpgx_bulk, pharmcat_bundle, ...
  name             text NOT NULL,
  url              text,
  licence_spdx     text NOT NULL,                              -- e.g. CC-BY-SA-4.0, MPL-2.0
  licence_url      text,
  attribution_text text NOT NULL,                              -- exact credit line to print in reports/exports
  share_alike      boolean NOT NULL DEFAULT false,             -- ShareAlike obligation on derivatives you distribute
  usage_policy_url text,
  notes            text
);

CREATE TABLE IF NOT EXISTS prov.reference_release (
  release_id    int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  schema_name   text NOT NULL UNIQUE CHECK (schema_name ~ '^ref_[a-z0-9_]+$'),
  label         text NOT NULL,                                  -- human label, e.g. 'ClinPGx 2026-11-05'
  status        text NOT NULL DEFAULT 'building'
                CHECK (status IN ('building','validated','active','retired','failed')),
  created_at    timestamptz NOT NULL DEFAULT now(),
  validated_at  timestamptz,
  activated_at  timestamptz,
  retired_at    timestamptz,
  notes         text
);
CREATE UNIQUE INDEX IF NOT EXISTS reference_release_one_active ON prov.reference_release ((true)) WHERE status = 'active';

CREATE TABLE IF NOT EXISTS prov.load_batch (
  batch_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  release_id     int NOT NULL REFERENCES prov.reference_release ON DELETE RESTRICT,
  started_at     timestamptz NOT NULL DEFAULT now(),
  finished_at    timestamptz,
  status         text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed')),
  loader_name    text NOT NULL,
  loader_version text NOT NULL,                                 -- git sha or semver of load/ scripts
  host           text,
  command_line   text,
  row_counts     jsonb,                                         -- {table: rows}
  notes          text
);
CREATE INDEX IF NOT EXISTS load_batch_release_idx ON prov.load_batch (release_id);

CREATE TABLE IF NOT EXISTS prov.source_file (
  source_file_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  batch_id       bigint NOT NULL REFERENCES prov.load_batch ON DELETE RESTRICT,
  source_id      smallint NOT NULL REFERENCES prov.source ON DELETE RESTRICT,
  relative_path  text NOT NULL,
  sha256         char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  size_bytes     bigint NOT NULL CHECK (size_bytes >= 0),
  row_count      bigint,
  source_created date,                                          -- from CREATED_yyyy-mm-dd.txt / file metadata
  source_version text,                                          -- e.g. definition version, 'v7'
  loaded_into    text[] NOT NULL DEFAULT '{}',                  -- reference tables fed by this file
  UNIQUE (batch_id, relative_path)
);
CREATE INDEX IF NOT EXISTS source_file_source_idx ON prov.source_file (source_id);
CREATE INDEX IF NOT EXISTS source_file_sha_idx ON prov.source_file (sha256);   -- "was this exact file loaded before?"

CREATE TABLE IF NOT EXISTS prov.load_check (
  check_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  batch_id   bigint NOT NULL REFERENCES prov.load_batch ON DELETE RESTRICT,
  check_name text NOT NULL,
  passed     boolean NOT NULL,
  expected   text,
  observed   text,
  checked_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS load_check_batch_idx ON prov.load_check (batch_id);

-- Atomically point schema "ref" (views + the query function) at a validated release and retire the previous one.
CREATE OR REPLACE FUNCTION prov.activate_release(p_release_id int) RETURNS void
LANGUAGE plpgsql AS $fn$
DECLARE
  s text;
  r record;
BEGIN
  SELECT schema_name INTO STRICT s FROM prov.reference_release
   WHERE release_id = p_release_id AND status IN ('validated','active','retired') FOR UPDATE;   -- 'retired' allowed = rollback

  FOR r IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'ref' AND c.relkind = 'v' LOOP
    EXECUTE format('DROP VIEW ref.%I', r.relname);
  END LOOP;
  FOR r IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = s AND c.relkind IN ('r','m') LOOP
    EXECUTE format('CREATE VIEW ref.%I AS SELECT * FROM %I.%I', r.relname, s, r.relname);
  END LOOP;
  EXECUTE 'DROP FUNCTION IF EXISTS ref.find_annotations(text[], text[], int[], text[], text[], text)';
  EXECUTE format($q$CREATE FUNCTION ref.find_annotations(
        p_rsids text[] DEFAULT '{}', p_chroms text[] DEFAULT '{}', p_positions int[] DEFAULT '{}',
        p_genes text[] DEFAULT '{}', p_alleles text[] DEFAULT '{}', p_max_level text DEFAULT '4')
      RETURNS SETOF %1$I.annotation_hit LANGUAGE sql STABLE AS
      $b$ SELECT * FROM %1$I.find_annotations(p_rsids, p_chroms, p_positions, p_genes, p_alleles, p_max_level) $b$$q$, s);
  EXECUTE 'GRANT USAGE ON SCHEMA ref TO pgx_reader';
  EXECUTE 'GRANT SELECT ON ALL TABLES IN SCHEMA ref TO pgx_reader';
  EXECUTE 'GRANT EXECUTE ON FUNCTION ref.find_annotations(text[], text[], int[], text[], text[], text) TO pgx_reader';

  UPDATE prov.reference_release SET status = 'retired', retired_at = now() WHERE status = 'active' AND release_id <> p_release_id;
  UPDATE prov.reference_release SET status = 'active', activated_at = coalesce(activated_at, now()) WHERE release_id = p_release_id;
END $fn$;

-- =====================================================================================
-- PART 2  AUDIT (append-only, hash-chained)
-- =====================================================================================
CREATE TABLE IF NOT EXISTS audit.event (
  event_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  occurred_at   timestamptz NOT NULL DEFAULT clock_timestamp(),
  actor         text NOT NULL,                                  -- session_user (the DB login)
  actor_role    text,                                           -- application role, from pgx.app_role
  app_user      text,                                           -- end user behind the app, from pgx.app_user
  action        text NOT NULL CHECK (action IN ('INSERT','UPDATE','DELETE','TRUNCATE','READ','EXPORT','GENERATE_REPORT','BREAK_GLASS')),
  table_schema  text,
  table_name    text,
  project_id    bigint,
  row_key       jsonb,
  old_values    jsonb,
  new_values    jsonb,
  reason        text,                                           -- pgx.reason; mandatory for BREAK_GLASS (see check)
  request_id    text,                                           -- pgx.request_id
  source_system text,                                           -- pgx.source_system
  prev_hash     bytea,
  row_hash      bytea NOT NULL,
  CONSTRAINT break_glass_needs_reason CHECK (action <> 'BREAK_GLASS' OR reason IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS audit_event_time_idx   ON audit.event (occurred_at);
CREATE INDEX IF NOT EXISTS audit_event_table_idx  ON audit.event (table_schema, table_name, occurred_at);
CREATE INDEX IF NOT EXISTS audit_event_project_idx ON audit.event (project_id, occurred_at);

CREATE OR REPLACE FUNCTION audit.compute_hash(p_prev bytea, e audit.event) RETURNS bytea
LANGUAGE sql IMMUTABLE AS $$
  SELECT sha256(coalesce(p_prev, '\x'::bytea) || convert_to(concat_ws('|',
      e.event_id, (extract(epoch FROM e.occurred_at))::numeric(20,6)::text, e.actor, e.actor_role, e.app_user,
      e.action, e.table_schema, e.table_name, e.project_id, e.row_key::text, e.old_values::text, e.new_values::text,
      e.reason, e.request_id, e.source_system), 'UTF8'))
$$;

-- Chain link. A global advisory lock serialises writers so the chain is linear (cost: audited writes are serial).
CREATE OR REPLACE FUNCTION audit.chain_link() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, audit AS $$
BEGIN
  PERFORM pg_advisory_xact_lock(hashtext('audit.event.chain'));
  SELECT row_hash INTO NEW.prev_hash FROM audit.event ORDER BY event_id DESC LIMIT 1;
  NEW.row_hash := audit.compute_hash(NEW.prev_hash, NEW);
  RETURN NEW;
END $$;

DROP TRIGGER IF EXISTS event_chain ON audit.event;
CREATE TRIGGER event_chain BEFORE INSERT ON audit.event FOR EACH ROW EXECUTE FUNCTION audit.chain_link();

CREATE OR REPLACE FUNCTION audit.deny_change() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'audit.event is append-only (% denied)', TG_OP; END $$;
DROP TRIGGER IF EXISTS event_no_update ON audit.event;
CREATE TRIGGER event_no_update BEFORE UPDATE OR DELETE ON audit.event FOR EACH ROW EXECUTE FUNCTION audit.deny_change();
DROP TRIGGER IF EXISTS event_no_truncate ON audit.event;
CREATE TRIGGER event_no_truncate BEFORE TRUNCATE ON audit.event FOR EACH STATEMENT EXECUTE FUNCTION audit.deny_change();

-- Write one event (used by triggers and by the app for READ / EXPORT / GENERATE_REPORT / BREAK_GLASS).
CREATE OR REPLACE FUNCTION audit.log_event(p_action text, p_schema text, p_table text, p_project bigint,
                                           p_row_key jsonb, p_old jsonb, p_new jsonb) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, audit AS $$
BEGIN
  -- Lock BEFORE the identity value is drawn, so event_id order == chain order. Audited writes should run at READ COMMITTED
  -- (the chain_link trigger must see the previous, already committed, event).
  PERFORM pg_advisory_xact_lock(hashtext('audit.event.chain'));
  INSERT INTO audit.event (actor, actor_role, app_user, action, table_schema, table_name, project_id,
                           row_key, old_values, new_values, reason, request_id, source_system, row_hash)
  VALUES (session_user, nullif(current_setting('pgx.app_role', true), ''), nullif(current_setting('pgx.app_user', true), ''),
          p_action, p_schema, p_table, p_project, p_row_key, p_old, p_new,
          nullif(current_setting('pgx.reason', true), ''), nullif(current_setting('pgx.request_id', true), ''),
          nullif(current_setting('pgx.source_system', true), ''), '\x00'::bytea);   -- real hash is set by trigger chain_link
END $$;

-- Row-change trigger. TG_ARGV = primary-key column names for row_key.
CREATE OR REPLACE FUNCTION audit.log_row_change() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, audit AS $$
DECLARE
  o jsonb := CASE WHEN TG_OP IN ('UPDATE','DELETE') THEN to_jsonb(OLD) END;
  n jsonb := CASE WHEN TG_OP IN ('INSERT','UPDATE') THEN to_jsonb(NEW) END;
  src jsonb := coalesce(n, o);
  k jsonb;
BEGIN
  SELECT jsonb_object_agg(a, src -> a) INTO k FROM unnest(TG_ARGV) AS a;
  PERFORM audit.log_event(TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME, (src ->> 'project_id')::bigint, k, o, n);
  RETURN NULL;
END $$;

-- Returns NULL when the chain is intact, else the first event_id whose hash or link is wrong.
CREATE OR REPLACE FUNCTION audit.verify_chain() RETURNS bigint
LANGUAGE plpgsql STABLE AS $$
DECLARE e audit.event; prev bytea := NULL;
BEGIN
  FOR e IN SELECT * FROM audit.event ORDER BY event_id LOOP
    IF e.prev_hash IS DISTINCT FROM prev OR e.row_hash <> audit.compute_hash(e.prev_hash, e) THEN RETURN e.event_id; END IF;
    prev := e.row_hash;
  END LOOP;
  RETURN NULL;
END $$;

REVOKE ALL ON audit.event FROM PUBLIC;
GRANT USAGE ON SCHEMA audit TO pgx_auditor, pgx_service;
GRANT SELECT ON audit.event TO pgx_auditor;
GRANT EXECUTE ON FUNCTION audit.log_event(text,text,text,bigint,jsonb,jsonb,jsonb) TO pgx_service;
GRANT EXECUTE ON FUNCTION audit.verify_chain() TO pgx_auditor;

-- =====================================================================================
-- PART 3  SAMPLE SIDE (research use; may hold human-subject data)  --  schema smp
-- Every table carries project_id (the tenant boundary); parents are unique on (project_id, id) and children
-- reference the pair, so a cross-project link cannot exist. RLS is ENABLED and FORCED and fails closed:
-- set  SET LOCAL pgx.project_id = '<n>'  inside each transaction (pooler-safe). No setting => zero rows.
-- Reference data is NOT referenced by FK from here (release schemas are replaced over time); a run/report
-- stores ref_release_id (FK to prov) plus natural keys and a frozen snapshot of what was shown.
-- Column classification is in COMMENT ON COLUMN (direct | quasi | clinical | technical | none).
-- =====================================================================================
CREATE OR REPLACE FUNCTION smp.current_project() RETURNS bigint
LANGUAGE sql STABLE AS $$ SELECT nullif(current_setting('pgx.project_id', true), '')::bigint $$;

CREATE TABLE IF NOT EXISTS smp.project (
  project_id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code                text NOT NULL UNIQUE CHECK (length(code) BETWEEN 2 AND 64),
  title               text NOT NULL,
  human_subject_data  boolean NOT NULL DEFAULT true,
  ethics_approval_ref text,                                      -- IRB/REC protocol number
  consent_scope       text,                                      -- what participants agreed to
  data_use_limitations text,                                     -- e.g. 'no re-identification; no commercial use'
  retention_until     date,
  created_at          timestamptz NOT NULL DEFAULT now(),
  closed_at           timestamptz,
  CONSTRAINT human_subject_needs_ethics CHECK (NOT human_subject_data OR ethics_approval_ref IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS smp.subject (
  subject_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  project_id       bigint NOT NULL REFERENCES smp.project ON DELETE RESTRICT,
  pseudonym        text NOT NULL CHECK (length(pseudonym) BETWEEN 4 AND 64),   -- random; key to real identity lives OUTSIDE this database
  sex_at_birth     text CHECK (sex_at_birth IN ('female','male','intersex','unknown')),
  ancestry_group   text,                                         -- self-reported or inferred; used only for frequency context
  consent_status   text NOT NULL DEFAULT 'consented' CHECK (consent_status IN ('consented','withdrawn','restricted')),
  consent_changed_at timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, subject_id),
  UNIQUE (project_id, pseudonym)
);
COMMENT ON COLUMN smp.subject.pseudonym IS 'class: quasi-identifier (pseudonymous key; re-identification key held outside the DB)';
COMMENT ON COLUMN smp.subject.sex_at_birth IS 'class: quasi-identifier / clinical';
COMMENT ON COLUMN smp.subject.ancestry_group IS 'class: quasi-identifier / sensitive (ethnic origin is special-category data in GDPR)';

CREATE TABLE IF NOT EXISTS smp.sample (
  sample_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  project_id     bigint NOT NULL,
  subject_id     bigint NOT NULL,
  sample_label   text NOT NULL,                                  -- lab id; must NOT embed names / MRNs
  assay          text NOT NULL CHECK (assay IN ('WES','WGS','panel','array')),
  genome_build   text NOT NULL CHECK (genome_build IN ('GRCh37','GRCh38')),
  sequencer      text,
  capture_kit    text,
  mean_coverage  numeric(7,2) CHECK (mean_coverage >= 0),
  collected_year smallint CHECK (collected_year BETWEEN 1990 AND 2100),   -- year only: dates are quasi-identifiers
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, sample_id),
  UNIQUE (project_id, sample_label),
  FOREIGN KEY (project_id, subject_id) REFERENCES smp.subject (project_id, subject_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS sample_subject_idx ON smp.sample (project_id, subject_id);
COMMENT ON TABLE smp.sample IS 'class: genomic sample metadata (indirectly identifying)';

CREATE TABLE IF NOT EXISTS smp.vcf_file (
  vcf_id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  project_id     bigint NOT NULL,
  sample_id      bigint NOT NULL,
  storage_uri    text NOT NULL,                                  -- object store / path; the VCF itself stays outside the DB
  sha256         char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  size_bytes     bigint NOT NULL CHECK (size_bytes > 0),
  caller         text,                                           -- e.g. GATK HaplotypeCaller / DeepVariant
  caller_version text,
  genome_build   text NOT NULL CHECK (genome_build IN ('GRCh37','GRCh38')),
  imported_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, vcf_id),
  UNIQUE (project_id, sha256),
  FOREIGN KEY (project_id, sample_id) REFERENCES smp.sample (project_id, sample_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS vcf_file_sample_idx ON smp.vcf_file (project_id, sample_id);

CREATE TABLE IF NOT EXISTS smp.pipeline_run (
  run_id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  project_id       bigint NOT NULL,
  sample_id        bigint NOT NULL,
  vcf_id           bigint NOT NULL,
  tool_name        text NOT NULL,                                -- 'PharmCAT'
  tool_version     text NOT NULL,
  container_digest text,
  code_git_sha     text,
  params           jsonb NOT NULL DEFAULT '{}',
  ref_release_id   int NOT NULL REFERENCES prov.reference_release ON DELETE RESTRICT,   -- reference DB used for annotation
  started_at       timestamptz NOT NULL DEFAULT now(),
  finished_at      timestamptz,
  status           text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed')),
  output_uri       text,
  output_sha256    char(64) CHECK (output_sha256 ~ '^[0-9a-f]{64}$'),
  UNIQUE (project_id, run_id),
  UNIQUE (project_id, run_id, sample_id, ref_release_id),        -- lets a report prove it matches the run's sample AND reference release
  FOREIGN KEY (project_id, sample_id) REFERENCES smp.sample (project_id, sample_id) ON DELETE RESTRICT,
  FOREIGN KEY (project_id, vcf_id)    REFERENCES smp.vcf_file (project_id, vcf_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS pipeline_run_sample_idx  ON smp.pipeline_run (project_id, sample_id);
CREATE INDEX IF NOT EXISTS pipeline_run_vcf_idx     ON smp.pipeline_run (project_id, vcf_id);
CREATE INDEX IF NOT EXISTS pipeline_run_release_idx ON smp.pipeline_run (ref_release_id);

-- Targeted PGx positions only (PharmCAT ~1-2k positions/sample). Whole-genome genotypes live in Parquet, not here.
CREATE TABLE IF NOT EXISTS smp.genotype_call (
  project_id  bigint NOT NULL,
  run_id      bigint NOT NULL,
  chrom       text NOT NULL,
  pos         integer NOT NULL CHECK (pos > 0),
  ref         text NOT NULL,
  alt         text NOT NULL,
  gt          text NOT NULL,                                     -- as in the VCF, e.g. 0/1, 1|1, ./.
  phased      boolean NOT NULL DEFAULT false,
  rsid        text,
  dp          integer CHECK (dp >= 0),
  gq          smallint CHECK (gq >= 0),
  filter      text,
  PRIMARY KEY (project_id, run_id, chrom, pos, ref, alt),
  FOREIGN KEY (project_id, run_id) REFERENCES smp.pipeline_run (project_id, run_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS genotype_call_locus_idx ON smp.genotype_call (project_id, chrom, pos);   -- "who carries X" (cohort queries)
COMMENT ON TABLE smp.genotype_call IS 'class: genetic data - direct-identifying in aggregate; immutable once written (no UPDATE/DELETE grant)';

CREATE TABLE IF NOT EXISTS smp.gene_call (
  project_id         bigint NOT NULL,
  run_id             bigint NOT NULL,
  gene_symbol        text NOT NULL,
  guideline_source   text NOT NULL CHECK (guideline_source IN ('CPIC','DPWG','FDA','none')),
  call_status        text NOT NULL CHECK (call_status IN ('called','partial','not_called')),
  diplotype          text,
  phenotype          text,
  activity_score     text,
  lookup_key         text,
  missing_positions  integer NOT NULL DEFAULT 0 CHECK (missing_positions >= 0),
  notes              text,
  PRIMARY KEY (project_id, run_id, gene_symbol, guideline_source),
  FOREIGN KEY (project_id, run_id) REFERENCES smp.pipeline_run (project_id, run_id) ON DELETE RESTRICT,
  CONSTRAINT called_has_diplotype CHECK (call_status = 'not_called' OR diplotype IS NOT NULL)
);
COMMENT ON TABLE smp.gene_call IS 'class: clinical (genetic result)';

CREATE TABLE IF NOT EXISTS smp.report (
  report_id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id       bigint NOT NULL,
  sample_id        bigint NOT NULL,
  run_id           bigint NOT NULL,
  ref_release_id   int NOT NULL REFERENCES prov.reference_release ON DELETE RESTRICT,
  report_version   int NOT NULL DEFAULT 1 CHECK (report_version > 0),
  status           text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','final','superseded','withdrawn')),
  supersedes_report_id uuid,
  intended_use     text NOT NULL DEFAULT 'research use only - not for clinical decision making',
  template_version text NOT NULL,
  attribution_text text NOT NULL,                                -- frozen copy of prov.source.attribution_text values shown
  generated_by     text NOT NULL,
  generated_at     timestamptz NOT NULL DEFAULT now(),
  reviewed_by      text,
  reviewed_at      timestamptz,
  file_uri         text,
  file_sha256      char(64) CHECK (file_sha256 ~ '^[0-9a-f]{64}$'),
  UNIQUE (project_id, report_id),
  FOREIGN KEY (project_id, sample_id) REFERENCES smp.sample (project_id, sample_id) ON DELETE RESTRICT,
  FOREIGN KEY (project_id, run_id, sample_id, ref_release_id) REFERENCES smp.pipeline_run (project_id, run_id, sample_id, ref_release_id) ON DELETE RESTRICT,
  FOREIGN KEY (project_id, supersedes_report_id) REFERENCES smp.report (project_id, report_id) ON DELETE RESTRICT,
  CONSTRAINT final_needs_review CHECK (status NOT IN ('final') OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS report_one_final_per_run ON smp.report (project_id, run_id) WHERE status = 'final';
CREATE INDEX IF NOT EXISTS report_sample_idx  ON smp.report (project_id, sample_id);
CREATE INDEX IF NOT EXISTS report_run_idx     ON smp.report (project_id, run_id);
CREATE INDEX IF NOT EXISTS report_release_idx ON smp.report (ref_release_id);
CREATE INDEX IF NOT EXISTS report_supersedes_idx ON smp.report (project_id, supersedes_report_id);

CREATE TABLE IF NOT EXISTS smp.report_item (
  project_id            bigint NOT NULL,
  report_id             uuid NOT NULL,
  item_no               int NOT NULL CHECK (item_no > 0),
  gene_symbol           text,
  diplotype             text,
  phenotype             text,
  chemical_id           text,                                    -- ClinPGx accession (natural key, no FK across releases)
  chemical_name         text NOT NULL,
  guideline_source      text,
  recommendation_text   text,
  clinical_annotation_id bigint,
  evidence_level        text CHECK (evidence_level IN ('1A','1B','2A','2B','3','4')),
  evidence_score        numeric(7,3),
  rank_no               int,
  snapshot              jsonb NOT NULL,                          -- exact ClinPGx/PharmCAT content rendered (self-contained report)
  PRIMARY KEY (project_id, report_id, item_no),
  FOREIGN KEY (project_id, report_id) REFERENCES smp.report (project_id, report_id) ON DELETE RESTRICT
);

-- Row-level security (tenant = project), fail closed, forced for the owner as well.
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['project','subject','sample','vcf_file','pipeline_run','genotype_call','gene_call','report','report_item'] LOOP
    EXECUTE format('ALTER TABLE smp.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE smp.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON smp.%I', t);
    EXECUTE format('CREATE POLICY tenant_isolation ON smp.%I USING (project_id = smp.current_project()) WITH CHECK (project_id = smp.current_project())', t);
  END LOOP;
END $$;

-- Audit triggers on control/result tables. genotype_call is immutable instead (no UPDATE/DELETE grant; bulk-loaded).
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT * FROM (VALUES ('project','project_id'),('subject','subject_id'),('sample','sample_id'),('vcf_file','vcf_id'),
                                 ('pipeline_run','run_id'),('report','report_id'),('report_item','report_id,item_no')) v(t,k) LOOP
    EXECUTE format('DROP TRIGGER IF EXISTS audit_row ON smp.%I', r.t);
    EXECUTE format('CREATE TRIGGER audit_row AFTER INSERT OR UPDATE OR DELETE ON smp.%I FOR EACH ROW EXECUTE FUNCTION audit.log_row_change(%s)',
                   r.t, (SELECT string_agg(quote_literal(x), ',') FROM unnest(string_to_array('project_id,' || r.k, ',')) x));
  END LOOP;
END $$;

GRANT USAGE ON SCHEMA smp TO pgx_service;
GRANT SELECT, INSERT, UPDATE ON smp.project, smp.subject, smp.sample, smp.vcf_file, smp.pipeline_run, smp.report TO pgx_service;
GRANT SELECT, INSERT ON smp.genotype_call, smp.gene_call, smp.report_item TO pgx_service;   -- immutable once written
GRANT EXECUTE ON FUNCTION smp.current_project() TO pgx_service;
GRANT USAGE ON SCHEMA prov TO pgx_service, pgx_reader;
GRANT SELECT ON prov.reference_release, prov.source TO pgx_service, pgx_reader;

-- =====================================================================================
-- PART 4  REFERENCE RELEASE (everything below is created inside schema :ref_schema)
-- =====================================================================================
BEGIN;
CREATE SCHEMA :"ref_schema";
SET LOCAL search_path = :"ref_schema", public;

-- ---- 4.1 genes, chemicals, conditions, variants --------------------------------------------------------
CREATE TABLE gene (
  gene_id                 text PRIMARY KEY CHECK (gene_id ~ '^PA[0-9]+$'),
  symbol                  text NOT NULL UNIQUE,
  name                    text,
  hgnc_ids                text[] NOT NULL DEFAULT '{}',          -- usually 1; 7 genes carry 2 ids in the file
  ncbi_gene_ids           bigint[] NOT NULL DEFAULT '{}',
  ensembl_ids             text[] NOT NULL DEFAULT '{}',          -- up to 7 per entry (HLA region)
  alt_symbols             text[] NOT NULL DEFAULT '{}',          -- file delimiter ", "
  alt_names_raw           text,                                  -- names may themselves contain commas -> kept raw
  is_vip                  boolean NOT NULL,
  has_variant_annotation  boolean NOT NULL,
  has_cpic_guideline      boolean NOT NULL,
  chromosome              text CHECK (chromosome ~ '^chr([0-9]{1,2}|X|Y|M|MT)$'),
  grch37_start            integer, grch37_stop integer,
  grch38_start            integer, grch38_stop integer,
  xrefs                   jsonb NOT NULL DEFAULT '{}',           -- {"UniProtKB":["P04217"], ...}
  CHECK (grch38_start IS NULL OR grch38_stop IS NULL OR grch38_start <= grch38_stop),
  CHECK (array_to_string(hgnc_ids, ',') ~ '^(HGNC:[0-9]+(,HGNC:[0-9]+)*)?$')
);
CREATE INDEX gene_hgnc_idx    ON gene USING gin (hgnc_ids);
CREATE INDEX gene_ensembl_idx ON gene USING gin (ensembl_ids);
CREATE INDEX gene_locus_idx   ON gene (chromosome, grch38_start, grch38_stop) WHERE grch38_start IS NOT NULL;   -- position -> gene
CREATE INDEX gene_annotated_idx ON gene (symbol) WHERE has_variant_annotation OR has_cpic_guideline;           -- hot subset (~2k of 25k)

CREATE TABLE chemical (
  chemical_id        text PRIMARY KEY CHECK (chemical_id ~ '^PA[0-9]+$'),
  name               text NOT NULL,
  name_lower         text GENERATED ALWAYS AS (lower(name)) STORED,
  types              text[] NOT NULL,                            -- Drug, Metabolite, Ion, Drug Class, Prodrug, ...
  is_drug            boolean NOT NULL,                           -- member of drugs.tsv (Drug / Drug Class / Prodrug)
  generic_names_raw  text,
  trade_names_raw    text,
  brand_mixtures_raw text,
  smiles             text,
  inchi              text,
  xrefs              jsonb NOT NULL DEFAULT '{}',
  external_vocab     jsonb NOT NULL DEFAULT '{}',
  rxnorm_ids         text[] NOT NULL DEFAULT '{}',
  atc_ids            text[] NOT NULL DEFAULT '{}',
  pubchem_cids       text[] NOT NULL DEFAULT '{}',
  has_dosing_guideline boolean,
  dosing_guideline_sources text,
  clinical_annotation_count integer, variant_annotation_count integer, pathway_count integer, vip_count integer,
  top_clinical_annotation_level text, top_fda_label_testing_level text, top_any_label_testing_level text,
  label_has_dosing_info boolean, top_cpic_pair_level text, fda_label_has_prescribing_info boolean,
  in_fda_pgx_association_sections text,
  UNIQUE (name_lower)
);
CREATE INDEX chemical_atc_idx ON chemical USING gin (atc_ids);
CREATE INDEX chemical_rxnorm_idx ON chemical USING gin (rxnorm_ids);
CREATE INDEX chemical_drug_idx ON chemical (name_lower) WHERE is_drug;

CREATE TABLE condition (                                       -- ClinPGx "phenotype" = disease/condition term
  condition_id   text PRIMARY KEY CHECK (condition_id ~ '^PA[0-9]+$'),
  name           text NOT NULL,
  name_lower     text GENERATED ALWAYS AS (lower(name)) STORED,
  alt_names_raw  text,
  xrefs          jsonb NOT NULL DEFAULT '{}',
  external_vocab jsonb NOT NULL DEFAULT '{}'                   -- MeSH, SnoMedCT, UMLS, MedDRA, HP, MONDO ...
);
CREATE INDEX condition_name_idx ON condition (name_lower);

CREATE TABLE variant (                                         -- dbSNP-registered variants annotated by ClinPGx
  variant_id     text PRIMARY KEY CHECK (variant_id ~ '^PA[0-9]+$'),
  rsid           text NOT NULL UNIQUE CHECK (rsid ~ '^rs[0-9]+$'),
  location_raw   text,                                         -- NC_000009.12:96023994 or NC_..:100_101
  refseq_acc     text,
  chrom          text CHECK (chrom ~ '^chr([0-9]{1,2}|X|Y|M)$'),
  pos_start      integer CHECK (pos_start > 0),
  pos_end        integer,
  genome_build   text CHECK (genome_build IN ('GRCh38','GRCh37','unknown')),
  variant_annotation_count integer, clinical_annotation_count integer, level12_clinical_annotation_count integer,
  guideline_annotation_count integer, label_annotation_count integer,
  CHECK (pos_end IS NULL OR pos_end >= pos_start)
);
CREATE INDEX variant_locus_idx ON variant (chrom, pos_start) INCLUDE (pos_end);   -- position -> rsID

CREATE TABLE variant_gene (
  variant_id text NOT NULL REFERENCES variant ON DELETE CASCADE,
  gene_id    text NOT NULL REFERENCES gene ON DELETE RESTRICT,
  PRIMARY KEY (variant_id, gene_id)
);
CREATE INDEX variant_gene_gene_idx ON variant_gene (gene_id);

CREATE TABLE variant_synonym (                                 -- retired rsIDs, HGVS names, other names
  variant_id text NOT NULL REFERENCES variant ON DELETE CASCADE,
  synonym    text NOT NULL,
  kind       text NOT NULL CHECK (kind IN ('rsid','hgvs','other')),
  PRIMARY KEY (variant_id, synonym)
);
CREATE INDEX variant_synonym_lookup_idx ON variant_synonym (synonym);

-- ---- 4.2 star alleles, allele function, diplotype -> phenotype (PharmCAT bundle, CPIC) -------------------
CREATE TABLE allele_definition_set (
  def_set_id         int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  gene_symbol        text NOT NULL,
  gene_id            text REFERENCES gene ON DELETE RESTRICT,
  source             text NOT NULL,                              -- 'CLINPGX' (PharmCAT translation file field)
  definition_version text NOT NULL,                              -- '2026-07-13-11-40'
  modification_date  timestamptz,
  genome_build       text NOT NULL,                              -- 'GRCh38.p14'
  chromosome         text NOT NULL,
  refseq_chromosome  text,
  UNIQUE (gene_symbol, definition_version)
);
CREATE INDEX allele_definition_set_gene_idx ON allele_definition_set (gene_id);

CREATE TABLE allele_locus (                                    -- one defining position of a gene
  def_set_id int NOT NULL REFERENCES allele_definition_set ON DELETE CASCADE,
  locus_idx  smallint NOT NULL,
  chrom      text NOT NULL,
  pos        integer NOT NULL CHECK (pos > 0),
  rsid       text,
  ref        text NOT NULL,
  alts       text[] NOT NULL,
  hgvs_g     text,
  PRIMARY KEY (def_set_id, locus_idx)
);
CREATE INDEX allele_locus_pos_idx ON allele_locus (chrom, pos);  -- position -> star allele candidates

CREATE TABLE named_allele (
  named_allele_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  def_set_id         int NOT NULL REFERENCES allele_definition_set ON DELETE CASCADE,
  clinpgx_allele_id  text,                                       -- PA accession of the allele
  name               text NOT NULL,                              -- '*2', 'c.1905+1G>A', 'Reference'
  is_reference       boolean NOT NULL,
  is_structural      boolean NOT NULL,
  UNIQUE (def_set_id, name),
  UNIQUE (named_allele_id, def_set_id)
);

CREATE TABLE named_allele_base (                               -- allele x locus matrix, defined cells only
  named_allele_id bigint NOT NULL,
  def_set_id      int NOT NULL,
  locus_idx       smallint NOT NULL,
  base            text NOT NULL,
  is_core         boolean NOT NULL DEFAULT true,                 -- position listed in the allele's corePositions
  PRIMARY KEY (named_allele_id, locus_idx),
  FOREIGN KEY (named_allele_id, def_set_id) REFERENCES named_allele (named_allele_id, def_set_id) ON DELETE CASCADE,
  FOREIGN KEY (def_set_id, locus_idx) REFERENCES allele_locus (def_set_id, locus_idx) ON DELETE CASCADE
);
CREATE INDEX named_allele_base_locus_idx ON named_allele_base (def_set_id, locus_idx);   -- FK + locus -> alleles

CREATE TABLE allele_function (
  gene_symbol    text NOT NULL,
  allele_name    text NOT NULL,
  function_term  text,                                           -- 'No function', 'Decreased function', ...
  activity_value text,                                           -- text: '1.0', '0.5', '>=3.0', 'n/a'
  lookup_key     text,
  source         text NOT NULL CHECK (source IN ('CPIC','DPWG')),
  source_version text NOT NULL,
  PRIMARY KEY (gene_symbol, allele_name, source)
);

CREATE TABLE diplotype_phenotype (
  diplotype_phenotype_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  gene_symbol     text NOT NULL,
  diplotype       text NOT NULL,                                 -- '*1/*2'
  phenotype       text NOT NULL,                                 -- 'Intermediate Metabolizer'
  activity_score  text,
  lookup_key      text,
  source          text NOT NULL CHECK (source IN ('CPIC','DPWG')),
  source_version  text NOT NULL,
  UNIQUE (gene_symbol, diplotype, source)
);
CREATE INDEX diplotype_phenotype_lookup_idx ON diplotype_phenotype (gene_symbol, lookup_key);

-- ---- 4.3 clinical annotations (ClinPGx "summary annotations"), ranked by level of evidence -------------
CREATE TABLE clinical_annotation (
  clinical_annotation_id bigint PRIMARY KEY,
  variant_text           text NOT NULL,                          -- verbatim: 'rs123' or 'CYP2C9*1, CYP2C9*3'
  gene_text              text,                                   -- verbatim (may list several genes)
  level_of_evidence      text NOT NULL CHECK (level_of_evidence IN ('1A','1B','2A','2B','3','4')),
  level_rank             smallint GENERATED ALWAYS AS (CASE level_of_evidence
                           WHEN '1A' THEN 1 WHEN '1B' THEN 2 WHEN '2A' THEN 3 WHEN '2B' THEN 4 WHEN '3' THEN 5 ELSE 6 END) STORED,
  level_override         text,
  level_modifiers        text[] NOT NULL DEFAULT '{}',           -- file delimiter ';'
  score                  numeric(8,3),
  phenotype_categories   text[] NOT NULL DEFAULT '{}',           -- Efficacy;Toxicity;Dosage;Metabolism/PK;PD;Other
  pmid_count             integer,
  evidence_count         integer,
  drugs_text             text NOT NULL,
  phenotypes_text        text,
  latest_history_date    date,
  url                    text,
  specialty_population   text
);
CREATE INDEX clinical_annotation_rank_idx ON clinical_annotation (level_rank, score DESC);

CREATE TABLE clinical_annotation_gene (
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  gene_symbol            text NOT NULL,
  gene_id                text REFERENCES gene ON DELETE RESTRICT,   -- NULL if the symbol is not in the gene file
  PRIMARY KEY (clinical_annotation_id, gene_symbol)
);
CREATE INDEX clinical_annotation_gene_sym_idx  ON clinical_annotation_gene (gene_symbol);  -- gene -> annotations (main query)
CREATE INDEX clinical_annotation_gene_id_idx   ON clinical_annotation_gene (gene_id);

CREATE TABLE clinical_annotation_chemical (
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  chemical_id            text NOT NULL REFERENCES chemical ON DELETE RESTRICT,
  PRIMARY KEY (clinical_annotation_id, chemical_id)
);
CREATE INDEX clinical_annotation_chemical_chem_idx ON clinical_annotation_chemical (chemical_id);

CREATE TABLE clinical_annotation_condition (
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  name_text              text NOT NULL,
  condition_id           text REFERENCES condition ON DELETE RESTRICT,
  PRIMARY KEY (clinical_annotation_id, name_text)
);
CREATE INDEX clinical_annotation_condition_idx ON clinical_annotation_condition (condition_id);

CREATE TABLE clinical_annotation_variant (                     -- tokens of the "Variant/Haplotypes" field
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  ord                    smallint NOT NULL,
  token                  text NOT NULL,                          -- 'rs4244285' | 'CYP2C19*2' | 'HLA-B*57:01' | 'SLC6A4 HTTLPR long form (L)'
  token_kind             text NOT NULL CHECK (token_kind IN ('rsid','star_allele','other')),
  gene_symbol            text,                                   -- prefix before '*' for star alleles
  variant_id             text REFERENCES variant ON DELETE RESTRICT,
  PRIMARY KEY (clinical_annotation_id, ord)
);
CREATE INDEX clinical_annotation_variant_token_idx ON clinical_annotation_variant (token);          -- rsid / allele -> annotations
CREATE INDEX clinical_annotation_variant_variant_idx ON clinical_annotation_variant (variant_id) WHERE variant_id IS NOT NULL;

CREATE TABLE clinical_annotation_allele (                      -- genotype/allele-level text + CPIC allele function
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  genotype_or_allele     text NOT NULL,
  annotation_text        text NOT NULL,
  allele_function        text,
  PRIMARY KEY (clinical_annotation_id, genotype_or_allele)
);

CREATE TABLE clinical_annotation_evidence (                    -- polymorphic pointer: evidence_id lives in variant_annotation / drug_label / guideline
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  evidence_id            text NOT NULL,
  evidence_type          text NOT NULL CHECK (evidence_type IN ('Variant Drug Annotation','Variant Phenotype Annotation',
                           'Variant Functional Assay Annotation','Clinical Guideline Annotation','Drug Label Annotation')),
  pmid                   bigint,
  summary                text,
  score                  numeric(8,3),
  PRIMARY KEY (clinical_annotation_id, evidence_id)
);
CREATE INDEX clinical_annotation_evidence_ev_idx ON clinical_annotation_evidence (evidence_id);

CREATE TABLE clinical_annotation_history (
  clinical_annotation_id bigint NOT NULL REFERENCES clinical_annotation ON DELETE CASCADE,
  event_no               integer NOT NULL,
  event_date             date NOT NULL,
  event_type             text NOT NULL CHECK (event_type IN ('Create','Update','Note','Correction','Publish')),
  comment                text,
  PRIMARY KEY (clinical_annotation_id, event_no)
);

CREATE TABLE clinical_variant_flat (                           -- clinicalVariants.tsv verbatim (has no id; redundant with clinical_annotation)
  row_no                 integer PRIMARY KEY,
  variant_text           text NOT NULL,
  gene_text              text,
  type_text              text NOT NULL,
  level_of_evidence      text NOT NULL CHECK (level_of_evidence IN ('1A','1B','2A','2B','3','4')),
  chemicals_text         text NOT NULL,
  phenotypes_text        text,
  clinical_annotation_id bigint REFERENCES clinical_annotation ON DELETE RESTRICT   -- NULL when the natural key is ambiguous
);
CREATE INDEX clinical_variant_flat_ca_idx ON clinical_variant_flat (clinical_annotation_id);

-- ---- 4.4 variant annotations (study-level evidence) -----------------------------------------------------
CREATE TABLE variant_annotation (
  variant_annotation_id bigint PRIMARY KEY,
  ann_kind              text NOT NULL CHECK (ann_kind IN ('drug','phenotype','functional')),   -- var_drug_ann / var_pheno_ann / var_fa_ann
  variant_text          text NOT NULL,
  gene_text             text,
  drugs_text            text,
  pmid                  bigint NOT NULL,
  phenotype_categories  text[] NOT NULL DEFAULT '{}',
  significance          text CHECK (significance IN ('yes','no','not stated')),
  notes                 text,
  sentence              text,
  alleles               text,
  specialty_population  text,
  metabolizer_types     text,
  is_associated         boolean,                                 -- 'Associated with' / 'Not associated with'
  direction_of_effect   text CHECK (direction_of_effect IN ('increased','decreased')),
  effect_term           text,                                    -- PD/PK terms | Side effect/efficacy/other | Functional terms
  phenotype_text        text,                                    -- var_pheno_ann only
  assay_type            text,                                    -- var_fa_ann only
  gene_product          text,                                    -- var_fa_ann only
  cell_type             text,                                    -- var_fa_ann only
  population_types      text,
  population_phenotypes text,
  comparison_alleles    text,
  comparison_metabolizer_types text,
  multiple_drugs_andor  text CHECK (multiple_drugs_andor IN ('and','or')),
  multiple_phenotypes_andor text CHECK (multiple_phenotypes_andor IN ('and','or'))
);
CREATE INDEX variant_annotation_pmid_idx ON variant_annotation (pmid);
CREATE INDEX variant_annotation_kind_idx ON variant_annotation (ann_kind);

CREATE TABLE variant_annotation_gene (
  variant_annotation_id bigint NOT NULL REFERENCES variant_annotation ON DELETE CASCADE,
  gene_symbol           text NOT NULL,
  gene_id               text REFERENCES gene ON DELETE RESTRICT,
  PRIMARY KEY (variant_annotation_id, gene_symbol)
);
CREATE INDEX variant_annotation_gene_sym_idx ON variant_annotation_gene (gene_symbol);
CREATE INDEX variant_annotation_gene_id_idx  ON variant_annotation_gene (gene_id);

CREATE TABLE variant_annotation_chemical (
  variant_annotation_id bigint NOT NULL REFERENCES variant_annotation ON DELETE CASCADE,
  chemical_id           text NOT NULL REFERENCES chemical ON DELETE RESTRICT,
  PRIMARY KEY (variant_annotation_id, chemical_id)
);
CREATE INDEX variant_annotation_chemical_chem_idx ON variant_annotation_chemical (chemical_id);

CREATE TABLE variant_annotation_variant (
  variant_annotation_id bigint NOT NULL REFERENCES variant_annotation ON DELETE CASCADE,
  ord                   smallint NOT NULL,
  token                 text NOT NULL,
  token_kind            text NOT NULL CHECK (token_kind IN ('rsid','star_allele','other')),
  variant_id            text REFERENCES variant ON DELETE RESTRICT,
  PRIMARY KEY (variant_annotation_id, ord)
);
CREATE INDEX variant_annotation_variant_token_idx ON variant_annotation_variant (token);
CREATE INDEX variant_annotation_variant_vid_idx ON variant_annotation_variant (variant_id) WHERE variant_id IS NOT NULL;

CREATE TABLE study_parameter (
  study_parameter_id    bigint PRIMARY KEY,
  variant_annotation_id bigint NOT NULL REFERENCES variant_annotation ON DELETE CASCADE,
  study_type            text,
  study_cases           numeric,
  study_controls        numeric,
  characteristics       text,
  characteristics_type  text,
  frequency_in_cases    numeric, allele_of_frequency_in_cases text,
  frequency_in_controls numeric, allele_of_frequency_in_controls text,
  p_value_raw           text,                                    -- '< 0.001', '= 0.231'
  p_value_op            text,
  p_value               double precision,
  ratio_stat_type       text CHECK (ratio_stat_type IN ('OR','RR','HR','Unknown')),
  ratio_stat            double precision,
  ci_start              double precision,
  ci_stop               double precision,
  biogeographical_groups text                                    -- free list incl. long qualifiers; vocabulary in README (PMID 30506572)
);
CREATE INDEX study_parameter_va_idx ON study_parameter (variant_annotation_id);

-- ---- 4.5 guidelines (CPIC / DPWG / others), recommendations, CPIC pairs --------------------------------
CREATE TABLE guideline (
  guideline_id        text PRIMARY KEY CHECK (guideline_id ~ '^PA[0-9]+$'),   -- 'Guideline Annotation' accession
  name                text NOT NULL,
  source              text NOT NULL,                             -- CPIC, DPWG, RNPGx, CPNDS, CFF, FDA, ...
  origin              text NOT NULL CHECK (origin IN ('clinpgx_bulk','pharmcat_bundle')),
  version             integer,
  has_recommendation  boolean,
  dosing_information  boolean, alternate_drug_available boolean, other_prescribing_guidance boolean,
  cancer_genome       boolean, pediatric boolean,
  summary_html        text,
  text_html           text,
  latest_history_date date
);
CREATE INDEX guideline_source_idx ON guideline (source);
CREATE TABLE guideline_gene (
  guideline_id text NOT NULL REFERENCES guideline ON DELETE CASCADE,
  gene_id      text REFERENCES gene ON DELETE RESTRICT,
  gene_symbol  text NOT NULL,
  PRIMARY KEY (guideline_id, gene_symbol)
);
CREATE INDEX guideline_gene_gene_idx ON guideline_gene (gene_id);
CREATE INDEX guideline_gene_symbol_idx ON guideline_gene (gene_symbol);
CREATE TABLE guideline_chemical (
  guideline_id text NOT NULL REFERENCES guideline ON DELETE CASCADE,
  chemical_id  text NOT NULL REFERENCES chemical ON DELETE RESTRICT,
  PRIMARY KEY (guideline_id, chemical_id)
);
CREATE INDEX guideline_chemical_chem_idx ON guideline_chemical (chemical_id);
CREATE TABLE guideline_literature (
  guideline_id text NOT NULL REFERENCES guideline ON DELETE CASCADE,
  pmid         bigint NOT NULL,
  title        text,
  PRIMARY KEY (guideline_id, pmid)
);
CREATE TABLE guideline_recommendation (                        -- PharmCAT prescribing_guidance.json (genotype/phenotype -> advice)
  recommendation_id  text PRIMARY KEY CHECK (recommendation_id ~ '^PA[0-9]+$'),
  guideline_id       text NOT NULL REFERENCES guideline ON DELETE CASCADE,
  population         text,
  classification     text,                                       -- Strong / Moderate / Optional / No recommendation / N/A
  text_html          text,
  implications       text[] NOT NULL DEFAULT '{}',
  dosing_information boolean, alternate_drug_available boolean, other_prescribing_guidance boolean
);
CREATE INDEX guideline_recommendation_gl_idx ON guideline_recommendation (guideline_id);
CREATE TABLE recommendation_lookup (                           -- a recommendation applies when ANY alt_no group matches ALL its (gene, value) pairs
  recommendation_id text NOT NULL REFERENCES guideline_recommendation ON DELETE CASCADE,
  alt_no            smallint NOT NULL,
  gene_symbol       text NOT NULL,
  lookup_value      text NOT NULL,                               -- phenotype, activity score or allele-presence text
  PRIMARY KEY (recommendation_id, alt_no, gene_symbol)
);
CREATE INDEX recommendation_lookup_idx ON recommendation_lookup (gene_symbol, lookup_value);
CREATE TABLE cpic_gene_drug_pair (
  pair_id             int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  drug_name           text NOT NULL,
  gene_symbol         text NOT NULL,
  chemical_id         text REFERENCES chemical ON DELETE RESTRICT,
  gene_id             text REFERENCES gene ON DELETE RESTRICT,
  guideline_page_id   text,                                      -- PA166251xxx = guideline page, NOT the PA166104xxx annotation ids
  guideline_url       text,
  cpic_level          text,
  clinpgx_level       text,
  pgx_on_fda_label    text,
  pmids               text[] NOT NULL DEFAULT '{}',
  UNIQUE (drug_name, gene_symbol)
);
CREATE INDEX cpic_pair_chem_idx ON cpic_gene_drug_pair (chemical_id);
CREATE INDEX cpic_pair_gene_idx ON cpic_gene_drug_pair (gene_id);

-- ---- 4.6 drug labels --------------------------------------------------------------------------------------
CREATE TABLE drug_label (
  drug_label_id          text PRIMARY KEY CHECK (drug_label_id ~ '^PA[0-9]+$'),
  name                   text NOT NULL,
  source                 text NOT NULL CHECK (source IN ('FDA','EMA','HCSC','Swissmedic','PMDA')),
  biomarker_flag         text,
  testing_level          text CHECK (testing_level IN ('Testing Required','Testing Recommended','Actionable PGx','Informative PGx','No Clinical PGx')),
  has_prescribing_info   boolean NOT NULL, has_dosing_info boolean NOT NULL, has_alternate_drug boolean NOT NULL,
  has_other_prescribing_guidance boolean NOT NULL, cancer_genome boolean NOT NULL,
  latest_history_date    date
);
CREATE INDEX drug_label_source_idx ON drug_label (source);
CREATE TABLE drug_label_gene (
  drug_label_id text NOT NULL REFERENCES drug_label ON DELETE CASCADE,
  gene_symbol   text NOT NULL,
  gene_id       text REFERENCES gene ON DELETE RESTRICT,
  PRIMARY KEY (drug_label_id, gene_symbol)
);
CREATE INDEX drug_label_gene_sym_idx ON drug_label_gene (gene_symbol);
CREATE INDEX drug_label_gene_id_idx ON drug_label_gene (gene_id);
CREATE TABLE drug_label_chemical (
  drug_label_id text NOT NULL REFERENCES drug_label ON DELETE CASCADE,
  chemical_id   text NOT NULL REFERENCES chemical ON DELETE RESTRICT,
  PRIMARY KEY (drug_label_id, chemical_id)
);
CREATE INDEX drug_label_chemical_chem_idx ON drug_label_chemical (chemical_id);
CREATE TABLE drug_label_variant (
  drug_label_id text NOT NULL REFERENCES drug_label ON DELETE CASCADE,
  token         text NOT NULL,
  PRIMARY KEY (drug_label_id, token)
);
CREATE INDEX drug_label_variant_token_idx ON drug_label_variant (token);

-- ---- 4.7 pathways, relationships, text-mined annotations --------------------------------------------------
CREATE TABLE pathway (
  pathway_id       text PRIMARY KEY CHECK (pathway_id ~ '^PA[0-9]+$'),
  name             text NOT NULL,
  authors          text,
  is_pharmacokinetic boolean, is_pharmacodynamic boolean, is_pediatric boolean,
  summary_html     text,
  description_html text,
  interaction_count integer,                                      -- interactions/nodes not modelled (diagram data); count kept
  latest_history_date date
);
CREATE TABLE pathway_gene (
  pathway_id text NOT NULL REFERENCES pathway ON DELETE CASCADE,
  gene_id    text NOT NULL REFERENCES gene ON DELETE RESTRICT,
  PRIMARY KEY (pathway_id, gene_id)
);
CREATE INDEX pathway_gene_gene_idx ON pathway_gene (gene_id);
CREATE TABLE pathway_chemical (
  pathway_id  text NOT NULL REFERENCES pathway ON DELETE CASCADE,
  chemical_id text NOT NULL REFERENCES chemical ON DELETE RESTRICT,
  PRIMARY KEY (pathway_id, chemical_id)
);
CREATE INDEX pathway_chemical_chem_idx ON pathway_chemical (chemical_id);
CREATE TABLE pathway_condition (
  pathway_id   text NOT NULL REFERENCES pathway ON DELETE CASCADE,
  condition_id text NOT NULL REFERENCES condition ON DELETE RESTRICT,
  PRIMARY KEY (pathway_id, condition_id)
);
CREATE INDEX pathway_condition_cond_idx ON pathway_condition (condition_id);

CREATE TABLE relationship (                                     -- graph edges; file lists every edge twice, one canonical direction kept
  entity1_type text NOT NULL CHECK (entity1_type IN ('Chemical','SNV','Phenotype','Variant','Gene','StarAllele','HlaAllele','Haplotype','GeneCopyNumberVariation')),
  entity1_id   text NOT NULL,
  entity2_type text NOT NULL CHECK (entity2_type IN ('Chemical','SNV','Phenotype','Variant','Gene','StarAllele','HlaAllele','Haplotype','GeneCopyNumberVariation')),
  entity2_id   text NOT NULL,
  entity1_name text, entity2_name text,
  evidence     text[] NOT NULL,                                   -- VariantAnnotation, ClinicalAnnotation, GuidelineAnnotation, LabelAnnotation, Pathway ...
  association  text NOT NULL CHECK (association IN ('associated','not associated','ambiguous')),
  is_pk        boolean NOT NULL, is_pd boolean NOT NULL,                 -- is_pk is false for every row in the 2026-11-05 file
  pmids        text[] NOT NULL DEFAULT '{}',
  PRIMARY KEY (entity1_type, entity1_id, entity2_type, entity2_id),
  CHECK ((entity1_id, entity1_type) <= (entity2_id, entity2_type))      -- canonical direction only
);
CREATE INDEX relationship_e2_idx ON relationship (entity2_type, entity2_id);   -- reverse direction lookups (e1 is the PK prefix)

CREATE TABLE text_mined_annotation (                            -- PGxMine / automated: LOW trust, never used for ranking
  text_mined_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  chemical_id      text REFERENCES chemical ON DELETE RESTRICT,     -- NULL for 354 rows whose id is a MeSH supplementary id (Cxxxxxx)
  chemical_ref_raw text NOT NULL,                                   -- id exactly as released
  chemical_name    text,
  variation_id     text,
  variation_name   text, variation_type text,
  gene_symbols     text[] NOT NULL DEFAULT '{}',
  pmid             bigint NOT NULL,
  literature_title text, publication_year smallint, journal text,
  sentence         text NOT NULL,
  miner            text
);
CREATE INDEX text_mined_chem_idx ON text_mined_annotation (chemical_id);
CREATE INDEX text_mined_pmid_idx ON text_mined_annotation (pmid);

-- ---- 4.8 population frequencies (UK Biobank, All of Us) ---------------------------------------------------
CREATE TABLE allele_frequency (
  allele_frequency_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  cohort            text NOT NULL CHECK (cohort IN ('UKBB','AllOfUs')),
  gene_symbol       text NOT NULL,
  allele_name       text NOT NULL,
  population        text NOT NULL,                                -- UKBB: names ('European'); AllOfUs: codes ('eur'). NOT harmonised.
  n_observed        integer,
  n_total           integer,
  frequency         double precision NOT NULL CHECK (frequency BETWEEN 0 AND 1),
  n_subjects_genotyped integer,
  in_cpic           boolean,
  notes             text,
  UNIQUE (cohort, gene_symbol, allele_name, population)
);
CREATE INDEX allele_frequency_gene_idx ON allele_frequency (gene_symbol, allele_name);
CREATE TABLE phenotype_frequency (
  phenotype_frequency_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  cohort            text NOT NULL CHECK (cohort IN ('AllOfUs')),
  gene_symbol       text NOT NULL,
  kind              text NOT NULL CHECK (kind IN ('phenotype','activity_score')),
  label             text NOT NULL,
  population        text NOT NULL,
  n                 integer,
  frequency         double precision NOT NULL CHECK (frequency BETWEEN 0 AND 1),
  n_subjects_genotyped integer,
  in_cpic           boolean,
  notes             text,
  UNIQUE (cohort, gene_symbol, kind, label, population)
);

-- ---- 4.9 the main query: positions / rsIDs / genes / alleles -> drugs ranked by evidence ---------------
-- One row per (annotation, drug, locus) so that a lookup by rsID, by position or by star allele is a single index probe.
CREATE MATERIALIZED VIEW annotation_search AS
SELECT ca.clinical_annotation_id, cac.chemical_id, ca.level_rank, ca.score,
       'rsid'::text AS match_kind, cav.token, v.rsid, v.variant_id, v.chrom, v.pos_start, v.pos_end, cav.gene_symbol
  FROM clinical_annotation ca
  JOIN clinical_annotation_chemical cac USING (clinical_annotation_id)
  JOIN clinical_annotation_variant cav ON cav.clinical_annotation_id = ca.clinical_annotation_id AND cav.token_kind = 'rsid'
  JOIN variant v ON v.variant_id = cav.variant_id
UNION ALL
-- star-allele annotations reached from a genomic position through the allele definition (candidate only: the caller must confirm the allele)
SELECT ca.clinical_annotation_id, cac.chemical_id, ca.level_rank, ca.score,
       'star_allele_locus', cav.token, al.rsid, NULL, al.chrom, al.pos, al.pos, cav.gene_symbol
  FROM clinical_annotation ca
  JOIN clinical_annotation_chemical cac USING (clinical_annotation_id)
  JOIN clinical_annotation_variant cav ON cav.clinical_annotation_id = ca.clinical_annotation_id AND cav.token_kind = 'star_allele'
  JOIN allele_definition_set ds ON ds.gene_symbol = cav.gene_symbol
  JOIN named_allele na ON na.def_set_id = ds.def_set_id AND ds.gene_symbol || na.name = cav.token AND NOT na.is_reference
  JOIN named_allele_base nab ON nab.named_allele_id = na.named_allele_id AND nab.is_core
  JOIN allele_locus al ON al.def_set_id = nab.def_set_id AND al.locus_idx = nab.locus_idx;
CREATE INDEX annotation_search_rsid_idx  ON annotation_search (rsid) WHERE match_kind = 'rsid';
CREATE INDEX annotation_search_locus_idx ON annotation_search (chrom, pos_start);
CREATE INDEX annotation_search_token_idx ON annotation_search (token);
CREATE INDEX annotation_search_variant_idx ON annotation_search (variant_id) WHERE variant_id IS NOT NULL;
CREATE INDEX annotation_search_ca_idx ON annotation_search (clinical_annotation_id);

CREATE TYPE annotation_hit AS (
  drug_rank              bigint,
  chemical_id            text,
  chemical_name          text,
  clinical_annotation_id bigint,
  level_of_evidence      text,
  score                  numeric,
  evidence_count         integer,
  pmid_count             integer,
  phenotype_categories   text[],
  match_basis            text[],      -- rsid | rsid_synonym | position | star_allele | star_allele_locus | gene
  matched_on             text[],
  gene_symbols           text[],
  best_cpic_level        text,
  has_guideline          boolean,
  has_label              boolean
);

-- p_chroms/p_positions are parallel arrays (GRCh38, 'chr7' + 99000000). p_max_level: lowest level to return ('1A'..'4').
-- Ordering = evidence: best level of the drug, then best score, then guideline presence; within a drug: level, score.
CREATE FUNCTION find_annotations(
  p_rsids text[] DEFAULT '{}', p_chroms text[] DEFAULT '{}', p_positions int[] DEFAULT '{}',
  p_genes text[] DEFAULT '{}', p_alleles text[] DEFAULT '{}', p_max_level text DEFAULT '4')
RETURNS SETOF annotation_hit LANGUAGE sql STABLE AS $$
  WITH q_pos AS (SELECT * FROM unnest(p_chroms, p_positions) AS t(chrom, pos)),
  hits AS (
    SELECT s.clinical_annotation_id, s.chemical_id, 'rsid' AS basis, s.rsid AS matched
      FROM annotation_search s WHERE s.match_kind = 'rsid' AND s.rsid = ANY (p_rsids)
    UNION ALL                                                   -- retired / merged rsIDs
    SELECT s.clinical_annotation_id, s.chemical_id, 'rsid_synonym', vs.synonym
      FROM variant_synonym vs JOIN annotation_search s ON s.variant_id = vs.variant_id AND s.match_kind = 'rsid'
     WHERE vs.synonym = ANY (p_rsids) AND vs.kind = 'rsid' AND vs.synonym <> s.rsid
    UNION ALL                                                   -- genomic position (SNV or short range; ranges in the file are <= 1000 bp)
    SELECT s.clinical_annotation_id, s.chemical_id,
           CASE s.match_kind WHEN 'rsid' THEN 'position' ELSE 'star_allele_locus' END, q.chrom || ':' || q.pos
      FROM q_pos q JOIN annotation_search s
        ON s.chrom = q.chrom AND s.pos_start BETWEEN q.pos - 1000 AND q.pos AND s.pos_end >= q.pos
    UNION ALL                                                   -- called star alleles, e.g. 'CYP2C19*2'
    SELECT cav.clinical_annotation_id, cac.chemical_id, 'star_allele', cav.token
      FROM clinical_annotation_variant cav JOIN clinical_annotation_chemical cac USING (clinical_annotation_id)
     WHERE cav.token = ANY (p_alleles)
    UNION ALL                                                   -- everything known for a gene (broad)
    SELECT cag.clinical_annotation_id, cac.chemical_id, 'gene', cag.gene_symbol
      FROM clinical_annotation_gene cag JOIN clinical_annotation_chemical cac USING (clinical_annotation_id)
     WHERE cag.gene_symbol = ANY (p_genes)
  ),
  per_ann AS (
    SELECT h.chemical_id, h.clinical_annotation_id,
           array_agg(DISTINCT h.basis) AS match_basis, array_agg(DISTINCT h.matched) AS matched_on
      FROM hits h GROUP BY h.chemical_id, h.clinical_annotation_id
  ),
  scored AS (
    SELECT p.chemical_id, c.name AS chemical_name, p.clinical_annotation_id, ca.level_of_evidence, ca.level_rank, ca.score,
           ca.evidence_count, ca.pmid_count, ca.phenotype_categories, p.match_basis, p.matched_on,
           (SELECT array_agg(g.gene_symbol ORDER BY g.gene_symbol) FROM clinical_annotation_gene g WHERE g.clinical_annotation_id = p.clinical_annotation_id) AS gene_symbols,
           (SELECT min(cp.cpic_level) FROM cpic_gene_drug_pair cp JOIN clinical_annotation_gene g ON g.gene_symbol = cp.gene_symbol
             WHERE g.clinical_annotation_id = p.clinical_annotation_id AND cp.chemical_id = p.chemical_id) AS best_cpic_level,
           EXISTS (SELECT 1 FROM guideline_chemical gc WHERE gc.chemical_id = p.chemical_id) AS has_guideline,
           EXISTS (SELECT 1 FROM drug_label_chemical dl WHERE dl.chemical_id = p.chemical_id) AS has_label
      FROM per_ann p
      JOIN clinical_annotation ca USING (clinical_annotation_id)
      JOIN chemical c USING (chemical_id)
     WHERE ca.level_rank <= (CASE p_max_level WHEN '1A' THEN 1 WHEN '1B' THEN 2 WHEN '2A' THEN 3 WHEN '2B' THEN 4 WHEN '3' THEN 5 ELSE 6 END)
  ),
  drug AS (
    SELECT *, min(level_rank) OVER w AS drug_best_rank, max(score) OVER w AS drug_best_score
      FROM scored WINDOW w AS (PARTITION BY chemical_id)
  )
  SELECT dense_rank() OVER (ORDER BY drug_best_rank, drug_best_score DESC NULLS LAST, chemical_name)::bigint,
         chemical_id, chemical_name, clinical_annotation_id, level_of_evidence, score, evidence_count, pmid_count,
         phenotype_categories, match_basis, matched_on, gene_symbols, best_cpic_level, has_guideline, has_label
    FROM drug
   ORDER BY 1, level_rank, score DESC NULLS LAST, clinical_annotation_id
$$;

ALTER FUNCTION find_annotations(text[], text[], int[], text[], text[], text) SET search_path = :"ref_schema", public;

-- ---- 4.10 grants + registration --------------------------------------------------------------------------
GRANT USAGE ON SCHEMA :"ref_schema" TO pgx_reader, pgx_service;
GRANT SELECT ON ALL TABLES IN SCHEMA :"ref_schema" TO pgx_reader, pgx_service;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA :"ref_schema" TO pgx_reader, pgx_service;
GRANT ALL ON ALL TABLES IN SCHEMA :"ref_schema" TO pgx_loader;
GRANT USAGE ON SCHEMA :"ref_schema" TO pgx_loader;
COMMENT ON SCHEMA :"ref_schema" IS 'Immutable reference release; licence: see prov.source (ClinPGx data CC BY-SA 4.0 - attribution + share-alike).';
COMMIT;
