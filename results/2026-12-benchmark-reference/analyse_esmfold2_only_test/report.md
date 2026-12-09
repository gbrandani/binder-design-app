# Binder benchmark analysis (RANDOM LABELS (code test))

manifest /media/brandani/data/tools/binder_benchmark/runs/manifest.tsv; table /media/brandani/data/tools/binder_benchmark/overath/final_dataset.csv; runs {'esm': {'designs_in_results': 3611, 'errors': 0}}; bootstrap 100; seed 20261204


## S1 macro AUC, population P-fair (7 strata, 2735 designs); 95% interval from 100 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.512 | 0.440 | 0.572 | 7 | 2735 | 0 |
| tbl_colab_ipae | primary | 0.534 | 0.458 | 0.612 | 7 | 2735 | 15 |
| tbl_af3_ipae | primary | 0.540 | 0.446 | 0.618 | 7 | 2735 | 0 |
| tbl_boltz1_ipae | primary | 0.582 | 0.512 | 0.657 | 7 | 2735 | 0 |
| base_rosetta_dG | baseline | 0.531 | 0.429 | 0.614 | 7 | 2735 | 0 |
| base_rosetta_sc | baseline | 0.573 | 0.501 | 0.639 | 7 | 2735 | 0 |
| base_binder_length | baseline | 0.459 | 0.396 | 0.514 | 7 | 2735 | 0 |
| ours_esm_i_pae | primary | 0.508 | 0.427 | 0.575 | 7 | 2735 | 0 |

(exploratory metrics: see macro_auc_P-fair.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## S1 macro AUC, population P-all (13 strata, 3259 designs); 95% interval from 100 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.515 | 0.461 | 0.567 | 13 | 3259 | 0 |
| tbl_colab_ipae | primary | 0.509 | 0.459 | 0.570 | 13 | 3259 | 20 |
| tbl_af3_ipae | primary | 0.514 | 0.455 | 0.565 | 13 | 3259 | 0 |
| tbl_boltz1_ipae | primary | 0.522 | 0.479 | 0.574 | 13 | 3259 | 0 |
| base_rosetta_dG | baseline | 0.507 | 0.451 | 0.565 | 13 | 3259 | 0 |
| base_rosetta_sc | baseline | 0.505 | 0.452 | 0.541 | 13 | 3259 | 0 |
| base_binder_length | baseline | 0.480 | 0.435 | 0.532 | 13 | 3259 | 0 |
| ours_esm_i_pae | primary | 0.487 | 0.429 | 0.533 | 13 | 3259 | 0 |

(exploratory metrics: see macro_auc_P-all.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## S1 macro AUC, population P-fair_without_FGFR2 (6 strata, 612 designs); 95% interval from 100 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.518 | 0.435 | 0.589 | 6 | 612 | 0 |
| tbl_colab_ipae | primary | 0.546 | 0.459 | 0.635 | 6 | 612 | 15 |
| tbl_af3_ipae | primary | 0.546 | 0.437 | 0.637 | 6 | 612 | 0 |
| tbl_boltz1_ipae | primary | 0.595 | 0.514 | 0.682 | 6 | 612 | 0 |
| base_rosetta_dG | baseline | 0.539 | 0.424 | 0.638 | 6 | 612 | 0 |
| base_rosetta_sc | baseline | 0.590 | 0.503 | 0.670 | 6 | 612 | 0 |
| base_binder_length | baseline | 0.451 | 0.380 | 0.515 | 6 | 612 | 0 |
| ours_esm_i_pae | primary | 0.515 | 0.420 | 0.594 | 6 | 612 | 0 |

(exploratory metrics: see macro_auc_P-fair_without_FGFR2.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## S1 macro AUC, population P-all_without_FGFR2 (12 strata, 1136 designs); 95% interval from 100 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.519 | 0.459 | 0.575 | 12 | 1136 | 0 |
| tbl_colab_ipae | primary | 0.513 | 0.460 | 0.580 | 12 | 1136 | 20 |
| tbl_af3_ipae | primary | 0.515 | 0.453 | 0.571 | 12 | 1136 | 0 |
| tbl_boltz1_ipae | primary | 0.524 | 0.478 | 0.580 | 12 | 1136 | 0 |
| base_rosetta_dG | baseline | 0.510 | 0.448 | 0.573 | 12 | 1136 | 0 |
| base_rosetta_sc | baseline | 0.507 | 0.450 | 0.547 | 12 | 1136 | 0 |
| base_binder_length | baseline | 0.477 | 0.430 | 0.534 | 12 | 1136 | 0 |
| ours_esm_i_pae | primary | 0.489 | 0.428 | 0.538 | 12 | 1136 | 0 |

(exploratory metrics: see macro_auc_P-all_without_FGFR2.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## Primary contrasts (plan S1 and S3); headline population is P-fair

| population | contrast | difference | ci_lo | ci_hi | excludes_zero |
|---|---|---|---|---|---|
| P-fair | ours_esm_i_pae - 0.5 | 0.008 | -0.073 | 0.075 | False |
| P-all | ours_esm_i_pae - 0.5 | -0.013 | -0.071 | 0.033 | False |
| P-fair_without_FGFR2 | ours_esm_i_pae - 0.5 | 0.015 | -0.080 | 0.094 | False |
| P-all_without_FGFR2 | ours_esm_i_pae - 0.5 | -0.011 | -0.072 | 0.038 | False |

## S2 leave-one-target-out thresholds (20% false-positive rate on the training targets); mean over held-out targets

| population | metric | mean_tpr | mean_fpr | targets | lr_plus |
|---|---|---|---|---|---|
| P-all | ours_esm_i_pae | 0.202 | 0.237 | 11 | 0.851 |
| P-all | tbl_af2ig_ipae | 0.299 | 0.264 | 11 | 1.131 |
| P-all | tbl_af3_ipae | 0.228 | 0.252 | 11 | 0.904 |
| P-all | tbl_boltz1_ipae | 0.189 | 0.252 | 11 | 0.747 |
| P-all | tbl_colab_ipae | 0.244 | 0.245 | 11 | 0.999 |
| P-fair | ours_esm_i_pae | 0.287 | 0.244 | 6 | 1.177 |
| P-fair | tbl_af2ig_ipae | 0.215 | 0.209 | 6 | 1.030 |
| P-fair | tbl_af3_ipae | 0.243 | 0.227 | 6 | 1.069 |
| P-fair | tbl_boltz1_ipae | 0.251 | 0.195 | 6 | 1.287 |
| P-fair | tbl_colab_ipae | 0.365 | 0.263 | 6 | 1.388 |

## Interface PAE below 10 A (the literature threshold), mean over strata

| population | metric | mean_tpr | mean_fpr | strata | lr_plus |
|---|---|---|---|---|---|
| P-all | ours_esm_i_pae | 0.519 | 0.519 | 13 | 1.000 |
| P-all | tbl_af2ig_ipae | 0.532 | 0.534 | 13 | 0.996 |
| P-all | tbl_af3_ipae | 0.585 | 0.566 | 13 | 1.035 |
| P-all | tbl_boltz1_ipae | 0.682 | 0.615 | 13 | 1.110 |
| P-all | tbl_colab_ipae | 0.658 | 0.617 | 13 | 1.068 |
| P-fair | ours_esm_i_pae | 0.226 | 0.178 | 7 | 1.272 |
| P-fair | tbl_af2ig_ipae | 0.147 | 0.157 | 7 | 0.938 |
| P-fair | tbl_af3_ipae | 0.279 | 0.253 | 7 | 1.103 |
| P-fair | tbl_boltz1_ipae | 0.435 | 0.321 | 7 | 1.354 |
| P-fair | tbl_colab_ipae | 0.380 | 0.323 | 7 | 1.176 |

## S4 design 20, pick the best 5: binders among the 5 picks (mean over strata)

| population | metric | hits | hits_random | p_hit | p_hit_random |
|---|---|---|---|---|---|
| P-all | ours_esm_i_pae | 0.710 | 0.779 | 0.487 | 0.490 |
| P-all | tbl_af2ig_ipae | 0.843 | 0.780 | 0.519 | 0.494 |
| P-all | tbl_af3_ipae | 0.770 | 0.777 | 0.488 | 0.490 |
| P-all | tbl_boltz1_ipae | 0.733 | 0.769 | 0.510 | 0.486 |
| P-all | tbl_colab_ipae | 0.790 | 0.781 | 0.502 | 0.493 |
| P-fair | ours_esm_i_pae | 0.437 | 0.421 | 0.382 | 0.359 |
| P-fair | tbl_af2ig_ipae | 0.407 | 0.423 | 0.344 | 0.361 |
| P-fair | tbl_af3_ipae | 0.443 | 0.419 | 0.388 | 0.358 |
| P-fair | tbl_boltz1_ipae | 0.532 | 0.409 | 0.440 | 0.351 |
| P-fair | tbl_colab_ipae | 0.515 | 0.423 | 0.403 | 0.360 |

## S6b shuffled-sequence control: pass rates at the 20%-false-positive threshold of each population

| metric | population | n | median_real | median_shuffled | threshold_20pct_fpr | pass_rate_real_same_designs | pass_rate_shuffled |
|---|---|---|---|---|---|---|---|
| ours_esm_i_pae | P-fair | 200 | 8.992 | 25.294 | 10.987 | 0.545 | 0.000 |
| ours_esm_i_pae | P-all | 200 | 8.992 | 25.294 | 4.836 | 0.205 | 0.000 |
| ours_esm_iptm | P-fair | 200 | 0.769 | 0.171 | 0.792 | 0.475 | 0.020 |
| ours_esm_iptm | P-all | 200 | 0.769 | 0.171 | 0.895 | 0.255 | 0.000 |
| ours_esm_ipsae_d0res_min | P-fair | 200 | 0.394 | 0.000 | 0.390 | 0.500 | 0.000 |
| ours_esm_ipsae_d0res_min | P-all | 200 | 0.394 | 0.000 | 0.712 | 0.235 | 0.000 |
