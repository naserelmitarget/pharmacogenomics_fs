-- Verification of the loaded reference release (run after load_clinpgx.py).  psql -v ON_ERROR_STOP=1 -d pgx -f verify.sql
\pset pager off
\pset null '(null)'
\echo '== 1. row counts: live tables vs prov.load_batch.row_counts (expect 0 mismatches)'
WITH rel AS (SELECT schema_name FROM prov.reference_release WHERE status = 'active'),
live AS (
  SELECT c.relname AS tbl,
         (xpath('/row/n/text()', query_to_xml(format('select count(*) as n from %I.%I', rel.schema_name, c.relname), false, true, '')))[1]::text::bigint AS n
    FROM rel JOIN pg_namespace ns ON ns.nspname = rel.schema_name JOIN pg_class c ON c.relnamespace = ns.oid AND c.relkind IN ('r','m')),
logged AS (
  SELECT key AS tbl, value::bigint AS n FROM prov.load_batch lb, jsonb_each_text(lb.row_counts)
   WHERE lb.batch_id = (SELECT max(batch_id) FROM prov.load_batch WHERE status = 'succeeded'))
SELECT count(*) FILTER (WHERE live.n IS DISTINCT FROM logged.n) AS mismatching_tables, count(*) AS tables_compared
  FROM live FULL JOIN logged USING (tbl);

\echo '== 2. constraints: every FK / check / unique is validated (expect 0 not validated)'
SELECT count(*) AS not_validated FROM pg_constraint WHERE NOT convalidated;

\echo '== 3. provenance of the active release'
SELECT r.release_id, r.schema_name, r.status, r.label, b.loader_version, b.status AS batch_status,
       (SELECT count(*) FROM prov.source_file f WHERE f.batch_id = b.batch_id) AS files_hashed,
       (SELECT count(*) FROM prov.load_check c WHERE c.batch_id = b.batch_id AND NOT c.passed) AS failed_checks,
       (SELECT count(*) FROM prov.load_check c WHERE c.batch_id = b.batch_id) AS checks
  FROM prov.reference_release r JOIN prov.load_batch b USING (release_id) WHERE r.status = 'active';
SELECT s.code, s.licence_spdx, s.share_alike, count(f.*) AS files, min(f.source_created) AS earliest_created, max(f.source_created) AS latest_created
  FROM prov.source s JOIN prov.source_file f USING (source_id) GROUP BY 1, 2, 3 ORDER BY 1;

\echo '== 4. content sanity (numbers must equal the profile of the source files)'
SELECT (SELECT count(*) FROM ref.gene) genes, (SELECT count(*) FROM ref.gene WHERE has_variant_annotation) genes_with_var_ann,
       (SELECT count(*) FROM ref.chemical) chemicals, (SELECT count(*) FROM ref.chemical WHERE is_drug) drugs,
       (SELECT count(*) FROM ref.variant) variants, (SELECT count(*) FROM ref.clinical_annotation) clinical_annotations,
       (SELECT count(*) FROM ref.clinical_variant_flat) clinicalVariants_rows;
SELECT level_of_evidence, count(*) FROM ref.clinical_annotation GROUP BY 1 ORDER BY min(level_rank);

\echo '== 5. clinicalVariants.tsv is the same content as summary annotations (expect equal = true)'
SELECT (SELECT count(*) FROM ref.clinical_variant_flat f JOIN ref.clinical_annotation c
          ON f.variant_text = replace(c.variant_text, ';', ',') AND f.chemicals_text = replace(c.drugs_text, ';', ',')
         AND f.level_of_evidence = c.level_of_evidence AND coalesce(f.gene_text,'') = replace(coalesce(c.gene_text,''), ';', ',')
         AND coalesce(f.phenotypes_text,'') = replace(coalesce(c.phenotypes_text,''), ';', ',')) >= 5192 AS equal;

\echo '== 6. MAIN QUERY: rsIDs + position + gene -> drugs ranked by evidence (top 12 rows)'
SELECT drug_rank, chemical_name, level_of_evidence AS lvl, score, match_basis, matched_on, gene_symbols, best_cpic_level AS cpic
  FROM ref.find_annotations(p_rsids => ARRAY['rs9923231','rs4149056','rs1801133'], p_chroms => ARRAY['chr10'], p_positions => ARRAY[94781859], p_max_level => '2B')
 ORDER BY drug_rank, level_of_evidence, score DESC LIMIT 12;

\echo '== 7. expected answers (each must be true)'
SELECT 'rs9923231 -> warfarin level 1A'  AS expectation, EXISTS (SELECT 1 FROM ref.find_annotations(p_rsids => ARRAY['rs9923231']) WHERE chemical_name = 'warfarin' AND level_of_evidence = '1A') AS ok
UNION ALL SELECT 'rs4149056 -> simvastatin level 1A', EXISTS (SELECT 1 FROM ref.find_annotations(p_rsids => ARRAY['rs4149056']) WHERE chemical_name = 'simvastatin' AND level_of_evidence = '1A')
UNION ALL SELECT 'CYP2C19*2 (called allele) -> clopidogrel level 1A', EXISTS (SELECT 1 FROM ref.find_annotations(p_alleles => ARRAY['CYP2C19*2']) WHERE chemical_name = 'clopidogrel' AND level_of_evidence = '1A')
UNION ALL SELECT 'chr10:94781859 (GRCh38, defines CYP2C19*2) -> clopidogrel via allele-definition locus', EXISTS (SELECT 1 FROM ref.find_annotations(p_chroms => ARRAY['chr10'], p_positions => ARRAY[94781859]) WHERE chemical_name = 'clopidogrel' AND 'star_allele_locus' = ANY (match_basis))
UNION ALL SELECT 'gene CYP2D6 -> codeine present', EXISTS (SELECT 1 FROM ref.find_annotations(p_genes => ARRAY['CYP2D6']) WHERE chemical_name = 'codeine')
UNION ALL SELECT 'result is ordered: best level never worse than a later drug', (SELECT bool_and(best <= nxt) FROM (SELECT min(level_rank) best, lead(min(level_rank)) OVER (ORDER BY drug_rank) nxt FROM (SELECT drug_rank, (CASE level_of_evidence WHEN '1A' THEN 1 WHEN '1B' THEN 2 WHEN '2A' THEN 3 WHEN '2B' THEN 4 WHEN '3' THEN 5 ELSE 6 END) level_rank FROM ref.find_annotations(p_genes => ARRAY['CYP2C19','CYP2D6'])) q GROUP BY drug_rank) z WHERE nxt IS NOT NULL)
UNION ALL SELECT 'unknown input returns nothing', NOT EXISTS (SELECT 1 FROM ref.find_annotations(p_rsids => ARRAY['rs0'], p_genes => ARRAY['NOTAGENE']))
UNION ALL SELECT 'star allele in definitions: CYP2C19*2 has core position 94781859', EXISTS (SELECT 1 FROM ref.named_allele_base b JOIN ref.named_allele n USING (named_allele_id) JOIN ref.allele_definition_set d ON d.def_set_id = n.def_set_id JOIN ref.allele_locus l ON l.def_set_id = b.def_set_id AND l.locus_idx = b.locus_idx WHERE d.gene_symbol = 'CYP2C19' AND n.name = '*2' AND b.is_core AND l.pos = 94781859)
UNION ALL SELECT 'CYP2C19 *1/*2 -> Intermediate Metabolizer (CPIC table)', EXISTS (SELECT 1 FROM ref.diplotype_phenotype WHERE gene_symbol = 'CYP2C19' AND diplotype = '*1/*2' AND phenotype = 'Intermediate Metabolizer')
UNION ALL SELECT 'CYP2C19 *2 = No function', EXISTS (SELECT 1 FROM ref.allele_function WHERE gene_symbol = 'CYP2C19' AND allele_name = '*2' AND function_term = 'No function');

\echo '== 8. index use (plan of the rsID and the position probe, rows/time)'
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING ON, SUMMARY ON)
SELECT clinical_annotation_id, chemical_id FROM ref.annotation_search WHERE match_kind = 'rsid' AND rsid = ANY (ARRAY['rs9923231','rs4149056','rs1801133']);
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING ON, SUMMARY ON)
SELECT clinical_annotation_id FROM ref.annotation_search WHERE chrom = 'chr10' AND pos_start BETWEEN 94781859 - 1000 AND 94781859 AND pos_end >= 94781859;
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING ON, SUMMARY ON)
SELECT * FROM ref.find_annotations(p_rsids => ARRAY['rs9923231','rs4149056','rs1801133'], p_chroms => ARRAY['chr10'], p_positions => ARRAY[94781859], p_genes => ARRAY['CYP2C19','CYP2D6']);

\echo '== 9. size on disk per table (top 12) and total'
SELECT c.relname AS tbl, pg_size_pretty(pg_total_relation_size(c.oid)) AS total, pg_size_pretty(pg_relation_size(c.oid)) AS heap, c.reltuples::bigint AS approx_rows
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN prov.reference_release r ON r.schema_name = n.nspname AND r.status = 'active'
 WHERE c.relkind IN ('r','m') ORDER BY pg_total_relation_size(c.oid) DESC LIMIT 12;
SELECT pg_size_pretty(sum(pg_total_relation_size(c.oid))) AS release_schema_total_incl_indexes
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN prov.reference_release r ON r.schema_name = n.nspname AND r.status = 'active' WHERE c.relkind IN ('r','m');
SELECT pg_size_pretty(pg_database_size(current_database())) AS database_total;
