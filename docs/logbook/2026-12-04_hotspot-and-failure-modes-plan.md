# Hotspot choice and failure modes: plan for a re-analysis of the benchmark data (A), a per-design failure profile (C) and an outline of new design runs (B)

Date 2026-12-04, desktop (RTX 2080 SUPER 8 GB), live entry. **Status: registered by the commit that adds this file, made on the operator's instruction of 2026-12-08; the operator has not reviewed the text in detail (nothing recorded to that effect). Nothing in it has been run.** The commit hash is the registration of the plan. Anything done differently afterwards goes into a "Deviations" section at the end. Companion of `2026-12-04_binder-benchmark-plan.md` (called "the benchmark plan" below); its data, strata, populations, bootstrap and seed are reused, not redefined.

## Principle: continuous metrics, full distributions

The operator's rule (2026-12-04): the primary results of every analysis here are continuous metrics and their full distributions. Pass rates at a threshold may be given as a summary next to them, never instead of them. No design is discarded on the way; each is described by its whole profile of numbers. The same profile is what a user of the pipeline would be shown.

## Aim

1. **(A) Epitope type.** Where on the target does a design bind (its *realised epitope*), and does this relate to (a) how well each predictor metric separates binders from non-binders, and (b) whether a design is a binder at all? This is the part of "easy and hard hotspots" that published designs can show.
2. **(C) Why do designs fail?** Define, for every design, a profile of continuous quantities that separate the possible failure modes (binder does not fold; binder folds but sits elsewhere; interface not confident; predicted contacts differ from the designed ones), and describe how binders and non-binders differ on them.
3. **(B) Hotspot choice in new runs** is only outlined here (last section) and gets its own registration once the time per design of the design model is measured.

Out of scope: any claim about the effect of the *requested* hotspot on success (the dataset does not contain it, see below); experimental work.

## What the dataset can and cannot show

- **No requested hotspot.** `final_dataset.csv` has no hotspot column [checked 2026-12-04 by column names: 312 columns, none naming a hotspot]. What it has, per design and for the designer's own pose (`input_*` columns): the target residues in contact with the binder (`input_distbased_intf_res_target`, residue name + number; `input_pymol_intf_res_target`), the secondary-structure composition of the epitope (`input_pymol_epitope_helix/_sheet/_loop`, percent), buried surface (`input_pymol_delta_SASA`), and others. These describe the realised epitope, not what was asked of the design method.
- **Confounded by target, source and method.** Epitope features differ mostly between targets, and a stratum is one target-and-method combination. Within a stratum the epitope varies less; some features may barely vary there and cannot be analysed (reported).
- **Power is small.** 386 binders in 3,611 designs, 193 of them in one stratum (Cao FGFR2); an interaction (does the validator work worse on some epitopes) needs large effects to be seen. Results come with intervals; a null result means "not resolvable here".
- **Labels are heterogeneous and the binder rate is partly set by the authors** (benchmark plan, Data and Deviation 1); only within-stratum ranks and AUCs are used, never base rates.
- **AF2 is given the design pose as initial guess**, so AF2 pose quantities are not independent of the designed pose; ESMFold2 sees sequences only. Both are shown, and this difference is stated wherever they are compared.

## Information already seen (disclosure)

- Column names of the dataset; for the eight columns listed above the number of filled rows (3,669 to 3,676 of 3,676) and one example value each. No feature was compared with a label or with a score.
- The ESMFold2-Fast runs on all 3,611 designs and on the 200 shuffled controls exist; the run summary (counts, errors) was read. No score was compared with a label. The AF2 runs have not been done.
- The results of the benchmark plan's analyses are not known to the author of this plan. **Order:** this analysis is run after the benchmark plan's main analysis, once; features and ledger quantities (which need no labels) may be computed before.

## Part A: epitope features and analyses

**Population and strata:** as the benchmark plan: P-fair (headline), P-all (sensitivity), each with and without Cao FGFR2. Every feature is converted to a within-stratum rank in [0, 1] (average ranks for ties) before it is compared across strata.

**Features (fixed here, all from the designer's pose, computed without labels):**

| Code | Feature | Source |
| --- | --- | --- |
| E1 | Epitope size: number of target residues in contact with the binder | count of entries in `input_distbased_intf_res_target` |
| E2 | Epitope loop fraction (percent) | `input_pymol_epitope_loop` |
| E3 | Epitope helix fraction, sheet fraction (percent) | `input_pymol_epitope_helix`, `_sheet` |
| E4 | Epitope hydrophobic fraction: fraction of contact residues in {A, C, F, I, L, M, V, W, Y} (a convention fixed here) | residue names in `input_distbased_intf_res_target` |
| E5 | Epitope charged fraction: {D, E, K, R, H} | same |
| E6 | Epitope fragmentation: number of runs of consecutive residue numbers among the contact residues (fewer = more compact patch) | same |
| E7 | Buried surface, Å² | `input_pymol_delta_SASA` |

Multi-part targets (the pMHC sets): residue numbers in `input_distbased_intf_res_target` carry no chain identifier, so E1, E4 to E6 are computed only where the numbering is unambiguous (single target chain); otherwise the design is left out of that feature and the number left out is reported. Designs with an empty feature value (7 rows for the PyMOL columns) are left out of that feature.

**Primary contrasts (the only ones with a stated test, 4 in total, Holm correction over the 4):** for each predictor in {ESMFold2-Fast, AF2} on P-fair, the interaction between the within-stratum rank of its primary metric (interface PAE, oriented so that higher = more likely binder) and the within-stratum rank of (P1) E2 epitope loop fraction, and (P2) E1 epitope size, in a logistic regression of the binder label with one intercept per stratum:

`label ~ stratum + r + f + r*f`

(r metric rank, f feature rank). The coefficient of `r*f` is the quantity: positive means the metric separates better when the feature is high. Interval: the paired stratified bootstrap of the benchmark plan (2,000 resamples of the designs within each stratum, seed 20261204); resamples in which the fit does not converge are counted and reported.

**Secondary, exploratory (number of tests stated next to every result):**

- A1 distribution of each feature per stratum (plots, no test); features without variation in a stratum are listed.
- A2 the same interaction for the other features E3 to E7 and for the other predictor metrics of the benchmark plan's panel.
- A3 does the feature itself carry information: per stratum the two-sided AUC of the feature against the label, macro-average over the strata with the same bootstrap; and the Spearman correlation between the feature and each predictor's primary metric within stratum.
- A4 an easier-to-read companion of the primary contrasts: per stratum split the designs at the median of the feature, AUC of the metric in each half, difference of the AUCs, macro-averaged with the bootstrap. (A median split is a presentation device, not the primary analysis.)

## Part C: the failure profile

For every design and each predictor (ESMFold2-Fast, AF2) the following continuous quantities, all computed from outputs already saved by the runners; none needs a threshold:

| Code | Quantity | Says | ESMFold2-Fast | AF2 |
| --- | --- | --- | --- | --- |
| F1 | binder pLDDT (mean) | does the predictor find the binder sequence confident | `plddt_binder` | `plddt_binder` |
| F2 | binder fold RMSD, Å: C-alpha RMSD of the predicted binder to the designed binder after superposing the binder on itself | does the sequence fold into the designed binder (failure mode 1) | `rmsd_binder_fold` | computed offline from the saved complex with the same superposition code |
| F3 | binder placement RMSD, Å: binder C-alpha RMSD after superposing the target | does the binder sit where designed (failure mode 2) | `rmsd_binder_placed` | `rmsd_to_design` (design pose is the initial guess, see above) |
| F4 | target RMSD, Å: target C-alpha RMSD after its own superposition | does the predictor change the target | `rmsd_target` | computed offline |
| F5 | interface confidence: mean interface PAE (Å), **minimum interface PAE (Å)**, ipSAE, ipTM | does the predictor believe in the interface | `i_pae_A`, minimum and ipSAE from the saved PAE matrix, `iptm` | `i_pae_A`, minimum and ipSAE from the saved PAE matrix, `i_ptm` |
| F6 | epitope recovery: fraction of the designed contact residues on the target that are also in contact in the prediction (a target atom is in contact if it is closer than 4.5 Å to at least one binder atom; a residue is in contact if one of its atoms is; same code on the designed and the predicted complex) | are the predicted contacts the designed ones | computed offline | computed offline |

Why minimum interface PAE and 4.5 Å (added 2026-12-08 after reading the RFD4-Proteina paper, SI sections S1 and S8.2): the paper's success criterion for protein binders uses the *minimum* interface PAE (at most 1.5 Å, from AF3 refolding), together with a binder RMSD of at most 2.5 Å after aligning on the target and a binder pTM of at least 0.80, and its definition of a hotspot is "target atoms within 4.5 Å of at least one binder atom". The mean interface PAE of the benchmark plan stays the primary metric there; the minimum is added here as a profile quantity so that our numbers can be set beside the paper's. The paper's thresholds are not adopted (see the principle above).

**Descriptive outputs (no thresholds, no test):**

- C1 per stratum and quantity, the distributions of binders and non-binders side by side (violin or empirical cumulative curves), predictor by predictor.
- C2 Spearman correlations among F1 to F6 within strata: which quantities carry separate information.
- C3 the *weakest stage* of a design, defined without labels: each of F1, F2, F3, F5 (interface PAE), F6 is converted to its within-stratum percentile, oriented so that 100 = worst; the weakest stage is the one with the highest percentile. Tabulated per label and stratum: for non-binders, which stage is weakest most often. A description of where designs look worst, not a diagnosis of the cause.
- C4 for each quantity the AUC against the label per stratum and macro-averaged (same machinery as S1 of the benchmark plan), as exploratory results; this tells which failure-mode quantity separates binders best.

The binder-alone prediction (a second call without the target) is **not** part of this plan. The complex call gives F2 and F3 together; whether a second call adds information is a separate question for which these data can only be an indication.

## Outputs and storage

- Features and profile quantities as one table in `/media/brandani/data/tools/binder_benchmark/runs/` (one row per design, no labels in it); analysis script and results in the repository under `pipeline/benchmark/` and `results/2026-12-hotspot-failure/` (small files only), the script written and tested with permuted labels before the labelled run, as for the benchmark plan.
- The label is joined only in the analysis script, after the plan is committed.

## What would change the plan

- If the dataset's documentation shows that `input_distbased_intf_res_target` does not use the contact definition assumed here (not yet read; the Zenodo description of the `input_*` columns is to be read first), E1, E4 to E6 are recomputed from the input structures with the 4.5 Å rule of F6 and the change is recorded.
- Anything that needs the source publications (which target structure, which selection filter) waits for them.

## Part B: outline only (not registered here)

New design runs with the design model, on a few targets chosen by the operator, to learn how the *requested* hotspot affects the continuous metrics of the failure profile. To be registered separately, after a pilot that measures the time per design and the spread of the metrics on this GPU. What the registration will have to fix:

- **What the design model was trained on (RFD4-Proteina SI, S1 and S2):** hotspots are per-atom features; during training they are target atoms within 4.5 Å of at least one binder atom in the true complex, and a subset of these contacts is provided. A hotspot taken from a known interface is therefore close to what the model saw; an off-interface surface patch is outside that distribution, so it is a deliberate experiment and not a default.
- **Conditions:** number of hotspot residues (for example 1, 3, 5, 10), hydrophobic versus polar residues, a site of a known interface versus other surface patches, and no hotspot as control. The atom selection per residue (all atoms of the residue, or only those facing the binder) is an open technical point to be tested first.
- **Unit and sample size:** the design; sample size per condition from the pilot spread with continuous metrics (for orientation: telling pass rates of 5% from 10% would need about 430 designs per condition and 1% from 2% about 2,300, normal approximation, which is why continuous metrics are the primary outcome).
- **Primary comparison:** the full distributions of interface PAE and of the failure profile quantities between conditions (bootstrap differences of medians and of the best decile, since the best designs are the ones used), plus the realised hotspot contact: the fraction of requested hotspot atoms (4.5 Å rule) in contact with the binder, in the design and in the prediction.
- **Randomisation and blinding of analysis:** the order of conditions randomised across runs; the analysis script fixed before the runs.
- **Limit stated in advance:** predicted success is not binding; only the benchmark data speak about real binding.
