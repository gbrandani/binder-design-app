# Binder benchmark analysis (real labels)

manifest /media/brandani/data/tools/binder_benchmark/runs/manifest.tsv; table /media/brandani/data/tools/binder_benchmark/overath/final_dataset.csv; runs {'esm': {'designs_in_results': 3611, 'errors': 0}}; bootstrap 2000; seed 20261204


## S1 macro AUC, population P-fair (7 strata, 2735 designs); 95% interval from 2000 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.649 | 0.560 | 0.729 | 7 | 2735 | 0 |
| tbl_colab_ipae | primary | 0.666 | 0.599 | 0.726 | 7 | 2735 | 15 |
| tbl_af3_ipae | primary | 0.833 | 0.774 | 0.885 | 7 | 2735 | 0 |
| tbl_boltz1_ipae | primary | 0.713 | 0.640 | 0.781 | 7 | 2735 | 0 |
| base_rosetta_dG | baseline | 0.656 | 0.590 | 0.716 | 7 | 2735 | 0 |
| base_rosetta_sc | baseline | 0.626 | 0.558 | 0.687 | 7 | 2735 | 0 |
| base_binder_length | baseline | 0.495 | 0.428 | 0.564 | 7 | 2735 | 0 |
| ours_esm_i_pae | primary | 0.780 | 0.707 | 0.846 | 7 | 2735 | 0 |

(exploratory metrics: see macro_auc_P-fair.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## S1 macro AUC, population P-all (13 strata, 3259 designs); 95% interval from 2000 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.649 | 0.596 | 0.697 | 13 | 3259 | 0 |
| tbl_colab_ipae | primary | 0.665 | 0.616 | 0.710 | 13 | 3259 | 20 |
| tbl_af3_ipae | primary | 0.786 | 0.747 | 0.822 | 13 | 3259 | 0 |
| tbl_boltz1_ipae | primary | 0.685 | 0.639 | 0.728 | 13 | 3259 | 0 |
| base_rosetta_dG | baseline | 0.659 | 0.614 | 0.701 | 13 | 3259 | 0 |
| base_rosetta_sc | baseline | 0.608 | 0.553 | 0.656 | 13 | 3259 | 0 |
| base_binder_length | baseline | 0.496 | 0.452 | 0.540 | 13 | 3259 | 0 |
| ours_esm_i_pae | primary | 0.714 | 0.667 | 0.760 | 13 | 3259 | 0 |

(exploratory metrics: see macro_auc_P-all.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## S1 macro AUC, population P-fair_without_FGFR2 (6 strata, 612 designs); 95% interval from 2000 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.631 | 0.530 | 0.725 | 6 | 612 | 0 |
| tbl_colab_ipae | primary | 0.647 | 0.570 | 0.719 | 6 | 612 | 15 |
| tbl_af3_ipae | primary | 0.845 | 0.778 | 0.905 | 6 | 612 | 0 |
| tbl_boltz1_ipae | primary | 0.702 | 0.617 | 0.782 | 6 | 612 | 0 |
| base_rosetta_dG | baseline | 0.663 | 0.588 | 0.733 | 6 | 612 | 0 |
| base_rosetta_sc | baseline | 0.637 | 0.558 | 0.706 | 6 | 612 | 0 |
| base_binder_length | baseline | 0.513 | 0.433 | 0.591 | 6 | 612 | 0 |
| ours_esm_i_pae | primary | 0.775 | 0.689 | 0.851 | 6 | 612 | 0 |

(exploratory metrics: see macro_auc_P-fair_without_FGFR2.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## S1 macro AUC, population P-all_without_FGFR2 (12 strata, 1136 designs); 95% interval from 2000 paired bootstrap resamples

| metric | group | macro_auc | ci_lo | ci_hi | strata | designs | missing |
|---|---|---|---|---|---|---|---|
| tbl_af2ig_ipae | primary | 0.640 | 0.584 | 0.693 | 12 | 1136 | 0 |
| tbl_colab_ipae | primary | 0.655 | 0.602 | 0.703 | 12 | 1136 | 20 |
| tbl_af3_ipae | primary | 0.788 | 0.746 | 0.827 | 12 | 1136 | 0 |
| tbl_boltz1_ipae | primary | 0.677 | 0.628 | 0.724 | 12 | 1136 | 0 |
| base_rosetta_dG | baseline | 0.662 | 0.614 | 0.709 | 12 | 1136 | 0 |
| base_rosetta_sc | baseline | 0.612 | 0.552 | 0.664 | 12 | 1136 | 0 |
| base_binder_length | baseline | 0.505 | 0.457 | 0.553 | 12 | 1136 | 0 |
| ours_esm_i_pae | primary | 0.706 | 0.655 | 0.756 | 12 | 1136 | 0 |

(exploratory metrics: see macro_auc_P-all_without_FGFR2.tsv; 35 of them; whatever ranks first there is an exploratory finding)


## Primary contrasts (plan S1 and S3); headline population is P-fair

| population | contrast | difference | ci_lo | ci_hi | excludes_zero |
|---|---|---|---|---|---|
| P-fair | ours_esm_i_pae - 0.5 | 0.280 | 0.207 | 0.346 | True |
| P-all | ours_esm_i_pae - 0.5 | 0.214 | 0.167 | 0.260 | True |
| P-fair_without_FGFR2 | ours_esm_i_pae - 0.5 | 0.275 | 0.189 | 0.351 | True |
| P-all_without_FGFR2 | ours_esm_i_pae - 0.5 | 0.206 | 0.155 | 0.256 | True |

## S2 leave-one-target-out thresholds (20% false-positive rate on the training targets); mean over held-out targets

| population | metric | mean_tpr | mean_fpr | targets | lr_plus |
|---|---|---|---|---|---|
| P-all | ours_esm_i_pae | 0.452 | 0.232 | 11 | 1.949 |
| P-all | tbl_af2ig_ipae | 0.355 | 0.270 | 11 | 1.313 |
| P-all | tbl_af3_ipae | 0.474 | 0.241 | 11 | 1.968 |
| P-all | tbl_boltz1_ipae | 0.436 | 0.244 | 11 | 1.786 |
| P-all | tbl_colab_ipae | 0.356 | 0.241 | 11 | 1.478 |
| P-fair | ours_esm_i_pae | 0.674 | 0.248 | 6 | 2.715 |
| P-fair | tbl_af2ig_ipae | 0.443 | 0.201 | 6 | 2.204 |
| P-fair | tbl_af3_ipae | 0.718 | 0.244 | 6 | 2.937 |
| P-fair | tbl_boltz1_ipae | 0.551 | 0.226 | 6 | 2.431 |
| P-fair | tbl_colab_ipae | 0.527 | 0.261 | 6 | 2.014 |

## Interface PAE below 10 A (the literature threshold), mean over strata

| population | metric | mean_tpr | mean_fpr | strata | lr_plus |
|---|---|---|---|---|---|
| P-all | ours_esm_i_pae | 0.766 | 0.492 | 13 | 1.557 |
| P-all | tbl_af2ig_ipae | 0.653 | 0.521 | 13 | 1.255 |
| P-all | tbl_af3_ipae | 0.810 | 0.542 | 13 | 1.495 |
| P-all | tbl_boltz1_ipae | 0.789 | 0.603 | 13 | 1.308 |
| P-all | tbl_colab_ipae | 0.732 | 0.610 | 13 | 1.201 |
| P-fair | ours_esm_i_pae | 0.592 | 0.141 | 7 | 4.199 |
| P-fair | tbl_af2ig_ipae | 0.369 | 0.135 | 7 | 2.742 |
| P-fair | tbl_af3_ipae | 0.652 | 0.216 | 7 | 3.024 |
| P-fair | tbl_boltz1_ipae | 0.625 | 0.301 | 7 | 2.076 |
| P-fair | tbl_colab_ipae | 0.526 | 0.308 | 7 | 1.706 |

## S4 design 20, pick the best 5: binders among the 5 picks (mean over strata)

| population | metric | hits | hits_random | p_hit | p_hit_random |
|---|---|---|---|---|---|
| P-all | ours_esm_i_pae | 1.306 | 0.774 | 0.738 | 0.489 |
| P-all | tbl_af2ig_ipae | 1.192 | 0.774 | 0.644 | 0.490 |
| P-all | tbl_af3_ipae | 1.586 | 0.774 | 0.811 | 0.490 |
| P-all | tbl_boltz1_ipae | 1.262 | 0.774 | 0.706 | 0.490 |
| P-all | tbl_colab_ipae | 1.169 | 0.783 | 0.645 | 0.495 |
| P-fair | ours_esm_i_pae | 1.090 | 0.420 | 0.705 | 0.359 |
| P-fair | tbl_af2ig_ipae | 0.729 | 0.421 | 0.535 | 0.359 |
| P-fair | tbl_af3_ipae | 1.252 | 0.421 | 0.757 | 0.360 |
| P-fair | tbl_boltz1_ipae | 0.958 | 0.421 | 0.648 | 0.360 |
| P-fair | tbl_colab_ipae | 0.716 | 0.432 | 0.510 | 0.367 |

## S6b shuffled-sequence control: pass rates at the 20%-false-positive threshold of each population

| metric | population | n | median_real | median_shuffled | threshold_20pct_fpr | pass_rate_real_same_designs | pass_rate_shuffled |
|---|---|---|---|---|---|---|---|
| ours_esm_i_pae | P-fair | 200 | 8.992 | 25.294 | 12.007 | 0.555 | 0.000 |
| ours_esm_i_pae | P-all | 200 | 8.992 | 25.294 | 5.059 | 0.230 | 0.000 |
| ours_esm_iptm | P-fair | 200 | 0.769 | 0.171 | 0.738 | 0.545 | 0.030 |
| ours_esm_iptm | P-all | 200 | 0.769 | 0.171 | 0.885 | 0.310 | 0.000 |
| ours_esm_ipsae_d0res_min | P-fair | 200 | 0.394 | 0.000 | 0.267 | 0.560 | 0.010 |
| ours_esm_ipsae_d0res_min | P-all | 200 | 0.394 | 0.000 | 0.688 | 0.275 | 0.000 |
