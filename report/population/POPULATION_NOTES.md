# Population distribution of actionable PGx alleles

Source: CPIC `population_frequency_view`, downloaded through the public PostgREST API. Allele function from CPIC `allele.clinicalfunctionalstatus`.

Genes covered: 19 (ABCG2, CACNA1S, CYP2B6, CYP2C19, CYP2C9, CYP2D6, CYP3A5, CYP4F2, DPYD, G6PD, HLA-A, HLA-B, MT-RNR1, NUDT15, RYR1, SLCO1B1, TPMT, UGT1A1, VKORC1).

Population groups (9): African American/Afro-Caribbean, American, Central/South Asian, East Asian, European, Latino, Near Eastern, Oceanian, Sub-Saharan African.

## How to read these files

- `allele_frequency_by_population.csv` is the raw joined table.
- `gene_burden_by_population.csv` sums allele frequencies by function class. `frequency_sum_all_alleles` shows how much of each cell CPIC actually tabulates; a value well below 1 means the gene is incompletely characterised in that group.
- `phenotype_frequency_by_population.csv` applies Hardy-Weinberg to the summed reduced-function frequency. It is a coarse two-allele model.
- `population_comparison.csv` sets Near Eastern against the other eight groups.

## Three cautions that must travel with these numbers

1. **Near Eastern is not Omani.** It is CPIC's grouping of Middle Eastern populations, pooled across studies of differing design. It is the closest available proxy and no more than that.
2. **Hardy-Weinberg underestimates homozygotes in consanguineous populations.** Predicted poor-metaboliser frequencies are therefore a floor, not an estimate, for Oman.
3. **Subject counts differ by orders of magnitude between groups.** European estimates rest on hundreds of thousands of subjects; several other groups rest on a few thousand. Equal-looking frequencies are not equally certain. The `n_subjects` column is in every output for this reason.
