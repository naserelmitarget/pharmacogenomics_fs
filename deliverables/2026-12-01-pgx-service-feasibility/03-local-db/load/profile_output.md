# ClinPGx bulk file profile

| file | rows | cols | key columns | key dupes (groups/extra rows) | key null % |
|---|---|---|---|---|---|
| genes | 25041 | 17 | PharmGKB Accession Id | 0/0 | PharmGKB Accession Id: 0.0 |
| drugs | 3770 | 26 | PharmGKB Accession Id | 0/0 | PharmGKB Accession Id: 0.0 |
| chemicals | 5329 | 26 | PharmGKB Accession Id | 0/0 | PharmGKB Accession Id: 0.0 |
| variants | 7706 | 11 | Variant ID | 0/0 | Variant ID: 0.0 |
| clinicalVariants | 5192 | 6 | variant + gene + level of evidence + chemicals + phenotypes + type | 21/21 | variant: 0.0 |
| summary_annotations | 5192 | 15 | Summary Annotation ID | 0/0 | Summary Annotation ID: 0.0 |
| summary_ann_alleles | 16122 | 4 | Summary Annotation ID + Genotype/Allele | 0/0 | Summary Annotation ID: 0.0 |
| summary_ann_evidence | 15542 | 7 | Summary Annotation ID + Evidence ID | 0/0 | Summary Annotation ID: 0.0 |
| summary_ann_history | 14057 | 4 | Summary Annotation ID + Date (YYYY-MM-DD) + Type + Comment | 6/6 | Summary Annotation ID: 0.0 |
| var_drug_ann | 13057 | 22 | Variant Annotation ID | 0/0 | Variant Annotation ID: 0.0 |
| var_pheno_ann | 14579 | 25 | Variant Annotation ID | 0/0 | Variant Annotation ID: 0.0 |
| var_fa_ann | 2198 | 23 | Variant Annotation ID | 0/0 | Variant Annotation ID: 0.0 |
| study_parameters | 36133 | 17 | Study Parameters ID | 0/0 | Study Parameters ID: 0.0 |
| drugLabels | 1447 | 15 | PharmGKB ID | 0/0 | PharmGKB ID: 0.0 |
| drugLabels.byGene | 240 | 4 | Gene ID | 0/0 | Gene ID: 0.0 |
| phenotypes | 1622 | 5 | PharmGKB Accession Id | 0/0 | PharmGKB Accession Id: 0.0 |
| relationships | 258083 | 11 | Entity1_id + Entity1_type + Entity2_id + Entity2_type + Evidence + Association + PK + PD + PMIDs | 0/0 | Entity1_id: 0.0 |
| automated_annotations | 20223 | 17 | Chemical ID + Variation ID + Literature ID + Sentence | 746/1065 | Chemical ID: 0.0 |

### Null rate of selected columns (% empty)

- **genes**: PharmGKB Accession Id 0.0%, Symbol 0.0%, HGNC ID 0.0%, NCBI Gene ID 0.6%, Ensembl Id 5.5%, Chromosome 3.2%, Chromosomal Start - GRCh38 2.9%
- **drugs**: PharmGKB Accession Id 0.0%, Name 0.0%, Type 0.0%, RxNorm Identifiers 50.6%, ATC Identifiers 23.2%
- **chemicals**: PharmGKB Accession Id 0.0%, Name 0.0%, Type 0.0%
- **variants**: Variant ID 0.0%, Variant Name 0.0%, Gene IDs 9.6%, Gene Symbols 9.6%, Location 0.1%
- **clinicalVariants**: variant 0.0%, gene 4.9%, type 0.0%, level of evidence 0.0%, chemicals 0.0%, phenotypes 19.5%
- **summary_annotations**: Summary Annotation ID 0.0%, Variant/Haplotypes 0.0%, Gene 4.9%, Level of Evidence 0.0%, Drug(s) 0.0%, Phenotype(s) 19.5%
- **summary_ann_alleles**: Summary Annotation ID 0.0%, Genotype/Allele 0.0%, Allele Function 91.3%
- **summary_ann_evidence**: Summary Annotation ID 0.0%, Evidence ID 0.0%, PMID 3.3%
- **summary_ann_history**: Summary Annotation ID 0.0%, Date (YYYY-MM-DD) 0.0%
- **var_drug_ann**: Variant Annotation ID 0.0%, Variant/Haplotypes 0.0%, Gene 2.6%, Drug(s) 0.0%, PMID 0.0%
- **var_pheno_ann**: Variant Annotation ID 0.0%, Variant/Haplotypes 0.0%, Gene 2.9%, Drug(s) 6.4%, PMID 0.0%
- **var_fa_ann**: Variant Annotation ID 0.0%, Variant/Haplotypes 0.0%, Gene 2.3%, Drug(s) 30.3%, PMID 0.0%
- **study_parameters**: Study Parameters ID 0.0%, Variant Annotation ID 0.0%
- **drugLabels**: PharmGKB ID 0.0%, Source 0.0%, Chemicals 0.0%, Genes 13.4%
- **drugLabels.byGene**: Gene ID 0.0%, Gene Symbol 0.0%, Label IDs 0.0%
- **phenotypes**: PharmGKB Accession Id 0.0%, Name 0.0%
- **relationships**: Entity1_id 0.0%, Entity1_type 0.0%, Entity2_id 0.0%, Entity2_type 0.0%
- **automated_annotations**: Chemical ID 0.0%, Variation ID 30.3%, Gene IDs 36.4%, PMID 0.0%

### Multi-valued fields: delimiter evidence (number of rows containing the delimiter)

- genes.`Alternate Names`: {';': 56, ', ': 9150, ',': 9172}
- genes.`Alternate Symbols`: {', ': 12897, ',': 12897}
- genes.`Cross-references`: {', ': 24888, ',': 24888}
- drugs.`Generic Names`: {';': 12, ', ': 1269, ',': 1443}
- drugs.`Trade Names`: {';': 3, ', ': 1210, ',': 1210}
- drugs.`Cross-references`: {', ': 2155, ',': 2155}
- drugs.`Type`: {', ': 80, ',': 80}
- drugs.`External Vocabulary`: {', ': 2284, ',': 2284}
- drugs.`RxNorm Identifiers`: {', ': 45, ',': 45}
- drugs.`ATC Identifiers`: {', ': 360, ',': 360}
- drugs.`Dosing Guideline Sources`: {', ': 62, ',': 62}
- variants.`Gene IDs`: {',': 629}
- variants.`Gene Symbols`: {',': 629}
- variants.`Synonyms`: {', ': 7706, ',': 7706}
- clinicalVariants.`variant`: {', ': 398, ',': 398}
- clinicalVariants.`chemicals`: {', ': 71, ',': 970}
- clinicalVariants.`phenotypes`: {', ': 194, ',': 971}
- clinicalVariants.`type`: {',': 106}
- summary_annotations.`Variant/Haplotypes`: {', ': 398, ',': 398}
- summary_annotations.`Drug(s)`: {';': 921, ', ': 71, ',': 77}
- summary_annotations.`Phenotype(s)`: {';': 845, ', ': 194, ',': 194}
- summary_annotations.`Level Modifiers`: {';': 299}
- var_drug_ann.`Variant/Haplotypes`: {', ': 2037, ',': 2037}
- var_drug_ann.`Drug(s)`: {', ': 1834, ',': 1851}
- var_drug_ann.`Phenotype Category`: {', ': 647, ',': 647}
- var_pheno_ann.`Drug(s)`: {', ': 3237, ',': 3238}
- drugLabels.`Chemicals`: {';': 7, ', ': 5, ',': 5}
- drugLabels.`Genes`: {';': 362}
- drugLabels.`Variants/Haplotypes`: {';': 76, ', ': 3, ',': 3}
- drugLabels.byGene.`Label IDs`: {';': 186}
- phenotypes.`Alternate Names`: {';': 1, ', ': 1182, ',': 1182}
- phenotypes.`External Vocabulary`: {', ': 1455, ',': 1455}
- relationships.`Evidence`: {',': 72488}
- relationships.`PMIDs`: {';': 49974}

### Observed value sets (low-cardinality)

- clinicalVariants.`level of evidence` (6 distinct): {'3': 4479, '1A': 314, '4': 310, '2A': 46, '2B': 25, '1B': 18}
- clinicalVariants.`type` (13 distinct): {'Efficacy': 2020, 'Toxicity': 1880, 'Metabolism/PK': 651, 'Other': 269, 'Dosage': 261, 'Efficacy,Toxicity': 58, 'Efficacy,Metabolism/PK': 17, 'Dosage,Efficacy': 8, 'Dosage,Metabolism/PK': 8, 'Dosage,Toxicity': 7, 'Toxicity,Metabolism/PK': 6, 'PD': 5}
- summary_annotations.`Level of Evidence` (6 distinct): {'3': 4479, '1A': 314, '4': 310, '2A': 46, '2B': 25, '1B': 18}
- summary_annotations.`Phenotype Category` (13 distinct): {'Efficacy': 2020, 'Toxicity': 1880, 'Metabolism/PK': 651, 'Other': 269, 'Dosage': 261, 'Efficacy;Toxicity': 58, 'Efficacy;Metabolism/PK': 17, 'Dosage;Metabolism/PK': 8, 'Dosage;Efficacy': 8, 'Dosage;Toxicity': 7, 'Toxicity;Metabolism/PK': 6, 'PD': 5}
- summary_ann_alleles.`Allele Function` (11 distinct): {'': 14718, 'No function': 575, 'Normal function': 306, 'Decreased function': 288, 'Uncertain function': 159, 'Increased function': 34, 'Presence': 18, 'IV/Normal': 16, 'III/Deficient': 6, 'II/Deficient': 1, 'Unknown function': 1}
- summary_ann_evidence.`Evidence Type` (5 distinct): {'Variant Phenotype Annotation': 7641, 'Variant Drug Annotation': 6567, 'Variant Functional Assay Annotation': 822, 'Clinical Guideline Annotation': 438, 'Drug Label Annotation': 74}
- summary_ann_history.`Type` (5 distinct): {'Update': 10118, 'Create': 3739, 'Note': 182, 'Correction': 11, 'Publish': 7}
- drugs.`Type` (8 distinct): {'Drug': 2553, 'Drug Class': 1101, 'Drug, Biological Intermediate': 44, 'Prodrug': 36, 'Drug, Metabolite': 29, 'Drug, Metabolite, Biological Intermediate': 4, 'Drug, Ion': 2, 'Drug, Small Molecule': 1}
- chemicals.`Type` (16 distinct): {'Drug': 2553, 'Metabolite': 1395, 'Drug Class': 1101, 'Biological Intermediate': 118, 'Drug, Biological Intermediate': 44, 'Prodrug': 36, 'Metabolite, Biological Intermediate': 31, 'Drug, Metabolite': 29, 'Ion': 5, 'Drug, Metabolite, Biological Intermediate': 4, 'Ion, Biological Intermediate': 4, 'Small Molecule': 3}
- drugLabels.`Source` (5 distinct): {'FDA': 539, 'HCSC': 392, 'EMA': 336, 'Swissmedic': 128, 'PMDA': 52}
- drugLabels.`Testing Level` (6 distinct): {'': 483, 'Testing Required': 376, 'Actionable PGx': 312, 'Informative PGx': 162, 'No Clinical PGx': 87, 'Testing Recommended': 27}
- relationships.`Entity1_type` (9 distinct): {'Chemical': 73646, 'SNV': 61059, 'Phenotype': 59349, 'Variant': 33143, 'Gene': 21867, 'StarAllele': 6526, 'HlaAllele': 1790, 'Haplotype': 507, 'GeneCopyNumberVariation': 196}
- relationships.`Entity2_type` (9 distinct): {'Chemical': 73646, 'SNV': 61059, 'Phenotype': 59349, 'Variant': 33143, 'Gene': 21867, 'StarAllele': 6526, 'HlaAllele': 1790, 'Haplotype': 507, 'GeneCopyNumberVariation': 196}
- relationships.`Association` (3 distinct): {'associated': 147291, 'not associated': 76540, 'ambiguous': 34252}
- study_parameters.`Study Type` (102 distinct): {'cohort': 18234, '': 4222, 'case/control': 3530, 'meta-analysis': 1427, 'case series': 1105, 'clinical trial': 1034, 'cohort, retrospective': 1033, 'cohort, prospective': 950, 'GWAS': 640, 'prospective': 573, 'retrospective': 572, 'cohort, clinical trial': 260}
- study_parameters.`Biogeographical Groups` (1229 distinct): {'Unknown': 9622, 'European': 8410, 'East Asian': 7969, 'Multiple groups': 2501, 'African American/Afro-Caribbean': 769, 'Near Eastern': 678, 'Central/South Asian': 616, 'Sub-Saharan African': 532, 'Latino': 393, 'Multiple groups, Participants were of mixed heritage but were at least one sixteenth Native American. 60% of the sample had over 50% Native American heritage.': 194, '': 140, 'Multiple groups, Participants were African American or non-Hispanic white': 112}
- drugs.`Top CPIC Pairs Level` (9 distinct): {'': 3446, 'C': 117, 'A': 78, 'B/C': 53, 'D': 36, 'B': 22, 'A/B': 9, 'C/D': 8, 'Retired': 1}
- genes.`Chromosome` (26 distinct): {'chr1': 2296, 'chr11': 1605, 'chr19': 1592, 'chr2': 1473, 'chr17': 1315, 'chr14': 1257, 'chr6': 1244, 'chr3': 1201, 'chr7': 1161, 'chr12': 1154, 'chrX': 1033, 'chr5': 974}

### Foreign-key coverage (child value found in parent key)

- genes.Symbol is NOT unique: 0 duplicated symbols (e.g. [])
- drugs subset of chemicals (by id): 3770/3770
- clinicalVariants.gene -> genes.Symbol: 4804/4938 found (97.3%); distinct missing 66 e.g. ['ABCB1,RUNDC3B', 'ABCC8,KCNJ11', 'ADORA2A,ADORA2A-AS1', 'ADORA2A,SPECC1L', 'ANKK1,DRD2']
- summary_annotations.Gene -> genes.Symbol: 4804/4938 found (97.3%); distinct missing 66 e.g. ['ABCB1;RUNDC3B', 'ABCC8;KCNJ11', 'ADORA2A;ADORA2A-AS1', 'ADORA2A;SPECC1L', 'ANKK1;DRD2']
- var_drug_ann.Gene -> genes.Symbol: 12513/12716 found (98.4%); distinct missing 51 e.g. ['ABCC2, NANOGP6', 'ABCC8, KCNJ11', 'ADORA2A, ADORA2A-AS1', 'ANKK1, DRD2', 'APOC1, APOE']
- var_pheno_ann.Gene -> genes.Symbol: 13911/14162 found (98.2%); distinct missing 77 e.g. ['ABCC8, KCNJ11', 'ACBD4, PLCD3', 'ADORA2A, SPECC1L', 'ANKK1, DRD2', 'APOC1, APOE']
- var_fa_ann.Gene -> genes.Symbol: 2133/2148 found (99.3%); distinct missing 10 e.g. ['ABCD1, BCAP31', 'C18orf56, TYMS', 'CBR1, SETD4', 'FASTKD3, MTRR', 'HSPA5, RABEPK']
- variants.Gene IDs(split ',') -> genes.id: 7998/7998 found (100.0%); distinct missing 0 e.g. []
- drugLabels.byGene.Gene ID -> genes.id: 240/240 found (100.0%); distinct missing 0 e.g. []
- summary_ann_alleles.id -> summary_annotations: 16122/16122 found (100.0%); distinct missing 0 e.g. []
- summary_ann_evidence.id -> summary_annotations: 15542/15542 found (100.0%); distinct missing 0 e.g. []
- summary_ann_history.id -> summary_annotations: 14057/14057 found (100.0%); distinct missing 0 e.g. []
- variant annotation IDs unique across the 3 files: total 29834 rows, 29834 distinct ids
- study_parameters.Variant Annotation ID -> var_*_ann: 36133/36133 found (100.0%); distinct missing 0 e.g. []
- summary_ann_evidence.Evidence ID (variant-type) -> var_*_ann: 15030/15030 found (100.0%); distinct missing 0 e.g. []
- summary_ann_evidence.Evidence ID (label-type) -> drugLabels: 74/74 found (100.0%); distinct missing 0 e.g. []
- relationships.Entity1_id (Gene) -> genes: 21867/21867 found (100.0%); distinct missing 0 e.g. []
- relationships.Entity2_id (Chemical) -> chemicals: 73646/73646 found (100.0%); distinct missing 0 e.g. []
- relationships.Entity2_id (Disease/Phenotype) -> phenotypes: 59349/59349 found (100.0%); distinct missing 0 e.g. []
- relationships.Entity1_id (SNV) -> variants.Variant ID: 33065/94202 found (35.1%); distinct missing 13406 e.g. ['PA165948041', 'PA166048675', 'PA166048676', 'PA166048678', 'PA166048679']

### Semicolon/comma token coverage: drug names -> chemicals.Name

- clinicalVariants.chemicals tokens (split ';') matched by lower(chemicals.Name): 4271/5192; missing e.g. ['Ace Inhibitors, Plain,Angiotensin II Antagonists,Beta Blocking Agents,digoxin,diuretics,spironolactone', 'Alkylating Agents,cisplatin', 'Analgesics,Antiinflammatory agents, non-steroids,Ergot alkaloids,opioids,sumatriptan', 'Antihypertensives,Antihypertensives And Diuretics In Combination,diuretics', 'Antihypertensives,Beta Blocking Agents', 'Antiinflammatory agents, non-steroids,aspirin', 'Antiinflammatory agents, non-steroids,celecoxib,diclofenac', 'Antivirals for treatment of HIV infections, combinations,Drugs For Treatment Of Tuberculosis']
- summary_annotations.Drug(s) tokens matched: 7024/7024; missing e.g. []
- chemicals.Name case-insensitive duplicates: 0

### clinicalVariants.tsv vs summary_annotations.tsv (are they the same 5192 rows?)

- natural-key join after normalising ';'->',' (variant, gene, level, chemicals, phenotypes): unique match 5034, ambiguous 158, no match 0
- multiset identical (clinicalVariants == summary_annotations on those 5 fields): True

### Gene location (GRCh38) availability

- genes with GRCh38 start: 24309/25041; Has Variant Annotation=Yes: 2067; Has CPIC Dosing Guideline=Yes: 34
- variants.Location patterns: [('NC_N.N:N', 7637), ('NC_N.N:N_N', 60), ('', 9)]
- variants with rsID-style name: 7706/7706
- clinicalVariants.variant forms: rsID-only 4593, star-allele/haplotype-like 551, other 48

### JSON files

- guidelineAnnotations.json: 219 files; by source {'DPWG': 111, 'CPIC': 78, 'CPNDS': 6, 'CFF': 1, 'RNPGx': 16, 'AusNZ': 1, 'AHA': 1, 'AIOM': 2, 'CERSI': 1, 'ACR': 1, 'SEFF/SEOM': 1}; gene links 254; chemical links 375
- pathways.json: 286 pathways; gene links 2947; chemical links 1548; interactions 4025
- cpic-genes-drugs.tsv: 319 rows; header ['Drug', 'Gene', 'Guideline', 'CPIC Level', 'ClinPGx Level of Evidence', 'PGx on FDA Label', 'CPIC Publications (PMID)']
