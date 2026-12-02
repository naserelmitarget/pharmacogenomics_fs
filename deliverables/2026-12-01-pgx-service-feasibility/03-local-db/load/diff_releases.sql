-- What changed between two reference releases?   Use after loading a new release, BEFORE activating it.
--   psql -v old=ref_20261105 -v new=ref_20270501 -d pgx -f diff_releases.sql
-- Compares tables with a single-column natural key: rows added, removed, and changed (same key, different content).
SELECT set_config('diff.old', :'old', false), set_config('diff.new', :'new', false) \gset
CREATE TEMP TABLE diff (tbl text, rows_old bigint, rows_new bigint, added bigint, removed bigint, changed bigint);
DO $$
DECLARE r record; o text := current_setting('diff.old'); n text := current_setting('diff.new');
BEGIN
  FOR r IN SELECT * FROM (VALUES ('gene','gene_id'),('chemical','chemical_id'),('condition','condition_id'),('variant','variant_id'),
             ('clinical_annotation','clinical_annotation_id'),('variant_annotation','variant_annotation_id'),('study_parameter','study_parameter_id'),
             ('guideline','guideline_id'),('guideline_recommendation','recommendation_id'),('drug_label','drug_label_id'),('pathway','pathway_id')) v(t, k) LOOP
    EXECUTE format($q$INSERT INTO diff SELECT %1$L,
        (SELECT count(*) FROM %2$I.%1$I), (SELECT count(*) FROM %3$I.%1$I),
        (SELECT count(*) FROM %3$I.%1$I x WHERE NOT EXISTS (SELECT 1 FROM %2$I.%1$I y WHERE y.%4$I = x.%4$I)),
        (SELECT count(*) FROM %2$I.%1$I y WHERE NOT EXISTS (SELECT 1 FROM %3$I.%1$I x WHERE y.%4$I = x.%4$I)),
        (SELECT count(*) FROM %3$I.%1$I x JOIN %2$I.%1$I y ON y.%4$I = x.%4$I WHERE x::text IS DISTINCT FROM y::text)$q$, r.t, o, n, r.k);
  END LOOP;
END $$;
SELECT * FROM diff ORDER BY tbl;
SELECT sum(added) AS total_added, sum(removed) AS total_removed, sum(changed) AS total_changed FROM diff;
