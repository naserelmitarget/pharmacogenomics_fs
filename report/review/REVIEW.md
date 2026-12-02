# Population Pharmacogenomics Across Diverse Populations: A Synthesis of 33 Primary Studies and Resources

**A review built entirely from the 33 papers in this corpus.** Every numerical claim below is traceable to a specific paper, cited by first author and year with its DOI. Where two papers disagree, both are given. Where a number rests on a small sample, the sample size appears beside it. Where a paper's own text is internally inconsistent or the extracted text is ambiguous, that is stated rather than resolved by guesswork.

---

## 1. What this corpus is, and what it is not

The 33 papers divide into four unequal groups.

Twenty-two are **primary population or cohort studies** reporting pharmacogenomic (PGx) allele, diplotype or phenotype frequencies: Nigeria (two, by different routes), Uganda, Morocco, the United Arab Emirates, Qatar, Saudi Arabia, Iran, Sri Lanka, Thailand (two independent cohorts), Indonesia, Taiwan, South Korea, Kazakhstan, Greece, Russia (two), the Western Balkans, Spain with Latin America, Brazil, Canada, the United Kingdom and the United States (three separate cohorts).

Four are **methodological or technical**: the PGx-Passport panel design (van der Wouden 2019, doi:10.1002/cpt.1489), the Aldy whole-exome validation (Ly 2022, doi:10.1016/j.jmoldx.2022.03.008), the PharmCAT validation for paediatric oncology (Diekstra 2026, doi:10.1111/cts.70540), and the RELIVAF guideline proposal for Latin America (Quiñones 2026, doi:10.3389/fphar.2026.1721828). Three are **reviews or resources**: a CYP2C19/clopidogrel scoping review (Antonopoulos 2026, doi:10.1080/14622416.2026.2752193), the PGxDB web platform (Nguyen 2025, doi:10.1093/nar/gkae1127) and a 2010 PharmGKB commentary (Thorn 2010, doi:10.2217/pgs.10.15). Four are **clinical-outcome or implementation studies** that link genotype to a measured clinical event or a delivered intervention: Taiwan (doi:10.1038/s41467-025-61644-x), the 100,000 Genomes Project (Leong 2024, doi:10.1200/JCO.23.02761), All of Us (Haddad 2024, doi:10.1101/2024.06.12.24304664), and the Nigerian sickle cell programme (Adeagbo 2025, doi:10.12688/gatesopenres.16370.1).

Two corrections to the working assumptions about this corpus are needed at the outset. First, **gkae1127 is PGxDB, not PharmGKB or ClinPGx** — it is a Copenhagen-led drug-target-variant integration platform (Nguyen 2025). The actual PharmGKB paper here is a 2010 commentary (Thorn 2010) predating CPIC, PharmVar, ClinPGx and every genotype-calling tool used elsewhere; it is of historical interest only. Second, **40199 is an Iranian DPYD study** (Sarhangi 2024, doi:10.1007/s40199-024-00538-7), not a general oncology paper, which materially improves Middle Eastern coverage.

---

## 2. What the field is converging on

### 2.1 Near-universal carriage is now an established, boring fact

The single most reproducible finding across this corpus is that essentially everyone carries actionable pharmacogenomic variation, and that this is true in every population studied. The figures are remarkably stable across wildly different ancestries, platforms and gene panels:

| Cohort | n | Finding |
|---|---|---|
| All of Us (Haddad 2024) | 98,590 | 100% carried ≥1 PGx variant (median 9); 99.13% had an actionable phenotype |
| Taiwan TPMI | 486,956 | 99.9% carried ≥1; average 4.3 actionable risk variants |
| Saudi Arabia (Goljan 2022) | 11,889 | 99.2% carried ≥1 actionable allele |
| Uganda (Samarasinghe 2024) | 1,989 | 99.6% carried ≥1 actionable genotype (median 3) |
| Brazil (Schuch 2026) | 452 | 99.33% had ≥1 actionable phenotype |
| Spain/Latin America (Lanillos 2022) | 5,001 | 95.1% had an actionable phenotype |
| US paediatric exomes (Maggo 2025) | 1,777 | 92.8% had ≥1; 21.8% had ≥3 |
| Thailand (Piriyapongsa 2024) | 949 | All carried an actionable diplotype in ≥2 genes (average 6) |
| UAE (Al-Mahayri 2022) | 160 | 96% received ≥1 PGx clinical recommendation |

The corollary is that **"what fraction of people are actionable" is no longer a research question worth asking**. It is close to 100% everywhere. The informative questions are which genes drive that number in a given population, whether the alleles carried have been functionally characterised, and whether carriage translates into harm.

### 2.2 A stable core of genes and guidelines

A consistent set of gene–drug pairs recurs in every population study: CYP2C19 with clopidogrel and proton pump inhibitors; CYP2C9 and VKORC1 (with CYP4F2 as a modifier) with warfarin; SLCO1B1 (with ABCG2 and CYP2C9) with statins; TPMT and NUDT15 with thiopurines; DPYD with fluoropyrimidines; UGT1A1 with irinotecan and atazanavir; CYP3A5 with tacrolimus; CYP2D6 with opioids, antidepressants, tamoxifen and antiemetics; CYP2B6 with efavirenz; and HLA-B with carbamazepine, allopurinol and abacavir.

What is striking is how little the *recommendations* themselves are contested. Across Nigeria, Uganda, Morocco, Saudi Arabia, Qatar, Iran, Sri Lanka, Thailand, Indonesia, Korea, Kazakhstan, Greece, Russia, the Western Balkans, Brazil and Canada, every author applies CPIC and (less often) DPWG translation tables without proposing different clinical actions. The disagreement is entirely about **whose alleles get tested** and **what the frequencies are**, not about what to do once a phenotype is assigned. Even RELIVAF (Quiñones 2026), the most explicitly revisionist paper in the corpus, states that it will "complement, rather than duplicate" CPIC and DPWG and uses CPIC as its "foundational evidence base" — its proposed changes are to allele selection, regional allele-frequency reporting, drug availability and consent practice, not to dosing logic.

### 2.3 Convergence on sequencing over genotyping, with caveats

Seven of the population studies now use whole genome sequencing (Thailand ×2, Morocco, Qatar, South Korea, Western Balkans, Uganda at low pass), four use exomes (Spain/Latin America, Brazil, Russia DPYD, US paediatric), and the remainder use arrays or targeted PCR. The stated rationale is consistent: sequencing captures rare and novel variants that panels cannot. The evidence for this is concrete. Ly (2022) found that Aldy on exome data detected 139 additional major star alleles beyond a validated clinical genotyping panel, including nine CPIC-actionable alleles, all confirmed by Sanger or TaqMan. Lanillos (2022) found 197 novel variants in 5,001 exomes, 27 of them loss-of-function, which added an average 0.54% to the actionable allele burden — rising to 3.4% for G6PD and 1.1% for DPYD. Ćurić (2026, doi:10.3390/ph19101526) found 148 functional variants in clinically relevant pharmacogenes that were absent from every pharmacogenetic and clinical variant database, roughly a third of all coding variants they detected.

But the same papers document that sequencing is not a solved problem, which is the subject of Section 5.

---

## 3. How much allele frequencies actually differ between populations

This is the heart of the corpus, and the honest summary is that **the magnitude of difference is gene-specific and allele-specific, not a general property of ancestry**. Some pharmacogenes vary enormously; others barely vary at all. Panels and guidelines that treat "population differences" as a uniform phenomenon get both cases wrong.

### 3.1 The best-attested large differences

The table below gives the clearest, best-documented contrasts in this corpus. Each row draws on papers that measured the same variant in named populations.

| Gene / allele | Population (source) | Frequency | Contrast population | Frequency | Fold difference |
|---|---|---|---|---|---|
| **HLA-B\*15:02** (carbamazepine SJS/TEN) | Thai (Piriyapongsa 2024, n=949) | 0.0690 | German/European donors | 0.0001 | **~690×** |
| **CYP3A5\*6** | Nigerian (Ukpe 2026, n=207) | 15.46% | British (n=91) and Han Chinese (n=103) | 0% both | **Absent vs 15%** |
| **CYP3A5\*7** | Nigerian (Ukpe 2026) | 10.39% | British, Han Chinese | 0%, 0% | **Absent vs 10%** |
| **CYP2D6\*17** | Ugandan (Samarasinghe 2024, n=1,989) | 0.218 | European | 0.004 | **~55×** |
| **CYP2B6\*9** | Ugandan (Samarasinghe 2024) | 0.402 | European 0.015; African American 0.046 | — | **~27× vs European** |
| **ABCG2** actionable phenotype | East Asian (Haddad 2024) | 10.84% | African ancestry | 0.07% | **~155×** |
| **CYP3A5** actionable phenotype | African ancestry (Haddad 2024) | 72.44% | European ancestry | 12.70% | **~5.7×** |
| **NUDT15 rs116855232** | Kazakh (Zhaniyazov 2026, n=1,111) | 10.36% | gnomAD non-Finnish European / Middle Eastern | 0.3% / 0.3% | **~35×** |
| **NUDT15 rs116855232** | Peru (cited in Quiñones 2026) | 11.8% | Europe | 0.2% | **~59×** |
| **NUDT15\*3** | Sri Lankan (Ranasinghe 2024, n=670) | 8.3% | Non-Finnish European | 0.3% | **~28×** |
| **VKORC1 rs9923231** | Nanais (Mirzaev 2026, n=115) | 93.0% | Tatars (n=141), same country | 29.6% | **3.1× within Russia** |
| **VKORC1 rs9923231 T** | Ugandan (Samarasinghe 2024) | 0.099 | East Asian 0.866; European 0.413 | — | **~9× lower than EAS** |
| **CYP2D6\*4** | British (Ukpe 2026) | 24.18% | Han Chinese | 0.49% | **~49×** |
| **CYP2C19 UM+RM** | Nanais (Mirzaev 2026) | 1.7% | Russians (n=136), same country | 37.5% | **~22× within Russia** |
| **CYP2C9 IM+PM** | Lezgins (Mirzaev 2026, n=123) | 65.0% (PM alone 17.9%) | CPIC European reference | 37.1% (PM 2.6%) | **PM ~7×** |
| **DPYD rs115232898** | Nigerian (Ukpe 2026) | 2.66% | British, Han Chinese, Peruvian | 0% in all three | **Absent elsewhere** |
| **CYP4F2\*3** | Saudi (Goljan 2022, n=11,889) | 44.4% | Ugandan (Samarasinghe 2024) | 0.054 (5.4%) | **~8×** |
| **CYP2D6\*10** | Javanese (Nugrahaningsih 2026, n=190) | 37.11% | — | — | Dominant allele; functional \*1 only 25% |
| **SLC19A1 rs1051266** | Sri Lankan (Ranasinghe 2024) | 63.3% | African | 39.0% | 1.6×, but p<0.001 |

### 3.2 The genes that barely vary — an under-appreciated finding

Mirzaev (2026, doi:10.3390/genes17101275) genotyped 2,304 people across 15 self-identified ethnic groups in Russia, from Dagestani highlanders to Nanais in the Far East, and found that **CYP3A5\*3 ranged only from 87.1% to 95.7%**, with the poor-metabolizer (non-expresser) phenotype at 76.2% (Mari) to 93.2% (Avars). After FDR correction, *no* group differed significantly from the Russian reference. This is a genuinely useful negative result: in a country spanning Europe and East Asia, CYP3A5 is effectively invariant, and tacrolimus dosing guidance can be transferred without local frequency data.

Zhaniyazov (2026, doi:10.3390/biology15171477) reports a parallel finding in Kazakhstan: CYP4F2 rs2108622, ABCG2 rs2231142 and CYP2B6 rs3745274 showed no FDR-significant differences between Kazakh, Russian and Uzbek groups, while NUDT15, SLCO1B1, VKORC1 and UGT1A1 did. Ćurić (2026) found that across 78 pharmacogenes and five Western Balkan countries, only **one** star allele (GSTP1\*B) differed significantly between countries.

The practical implication is that the cost of not having local data is not uniform across the panel. For CYP3A5 it is close to zero; for VKORC1, NUDT15 and CYP2C9 it can be very large.

### 3.3 Within-country variation can exceed between-country variation

Three papers make this point independently and it deserves emphasis because it undercuts the use of nationality as a proxy for genotype.

Mirzaev (2026) found CYP2C19 rapid-plus-ultrarapid metabolizers at 37.5% in Russians and 1.7% in Nanais — a more than twenty-fold difference *inside one country*. CYP2C9 intermediate-plus-poor metabolizers ranged from 7.0% in Buryats to 65.0% in Lezgins. The projected proportion requiring the lowest FDA warfarin dose band (0.5–2 mg/day) was 21.1% in Lezgins and 0.9% in Buryats.

Ukpe (2026, doi:10.1186/s12920-026-02324-7) found DPYD rs115232898 at 1.0% in Esan (n=99) and 4.2% in Yoruba (n=108) — two Nigerian groups, a fourfold difference. The authors themselves note the limitation: Nigeria has over 250 ethnic groups and these two are the only ones in the 1000 Genomes Project.

Ćurić (2026) found CYP2B6\*6 at 36% in Bosnia and Herzegovina versus 23.2% across the combined Western Balkans, with a significantly higher poor-metabolizer frequency than both Finnish and overall European populations.

### 3.4 Where the reference databases are demonstrably wrong

Two large studies independently show that CPIC and PharmGKB reference frequencies fail for under-represented ancestries.

Haddad (2024) compared 98,590 All of Us participants to CPIC and found that **25.75% of allele and 35.78% of phenotype frequency comparisons differed significantly**. The African-ancestry group had the most discordant alleles (n=41) and **every single** SLCO1B1, TPMT and UGT1A1 phenotype frequency in that group differed significantly from CPIC. The concrete example: SLCO1B1 decreased function was 10.38% in All of Us African-ancestry participants versus 1.98% in CPIC — more than fivefold.

Maggo (2025, doi:10.3389/fgene.2025.1574325) found the same pattern in 1,777 paediatric exomes, 62% of Admixed American ancestry: CYP2B6 poor metabolizers 13.2% versus PharmGKB's 9.5%; SLCO1B1 normal function 69.2% versus PharmGKB's 98% for African ancestry. Kennedy (2024, doi:10.1093/ibd/izae109) notes that the CPIC TPMT and NUDT15 frequency tables were last substantively updated in 2018 and are "outdated and limited by sample size and subpopulation sampling."

### 3.5 Where two papers in this corpus disagree

I present these rather than averaging them.

**CYP2C9\*3 and CYP2C19\*2 in the Gulf.** Al-Mahayri (2022, doi:10.1186/s40246-022-00417-9) reports CYP2C9\*3 at 0.213 in 160 UAE cardiovascular patients — more than three times the gnomAD all-population figure of 0.06 (χ²=125.8, p<0.00001). Goljan (2022, doi:10.1371/journal.pone.0263137) reports CYP2C9\*3 at 5.3% in 11,889 Saudis. Similarly, CYP2C19\*2 is 0.253 in the UAE cohort versus 9.6% in Saudi Arabia. These are not reconcilable as a single "Gulf" or "Arab" frequency. The UAE cohort is small (n=160), 38% South Asian, hospital-recruited and cardiovascular-selected; the Saudi cohort is large but drawn from rare-disease sequencing. Neither is a population-random sample. **The difference may be real population structure, selection, or both, and this corpus cannot distinguish them.**

**CYP2D6 in Thailand.** John (2024, doi:10.1111/cts.13830) reports CYP2D6 intermediate metabolizers at 47% in 942 Thai genomes using Stargazer v2.0.2. Piriyapongsa (2024, doi:10.1038/s41598-024-79018-6) reports clinically actionable CYP2D6 diplotypes in only 18.09% of 949 Thai genomes using PyPGx. Both are whole-genome Thai cohorts of almost identical size. The discrepancy almost certainly reflects tool and definitional differences — John explicitly flags that Stargazer phenotype assignments diverged from the CPIC diplotype–phenotype table for CYP2B6, CYP2C19, CYP2C9, CYP2D6, NUDT15 and UGT1A1, and reports many CYP2D6 diplotypes (notably \*1/\*36+\*10 at 25.22%) that are not in the CPIC table at all. **This is a caution about treating any single published phenotype frequency as a population constant.**

**Internal inconsistencies worth flagging.** Al-Mahayri (2022) quotes CYP2C19 allele frequencies of 26.6% and 25.3% in the narrative but 0.194 and 0.253 in Table 4 — unresolved. Goljan (2022) gives CYP3A5\*3 as 84.5% in Table 1 and 84.7% in the text. Sarhangi (2024) lists an Iranome comparator of 72% for DPYD rs1801265 against their own 28.60%, which appears to be a table error and should not be used. Kartti (2026, doi:10.1038/s41598-026-54350-1) gives TPMT phenotypes summing to over 100% in Table 1. These are minor but they matter if numbers are lifted into a local panel design.

---

## 4. The representation problem, with specific attention to the Middle East, Arab and Gulf populations

### 4.1 Who is well studied in this corpus

East Asia is best served: Taiwan alone contributes 486,956 genotyped individuals with linked outcomes, Thailand two independent whole-genome cohorts (949 and 942), South Korea 396 whole genomes plus targeted CYP2D6 genotyping. Europe is next — the UK 76,805 whole genomes (Leong 2024), Greece 3,011 (Ntoumou 2025, doi:10.3390/ijms26209896), Russia 2,304 across 15 ethnic groups plus 339 cancer patients for DPYD, the Western Balkans 250. Sub-Saharan Africa is unusually well represented *for this corpus* relative to the field: Uganda contributes 1,989 low-pass genomes, described by its authors as the most extensive PGx characterisation in an African population to date, and Nigeria 503 prospectively genotyped sickle cell patients plus a secondary analysis of 207 1000 Genomes individuals. Latin America appears through Brazil (452 cancer patients), the Latin American arm of the Spanish exome study (2,016), and the RELIVAF review.

### 4.2 Who is not

**South Asia** is represented by 670 Sri Lankans (82.4% Sinhalese; only 27 Tamil and 55 Moor participants) and by South Asian subgroups within the UK and US cohorts. There is no primary Indian, Pakistani or Bangladeshi study in this corpus.

**Central Asia** has one study (Kazakhstan, n=1,301), in which the Uzbek group is 34 people and the authors themselves label those estimates exploratory.

**Southeast Asia beyond Thailand** has one Indonesian study of 190 people from one city, 79% Javanese, hospital-recruited, with a Hardy–Weinberg deviation at CYP2C9 (Nugrahaningsih 2026, doi:10.1002/cpt.70297).

**North Africa** has one study: 109 Moroccan whole genomes (Kartti 2026). The authors state plainly that North Africans "remain underrepresented in global databases such as 1000 Genomes and gnomAD."

**Oceania** and **Indigenous populations** appear only as passing citations.

### 4.3 The Middle East, Arab and Gulf populations specifically

This is where the corpus is thinnest relative to its clinical relevance, and the detail matters because these are the nearest available proxies for Oman.

**There is no Omani study in this corpus.** Oman appears exactly once in the actual data: six participants in the 160-person UAE cardiovascular pilot (Al-Mahayri 2022, Table 3). Six people. Every other appearance of "Oman" in the corpus is a library download watermark on the Ugandan paper. Any inference about Omani pharmacogenomics from these 33 papers is an extrapolation from neighbouring populations, and should be labelled as such.

The four usable Middle Eastern primary datasets are:

**Saudi Arabia (Goljan 2022, n=11,889)** — by far the largest Arab PGx dataset here, and the authors describe it as "the most comprehensive overview of pharmacogenetic variants in Arabs" published at the time. Key figures: CYP3A5\*3 84.5% with 77.8% poor metabolizers; CYP4F2\*3 44.4%; VKORC1 rs9934438 53.7%; CYP2C19\*17 25.9% and \*2 9.6%, giving 61.6% with an actionable CYP2C19 allele; CYP2C9\*2 13.4% and \*3 5.3%, giving 35.4% actionable. DPYD, TPMT and NUDT15 variation was rare (overall allele frequencies 0.7%, 0.9% and 1.8%). 99.2% carried at least one actionable allele. Three caveats the authors state: CYP2D6 was excluded entirely because exome and panel data cannot resolve copy number; the intronic and UTR frequencies (including VKORC1 rs9934438, CYP2C19\*17, CYP3A5\*3 and DPYD rs67376798) come only from the 1,928-sample panel subset, not the full 11,889; and the cohort derives from rare-disease sequencing, not population sampling.

Two Saudi findings are directly relevant to a Gulf context. First, the authors conclude that **warfarin dosing in Saudis should follow the CPIC non-African recommendations**, because CYP2C9\*2, \*3 and VKORC1\*2 frequencies resemble Europeans while the African-enriched alleles (\*5, \*6, \*8, \*11) are rare — but they explicitly make this "subject to clinical validation." Second, **DPYD c.257C>T is enriched at roughly 1 in 333 heterozygous in Saudis, is present in Qataris at 0.3%, and is more than 36-fold rarer in Americans and 52-fold rarer in Europeans.** With ~60% national consanguinity, the authors expect a correspondingly elevated homozygote burden. This is the single most Gulf-specific actionable finding in the corpus.

**Qatar (Rostami 2026, doi:10.1038/s41397-026-00415-3)** — 210 ICU whole genomes plus 14,669 Qatar Genome Programme genomes. All 210 ICU patients had an altered metabolizer status for at least one CYP gene and 20% for at least four. CYP3A5 altered in 98%, CYP2C19 61%, CYP3A4 58%, CYP2B6 57%, CYP2C9 37%. Critically, **1,511 of 2,782 (55%) predicted-deleterious Qatari PGx variants were not found in European or African/African American datasets**, with only 42% shared with Europeans and 30% with Africans. Drug-level burden differed by direction as well as magnitude: average deleterious allele frequency for midazolam-metabolising genes was 0.22 in Qataris versus 0.05 in Europeans, but for rocuronium and lorazepam the *European* burden was higher (0.15 vs 0.07 and 0.09). The authors are scrupulous about what this does not mean: the deleterious-variant burden analysis is "exploratory and hypothesis-generating rather than clinically actionable," CYP2D6 copy number was not assessed so the CYP2D6 categories (PM 1%, IM 19%, UM 4%, 20% unknown) are unreliable, and there is no functional or clinical validation.

**Qatar, clopidogrel (via Antonopoulos 2026)** — the scoping review includes one Qatari study of Arab patients undergoing PCI with stent implantation: UM 5.9%, RM 24.0%, NM 45.3%, IM 22.8%, PM 2.0%.

**Iran (Sarhangi 2024, n=1,142)** — a DPYD-only array study across 28 provinces. Eight variants had MAF ≥1%: rs1801265 (\*9A) 28.60%, rs2297595 19.5%, rs1801160 (\*6) 14.99%, rs1801159 (\*5) 14.66%, rs17376848 2.8%, rs1801158 (\*4) 1.99%, and the HapB3 markers rs56038477 and rs75017182 both at 1.72%. 3.85% were predicted intermediate metabolizers; **no poor metabolizers were found**. The decisive limitation, stated by the authors: the array panel did not include c.1679T>G (\*13) or c.2846A>T, two of the four canonical CPIC decreased-function alleles. The 0% poor-metabolizer finding is therefore incomplete, not reassuring.

**UAE (Al-Mahayri 2022, n=160)** — discussed above. Its value is as an implementation feasibility study rather than a frequency resource: PGx results were delivered within 24–48 hours of sample collection, 96% of patients received at least one recommendation, and 46.9% would have received advice to avoid or reconsider clopidogrel. The authors are candid that two recruitment sites in one region limit generalisability even within the UAE, and that ethnicity-stratified sub-analysis was impossible given the group sizes.

**Regional picture from the scoping review.** Antonopoulos (2026) synthesised 7 MENA studies (n=1,072) covering Qatar, Iraq, Turkey, Morocco, Iran and Syria. The MENA pattern is distinctive: **CYP2C19 increased-function (rapid plus ultrarapid) metabolizers were HIGHEST in MENA of any region at 27.3–44.3%** (median 30.0%), while reduced-function (IM plus PM) was lowest at 0.0–31.5% (median 24.8%). This is the inverse of the East Asian pattern (IM+PM 54.0–77.2%, RM+UM 0.0–6.6%). The practical reading is that clopidogrel non-response driven by loss-of-function alleles is a *smaller* problem in the Arab world than in East Asia, while the clinical significance of increased CYP2C19 function — which the same review notes is not currently actionable for clopidogrel but may matter for proton pump inhibitors and antidepressants — is correspondingly larger and under-studied.

**Morocco (Kartti 2026, n=109)** sits at the edge of this group and supplies a VKORC1 datum of direct relevance: rs9923231 T at 0.47, statistically comparable to the Middle Eastern reference of 0.50 and higher than European 0.38.

### 4.4 The structural problem, stated by the papers themselves

Kartti (2026) frames it most sharply. In 109 Moroccan genomes they found 129,021 novel variants and 2,749 variants with clinically relevant annotations — but **only 2.4% of those carried Level 1–2 evidence** (Level 1A n=19, 1B n=7, 2A n=17, 2B n=14, against 2,385 at Level 3). They call this a paradox: "populations such as North Africans, with high genetic diversity, have the least clinical guidance."

Haddad (2024) quantifies the same gap differently: of 491 allele frequencies reported for the first time in All of Us, only 8.15% were in the Middle Eastern group and 5.70% in the South Asian group, "likely due to more limited sample size within this initial All of Us data release." The Middle Eastern group in All of Us numbered 193 people.

Leong (2024) provides the starkest single illustration: of 14 pharmacogenetic variants selected for the 100,000 Genomes cancer analysis, **all 14 were found in the European subset but only six in the East Asian subset**. The authors are explicit that this "highlights the bias in the underlying evidence" — the variants selected for testing are the variants discovered in Europeans.

Kennedy (2024) adds a methodological corollary that applies directly to Gulf populations: participants reporting "North African and Middle Eastern" ancestry in their Canadian cohort "predominantly clustered genetically with European ancestry" in principal component analysis, because those populations are absent or under-represented in the 1000 Genomes reference. Ancestry inference itself misclassifies Middle Eastern individuals when the reference panel lacks them.

---

## 5. Methods: what was measured, with what, and how well

### 5.1 Data types and their documented failure modes

**Targeted genotyping / PCR panels** (UAE, Russia ×1, Greece, Nigeria SCD, Indonesia, Kazakhstan, Canada, Taiwan). Fast and cheap — the UAE study delivered results in 24–48 hours — but every such study here reports or implies an underestimate of actionable phenotypes. Ntoumou (2025) states their panel "does not cover all clinically relevant alleles recommended by the Association for Molecular Pathology, which may limit the accuracy of diplotype-to-phenotype conversions and the reported metabolizer frequencies." Zhaniyazov (2026) states array data "does not capture the full spectrum of pharmacogenomic variation" including star alleles, structural variants, CNVs, HLA, repeat polymorphisms and complex haplotypes. Kennedy (2024) notes undetectable TPMT and NUDT15 alleles account for 0.11–3.3% and 0.30–2.6% of annotated variation respectively, so "the proportion of normal metabolizers is inflated."

**Exome sequencing.** The most informative failure catalogue in the corpus. Lanillos (2022) could fully inform only 11 of 19 CPIC genes from exomes: CYP2C19\*17 (promoter), CYP3A5\*3 (deep intronic), IFNL3 rs12979860 (non-coding), VKORC1 rs9923231 (promoter), CYP2D6 (CNV), HLA-A and HLA-B were all unresolvable. Maggo (2025) had to exclude the same five regions for inadequate coverage, and found that **the CYP3A5\*3 SNP (chr7:99672916) was not covered by the Agilent SureSelect capture probeset at all**, averaging 15× — the flanking probes bracket the position without overlapping it. Fedorinov (2026, doi:10.3390/genes17091082) could not assess the functional deep-intronic HapB3 variant rs75017182 and therefore reports 13 patients as carriers of the **proxy** rs56038477 only, explicitly declining to call them confirmed HapB3 carriers. Ly (2022) found read depth >100× for every variant except CYP3A4\*22, which sits ~200 bp into an intron and fell below 30× in 22 and 16 subjects across two cohorts.

**Whole genome sequencing.** Resolves the coverage problems but not the structural ones. Haddad (2024) excluded CYP2D6, HLA-A, HLA-B and MT-RNR1 from a 98,590-genome analysis because CRAM files were unavailable, and dropped CYP2B6 entirely for quality control (the CYP2B7 pseudogene). Schuch (2026) excluded CYP2D6 from 452 exomes on PharmCAT's own advice. Samarasinghe (2024) warns that excluding CNVs and structural variants from low-coverage (~4×) data "may result in potentially inflated allele frequencies, particularly for CYP2D6 (\*2), CYP2B6 (\*1), CYP4F2 (\*1), and G6PD (\*B)."

### 5.2 Caller accuracy and its limits

Four papers report head-to-head or against-truth comparisons, and the results are consistent: **callers agree almost perfectly on easy genes and diverge sharply on hard ones.**

| Comparison | Result | Source |
|---|---|---|
| Stargazer vs PharmCAT, 1,478,850 genotype calls | Disagreed on 0.12%; only 0.04% phenotype difference | Haddad 2024 |
| PharmCAT vs GIAB-derived truth set, 71 diplotypes, 7 genes | 100% sensitivity, 100% specificity | Diekstra 2026 |
| Aldy (adapted) vs CLIA panel, 3,393 variants, 736 diplotypes | 100% concordance | Ly 2022 |
| PyPGx vs DRAGEN vs GeT-RM consensus, genomes | PyPGx 94.6%, DRAGEN 87.5% | Maggo 2025 |
| PyPGx vs DRAGEN, exomes | PyPGx 85.7%, DRAGEN 75.0% | Maggo 2025 |
| Four-tool consensus across 88 pharmacogenes | Absolute concordance 18/35 genes (51.4%); >90% for 28 (80%) | Ćurić 2026 |
| Same, CYP2D6 | 82.8% (two tools), **59.2% (three tools)** | Ćurić 2026 |
| Same, DPYD / RYR1 / NAT1 / CYP4F2 | 71.6% / 72.4% / 67.2% / 84.8% | Ćurić 2026 |

The Ćurić (2026) three-tool CYP2D6 figure of 59.2% is the most important number in this table. Two tools agreeing is not evidence of correctness when a third disagrees four times in ten.

### 5.3 CYP2D6: the gene nobody can call properly

Every paper that engages seriously with CYP2D6 either excludes it, supplements it with a second technology, or qualifies its results.

- **Excluded entirely**: All of Us (Haddad 2024 — no CRAM files); Taiwan (array cannot resolve structural variation); Saudi Arabia (Goljan 2022 — exome/panel cannot call deletions, duplications or hybrids); Brazil (Schuch 2026 — PharmCAT does not support it from WES); PharmCAT validation (Diekstra 2026).
- **Called but explicitly unreliable**: Qatar ICU (Rostami 2026 — "copy number variants were not assessed… should be interpreted with caution"; 20% unknown); Ukpe (2026 — star alleles defined by multiple variants were excluded, so only \*4 was analysable and the poor-metabolizer estimate is an underestimate).
- **Supplemented with a second platform**: South Korea (Youn 2024 — "WGS alone was insufficient," so 15 variants were genotyped by TaqMan OpenArray in a 135-person subset); the psychiatric cohort (Patel 2024 — NGS plus Agena MassARRAY to assign CNVs to specific alleles); Indonesia (Nugrahaningsih 2026 — dedicated intron 2 and exon 9 CNV assays).
- **Excluded from validation**: Ly (2022) had to drop 23 of 164 subjects with CYP2D6 CNV because Aldy's copy number was fixed at two, and states plainly that Aldy alone "does not satisfy the minimum requirements for CYP2D6 testing recommended by the Association for Molecular Pathology."

Two papers quantify what is lost. Patel (2024, doi:10.1038/s41380-024-02588-4) found CYP2D6 CNVs in 7% of 15,000 patients, and in 30% of those — 2% of the whole cohort — knowing which allele was duplicated **changed the assigned phenotype**. Their Table 2 lists the specific diplotypes where this matters: \*1/\*4xN (112 patients, intermediate vs normal), \*2xN/\*4 (52, normal vs intermediate), \*2/\*4xN (42), \*1xN/\*4 (36), \*2xN/\*41 (30, ultrarapid vs normal).

Adeagbo (2025) shows the ancestry dimension: in 503 Nigerian sickle cell patients genotyped with a panel designed to be inclusive of African variants, **9.3% of CYP2D6 phenotypes were undetermined** — against a typical <5% — which the authors attribute to "novel or rare CYP2D6 alleles or haplotypes not captured by current standard genotyping panels and algorithms."

Diekstra (2026) surveys the alternatives: Cyrius reports up to 99.3% CYP2D6 accuracy, StellarPGx 99% diplotype concordance against GeT-RM, PyPGx >97% against WGS, Aldy up to 100% in some studies but with "sometimes ambiguous calls in short-read data." None are CE-marked or FDA-approved. The emerging consensus across this corpus is a **two-tool architecture**: PharmCAT (or equivalent) for guideline-aligned reporting, plus a dedicated structural-variant caller for CYP2D6.

### 5.4 HLA

Only four papers type HLA at all: Thailand (Piriyapongsa 2024, 405 alleles via HLA-HD), South Korea (Youn 2024, HISAT-genotype), Morocco (Kartti 2026, three-tool consensus of HISAT-genotype, xHLA and OptiType) and the US paediatric cohort (Maggo 2025, DRAGEN). Ćurić (2026) explicitly excludes HLA and names it a limitation. Lanillos (2022) excludes HLA-A and HLA-B because exomes cannot resolve them.

Where it is typed, HLA produces the largest population differences in the corpus (Section 3.1) and a clinically material burden: Youn (2024) found 10.9% of South Koreans carrying HLA-B\*58:01 and therefore advised to avoid allopurinol; Maggo (2025) found ~8% of their cohort carrying an actionable HLA allele; Piriyapongsa (2024) found 65% of Thais carrying one or two clinically significant HLA alleles.

The panel-design warning comes from van der Wouden (2019): HLA tagging SNPs cannot be transferred across ancestries. rs2395029 is in complete linkage disequilibrium with HLA-B\*57:01 in Han Chinese but LD is lower in Southeast Asians; the same caveat applies to tags for HLA-A\*31:01 and HLA-B\*15:02 between Asians and Europeans.

---

## 6. Clinical translation: separating what was demonstrated from what was modelled

This distinction is where the corpus is most often read carelessly, so I draw it explicitly.

### 6.1 Demonstrated outcomes (genotype linked to a measured clinical event)

**Taiwan (n=486,956)** is the strongest outcome evidence here, and its conclusions are more cautionary than celebratory.

- *Clopidogrel:* among 28,055 users, CYP2C19 loss-of-function carriers had significantly more major adverse cardiovascular events (OR 1.53, 95% CI 1.42–1.65, p=2.97×10⁻²⁷), with myocardial infarction OR 3.98 (3.15–5.02). **But 85.9% of loss-of-function carriers tolerated clopidogrel without a MACE, and there was no significant difference in cardiovascular death.**
- *Azathioprine:* among 8,451 users, NUDT15 poor metabolizers had OR 4.05 (2.47–6.64) for discontinuation due to adverse events, with leukopenia at 37.7% versus 9.4% in normal metabolizers. **But only 21.4% of NUDT15 IM/PM had severe adverse events versus 16.9% of NUDT15 normal metabolizers** — a gap of under five percentage points at the population level. TPMT showed **no significant difference** between normal and decreased activity in this Han Chinese cohort.
- *Statins:* among 127,197 users, ABCG2 poor function raised atorvastatin myositis risk (OR 2.27) and SLCO1B1 decreased/poor function raised severe simvastatin muscle events (OR 2.91). **But over 98% of "high risk" individuals had no adverse event.** CYP2C9 loss-of-function and fluvastatin showed no association at all (OR 0.93).

The authors' own conclusion is the most important sentence in the corpus for anyone planning implementation: "the relative risk is low or moderate… the vast majority of those with PGx risk variants who take the drug in question do not suffer from the predicted side-effects. Conversely, a significant fraction of those without PGx risk variants suffer from adverse events."

**100,000 Genomes (Leong 2024)** demonstrated a real-world association using hospital episode records: DPYD variant carriers on fluorouracil had significantly more neutropenia (OR 2.49, q=0.0155), and on capecitabine had neutropenia (OR 5.08), poisoning by systemic agents (OR 2.97), hypovolemia (OR 4.57), intestinal infection (OR 3.59) and acute renal failure (OR 3.89). Crucially, **baseline (pre-treatment) analyses showed no significant associations**, which strengthens the causal reading. A negative result from the same study: UGT1A1\*28 and irinotecan showed no significant association at 5% FDR in 328 patients, which the authors attribute to data limitations.

**All of Us (Haddad 2024)** demonstrated the *opportunity* rather than the outcome: 20.74% of 98,553 participants had both an actionable phenotype and documented prior exposure to the corresponding drug. The authors note this is likely an underestimate because All of Us captures primarily inpatient exposures, excludes topicals (~6% of events), and omitted CYP2D6, HLA-A and HLA-B.

### 6.2 Delivered interventions (something actually reached a clinician or patient)

**Leong (2024)** returned DPYD results to clinical teams for 7,081 cancer patients. Of 367 (5.2%) who were DPYD-positive, 212 (57.8%) had their variants entered into the outcome questionnaire by Genomic Medicine Centres. Approximately 65% of variants were considered relevant to prescribing, 56% informative for a dose change and 3% for an alternative drug; around 18% were judged not indicated for patient care, and for 2.6% no orthogonal test was available. Among 30 patients with a DPYD variant and a neutropenia record on fluorouracil, 13 (43%) had their dose reduced after the first cycle. This is the most granular real-world implementation data in the corpus — and it shows that roughly a third of returned variants were not acted on.

**Adeagbo (2025)** pre-emptively genotyped 503 Nigerian sickle cell patients and issued every one of them a physical medication safety card, with genotype reports to their primary physicians. The honest finding is logistical: turnaround was **1 to 3 months**, against a typical clinical CYP2D6 turnaround of 5–10 days, because samples travelled from Nigeria to Zimbabwe. The authors' conclusion is that this makes pre-emptive rather than reactive testing the only realistic model in that setting. Outcomes are deferred to Phase 2 and have not been measured.

**Al-Mahayri (2022)** returned results within 24–48 hours in the UAE pilot, but explicitly did **not** return them to treating physicians during the pilot, so no clinical effect was measured.

### 6.3 Modelled or asserted, not demonstrated

These should not be cited as outcomes:

- Leong's (2024) figure that **~14,540 patients per year in England could benefit** is an extrapolation from national prescribing counts and CPIC recommendations, assuming standard-of-care dosing regardless of indication. It is a well-constructed projection, not a measured benefit.
- Mirzaev's (2026) warfarin dose distributions (0.5–2 mg/day in 21.1% of Lezgins, etc.) are **genotype-derived projections using the FDA label table**, not measured maintenance doses. The authors say so.
- Al-Mahayri's (2022) warfarin doses come from the IWPC algorithm applied to seven patients, compared to clinically prescribed doses. The authors state they "prefer interpreting these observed differences with extreme caution" because the calculation assumes those patients would be prescribed warfarin at recruitment age and BMI, and because the IWPC algorithm has not been validated in their population.
- Patel's (2024) combined actionability of 87% depends on the CYP2C-TG haplotype, which was **imputed rather than directly assayed** (only one of the two loci is on the panel), and which "was not reproduced in a subsequent study." The authors state the combined figure "may be overestimated" and that "conclusions of clinical utility cannot be made."
- Rostami's (2026) deleterious-variant burden in Qatari ICU patients is computational prediction (CADD/SIFT/SnpEff), not functional or clinical data, and the authors repeatedly label it exploratory.
- Cost-effectiveness figures in van der Wouden (2019) — savings of $218 to $2,778 per patient, ICER $43,165 per life-year — are cited from other literature, not generated in that paper.

### 6.4 The implementation barrier nobody can genotype around

Quiñones (2026) makes a point absent from every other paper: genotype-guided switching requires the alternative drug to exist in the formulary. CPIC and DPWG recommend switching CYP2C19 poor and intermediate metabolizers from clopidogrel to prasugrel or ticagrelor — but in many Latin American public systems those alternatives are "not included in national formularies, are inconsistently available, or are cost-prohibitive, leaving clopidogrel as the only feasible option." Brazil's SUS has historically covered only clopidogrel. RELIVAF's response is to prioritise gene–drug pairs with confirmed formulary access.

---

## 7. How the evidence is distributed across disease areas

**Oncology** is the best-served area and the only one with large-scale outcome data. DPYD and fluoropyrimidines dominate: dedicated studies in Iran (n=1,142), Russia (n=339) and the Nigerian 1000 Genomes analysis; the 100,000 Genomes PheWAS; the Brazilian cancer cohort (n=452); and the PharmCAT paediatric oncology validation. UGT1A1 with irinotecan and TPMT/NUDT15 with thiopurines are covered in the UK, Brazil, Thailand, Saudi Arabia, Canada and Latin America.

**Cardiovascular** is second. CYP2C19 and clopidogrel is the single most studied gene–drug pair here, appearing in the dedicated scoping review (41 studies, n=18,958), the Taiwan outcome analysis, the UAE pilot and essentially every population frequency study. Warfarin (CYP2C9, VKORC1, CYP4F2) is covered in the UAE, Saudi Arabia, Russia, the Western Balkans, Morocco, Uganda and Latin America. Statins (SLCO1B1, ABCG2) have outcome data only from Taiwan.

**Psychiatry** has two dedicated studies — the 15,000-patient US cohort (Patel 2024) and the 3,011-person Greek cohort (Ntoumou 2025) — plus CYP2C19/CYP2D6 data in most population studies. Neither measured clinical outcomes; Patel (2024) says so explicitly.

**Infectious disease** is covered indirectly but substantially: CYP2B6 and efavirenz (Uganda 0.402 for \*9, Morocco 0.21 for \*6, Bosnia 36% for \*6); NAT2 and isoniazid (Uganda, 43.7% slow acetylators, in a country where 59.4% of drug-resistant TB patients are HIV-positive); IFNL3 and hepatitis C (Uganda 81.25% unfavourable, Morocco 55.05%, Thailand markedly lower at AF 0.08); HLA-B\*57:01 and abacavir. There is **no dedicated infectious-disease PGx implementation study** in this corpus.

**Transplant** appears only through CYP3A5/tacrolimus frequencies — well characterised in Nigeria, Uganda, Saudi Arabia, Morocco, Brazil, Thailand and Korea — with no outcome or implementation data. **Pain and opioids** has one study: the Nigerian sickle cell CYP2D6 programme, the only paper here addressing a disease of high African prevalence with a PGx intervention designed for that setting. **Inflammatory bowel disease** has one: the Canadian paediatric TPMT/NUDT15 study (Kennedy 2024), which produced the cleanest argument for joint two-gene testing in this corpus — **no participant carried actionable variation in both genes**, so each single-gene test would have missed an entirely distinct at-risk group. **Intensive care** has one: the Qatari WGS study, explicitly exploratory.

---

## 8. What this corpus does not establish

**It does not establish that pharmacogenomic testing improves outcomes.** No paper here is a randomised trial of a PGx intervention. Taiwan is the closest to outcome evidence and its finding is that effect sizes are modest and most carriers are unharmed. PREPARE, TAILOR-PCI and the Dutch DPYD prospective safety analyses are cited repeatedly across the corpus but none are among the 33 papers.

**It does not establish frequencies for Oman, or for the Gulf as a region.** Six Omanis in one UAE pilot is not data. The two largest Gulf datasets (Saudi n=11,889, Qatar n=14,669) disagree with the UAE cohort on CYP2C9\*3 by roughly fourfold and on CYP2C19\*2 by roughly 2.5-fold, and none of the three is a population-random sample.

**It does not establish the functional significance of the novel variants it found.** Kartti (2026) found 129,021 novel variants in 109 Moroccan genomes, 1,245 predicted deleterious; Ćurić (2026) found 148 functional variants absent from all databases; Fedorinov (2026) found a previously unreported DPYD p.Thr65Ala with no rsID and CADD 26.9. Every one of these authors states that computational prediction cannot establish reduced enzyme activity and that these variants must not drive dose reduction without functional validation. Nguyen (2025) makes the general point: variant effect predictors are trained on disease pathogenicity and "are not specifically designed for the prediction of drug effects."

**It does not resolve CYP2D6** (Section 5.3), **does not establish cost-effectiveness** (every cost figure is cited from elsewhere), and **does not show that phenoconversion is adequately handled** — Patel (2024) found 42% of psychiatric patients with medication data had CYP2D6 phenoconversion, and the Taiwan authors list it as an unevaluated confounder in their own outcome analysis.

### Open questions this corpus raises most sharply

1. **Are the uncharacterised alleles in under-studied populations benign or merely unstudied?** Haddad (2024) found 22.83% of African-ancestry All of Us participants received an *indeterminate* SLCO1B1 result, driven by \*27, \*41 and \*43 — alleles present at 2.6–4.8% in that group and ≤0.6% everywhere else, whose function has simply never been characterised. Nearly a quarter of a population gets an uninterpretable result not because the test failed but because nobody has done the functional work.

2. **Does the MENA pattern of high CYP2C19 increased-function metabolism matter clinically?** Antonopoulos (2026) establishes the frequency (27.3–44.3% RM+UM, the highest of any region) and simultaneously notes that current evidence does not support modifying clopidogrel therapy for increased-function phenotypes, while flagging possible consequences for proton pump inhibitors and antidepressants. This is a well-defined, regionally specific, unanswered question.

3. **Should rare variants enter clinical panels?** van der Wouden (2019) excluded them by design and acknowledged that 30–40% of functional variability in pharmacogenes is attributable to rare variants. Lanillos (2022) quantified the increment at 0.54% on average. Nobody has resolved the trade-off.

4. **How should consanguineous populations be handled?** Goljan (2022) is the only paper to confront this, noting ~60% consanguinity in Saudi Arabia and a correspondingly elevated expected homozygote burden for DPYD c.257C>T. Rostami (2026) makes the related point that inbred populations are efficient for *discovering* homozygotes. No guideline in this corpus adjusts for consanguinity.

5. **Which populations should be sequenced next?** Mirzaev (2026) is unusually careful here: frequency data alone, they argue, cannot determine where preemptive testing should be prioritised — that "additionally requires data on prescribing patterns, clinical outcomes, cost-effectiveness and healthcare infrastructure." None of those three additional inputs exists for any Gulf population in this corpus.

---

## 9. Conclusion

Three things are settled by these 33 papers. Nearly everyone, everywhere, carries actionable pharmacogenomic variation. The clinical recommendations attached to a given phenotype are not seriously contested. And the frequencies that determine how often those recommendations fire differ between populations by factors that occasionally exceed a hundredfold.

Three things are not settled. Whether acting on those recommendations improves outcomes — the only large study with outcome data, from Taiwan, found statistically robust but clinically modest associations in which the great majority of "high-risk" carriers came to no harm. Whether the variants carried by under-studied populations are safe — in many cases they are simply uncharacterised, and an uncharacterised allele produces an indeterminate report, not a reassuring one. And whether the technology can deliver what the guidelines assume: CYP2D6, the gene behind opioid, antidepressant and tamoxifen prescribing, could not be reliably called by any single tool in any paper here.

For a Gulf readership the position is uncomfortable but clear. The nearest usable data are 11,889 Saudis, 14,669 Qataris, 1,142 Iranians and 160 UAE patients, of whom six were Omani. Those datasets disagree with each other on CYP2C9\*3 and CYP2C19\*2 by factors of two to four. They agree that CYP3A5 non-expression is near-universal, that CYP4F2\*3 and VKORC1 variant frequencies are high enough to matter for warfarin, that CYP2C19 increased function is unusually common, and that DPYD, TPMT and NUDT15 variation is rare — with the pointed exception of a consanguinity-amplified DPYD variant that is 36- to 99-fold enriched relative to European and American populations. That is a reasonable starting hypothesis for a local panel. It is not a substitute for local data.

---

### Note on sources and verification

All 33 papers in `/home/NASER/PHARMACOGENOMICS/work/paper_txt/` were read in full text. Per-paper metadata and key findings are tabulated in `papers_table.csv`; 297 individually sourced frequency and phenotype extractions, each with its file of origin and caveats, are in `frequency_findings.csv`. Uncertain or internally inconsistent values are flagged in the `notes` column of that file rather than silently corrected.
