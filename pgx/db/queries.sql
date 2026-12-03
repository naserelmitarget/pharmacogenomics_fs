-- Worked queries against the local DuckDB PGx database.
-- Run with:  duckdb work/pgx.duckdb < pgx/db/queries.sql
-- or from Python:  duckdb.connect('work/pgx.duckdb', read_only=True)

-- 1. What is in the database, and where did each table come from.
SELECT table_name, rows, source FROM build_manifest ORDER BY rows DESC LIMIT 15;

-- 2. Actionable allele burden by gene and population.
--    "Actionable" = no-function plus decreased-function alleles. Note that the
--    frequencies in a cell need not sum to 1: CPIC tabulates the alleles it has
--    data for, not an exhaustive partition.
SELECT gene, population,
       round(sum(CASE WHEN clinical_function IN ('No function','Decreased function')
                      THEN frequency ELSE 0 END), 4) AS reduced_function_freq,
       max(n_subjects) AS n_subjects_max
FROM v_allele_frequency_by_population
WHERE clinical_function IS NOT NULL
GROUP BY gene, population
HAVING reduced_function_freq > 0.05
ORDER BY gene, reduced_function_freq DESC;

-- 3. The Middle East gap: genes with no Near Eastern frequency data at all.
--    These are the genes where a service cannot borrow a published frequency.
SELECT DISTINCT gene FROM v_allele_frequency_by_population
EXCEPT
SELECT DISTINCT gene FROM v_allele_frequency_by_population WHERE population = 'Near Eastern';

-- 4. How thin is the Near Eastern evidence compared with European?
SELECT gene,
       max(CASE WHEN population='European'     THEN n_subjects END) AS n_european,
       max(CASE WHEN population='Near Eastern' THEN n_subjects END) AS n_near_eastern
FROM v_allele_frequency_by_population
GROUP BY gene
HAVING n_european IS NOT NULL AND n_near_eastern IS NOT NULL
ORDER BY (n_european::DOUBLE / nullif(n_near_eastern,0)) DESC;

-- 5. CPIC level A pairs where a label demands or recommends testing.
SELECT gene, drug, cpic_level, pgx_testing
FROM v_gene_drug_pairs
WHERE cpic_level = 'A' AND pgx_testing IN ('Testing Required','Testing Recommended')
ORDER BY gene, drug;

-- 6. From a called diplotype to a phenotype and a recommendation.
--    This is the lookup the reporting step performs for each gene.
SELECT d.genesymbol, d.diplotype, g.result AS phenotype
FROM src_cpic_diplotype d
LEFT JOIN src_cpic_gene_result g ON g.id = d.functionphenotypeid
WHERE d.genesymbol = 'CYP2C19'
ORDER BY d.diplotype
LIMIT 20;

-- 7. Which ClinPGx clinical variants reach the top evidence levels.
SELECT "level of evidence" AS evidence_level, count(*) AS n_variants
FROM v_clinical_annotations
GROUP BY 1 ORDER BY 1;

-- 8. How many allele-defining positions each gene needs, and how many of those
--    carry no rsID. A position without an rsID cannot be looked up in dbSNP or
--    gnomAD, which matters when checking capture-kit coverage.
SELECT * FROM v_pharmcat_positions;

-- 9. Drug coverage: how many distinct drugs have a CPIC level A pair.
SELECT cpic_level, count(DISTINCT drug) AS n_drugs, count(DISTINCT gene) AS n_genes
FROM v_gene_drug_pairs GROUP BY cpic_level ORDER BY cpic_level;
