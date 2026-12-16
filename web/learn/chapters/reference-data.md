---
id: reference-data
title: Reference data: designs tested in the laboratory
order: 9
summary: The published designs with laboratory results on which the check was run, how binders and non-binders differ in the numbers of the check for each target and pooled, and what these data cannot show.
status: draft
tutorial: read-the-numbers
---
The second model gives every design a set of numbers ([[learn:second-model]]). Whether these numbers relate to binding in the laboratory cannot be answered for the designs of the app, because none has been tested. It can be studied on designs that other groups made and tested. The same check was run on such a collection, and the numbers were compared between the designs that bound their target and those that did not. The results pages of the app show the same reference values next to the numbers of a design.

## The collection

The collection is a meta-analysis of published binder-design experiments [[ref:overath2025]], whose data are deposited at Zenodo [[ref:overath2025data]]. In each experiment a group designed small proteins ("mini-binders") against a target, produced them and tested in the laboratory whether they bound. The collection records the outcome for every design and lists 3,676 designs. Of these, 7 without target, binder or sequence were removed, and 58 designs of the Adaptyv competition were removed because target and binder together exceed 768 residues, the size limit of the route used for the large run. The remaining **3,611 designs** comprise 386 binders and 3,225 non-binders, with 15 targets in 20 experiments. A **binder** is a design that the collection records as binding in its experiment, and a **non-binder** a design that did not. A non-binder is not a random protein pair, and it has not been shown never to bind.

The designs were made with design methods that preceded RFD4-Proteina; none was made with it. The experiments differ in size and in how binding was defined (table). The experiment of Cao and colleagues on FGFR2 supplies 2,123 of the 3,611 designs (59%), of which 9% are binders; in the experiment of Watson and colleagues on Mdm2, 55 of 96 designs (57%) are binders.

| Source | Targets (binders / non-binders used here) | Definition of binding in the source [[ref:overath2025]] |
| --- | --- | --- |
| Cao et al. 2022 [[ref:cao2022]] | FGFR2 (193 / 1,930), EGFR (12 / 120), IL7Ra (7 / 70), SARS-CoV-2 RBD (9 / 90), VirB8 (9 / 90), TrkA (3 / 30), insulin receptor (2 / 20) | Sc50 in cell sorting below 4,000 nM |
| Watson et al. 2023 [[ref:watson2023]] | Mdm2 (55 / 41), IL7Ra (31 / 63), insulin receptor (18 / 77), PD-L1 (12 / 83), TrkA (6 / 89) | BLI response greater than 50% of the positive control at 10,000 nM binder |
| Bennett et al. 2023 [[ref:bennett2023]] | IL2Ra (6 / 60), LTK (3 / 30), IL10Ra (2 / 20) | Sc50 in cell sorting below 4,000 nM, some confirmed by BLI |
| Adaptyv competition, rounds 1 and 2 [[ref:cotet2025]] | EGFR (2 / 103 and 6 / 133) | BLI-measured KD below 10,000 nM |
| Johansen et al. 2025 [[ref:johansen2025]] | pMHC NY-ESO (1 / 40), pMHC SILSY (2 / 94) | log2 fold change of binder before and after sorting; no single cutoff; some confirmed by BLI |
| Vázquez Torres et al. 2025 [[ref:vazquez2025]] | short-chain α-neurotoxin (7 / 42) | yeast display sorting; some confirmed by BLI |

## What was run

For each of the 3,611 designs, ESMFold2-Fast (model `esmfold2-fast-2026-05`, the version of the app) received the sequences of the target chains and of the binder and returned one prediction, without alignment or template. From each prediction the numbers of [[learn:metrics]] were computed, except those based on contacts in the predicted structure, because the large run did not keep the predicted structures. As a control, 200 of the designs were run a second time with the sequence of the binder shuffled: the same amino acids in random order, which keeps the composition and removes the information carried by the order.

### Selection of the designs before the experiment

According to the preprint [[ref:overath2025]], some of its data had been pre-selected with the interface error of AlphaFold 2 (initial guess) before the designs were ordered. The non-binders of such an experiment have already been through a check of a similar kind. Here an experiment is counted as pre-selected if at least 85% of its designs have an AlphaFold 2 interface PAE below 10 Å in the collection's own columns. This criterion was applied to the scores and was not checked against the methods of the source papers. It identifies 8 of the 20 experiments: the five of Watson et al., the one of Vázquez Torres et al. and the two of Johansen et al.

### Three ways of summarising

Experiments differ in size and in the share of binders, so a summary depends on how designs are weighted. Three summaries are given.

1. **Per target.** All designs of one target, including those of several experiments.
2. **All designs pooled.** Every design counts once.
3. **Every experiment counted once.** Every experiment is given the same total weight in each group, for the 13 experiments with at least 6 binders and for the 7 of these that are not pre-selected.

With the binder and non-binder labels shuffled at random inside each experiment, the pooled binders and non-binders still differed by about 3 Å in the median mean interface PAE, because the experiments differ in size and in their typical values. This is the reason for the third summary.

## Results

### Per target

Medians of binders and of non-binders. Targets marked † have fewer than 6 binders, so their binder median rests on 1 to 3 designs.

| Target | Binders / non-binders | Mean interface PAE, Å (binders / non-binders) | ipTM (binders / non-binders) | Binder pLDDT (binders / non-binders) |
| --- | --- | --- | --- | --- |
| EGFR | 20 / 356 | 17.2 / 20.7 | 0.88 / 0.39 | 0.85 / 0.72 |
| FGFR2 | 193 / 1,930 | 7.3 / 17.0 | 0.76 / 0.27 | 0.82 / 0.67 |
| IL10Ra† | 2 / 20 | 5.0 / 23.5 | 0.96 / 0.26 | 0.91 / 0.76 |
| IL2Ra | 6 / 60 | 9.0 / 13.0 | 0.91 / 0.65 | 0.88 / 0.80 |
| IL7Ra | 38 / 133 | 5.2 / 7.2 | 0.89 / 0.76 | 0.89 / 0.83 |
| insulin receptor | 20 / 97 | 4.5 / 5.7 | 0.90 / 0.81 | 0.89 / 0.85 |
| LTK† | 3 / 30 | 5.5 / 16.9 | 0.95 / 0.48 | 0.88 / 0.73 |
| Mdm2 | 55 / 41 | 4.5 / 4.4 | 0.91 / 0.90 | 0.87 / 0.88 |
| PD-L1 | 12 / 83 | 4.0 / 5.0 | 0.91 / 0.84 | 0.90 / 0.87 |
| pMHC NY-ESO† | 1 / 40 | 4.6 / 5.2 | 0.95 / 0.94 | 0.91 / 0.90 |
| pMHC SILSY† | 2 / 94 | 4.2 / 4.3 | 0.96 / 0.95 | 0.92 / 0.92 |
| SARS-CoV-2 RBD | 9 / 90 | 9.6 / 25.4 | 0.66 / 0.13 | 0.79 / 0.69 |
| short-chain α-neurotoxin | 7 / 42 | 3.9 / 7.8 | 0.93 / 0.79 | 0.92 / 0.83 |
| TrkA | 9 / 119 | 4.6 / 5.5 | 0.86 / 0.80 | 0.89 / 0.87 |
| VirB8 | 9 / 90 | 7.1 / 19.3 | 0.83 / 0.25 | 0.82 / 0.65 |

The difference between binders and non-binders varies widely between targets. It is large for FGFR2, SARS-CoV-2 RBD, VirB8 and EGFR (the last in ipTM and binder pLDDT), and negligible for Mdm2 and the two pMHC targets, which belong to the experiments counted as pre-selected. The numbers for IL7Ra, insulin receptor and TrkA combine an experiment of Cao and colleagues with one of Watson and colleagues, and those for EGFR combine the experiment of Cao and colleagues with the two Adaptyv rounds. The binder median is on the better side of the non-binder median in 14 of the 15 targets for mean interface PAE and for ipSAE (d0res), in all 15 for ipTM and in 13 of 15 for binder pLDDT; the exceptions are Mdm2 (all three) and pMHC SILSY (binder pLDDT).

### All designs pooled

Median, and in brackets the 10th and 90th percentile, of the 386 binders and the 3,225 non-binders, each design counted once. The FGFR2 experiment makes up 59% of the designs, so these values largely reflect that experiment.

| Metric | Binders | Non-binders |
| --- | --- | --- |
| Mean interface PAE (Å) | 5.9 (3.9 to 17.4) | 16.7 (5.0 to 22.4) |
| ipTM | 0.855 (0.308 to 0.928) | 0.328 (0.161 to 0.894) |
| ipSAE (d0res) | 0.628 (0.014 to 0.803) | 0.015 (0.000 to 0.707) |
| Binder pLDDT | 0.855 (0.702 to 0.906) | 0.707 (0.551 to 0.881) |
| Binder fold RMSD (Å) | 0.72 (0.36 to 1.51) | 1.07 (0.38 to 3.22) |
| Binder placement RMSD (Å) | 2.50 (1.13 to 18.81) | 13.28 (1.61 to 27.04) |

### Every experiment counted once

Median, and in brackets the 10th and 90th percentile, with every experiment given the same weight in each group. The first two columns use the 13 experiments with at least 6 binders, the next two the 7 of these that are not pre-selected. The last column is the shuffled control.

| Metric | Binders, 13 experiments | Non-binders, 13 experiments | Binders, 7 not pre-selected | Non-binders, 7 not pre-selected | Binder sequence shuffled |
| --- | --- | --- | --- | --- | --- |
| Mean interface PAE (Å) | 5.50 (3.76 to 19.21) | 10.43 (4.16 to 24.57) | 9.03 (4.56 to 21.18) | 18.84 (8.77 to 26.32) | 25.29 (19.42 to 28.94) |
| ipTM | 0.889 (0.307 to 0.934) | 0.705 (0.163 to 0.908) | 0.872 (0.217 to 0.935) | 0.306 (0.130 to 0.868) | 0.171 (0.077 to 0.667) |
| ipSAE (d0res) | 0.693 (0.011 to 0.809) | 0.262 (0 to 0.756) | 0.631 (0 to 0.773) | 0.011 (0 to 0.544) | 0 (0 to 0.019) |
| Binder pLDDT | 0.879 (0.707 to 0.917) | 0.806 (0.588 to 0.896) | 0.869 (0.622 to 0.903) | 0.701 (0.545 to 0.853) | 0.460 (0.342 to 0.614) |
| Binder fold RMSD (Å) | 0.63 (0.32 to 1.93) | 0.74 (0.29 to 2.55) | 1.00 (0.43 to 2.39) | 1.07 (0.50 to 3.49) | 15.17 (10.19 to 23.97) |
| Binder placement RMSD (Å) | 2.48 (0.99 to 28.98) | 4.41 (1.19 to 35.16) | 4.55 (1.47 to 39.20) | 16.39 (3.02 to 41.48) | 27.72 (18.99 to 49.11) |

### Observations

- **The medians differ.** In the pooled summaries, binders have a lower mean interface PAE and higher ipTM, ipSAE and binder pLDDT than non-binders. Within each experiment, the binders have the better median in 7 of the 7 experiments that are not pre-selected, and in 12 of the 13 experiments for mean interface PAE, ipTM, binder pLDDT and ipSAE (d0res).
- **The groups overlap widely.** In the 13 experiments, 49% of the non-binders had a mean interface PAE under 10 Å, against 77% of the binders (each experiment counted once). The 90th percentile of the ipTM of non-binders (0.908) is close to that of binders (0.934), and one binder in ten has an ipTM below 0.307.
- **The difference depends on the target and on how designs were chosen.** It is larger in the 7 experiments that are not pre-selected (mean interface PAE 9.03 against 18.84 Å) than in the 13 (5.50 against 10.43 Å), and larger in the pooled data, which are dominated by one experiment, than in the 13.
- **The fold of the binder alone differs little.** The binder fold RMSD compares the predicted binder with the designed one and is similar for binders and non-binders in the 13 experiments (0.63 and 0.74 Å), whereas the placement of the binder relative to the target differs more.

### How well one number separates the groups

For one binder and one non-binder drawn at random from the same experiment, the probability that the binder has the better value of a metric is 0.5 if the metric carries no information and 1 if it always separates them (the area under the ROC curve). Averaged over experiments:

| Metric | 7 experiments not pre-selected | 13 experiments |
| --- | --- | --- |
| ipSAE (d0res) | 0.812 | 0.745 |
| ipTM | 0.800 | 0.731 |
| Binder pLDDT | 0.783 | 0.718 |
| Mean interface PAE | 0.780 | 0.714 |
| Binder length (for comparison) | 0.495 | 0.496 |

Intervals from resampling are about 0.05 to 0.06 on either side; for ipSAE in the 7 experiments the interval is 0.751 to 0.870. The binder length carries no information (0.5) and serves as the reference. This probability describes how often a binder looks better than a non-binder; it gives no limit above which a design is good and no probability that a given design binds.

### The shuffled control

With the sequence of the binder shuffled, the numbers lie far outside both groups: the median mean interface PAE is 25.3 Å, against 9.0 Å for the same 200 designs with their real sequence, and the median ipTM is 0.17 against 0.77. For 99% of the 200 pairs the shuffled sequence gives the larger binder fold RMSD, and for 93% the larger mean interface PAE. The shuffled sequences show the values for a sequence that carries no information; the non-binders lie between the binders and this end of the scale.

## Limits of the data

- The designs were made with other methods; no laboratory result exists for designs of RFD4-Proteina.
- The collection covers 15 targets.
- Binding was defined differently in each experiment (table above), and the labels were used as recorded.
- Whether the groups used ESMFold2 or a similar predictor to choose designs for ordering has not been checked. If they did, the numbers of the tested designs reflect that choice.
- The tables describe groups of designs and do not predict the outcome for a single design.
- The collection and the analysis are preprints that have not been peer reviewed.

The code, the per-design values and all summary tables are kept with the app's repository (`pipeline/benchmark/` and `results/2026-12-benchmark-reference/`).

## Use in the results pages

Next to the numbers of each design, the results pages show the medians and the 10th to 90th percentile of the binders and non-binders of the 13 experiments and of the 7 experiments, and of the shuffled sequences. No design is compared with them automatically: there is no limit, no mark and no ordering.
