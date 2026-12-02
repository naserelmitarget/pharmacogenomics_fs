-- Tests for the sample side (RLS, immutability, constraints), the audit chain and the release lifecycle.
-- Run as the cluster owner (superuser) AFTER schema.sql + load_clinpgx.py.  Everything is created in a throw-away
-- database; this script must never be pointed at a shared or production database.
-- psql -v ON_ERROR_STOP=1 -d pgx -f tests.sql        (exit code != 0 if any test fails)
\pset pager off
\set QUIET on
DROP SCHEMA IF EXISTS tst CASCADE;
CREATE SCHEMA tst;
CREATE TABLE tst.results (n serial, name text, pass boolean, detail text);
GRANT USAGE ON SCHEMA tst TO PUBLIC;
CREATE FUNCTION tst.rec(p_name text, p_pass boolean, p_detail text DEFAULT NULL) RETURNS void
  LANGUAGE sql SECURITY DEFINER AS $$ INSERT INTO tst.results (name, pass, detail) VALUES (p_name, coalesce(p_pass, false), p_detail) $$;
GRANT EXECUTE ON FUNCTION tst.rec(text, boolean, text) TO PUBLIC;
-- runs p_sql as the current role; true if it fails with SQLSTATE p_state
CREATE FUNCTION tst.fails_with(p_sql text, p_state text) RETURNS boolean LANGUAGE plpgsql AS $$
BEGIN EXECUTE p_sql; RETURN false;
EXCEPTION WHEN OTHERS THEN RETURN SQLSTATE = p_state; END $$;
GRANT EXECUTE ON FUNCTION tst.fails_with(text, text) TO PUBLIC;

\o /dev/null
-- ---------- fixtures (as superuser: RLS does not apply, audit triggers do) ----------
INSERT INTO smp.project (code, title, ethics_approval_ref, consent_scope) VALUES
  ('PROJ-A', 'Project A', 'REC-2026-001', 'PGx research use only'), ('PROJ-B', 'Project B', 'REC-2026-002', 'PGx research use only');
SELECT project_id AS pa FROM smp.project WHERE code = 'PROJ-A' \gset
SELECT project_id AS pb FROM smp.project WHERE code = 'PROJ-B' \gset
INSERT INTO smp.subject (project_id, pseudonym) VALUES (:pa, 'a-subj-0001'), (:pa, 'a-subj-0002'), (:pb, 'b-subj-0001');
INSERT INTO smp.sample (project_id, subject_id, sample_label, assay, genome_build)
  SELECT project_id, subject_id, 'S-' || pseudonym, 'WES', 'GRCh38' FROM smp.subject;
INSERT INTO smp.vcf_file (project_id, sample_id, storage_uri, sha256, size_bytes, genome_build)
  SELECT project_id, sample_id, 's3://bucket/' || sample_label || '.vcf.gz', md5(sample_label) || md5(sample_label || 'x'), 1000, 'GRCh38' FROM smp.sample;
INSERT INTO smp.pipeline_run (project_id, sample_id, vcf_id, tool_name, tool_version, ref_release_id, status)
  SELECT v.project_id, v.sample_id, v.vcf_id, 'PharmCAT', '3.4.0', (SELECT release_id FROM prov.reference_release WHERE status = 'active'), 'succeeded' FROM smp.vcf_file v;
INSERT INTO smp.genotype_call (project_id, run_id, chrom, pos, ref, alt, gt, rsid)
  SELECT project_id, run_id, 'chr10', 94781859, 'G', 'A', '0/1', 'rs4244285' FROM smp.pipeline_run;
INSERT INTO smp.gene_call (project_id, run_id, gene_symbol, guideline_source, call_status, diplotype, phenotype)
  SELECT project_id, run_id, 'CYP2C19', 'CPIC', 'called', '*1/*2', 'Intermediate Metabolizer' FROM smp.pipeline_run;
SELECT run_id AS run_a1 FROM smp.pipeline_run WHERE project_id = :pa ORDER BY run_id LIMIT 1 \gset
SELECT sample_id AS sample_a1 FROM smp.pipeline_run WHERE run_id = :run_a1 \gset
SELECT release_id AS rel FROM prov.reference_release WHERE status = 'active' \gset

-- ---------- T1..T4  row-level security as a NON-superuser role, tenant set per transaction ----------
BEGIN; SET LOCAL ROLE pgx_service; SET LOCAL pgx.project_id = :'pa';
  SELECT count(*) AS n_sample, (SELECT count(*) FROM smp.genotype_call) AS n_gt, (SELECT count(*) FROM smp.subject) AS n_subj, (SELECT count(DISTINCT project_id) FROM smp.sample) AS n_proj FROM smp.sample \gset a_
COMMIT;
SELECT tst.rec('T1 project A sees only its 2 samples, 2 genotype rows, 2 subjects', :a_n_sample = 2 AND :a_n_gt = 2 AND :a_n_subj = 2 AND :a_n_proj = 1, :'a_n_sample' || '/' || :'a_n_gt' || '/' || :'a_n_subj');
BEGIN; SET LOCAL ROLE pgx_service; SET LOCAL pgx.project_id = :'pb';
  SELECT count(*) AS n_sample FROM smp.sample \gset b_
COMMIT;
SELECT tst.rec('T2 project B sees only its 1 sample', :b_n_sample = 1, :'b_n_sample');
-- a new transaction with no tenant set (what a pooled connection looks like) must see nothing
BEGIN; SET LOCAL ROLE pgx_service;
  SELECT count(*) AS n_sample, (SELECT count(*) FROM smp.report) AS n_rep, (SELECT count(*) FROM smp.project) AS n_proj FROM smp.sample \gset n_
COMMIT;
SELECT tst.rec('T3 no tenant set -> zero rows (fail closed)', :n_n_sample = 0 AND :n_n_rep = 0 AND :n_n_proj = 0, :'n_n_sample');
BEGIN; SET LOCAL ROLE pgx_service; SET LOCAL pgx.project_id = :'pa';
  SELECT tst.rec('T4 insert of a project-B row while tenant = A is rejected (42501)',
    tst.fails_with(format('INSERT INTO smp.subject (project_id, pseudonym) VALUES (%s, ''x-evil-0001'')', :pb), '42501'));
  WITH u AS (UPDATE smp.sample SET sequencer = 'x' WHERE project_id = :pb RETURNING 1) SELECT tst.rec('T4b tenant A cannot UPDATE tenant B rows (0 rows affected)', count(*) = 0) FROM u;
COMMIT;
SELECT tst.rec('T5 setting does not leak out of the transaction (SET LOCAL)', coalesce(current_setting('pgx.project_id', true), '') = '', current_setting('pgx.project_id', true));

-- ---------- T6..T9  integrity ----------
SELECT tst.rec('T6 cross-project link impossible: sample of project B pointing at subject of project A (23503)',
  tst.fails_with(format('INSERT INTO smp.sample (project_id, subject_id, sample_label, assay, genome_build) SELECT %s, subject_id, ''X'', ''WES'', ''GRCh38'' FROM smp.subject WHERE project_id = %s LIMIT 1', :pb, :pa), '23503'));
SELECT tst.rec('T7 human-subject project requires an ethics reference (23514)',
  tst.fails_with($$INSERT INTO smp.project (code, title, human_subject_data) VALUES ('NOETHICS', 't', true)$$, '23514'));
SELECT tst.rec('T8 invalid genome build rejected (23514)',
  tst.fails_with(format('INSERT INTO smp.sample (project_id, subject_id, sample_label, assay, genome_build) SELECT %s, subject_id, ''Y'', ''WES'', ''hg19'' FROM smp.subject WHERE project_id = %s LIMIT 1', :pa, :pa), '23514'));
SELECT tst.rec('T9 final report needs a reviewer (23514)',
  tst.fails_with(format('INSERT INTO smp.report (project_id, sample_id, run_id, ref_release_id, status, template_version, attribution_text, generated_by) VALUES (%s,%s,%s,%s,''final'',''v1'',''a'',''u'')', :pa, :sample_a1, :run_a1, :rel), '23514'));
INSERT INTO smp.report (project_id, sample_id, run_id, ref_release_id, status, template_version, attribution_text, generated_by, reviewed_by, reviewed_at)
  VALUES (:pa, :sample_a1, :run_a1, :rel, 'final', 'v1', 'Data from ClinPGx (CC BY-SA 4.0)', 'svc', 'dr.x', now());
SELECT tst.rec('T10 only one final report per run (23505)',
  tst.fails_with(format('INSERT INTO smp.report (project_id, sample_id, run_id, ref_release_id, status, template_version, attribution_text, generated_by, reviewed_by, reviewed_at) VALUES (%s,%s,%s,%s,''final'',''v2'',''a'',''u'',''r'',now())', :pa, :sample_a1, :run_a1, :rel), '23505'));

-- ---------- T11..T13  immutability / least privilege for the service role ----------
BEGIN; SET LOCAL ROLE pgx_service; SET LOCAL pgx.project_id = :'pa';
  SELECT tst.rec('T11 service role cannot DELETE genotype calls (42501)', tst.fails_with('DELETE FROM smp.genotype_call', '42501'));
  SELECT tst.rec('T12 service role cannot UPDATE genotype calls (42501)', tst.fails_with('UPDATE smp.genotype_call SET gt = ''1/1''', '42501'));
  SELECT tst.rec('T13 service role cannot read audit.event directly (42501)', tst.fails_with('SELECT count(*) FROM audit.event', '42501'));
  SELECT tst.rec('T13b service role cannot write ref tables (42501)', tst.fails_with('DELETE FROM ref.gene', '42501'));
COMMIT;

-- ---------- T14..T19  audit trail ----------
-- an audited write through the app role, with context settings
BEGIN; SET LOCAL ROLE pgx_service; SET LOCAL pgx.project_id = :'pa';
  SET LOCAL pgx.app_user = 'alice'; SET LOCAL pgx.app_role = 'analyst'; SET LOCAL pgx.request_id = 'req-42'; SET LOCAL pgx.source_system = 'pgx-web'; SET LOCAL pgx.reason = 'quality review';
  UPDATE smp.report SET reviewed_by = 'dr.y' WHERE report_id IN (SELECT report_id FROM smp.report LIMIT 1);
  SELECT audit.log_event('GENERATE_REPORT', 'smp', 'report', :pa, '{"note":"report generated"}'::jsonb, NULL, NULL);
COMMIT;
SELECT tst.rec('T14 triggers wrote events for the fixtures and the UPDATE', (SELECT count(*) FROM audit.event WHERE table_name IN ('project','subject','sample','report')) >= 8, (SELECT count(*)::text FROM audit.event));
SELECT tst.rec('T15 UPDATE event carries actor, app_user, role, request id, reason, old and new values',
  EXISTS (SELECT 1 FROM audit.event WHERE action = 'UPDATE' AND table_name = 'report' AND actor = 'pgxadmin' AND app_user = 'alice' AND actor_role = 'analyst'
                 AND request_id = 'req-42' AND reason = 'quality review' AND old_values ->> 'reviewed_by' = 'dr.x' AND new_values ->> 'reviewed_by' = 'dr.y' AND row_key ? 'report_id'));
SELECT tst.rec('T16 hash chain verifies (NULL = intact)', audit.verify_chain() IS NULL, coalesce(audit.verify_chain()::text, 'intact'));
SELECT tst.rec('T17 UPDATE on audit.event denied even for the owner', tst.fails_with('UPDATE audit.event SET reason = ''x''', 'P0001'));
SELECT tst.rec('T17b DELETE on audit.event denied', tst.fails_with('DELETE FROM audit.event', 'P0001'));
SELECT tst.rec('T17c TRUNCATE on audit.event denied', tst.fails_with('TRUNCATE audit.event', 'P0001'));
SELECT tst.rec('T18 BREAK_GLASS without a reason is rejected (23514)', tst.fails_with($$SELECT audit.log_event('BREAK_GLASS','smp','sample',NULL,'{}','{}','{}')$$, '23514'));
BEGIN; SET LOCAL pgx.reason = 'emergency access ticket INC-1'; SELECT audit.log_event('BREAK_GLASS', 'smp', 'sample', :pa, '{"sample_id":1}'::jsonb, NULL, NULL); COMMIT;
SELECT tst.rec('T18b BREAK_GLASS with a reason is stored', EXISTS (SELECT 1 FROM audit.event WHERE action = 'BREAK_GLASS' AND reason LIKE 'emergency%'));
-- tamper detection: disable the guard trigger, rewrite one event, verify, roll everything back
BEGIN;
  ALTER TABLE audit.event DISABLE TRIGGER event_no_update;
  UPDATE audit.event SET new_values = '{"tampered":true}' WHERE event_id = (SELECT min(event_id) + 3 FROM audit.event);
  SELECT audit.verify_chain() AS broken_at, (SELECT min(event_id) + 3 FROM audit.event) AS expected_at \gset
ROLLBACK;
SELECT tst.rec('T19 tampering with one event is detected at that event', :broken_at = :expected_at, :'broken_at' || ' vs ' || :'expected_at');
SELECT tst.rec('T19b chain is intact again after the rollback', audit.verify_chain() IS NULL);

-- ---------- T20..T25  provenance + release lifecycle ----------
SELECT tst.rec('T20 a second ACTIVE release is impossible (23505)',
  tst.fails_with($$INSERT INTO prov.reference_release (schema_name, label, status) VALUES ('ref_dupe_test', 'x', 'active')$$, '23505'));
INSERT INTO prov.reference_release (schema_name, label) VALUES ('ref_notyet', 'a release still in status building');
SELECT release_id AS rel_building FROM prov.reference_release WHERE schema_name = 'ref_notyet' \gset
SELECT tst.rec('T21 a release that is not validated cannot be activated (P0002)', tst.fails_with(format('SELECT prov.activate_release(%s)', :rel_building), 'P0002'));
BEGIN; SET LOCAL ROLE pgx_reader;
  SELECT count(*) AS n_gene FROM ref.gene \gset r_
  SELECT count(*) AS n_hit FROM ref.find_annotations(p_genes => ARRAY['CYP2C19']) \gset r_
COMMIT;
SELECT tst.rec('T22 reader role queries ref.* views and ref.find_annotations() of the active release', :r_n_gene = 25041 AND :r_n_hit > 0, :'r_n_gene' || '/' || :'r_n_hit');
BEGIN; SET LOCAL ROLE pgx_reader;
  SELECT tst.rec('T23 reader role cannot see sample data (42501)', tst.fails_with('SELECT count(*) FROM smp.sample', '42501'));
  SELECT tst.rec('T23b reader role cannot modify reference data (42501)', tst.fails_with('UPDATE ref.gene SET symbol = symbol', '42501'));
COMMIT;
SELECT tst.rec('T24 every source file has a 64-hex sha256 and the batch lists >300 files', (SELECT count(*) FROM prov.source_file WHERE sha256 !~ '^[0-9a-f]{64}$') = 0 AND (SELECT count(*) FROM prov.source_file) > 300);
SELECT tst.rec('T25 a report cannot claim a different reference release than the run that produced it (23503)',
  tst.fails_with(format('INSERT INTO smp.report (project_id, sample_id, run_id, ref_release_id, template_version, attribution_text, generated_by) VALUES (%s,%s,%s,%s,''v1'',''a'',''u'')', :pa, :sample_a1, :run_a1, :rel_building), '23503'));
SELECT tst.rec('T26 a report cannot claim a different sample than the run (23503)',
  tst.fails_with(format('INSERT INTO smp.report (project_id, sample_id, run_id, ref_release_id, template_version, attribution_text, generated_by) SELECT %s, sample_id, %s, %s, ''v1'', ''a'', ''u'' FROM smp.sample WHERE project_id = %s AND sample_id <> %s LIMIT 1', :pa, :run_a1, :rel, :pa, :sample_a1), '23503'));

-- ---------- result ----------
\o
\set QUIET off
SELECT n, CASE WHEN pass THEN 'PASS' ELSE 'FAIL' END AS result, name, detail FROM tst.results ORDER BY n;
SELECT count(*) FILTER (WHERE pass) AS passed, count(*) FILTER (WHERE NOT pass) AS failed FROM tst.results;
DO $$ BEGIN IF EXISTS (SELECT 1 FROM tst.results WHERE NOT pass) THEN RAISE EXCEPTION 'tests failed'; END IF; END $$;
DROP SCHEMA tst CASCADE;
