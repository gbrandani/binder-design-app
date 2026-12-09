# Reference distributions of the ESMFold2 metrics: binders, non-binders, shuffled sequences

Date: 2026-12-09, live. Operator's request (2026-12-09): metrics of the designs should be shown against the metrics that ESMFold2 gives for true binders and for known non-binders ("critical data for the students to make decisions"); go-ahead given for comparing the experimentally tested designed binders with the scrambled ones (plan `2026-12-04_binder-benchmark-plan.md`, item 19 (c) and new item 20). Design of the overlay: `docs/app-design.md` section 7. Sources and registered code: `docs/references.md` R13 (ESMFold2), plan sections R2, R3, S1, S6.

## What the data are (counts only; no metric looked at before the code test)
- 3,611 designed mini-binders from published experiments (the Overath collection of the plan), each tested in the laboratory: 386 binders and 3,225 non-binders, in 20 source experiments (strata); 13 strata are eligible (at least 6 binders each; 3,259 designs, 371 binders). ESMFold2-Fast (`esmfold2-fast-2026-05`) was run on every design on 2026-12-04: target and binder sequences only, one prediction each, 0 errors. A control of 200 designs with the binder sequence shuffled (same composition, fixed seed) was run the same way.
- The strata differ strongly in the share of binders: 193 of 2,123 designs (9 %) in Cao et al FGFR2, 55 of 96 (57 %) in Mdm2 Watson et al, 31 of 94 (33 %) in IL7Ra Watson et al (counts from `runs/manifest.tsv`).
- The non-binders are designs that did not bind in the experiment: they are not random protein pairs. Natural complexes and unrelated pairs are not in this set (see the entry of 2026-12-04 on nanobody controls for the only natural complexes we ran: 8).

## What was written
- `pipeline/benchmark/reference_distributions.py`: for the metrics the app shows next to a design and that can be computed from the saved ESMFold2 outputs (plDDT of the binder, binder fold, binder placement and target RMSD, mean and minimum interface PAE, ipSAE with the three d0 choices (the smaller of the two directions, as in the app), ipTM, pTM, binder length), the number of designs, the mean and standard deviation, and the 10th, 25th, 50th, 75th and 90th percentiles, for binders, non-binders, shuffled and the same 200 designs with their real sequence. Not computed because the saved outputs of the full run have no predicted structures: contact recovery and the predicted contact residues. Hotspot and design-side metrics do not apply to this set.
- Tests: `pipeline/benchmark/test_reference_distributions.py` (9 tests: percentile definition against numpy, weights, missing values, the permutation, the noise band, the pooling confound on synthetic data). `pipeline/benchmark/run_reference.sh`: the exact commands, with the sha256 of scripts and inputs in a header.

## Code test with shuffled labels (done before any real-label result was looked at)
Command: `run_reference.sh test <benchmark folder> results/2026-12-benchmark-reference` (labels shuffled within each source, seed 1). Outputs in `results/2026-12-benchmark-reference/analyse_esmfold2_only_test/` and `descriptive_test/` (marked RANDOM LABELS).
1. **The registered `analyse.py` runs with ESMFold2 only** (no AF2 files) and with shuffled labels gives macro AUCs around 0.5 (0.46 to 0.58; 43 metrics, 7 to 13 strata). A few intervals exclude 0.5 by chance among 43 metrics (for example binder fold RMSD, population P-fair, 0.582 with interval 0.506 to 0.664, from 100 bootstrap resamples): this is the multiplicity the plan warns about, and the reason that exploratory results stay flagged.
2. **A flaw found in my first version of the descriptive script, by this test:** with shuffled labels the pooled binder and non-binder distributions still differed (median interface PAE 12.9 against 16.1 Å; seeds 1 to 3 gave gaps of -3.2, -3.2 and -3.5 Å every time, the same sign), because the strata differ in their share of binders and in their typical values, so a pooled comparison mixes the effect of the label with the effect of the stratum. Therefore the script now also gives (a) a summary in which every stratum counts once in each group (`equal_stratum_weight`), (b) the within-stratum difference of medians, and (c) a noise band: the same gap when the labels are shuffled within strata 200 times. In the 200 shuffles the equal-weight median gap has mean +0.23 Å and standard deviation 1.05 Å for mean interface PAE (95 % of shuffles between -1.4 and +2.9 Å), 0.047 for ipTM and 0.014 for binder pLDDT. The pooled gap is kept in the tables but must not be read as the effect of the label.
3. The recomputed interface PAE equals the runner's reported value to within 0.0006 Å in all designs (assertion in the script).

## Decisions and limits stated in advance
- Nothing here ranks, thresholds or tests. The band is a measure of noise, not a significance test.
- **What the numbers can and cannot mean for a user:** the groups are published experiments of other people, whose designs came from several methods; a binder here is a design that bound in their experiment; the reference is for ESMFold2-Fast with this model name and date only (R13); strata are not weighted by anything but equally in the balanced version. Whether ESMFold2 was used to choose which designs were ordered is not checked (plan caveat).

## Order of events (stated plainly)
1. Code test with shuffled labels (`header_test.txt`: `analyse.py` sha256 857733e2…, first version of `reference_distributions.py` c44d0eb1…). It showed the pooled-confound flaw above; the script was changed (equal-weight summaries, noise band) before any real-label look.
2. Real run 1, once (`header_real.txt`; `analyse.py` with 2000 bootstrap resamples and 10,000 draws, and the second version of the descriptive script). After looking at it I noticed that the descriptive script lacked the plan's headline population (the 7 strata that were not pre-filtered by AF2, "P-fair"; the 6 other eligible strata were chosen by AF2 before ordering and are mixed into the 13-stratum summary).
3. The script was extended with that population (equal weight per stratum, noise band, within-stratum summary) and the descriptive part was rerun with real labels (`header_real_descriptive.txt`, sha256 of the script 827a94cb…); `analyse.py` was not rerun. **All 96 rows of the first descriptive output are unchanged in the second (checked by comparing the tables); 24 rows were added.** The code test was repeated for the new code (`header_test_descriptive.txt`, shuffled labels, `descriptive_test/`, without the per-design file).
4. Nothing else was tried. No threshold, filter or choice of metric was changed after seeing results.

## Results (measured; ESMFold2-Fast `esmfold2-fast-2026-05`, one prediction per design; folder `results/2026-12-benchmark-reference/`)
Tables: `descriptive_real/summary_pooled.tsv` (all populations), `summary_per_stratum.tsv`, `within_stratum_shift.tsv`, `equal_weight_gap_with_noise_band.tsv`, `shuffled_vs_same_designs.tsv`, `values_per_design.tsv` (every design's values with its group); `analyse_esmfold2_only_real/` (the registered analysis, ESMFold2 only).

**A. Binders against non-binders: median and 10th to 90th percentile, every stratum counted once in each group.**

| Metric | 7 strata not pre-filtered: binders (n 242, effective 62) | same: non-binders (n 2,493, effective 705) | 13 eligible strata: binders (n 371) | same: non-binders (n 2,888) |
|---|---|---|---|---|
| Mean interface PAE, Å | 9.0 (4.6 to 21.2) | 18.8 (8.8 to 26.3) | 5.5 (3.8 to 19.2) | 10.4 (4.2 to 24.6) |
| ipTM | 0.87 (0.22 to 0.93) | 0.31 (0.13 to 0.87) | 0.89 (0.31 to 0.93) | 0.70 (0.16 to 0.91) |
| ipSAE (d0res) | 0.63 (0.00 to 0.77) | 0.01 (0.00 to 0.54) | 0.69 (0.01 to 0.81) | 0.26 (0.00 to 0.76) |
| Binder pLDDT | 0.87 (0.62 to 0.90) | 0.70 (0.54 to 0.85) | 0.88 (0.71 to 0.92) | 0.81 (0.59 to 0.90) |
| Binder fold RMSD, Å | 1.00 (0.43 to 2.39) | 1.07 (0.50 to 3.49) | 0.63 (0.32 to 1.93) | 0.74 (0.29 to 2.55) |
| Binder placement RMSD, Å | 4.6 (1.5 to 39.2) | 16.4 (3.0 to 41.5) | 2.5 (1.0 to 29.0) | 4.4 (1.2 to 35.2) |

- **Within each stratum** the binders have the better median in 7 of 7 strata not pre-filtered for interface PAE (lower), ipTM, pTM, ipSAE and binder pLDDT (higher); in the 13 strata, in 12 of 13 for interface PAE, ipTM, binder pLDDT and ipSAE (d0res), 11 of 13 for the other two ipSAE variants. Binder fold RMSD and target RMSD show no consistent direction (5 of 13 and 5 of 13 strata one way; the fold RMSD gap is -0.12 Å, barely outside its noise band); binder length none.
- **Noise band:** the equal-weight median gaps of the metrics above are outside the 95 % range of the gaps obtained with 200 shuffles of the labels within strata, except binder fold RMSD and target RMSD in the 7 strata (inside) and target RMSD in the 13 (inside). Example: mean interface PAE, 7 strata, gap -9.8 Å against a noise band of -1.8 to +2.0 Å.
- **The distributions overlap widely.** In the 13 strata the 90th percentile of the non-binders' ipTM (0.91) is almost the binders' (0.93), and 10 % of binders have ipTM below 0.31. The medians differ; no range separates them.
- **The size of the difference depends on how the designs were chosen**: it is much larger in the 7 strata not pre-filtered by AF2 (interface PAE 9.0 against 18.8 Å) than when the 6 pre-filtered strata are included (5.5 against 10.4 Å), because the non-binders of the pre-filtered strata had already passed an AF2 filter.

**B. Shuffled sequences (200 designs, same designs unshuffled for comparison).** Median mean interface PAE 25.3 Å (10th to 90th percentile 19.4 to 28.9) against 9.0 Å for the same designs with the real sequence; ipTM 0.17 against 0.77; binder pLDDT 0.46 against 0.82; binder fold RMSD 15.2 against 0.73 Å; ipSAE (d0res) 0.00 against 0.39. For each of the 200 pairs the shuffled sequence has the larger binder fold RMSD in 99 %, the lower pLDDT in 98 %, the larger mean interface PAE in 93 %. **Reading:** shuffling the binder sequence destroys the fold of the binder, so the shuffled control shows what "no sequence information" looks like (the floor); it is far from both binders and non-binders and is not a test of whether an interface is right. The real non-binders are the informative comparison. Target RMSD hardly moves (median 1.07 against 0.99 Å).

**C. The registered analysis, ESMFold2 only (S1, macro AUC over strata, 95 % interval from 2,000 paired bootstrap resamples).** Populations: not pre-filtered (7 strata) / all eligible (13).

| Metric | 7 strata | 13 strata |
|---|---|---|
| ipSAE (d0res, smaller direction) | 0.812 (0.751 to 0.870) | 0.745 (0.699 to 0.789) |
| ipTM | 0.800 (0.728 to 0.862) | 0.731 (0.682 to 0.776) |
| Binder pLDDT | 0.783 (0.713 to 0.848) | 0.718 (0.669 to 0.766) |
| Mean interface PAE | 0.780 (0.707 to 0.846) | 0.714 (0.667 to 0.760) |
| Binder placement RMSD | 0.669 (0.597 to 0.741) | 0.633 (0.576 to 0.686) |
| Binder fold RMSD | 0.559 (0.495 to 0.618) | 0.548 (0.499 to 0.595) |
| Binder length (baseline) | 0.495 (0.428 to 0.564) | 0.496 (0.452 to 0.540) |
| Rosetta interface dG of the input (baseline) | 0.656 (0.590 to 0.716) | 0.659 (0.614 to 0.701) |
| AF2 initial-guess interface PAE (dataset's own column) | 0.649 (0.560 to 0.729) | 0.649 (0.596 to 0.697) |

The plan's primary contrast, interface PAE against 0.5, is +0.280 (0.207 to 0.346) in the 7 strata and +0.214 (0.167 to 0.260) in the 13 (the interval excludes zero in all four populations). An AUC of 0.8 means that a randomly chosen binder has the better value than a randomly chosen non-binder of the same stratum 80 % of the time; it is a measure of ranking and says nothing about a threshold. 43 metrics were computed; the rows above are a selection (the metrics the app shows, plus the plan's baselines); the others are in `macro_auc_*.tsv` and are exploratory.
- **The literature line, interface PAE below 10 Å** (the value used with AF2; `report.md`): in the 7 strata it is met by 59 % of the binders and 14 % of the non-binders (averaged over strata); in the 13 strata by 77 % of the binders and **49 % of the non-binders**.
- **Shuffled sequences against the 20 %-false-positive thresholds of the populations** (plan S6b): 0 to 3 % pass, against 23 to 56 % of the same 200 designs with their real sequence.

## What this does and does not say
- Measured: the distributions above, for these designs, with this predictor. They are the reference values for the optional overlay of `docs/app-design.md` section 7 (the overlay is not built; the data files `data/reference/*.json` are not written; which population to show, and in what form, is a decision of the operator).
- Not shown by these data: that a design from RFD4-Proteina behaves like these designs (they come from several earlier methods and groups); that ESMFold2 numbers predict binding in a new target (13 strata, 13 targets); the effect of the date of the target structure (plan S5, not done).
- The effective number of binders in the 7-stratum summary is 62, so its percentiles, especially the 10th and 90th, are rough.
- ESMFold2 may have been used among the filters that chose which designs were ordered in some of the source experiments `[not checked]`; it would make the reference look better than it is for an unfiltered user.
- Not computed because the saved outputs have no predicted structure: contact recovery and the predicted-contact count.
