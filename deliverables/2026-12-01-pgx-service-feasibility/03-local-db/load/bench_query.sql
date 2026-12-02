-- pgbench custom script: the main query for a 3-rsID + 1-position + 2-gene input
SELECT count(*) FROM ref.find_annotations(p_rsids => ARRAY['rs9923231','rs4149056','rs1801133'], p_chroms => ARRAY['chr10'], p_positions => ARRAY[94781859], p_genes => ARRAY['CYP2C19','CYP2D6']);
