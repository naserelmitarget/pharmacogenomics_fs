# Grouping corrections: disease/indication groups, drug classes, gene difficulty classes

Piece 5 companion file. Date 2026-12-01. Reviewer: biology-expert agent.

Tags: `[high]` = checked against a named delivered file and reproducible from it; `[med]` = judgement from standard pharmacology/genetics that I did not verify against a source in this session; `[guess]` = my opinion.

Files reviewed:
- `01-quantification/scripts/config/disease_group_rules.tsv` (27 rules)
- `01-quantification/scripts/config/atc_to_disease_group.tsv` (38 prefixes)
- `01-quantification/scripts/config/gene_difficulty.tsv` (44 rules)
- `01-quantification/tables/q2_phenotype_term_to_group_map.csv` (364 applied terms)
- `01-quantification/tables/q2_matrix_atc1_x_disease_variants_all.csv` and the matrices printed in `REPORT.md`
- `01-quantification/tables/q3_gene_difficulty_per_gene.csv`, `q4_level12_entities_pharmcat_coverage.csv`

---

## A. Verdict on the taxonomy as a whole

The 20 groups are a reasonable clinical-specialty partition and I would keep most of them `[med]`. The design error is not the group names, it is that **one axis is being asked to carry three biologically independent things**:

1. the **indication** the drug is given for (why the patient is exposed),
2. the **organ system in which the pharmacogenetic effect appears** (where the signal is read out),
3. the **nature of the claim** (efficacy, dose, pharmacokinetics, toxicity).

The config already half-recognises this by having `adr` and `outcome` kinds, but it then collapses them: an ADR term causes the row to fall through to the ATC fallback, which re-labels it with the drug's *indication*. The result is that **1,938 of 7,024 SA x drug rows (27.6 %) carry an indication label derived only from the drug's ATC code**, and `894` of those had ADR-or-outcome-only phenotype text `[high: REPORT.md Q2 residue table]`. Those rows are labelled with a disease the annotation is not about.

Worked example of the damage: HLA-B\*58:01 with allopurinol. The phenotype text is a severe cutaneous reaction, so the row has only ADR terms; allopurinol's ATC code is M04, which `atc_to_disease_group.tsv` maps to **Metabolic/endocrine** `[high: atc_to_disease_group.tsv line 25]`. The flagship HLA-B\*58:01 association therefore appears in the endocrine bucket, invisible to anyone reading the Dermatology, Immunology or Rheumatology rows. The same mechanism puts abacavir/HLA-B\*57:01 under Infectious disease (correct for the indication, uninformative for the hazard) and carbamazepine/HLA-B\*15:02 under Neurology.

**The fix is structural, not a longer regex list:** keep the indication axis, and add two orthogonal, independently populated axes — `effect_axis` (efficacy / dose / PK / toxicity, which already exists as `phenotype_category`) and `readout_organ` (skin, marrow, liver, kidney, ear, muscle, CNS, metabolic) populated from the ADR term itself. Then a row can be, correctly, `indication = Rheumatology (gout)`, `effect_axis = toxicity`, `readout_organ = skin`. No single-label scheme can represent that `[guess]` but the three-column scheme is cheap and the terms are already parsed.

---

## B. Specific misgroupings found in the delivered tables

### B1. Regex substring collision: systemic lupus erythematosus labelled as an adverse reaction `[high]`

`q2_phenotype_term_to_group_map.csv` lines 53 and 84 assign **`Lupus erythematosus`** and **`Systemic lupus erythematosus`** to `adr / Adverse drug reaction (outcome term)`, while line 159 assigns **`Lupus Nephritis`** to `indication / Immunology`. The cause is reproducible from the config: rule order 11 contains the token `erythema`, which matches inside the word *erythematosus*, and order 11 fires before the immunology rule at order 38 `[high: disease_group_rules.tsv lines 3 and 19]`.

Biologically wrong, and in both directions. SLE is an indication (hydroxychloroquine, azathioprine, mycophenolate, belimumab). Drug-induced lupus is a real and separate ADR (hydralazine, procainamide, and NAT2 acetylator status is the classic association) `[med]`, but it is not what the ClinPGx term says. Two distinct biological entities have been merged under the wrong one, and the related term `Lupus Nephritis` went to a third place.

### B2. Drug-induced ototoxicity split from hearing loss `[high]`

`Ototoxicity` is `adr` (line 69), while `Hearing Loss` (line 281) and `Deafness` (line 280) are `indication / Ophthalmology/ENT`. These are the same biology: aminoglycoside-associated hearing loss with MT-RNR1 m.1555A>G, and cisplatin-associated hearing loss. The config's own note admits it ("Hearing Loss may be aminoglycoside ADR; left as ENT", `disease_group_rules.tsv` line 25). The consequence is that the MT-RNR1 gene — a CPIC level A pair set with 3 level-1A entities `[file: q3_gene_difficulty_per_gene.csv]` — is partly filed under an ophthalmology/ENT *indication*, which is not an indication for any of its drugs. Aminoglycosides are given for infection.

### B3. Treatment-emergent suicidality labelled as an indication `[high]`

`Suicide` and `suicidal ideation` are mapped to `indication / Psychiatry` (lines 309, 310). In the PGx literature these are antidepressant-associated adverse outcomes, not reasons to prescribe. They belong on the toxicity axis `[med]`.

### B4. Choroidal neovascularization filed as cardiovascular `[high]`

Line 110: `Choroidal Neovascularization` → `Cardiovascular (incl. lipids and thrombosis)`, because rule 36 matches the token `vascular`. It is an ophthalmic indication (anti-VEGF agents, ranibizumab/aflibercept/bevacizumab intravitreally) `[med]`.

### B5. Congenital abnormalities filed as musculoskeletal `[high]`

Line 195: `Congenital Abnormalities` → `Musculoskeletal/other`, via the token `congenital` in rule 46. In a PGx context this term carries teratogenicity annotations (valproate, methotrexate, warfarin in pregnancy) `[med]`. It is a toxicity readout in a reproductive context, and it also has a different experimental unit — the genotype that matters may be the fetus's, not the mother's.

### B6. Neonatal abstinence syndrome: the genotype and the phenotype are in different people `[high for the mapping; med for the mechanism]`

Line 63 maps `Neonatal Abstinence Syndrome` to `adr`, which is the right axis, but the deeper issue is unflagged: for maternal opioid or methadone annotations the drug exposure is the mother's and the measured phenotype is the neonate's. Any grouping, and any later statistical model, must record **whose genome was genotyped**. The same applies to `Premature Birth`, `Abortion, Spontaneous` and `Pregnancy`.

### B7. Applied map disagrees with the documented rules for at least one term `[high]`

`q2_phenotype_term_to_group_map.csv` line 15 assigns `Cardiomyopathy, Dilated` to `adr`, but no ADR regex in `disease_group_rules.tsv` matches that string, while rule 36 (`cardiomyopath`) would send it to Cardiovascular. I could not reproduce the applied label from the delivered config. Either an undocumented override exists or the config in the folder is not the one that produced the map. The *label* is biologically the better one (dilated cardiomyopathy in PGx annotations is overwhelmingly anthracycline cardiotoxicity) `[med]`, so the finding is a provenance/reproducibility defect, not a biology defect. Piece 1 should resolve it, because a rules file that does not reproduce its own output cannot be reviewed.

### B8. The ATC fallback puts tacrolimus biology in the wrong specialty `[high]`

`atc_to_disease_group.tsv` line 21 maps `L04` (immunosuppressants) to **Immunology/inflammatory/rheumatology**, with the note "also transplantation; phenotype text decides when present". The residue table shows **Transplantation received 147 rows from phenotype text and 0 from ATC** `[high: REPORT.md Q2 disease-group table]`, so every L04 row without explicit transplant phenotype text lands in Immunology. CYP3A5–tacrolimus is a CPIC level A pair and the gene's entire clinical meaning is transplant immunosuppression dosing. Mycophenolate mofetil (20 SA rows, no ATC code at all `[high: REPORT.md Q2 drugs-without-ATC table]`) has the same problem from the other direction.

### B9. ATC secondary codes create biologically impossible cells `[high]`

The ATC1 x disease matrix contains `D Dermatologicals x Transplantation = 56 variants`, `D x Substance use = 71`, `S Sensory organs x Transplantation = 18` and `V Various x Substance use = 71` `[high: REPORT.md ATC1 matrix]`. Piece 1 already identified the mechanism for ethanol (D08 and V03 secondary codes). The same artefact applies to tacrolimus/pimecrolimus (D11 topical codes) and to ciclosporin/ophthalmic preparations (S01). These cells are not findings about dermatology or sensory organs; they are an artefact of counting every ATC code a molecule carries. A drug with n ATC codes should not contribute n times to a specialty matrix.

### B10. Antiemetics: A-class default hides supportive oncology care `[med]`

`A` defaults to Gastroenterology/hepatology (line 2). A03/A04 antiemetics — ondansetron and tropisetron, the CPIC CYP2D6 pairs, and metoclopramide — are given mainly for chemotherapy-induced and post-operative nausea, not for GI disease. The `Postoperative Nausea and Vomiting` term is correctly `adr`, but the drug-side ATC fallback contradicts it.

### B11. Genuinely defensible calls I would keep `[med]`

- `Transplantation` ordered before Oncology, so Kidney Transplantation does not become Oncology — correct, and important for CYP3A5 and TPMT/azathioprine.
- `Long QT Syndrome` as a cardiovascular indication versus `Acquired Long QT Syndrome (aLQTS)` as an ADR — exactly the right distinction, and the config comments say so.
- Lipids inside Cardiovascular — correct for a SLCO1B1/statin service.
- `Pain and anaesthesia` ordered before Neurology so that `Neuropathic pain` lands in pain — correct.
- `Cystic Fibrosis` under Respiratory — defensible for a CFTR-modulator service even though the disease is multi-organ.
- Substance use as its own group — correct: CYP2A6/nicotine, CYP2B6/methadone, ALDH2/ethanol and OPRM1 are a coherent block, and it is 26 of the 290 level-1A/1B entities via CYP2A6 alone.

---

## C. Corrected rules, as a concrete list

### C1. Structural changes (do these first)

1. **Split one label into three columns** per SA x drug row: `indication_group`, `effect_axis` (reuse the existing `phenotype_category`: efficacy / dosage / metabolism-PK / toxicity / other), `readout_organ` (skin / marrow / liver / kidney / ear / muscle / CNS / cardiac / metabolic / fetal / none). Populate `readout_organ` from the ADR term, not from the drug.
2. **Never let an ADR-only row inherit an indication from ATC.** Give it `indication_group = "not stated (toxicity annotation)"` and keep the ATC-derived class in a separate column `atc_class_group`, clearly labelled as drug-class provenance. This moves 894 rows out of false indication buckets `[high: REPORT.md residue table]`.
3. **Cap each drug's contribution to the specialty matrix at one ATC code**: use the ATC code whose level-2 prefix matches the drug's primary indication, or, where ambiguous, count the drug once with weight 1/n and report both the weighted and unweighted matrix.
4. **Add a `specimen_axis` column** with values `germline`, `somatic_tumour`, `viral_pathogen`, `other_non_human`, `not_determined`. Nothing in the current pipeline distinguishes these, and the service's entire scope depends on it (see C4).
5. **Add a `genotyped_individual` column** (`patient`, `mother`, `neonate`, `donor`, `not_stated`) for the transplant, pregnancy and neonatal rows.
6. **Make the rules file reproduce the applied map.** Add a test that re-runs the regex set over the 364 terms and diffs against `q2_phenotype_term_to_group_map.csv`; B7 shows at least one term fails this now.

### C2. Term-level corrections to `disease_group_rules.tsv`

7. Anchor `erythema` as `^erythema|erythema multiforme|maculopapular` so it no longer matches *erythematosus*; add `lupus erythematosus|systemic lupus erythematosus` to the Immunology rule, and add a separate ADR term `drug-induced lupus` for when it appears.
8. Move `Hearing Loss` and `Deafness` to `adr` with `readout_organ = ear`; keep an `Ophthalmology/ENT` indication rule for `macular|glaucoma|retinal` only.
9. Move `Suicide` and `suicidal ideation` to `adr` (`readout_organ = CNS`), and keep `Depression`, `Major Depressive Disorder` as the indication.
10. Move `Choroidal Neovascularization` and `Retinal Diseases` to Ophthalmology; narrow rule 36's `vascular` token to `\bvascular disease|arteriosclero|cerebrovascular` so it stops capturing ocular neovascularisation.
11. Move `Congenital Abnormalities` to `adr` with `readout_organ = fetal` and `indication_group = Reproductive/obstetric`.
12. Move `Fractures, Bone`, `bone density` and `Osteoporosis` where the drug is an aromatase inhibitor or a corticosteroid to `adr` (`readout_organ = bone`); keep osteoporosis as an indication only for bisphosphonates and teriparatide (ATC M05).
13. Move `Lead Poisoning` out of Metabolic/endocrine into a new `Toxicology/antidote` group (chelation; the companion is V03 antidotes).
14. Move `Sleep Apnea Syndromes` to Respiratory; keep `Insomnia`, `Narcolepsy` and `Sleep Disorders` in Neurology but tag them `[guess]` — in annotation practice insomnia is as often a psychiatric-drug ADR as an indication.
15. Reclassify `tonsillectomy`, `Laparoscopic sleeve gastrectomy`, `Heart valve replacement`, `Hematopoietic stem cell transplantation` and `gastrectomy` as `kind = procedure_context`, not indications. They describe the exposure setting (codeine after tonsillectomy in children; altered absorption after bariatric surgery; warfarin after valve replacement), and treating them as diseases mixes a setting with a diagnosis.
16. Split `Malignant Hyperthermia` and `Butyrylcholinesterase deficiency` out of `adr` into `kind = pharmacogenetic_susceptibility_trait`. They are heritable traits that are silent until a specific drug exposure, which is a different object from an observed adverse event: the genotype is the trait, and RYR1/CACNA1S/BCHE carriers are reportable before any exposure.
17. Add `Gilbert syndrome` / `Hyperbilirubinemia` handling that distinguishes the constitutive UGT1A1 trait from atazanavir-associated hyperbilirubinaemia, if both appear.
18. Keep `Drug Resistance` as an outcome but add `specimen_axis = viral_pathogen` where the drug is an antiretroviral or an HCV antiviral — those annotations are about the virus's genome, not the host's, and a germline service cannot address them at all.

### C3. Corrections to `atc_to_disease_group.tsv`

19. `M04` (antigout: allopurinol, febuxostat) from Metabolic/endocrine to **Immunology/inflammatory/rheumatology**; the HLA-B\*58:01 hazard is then also carried on `readout_organ = skin`.
20. `L04` (immunosuppressants): make **Transplantation** the default for tacrolimus, ciclosporin, sirolimus, everolimus, mycophenolate and azathioprine-in-transplant, and let phenotype text move the row to Immunology when it names an autoimmune disease — i.e. invert the current precedence. Today 0 rows reach Transplantation via ATC.
21. `A03`/`A04` (antiemetics and prokinetics) to a new **Supportive care / antiemetic** group rather than Gastroenterology.
22. `B03` explicitly to Haematology (iron, folate, erythropoietins) and keep `B01` in Cardiovascular; `B02` (antihaemorrhagics, vitamin K) to Haematology.
23. `G03` (hormonal contraceptives and sex hormones): route the F5/F2 thrombosis annotations to Cardiovascular with `effect_axis = toxicity`, not to Reproductive/obstetric.
24. `S01` ophthalmic beta-blockers (timolol, a CYP2D6 substrate) stay in Ophthalmology, but add the rule from C1.3 so S-coded systemic drugs stop appearing in Transplantation and Substance use.
25. `D11` topical calcineurin inhibitors: exclude from the Transplantation count (artefact B9).
26. `V03` (antidotes, deferasirox, naloxone) to the new **Toxicology/antidote** group, not Other/various.
27. For the 105 SA drugs with no ATC code, add an explicit manual map for the ones that matter: metabolites (`o-desmethyltramadol`, `sn-38`, `cotinine`, `desmethylnaproxen`) should inherit the parent drug's group and be flagged `is_metabolite = true`; regimens (`FOLFIRI`), `radiotherapy` and `leucovorin` get `Oncology` with `is_regimen = true`; `mycophenolate mofetil` gets Transplantation `[high: REPORT.md drugs-without-ATC table]`.

### C4. Somatic versus germline (the correction with the largest commercial consequence)

28. The current `C_nongermline_or_other` class only catches genes that appear in Cancer Genome labels **and in no summary annotation**, which is why it holds 37 genes while **211 of 435 FDA pairs at Testing Required/Recommended/Actionable are Cancer Genome labels and sit in class A by default** `[high: REPORT.md Q3 difficulty summary]`. Replace the gene-level rule with a **pair-level** rule: the `specimen_axis` belongs to the (gene, drug, variant) triple, not to the gene. BRCA1/2, TP53 and KIT are germline in one context and somatic in another.
29. Reclassify `EGFR` immediately. It is currently `A_simple_snv_indel` tagged `[guess] default (not reviewed)` and it carries a **level 1A** entity, `rs121434568` with gefitinib `[high: q4_level12_entities_pharmcat_coverage.csv line 4; q3_gene_difficulty_per_gene.csv line 19]`. That variant is the EGFR p.L858R activating mutation, an acquired tumour mutation `[med]`. A germline WES/WGS service cannot deliver it, and a report that lists it as "not detected" would be true of the germline and useless clinically.
30. Correspondingly, the `Oncology` disease group (806 variants, 378 genes, the largest group) must be split into **germline oncology PGx** (DPYD/fluoropyrimidines, TPMT and NUDT15/thiopurines, UGT1A1/irinotecan, CYP2D6/tamoxifen, MT-RNR1 and SLC28A3/anthracyclines, G6PD/rasburicase) and **somatic tumour markers**. Only the first is in scope. Without this split the oncology headline is not a description of what the service can do.

### C5. Corrections to `gene_difficulty.tsv`

31. `CYP4F2` → `A_simple_snv_indel`. The file itself records the counter-evidence: PharmCAT matches it from VCF and `*3` is a coding SNV. The `[guess]` special-caller label came from the brief, not from biology.
32. `CYP2B6` → keep `B_special_caller`, but change the rationale from a bare paralog claim to the specific one: CYP2B6/CYP2B7 hybrid alleles (\*29, \*30) and the phase requirement for \*6. PharmCAT does match it from VCF, so the class means "VCF call is incomplete", not "no VCF route".
33. Add a fourth class rather than overloading B: `B1_structural_caller_required` (CYP2D6, CYP2A6, GSTM1, GSTT1, UGT2B17, SULT1A1, SMN1, CYP21A2, LPA) versus `B2_allele_typing_required` (HLA-A/B/C/DRB1/DPQB1, KIR) versus `B3_repeat_sizing_required` (SLC6A4, TYMS, DRD4, MAOA, UGT1A1 TA repeat). The mechanisms, the tools and the failure modes are different, and `UGT1A1` currently sits in class A with only a free-text caveat even though its headline allele is a repeat.
34. Add `G6PD` to a new `D_ploidy_or_mosaic` flag: X-linked, sex-aware ploidy required, and heterozygous females are functional mosaics so genotype does not predict enzyme activity. Class A is wrong for a gene where the genotype-to-phenotype step is itself unreliable.
35. Add an `interpretation_burden` column separate from `calling_difficulty`. RYR1 (319 coding positions, 39 level-1A/1B entities) and CFTR (93 positions, 47 entities) are easy to call and hard to interpret; CYP2D6 is the reverse. One column cannot say both, and together RYR1+CFTR+CACNA1S are 88 of the 290 level-1A/1B entities, i.e. 30 % of the "actionable" headline.
36. Mark `IFNL3`, `IFNL4` and `ITPA` with a `therapeutic_relevance` flag. Their drugs are peginterferon and ribavirin, largely displaced by direct-acting antivirals `[guess]`. They inflate the gene count without adding a deliverable.
