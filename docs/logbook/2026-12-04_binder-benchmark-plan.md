# Benchmark of AF2 and ESMFold2-Fast on experimentally tested mini-binders: analysis plan (written before any run)

Date 2026-12-04, desktop (RTX 2080 SUPER 8 GB, 31 GB RAM), live entry. **Status: DRAFT, not yet approved; nothing in it has been run.** When approved, this file is committed unchanged, and the commit hash is the registration of the plan. Anything done differently afterwards is recorded in a "Deviations" section at the end of this file, with the reason.

## Aim

Find out, with experimental labels, how well the two validators used in the pipeline separate designs that bind from designs that do not:

1. **AF2** as used in the pipeline (`pipeline/af2_check.py`: single sequence, target as template, design pose as initial guess, model 1 ptm, 3 recycles; no MSA).
2. **ESMFold2-Fast** through the Biohub API (`pipeline/esmfold2_check.py`: model `esmfold2-fast-2026-05`, client defaults, single sequence, no MSA, one prediction per design; the fast model ignores an MSA in any case).

Questions, in order of priority:

- **Q1 ranking.** Within one experiment, does the metric rank binders above non-binders? (This is how designs are picked in practice.)
- **Q2 threshold.** Is there a pass/fail rule on a metric that transfers to targets it was not tuned on? (This is what the app would show.)
- **Q3 combination.** Does using both predictors beat the better one alone?
- **Q4 date.** Does the result depend on whether the target structure or the experiment is older or newer than the training data of the predictors?
- **Q5 implementation check.** Does our AF2 run reproduce the AF2 values published with the dataset?

Out of scope (decided by the operator, 2026-12-04): nanobodies and other antibody formats; other predictors than AF2, ESMFold2-Fast and (from published numbers only) AF3; ESMFold2 with an MSA (it ignores it); our own AF2 runs with a target MSA (the dataset already holds an AF2-multimer run with a target MSA, see S7).

## Information already seen before this plan was written (disclosure)

- The dataset table was opened: row counts, sizes, target lengths, number of binders per source, and, per source, the range of the precomputed AF2 interface PAE **without labels** (used only to define which sources were pre-filtered, rule below). No score was compared with a label.
- A published report by Anthropic on binder design with its own models gives, on this same dataset, macro-averaged average precision 0.40 for AF2 initial guess (ipAE), 0.55 for AF3, 0.61 for ESMFold2 and 0.62 for ESMFold2-Fast, with wide, overlapping confidence intervals [read, first 4 pages; not independently checked]. The plan below was written knowing this, so a result that agrees with it is not a surprise, and the analysis does not rely on it.

## Data

- **Dataset:** Overath et al., Zenodo record 15722219, `final_dataset.csv`, version 1.0.0, CC-BY-4.0. SHA-256 `ced0e4cdc8b97989066eeb061dd8910cf9b8d919c6535ec6064a0681dc15bfba` [measured, file in `/media/brandani/data/tools/binder_benchmark/overath/`]. 3,676 rows, 313 columns. Each row: designed binder (chain A), target (chain B; for the pMHC targets B is three chains, listed in the `target_subchain_*` columns), the label `binder` (True/False, as assigned by the dataset's authors; the thresholds differ between experiments and are not re-derived here), the source experiment `source`, and precomputed scores of AF2 initial guess (`af2_*`), AF2-multimer from ColabFold (`colab_*`), AF3 (`af3_*`), Boltz-1 (`boltz1_*`) and Rosetta/PyMOL features of the design model (`input_*`). In the precomputed runs the binder had no MSA and the target had one (`msa_info`).
- **Cleaning (fixed here):**
  - D1 drop 7 rows with no target, binder or sequence (all have an empty `source`).
  - D2 drop rows with binder + target above 768 residues (tokens = `A_length` + `B_length`; `B_length` already is the whole target): 58 rows, 8 binders, all from the two Adaptyv EGFR rounds (full-length EGFR). The Biohub synchronous route takes at most 768 tokens [recorded in the 2026-12-04 nanobody entries, not re-checked today]. The same rows are dropped for both predictors so that all comparisons use the same designs.
  - Result: **3,611 designs, 386 binders (10.7%), 15 targets, 20 source experiments** [measured]. No duplicated binder sequences and no sequence with conflicting labels [measured].
  - *Correction of an earlier statement:* on 2026-12-04 I said about 430 rows (19 binders) were above 700 residues and proposed 3,243 designs. That count added the target length twice for the three-chain pMHC targets and used 700, not 768, as the limit. The correct figures are the ones above.
- **Strata.** Each source experiment is one stratum (one assay, one set of thresholds, one design method). Metrics are never pooled across strata before ranking, because labels and base rates differ between experiments (10 of the 20 sources have a binder rate of exactly 9.09%, a synthetic 1:10 ratio, so absolute rates there mean nothing; one source, Cao et al. FGFR2, has 59% of all rows).
  - *Eligible stratum:* at least 5 binders and at least 20 designs: **13 strata, 3,259 designs** [measured]. The other 7 strata are reported one by one and enter no macro average.
- **Pre-filtered strata.** Several experiments chose which designs to order using AF2 initial guess interface PAE below 10 Å, so for them that metric is range-restricted and any comparison favours the other predictor. Rule, computed from scores only: a source is *pre-filtered* if at least 85% of its designs have precomputed `af2_pae_interaction` < 10 Å [measured: IL7Ra Watson 0.99, InsulinR Watson 1.00, Pdl1 Watson 0.98, TrkA Watson 0.99, Mdm2 Watson 0.90, Vazquez-Torres 1.00, pMHC NY1 0.85, pMHC SILSY1 0.94; all other sources 0.00 to 0.70]. This should be checked against the methods of the source publications when they are read; if a source turns out to be filtered differently, the flag changes and the change is logged as a deviation.
- **Populations:**
  - **P-all:** the 13 eligible strata.
  - **P-fair:** the 7 eligible strata that are not pre-filtered (Adaptyv round 2, Bennett IL2Ra, Cao EGFR, Cao FGFR2, Cao IL7Ra, Cao SARS-CoV-2 RBD, Cao VirB8; 242 binders of which 193 are in Cao FGFR2). **The headline comparison of AF2 with ESMFold2-Fast is on P-fair**; P-all is the sensitivity analysis. Each is reported with and without Cao FGFR2, because it is so much larger than the rest.

## Runs

- **R1 AF2 (ours).** All 3,611 designs. Input: the design complex files in the dataset's `input_pdbs` (244 MB; not yet downloaded). Settings as in `pipeline/af2_check.py` defaults. Saved per design: all scalar outputs, the PAE matrix, the predicted complex.
- **R2 ESMFold2-Fast (API).** All 3,611 designs; target chains and binder from the same files (multi-chain targets sent as separate chains; `pipeline/esmfold2_check.py` must first be extended for that, it handles one target chain today). One prediction per design (the client has no seed). Saved per design: scalars, PAE matrix, pair-chain ipTM, predicted complex, time, and any error text. Rows the service refuses or fails on are recorded, retried once later, and kept as missing if they fail again (targets of pathogens or toxins, such as VirB8, SARS-CoV-2 RBD and the snake toxin, may be refused by the service's guardrails [not tested]).
- **R3 negative control.** 200 designs drawn at random (seed 0, stratified by source) with the binder sequence shuffled (same composition, fixed seed); run through R1 and R2. This gives the distribution of every metric when the sequence carries no information.
- **R4 pilot (before R1 and R2).** 24 designs (about 2 per target, chosen by seed, labels not looked at) through R1 and R2 to check the plumbing, the chain and residue matching, the timing and the memory. The pilot is judged on technical criteria only; it may lead to bug fixes, not to changes of the analysis.
- **Not rerun:** AF3, AF2-multimer (ColabFold) and Boltz-1; their scores come from the dataset table (S7).
- **What leaves the machine in R2:** the amino-acid sequences of the published designs and targets (public data), the model name and the folding settings, with the operator's Biohub key. Nothing else.
- **Order of work:** download inputs; extend and test the scripts on the pilot (the AF2 part needs the GPU, which waits for the reboot); R2 can run before the reboot as it needs no GPU; then R1; then R3; then analysis.

## Metrics (fixed before the runs)

| Predictor | **Primary metric** (one per predictor) | Secondary, exploratory |
| --- | --- | --- |
| AF2 (ours) | interface PAE, Å (`i_pae_A`; lower is better) | `i_ptm`, binder `plddt`, `ptm`, `rmsd_to_design` (binder C-alpha after aligning on the target), ipSAE computed from the saved PAE matrix |
| ESMFold2-Fast (ours) | interface PAE, Å (mean of both cross-chain PAE blocks; lower is better) | `iptm`, pair-chain ipTM, binder pLDDT, `rmsd_to_input`, ipSAE from the saved PAE matrix |
| AF2 initial guess, AF2-multimer, AF3, Boltz-1 (from the table) | `af2_pae_interaction`, `colab_ipae`, `af3_ipae`, `boltz1_ipae` | `*_iptm_avg`, `*_ipSAE_min`, `*_ipSAE_max`, `*_pDockQ2_*`, `*_LIS`, `*_complex_ipde_avg` (Boltz-1), `RMSD_complex_input_*` |
| Baselines that need no predictor | `input_rosetta_interface_dG`, `input_rosetta_interface_sc`, `A_length` (binder length) | |

The secondary list is a panel for finding which metric separates best; whatever wins there is an *exploratory* result, flagged as such, with the number of metrics tried stated next to it. ipSAE will be implemented from its published definition and checked against the dataset's own `*_ipSAE_*` values on the pilot and on the AF3/Boltz-1 PAE files if these are downloaded [not yet done; the formula and its d0 choices must be read from the source paper first].

## Analyses

- **S1 ranking (Q1).** Per stratum: ROC AUC of each metric (direction fixed in the table above; AUC is independent of the base rate). Macro-average over the strata of the population. 95% interval by bootstrap: 2,000 resamples of the designs within each stratum, same resamples for all metrics so that differences between metrics are paired. Also reported: average precision, and enrichment in the top 10% of each stratum (hit rate in the top 10% divided by the stratum's base rate). **Primary contrasts (the only ones with a stated test):** (i) AF2 interface PAE minus ESMFold2-Fast interface PAE, macro AUC, on P-fair; (ii) each primary metric against 0.5. Everything else is descriptive.
- **S2 threshold (Q2).** Leave-one-target-out (all strata of one target, for instance the three EGFR strata, leave together): choose the threshold on the other targets that gives a 20% false-positive rate, apply it to the held-out target, and report true-positive rate, false-positive rate and the positive likelihood ratio (TPR/FPR; unlike precision it does not depend on the base rate). Compared with the thresholds used in the literature (interface PAE below 10 Å for AF2 initial guess).
- **S3 combination (Q3).** (a) Mean of the within-stratum ranks of the two primary metrics; (b) "both pass" at the S2 thresholds. Paired against the better single metric as in S1.
- **S4 picking simulation.** Per stratum: draw 20 designs at random, take the 5 best by the metric, count binders; 10,000 draws; compared with 5 random picks. Gives the expected hits in a round of "design 20, order 5".
- **S5 date (Q4), descriptive only** (about a dozen targets cannot carry a test). Per stratum: the AUCs against (a) the year of the source publication, (b) the release date of the target structure or of the closest target-ligand complexes in the PDB relative to the training cutoffs. The target structures are to be identified from the methods of the source publications and the date from the RCSB (only public PDB identifiers would be sent); if a target structure cannot be identified, the stratum is listed as "unknown". Cutoffs, to be verified from the model papers/cards before use: ESMFold2 September 2021 [model card, read through a subagent; not checked directly]; AF2 monomer ptm weights 2018-04-30 and AF2-multimer v3 2021-09-30 [from memory, unverified]. The designed binders themselves are new sequences by construction, so they cannot be in the training data; what the date analysis tests is whether the targets and their natural binding modes were.
- **S6 controls (Q5 and null).** (a) Reproduction of AF2: Spearman correlation and median absolute difference between our `i_pae_A` and the table's `af2_pae_interaction` over all designs; expected to be high; if the Spearman is below 0.9 or the median difference above 1 Å we look for the cause (different parameters, ColabDesign version, recycles) before any other analysis and report it either way. (b) From R3: the fraction of shuffled sequences that pass each threshold of S2 (the null pass rate), and the shuffled-versus-real shift of each metric.
- **S7 comparison with other predictors.** Same S1 pipeline applied to the table's AF2 initial guess, AF2-multimer (target MSA), AF3 (target MSA), Boltz-1 and to the baselines, on the same designs. These are the "with target MSA" arms; they are not reruns, so differences in settings are not controlled.
- **Missing values.** Primary analysis: designs a predictor failed on are dropped for that predictor, and the number dropped per stratum is reported. Sensitivity: failed = worst score. If more than 5% of a stratum fails for one predictor, that stratum is reported separately.

## What this benchmark can and cannot show (stated in advance)

- **Power is limited.** For a stratum with 9 binders among 99 designs and a true AUC around 0.7 the standard error of the AUC is about 0.10 (Hanley-McNeil approximation, hand calculation). The macro-average over 7 strata can therefore resolve differences of roughly 0.1 or more, not smaller ones. Results will be reported with their intervals and not as a ranking of near-equals.
- **Labels are heterogeneous.** Different assays, thresholds and base rates; a "binder" in one experiment is not a binder in another. Absolute hit rates from this dataset are not the hit rates to expect in the app.
- **Selection bias.** All designs were chosen for ordering by some filter; the filters differ and are only partly known. In pre-filtered strata AF2 interface PAE is range-restricted (P-fair is the guard against this); ESMFold2 may have been used in filters of the Adaptyv competition [not checked].
- **Design method.** The designs come from earlier generations of methods (RFdiffusion, Rosetta, others), not from RFD4-Proteina; a validator that works on them is not proven on RFD4 designs.
- **Predictor settings.** One AF2 model, one ESMFold2 prediction per design; more models or seeds could change the numbers. Chosen for cost and because it mirrors what the app would do.
- **A service dependency.** ESMFold2 through the API runs on a model that the provider may change; model name and run dates are recorded, raw outputs kept.

## Outputs and storage

- Raw outputs (JSON lines, PAE matrices, predicted complexes) on the data disk under `/media/brandani/data/tools/binder_benchmark/runs/`, appended per design so that a run can be stopped and resumed; scripts in `pipeline/` and `pipeline/exploration/` with their SHA-256 in `pipeline/SHA256SUMS`; summary tables, figures and the analysis script in `results/2026-12-binder-benchmark/` (small files only, no predicted structures in git).
- The analysis script is written and committed **before** the full runs, tested on the pilot with random labels, so it cannot be tuned on the results.

## Gaps and open points (not decided)

- Inputs of the design complexes (`input_pdbs`, 244 MB) not yet downloaded; whether their chain naming and residue numbering match `A_seq`/`B_seq` is unchecked.
- `esmfold2_check.py` needs multi-chain target support; `af2_check.py` already takes several target chains (`--target B,C`) but not yet tested on the pMHC inputs.
- Timing is unmeasured for this set: AF2 recompiles for every new input shape (380 distinct binder length and target combinations in the cleaned set), so the AF2 run is a matter of many hours (earlier rough estimate 10 h) and ESMFold2 of a few hours (earlier rough estimate 3 h); to be measured on the pilot. The memory of the 8 GB GPU for the largest inputs (up to 768 residues) is unmeasured; the largest AF2 run recorded so far had 529 residues.
- Source publications not yet read for filtering and for target structure identities (S5, pre-filter flags).
- The 7 non-eligible strata and the 58 excluded large rows are not analysed; they could be added later.

## Deviations from the plan and clarifications

Entries are added in time order; none changes the text registered above, which stays as committed (`994bd88`). Written before any score was compared with a label.

**2026-12-04, after the approval and before the first full run**

1. *Correction of a description.* The plan calls the 1:10 binder to non-binder ratio of 10 sources "synthetic" (and "artificial"). The preprint says the authors **sub-sampled** a tenfold excess of non-binders for the Bennett et al. and Cao et al. sets, because the full sets were too large for their pipeline [read in the preprint through a subagent, quoted there]. The non-binders are real; only the ratio is the authors' choice. The consequence stays: absolute hit rates in those sets mean nothing, and only rankings within a stratum are used.
2. *Confirmation of the pre-filter rule.* The preprint states that "for several studies AF2 ipAE was used to filter in silico designs" and that this may deflate the apparent power of that metric. It names no studies and no cutoff, so the rule of the plan (at least 85% of a source below 10 A) stays; the flags are listed in the manifest log.
3. *The dataset table versus the preprint.* The preprint reports 3,766 designs and 436 binders; the released table has 3,676 rows and 394 binders (3,669 and about 393 after the 7 empty rows). The preprint does not explain the difference. We use the table, as planned.
4. *Overath's own metric choice.* They report average precision, not AUC, and their best single metric is the AF3 ipSAE_min. The plan reports both (AUC primary, AP and enrichment secondary).
5. *Multi-part targets.* The design files hold all parts of the pMHC targets in one chain B (the table lists the parts in `target_subchain_*`). For ESMFold2 the target is sent as separate chains split at the lengths of the table (137 designs: 131 with 3 parts, 6 with 2 parts), and the binder follows as the last chain; interface PAE is the mean over the binder block against all target tokens. AF2 takes the file as it is (one target chain B). Not verified: that the dataset's own AF2 run treated chain B the same way.
6. *Pair-chain ipTM is dropped.* The plan did not list it, but `esmfold2_check.py` requested it. In the pilot the service returned nothing for it (empty array, 24 of 24 designs) for the fast model; the plain `iptm` is returned and used.
7. *Pilot, as run (`pipeline/benchmark/make_manifest.py`, seed 1, labels not used):* one random design per target (15), the 3 largest designs (all 768 tokens, EGFR), then random designs up to 24; the plan only said "about 2 per target". Technical result of the ESMFold2 pilot: 24 of 24 calls returned, no errors, all fields present, the RMSD to the input structure computed for all, 2 to 22 s per call (median 3.9 s, 768-token designs about 20 s), about 250 kB per design saved. The AF2 pilot waits for the reboot (the GPU driver and library versions do not match).
8. *Unspecified details, now fixed.* (a) S2: when thresholds are chosen on the training targets, every stratum counts equally for the non-binders (weights 1 over the number of non-binders of the stratum); pass means score at or above the threshold. (b) S3: the combination is the mean of the within-stratum rank percentiles of the two primary metrics, computed over the designs where both exist and then resampled with the designs; the single metrics are compared with it on those same designs. (c) S4: only designs with a value for that metric enter the pool; 10,000 draws per stratum and metric. (d) Enrichment: the top 10% of a stratum is ceil(0.1 n) designs, ties broken by file order. (e) ipSAE panel: d0res, d0chn and d0dom, each as min and as max of the two directions (target to binder, binder to target), PAE cutoff 10 A, the target taken as one block; `ipsae_d0res_min` is the analogue of the "ipSAE_min" of the dataset; the reference script has only the max of the two directions, min and mean are our additions. (f) Bootstrap: 2,000 resamples of the designs within each stratum, seed 20261204 (per stratum: the seed and the stratum number), the same resamples for all metrics; AP and enrichment are bootstrapped for the primary and derived metrics only. (g) The analysis is also reported for each population without Cao FGFR2, as the plan says.
9. *ipSAE checked by reading.* The reference script (DunbrackLab/IPSAE, `ipsae.py`, SHA-256 starting `10cf9b08`) was read line by line against `pipeline/benchmark/ipsae.py`: `ptm_func`, `calc_d0`, `calc_d0_array` (L floored at 26), the validity mask, the mean over valid residues and the maximum over the aligned residue, d0chn and d0dom counts all agree. **Running the reference script on a pilot output, as an independent numerical check, was blocked by the session's permission system and has not been done**; `test_stats.py` instead compares the code with a separate loop implementation of the same formulas. A numerical comparison with the reference script, and with the dataset's own `*_ipSAE_*` values, is still open.
10. *Statistics code tested on synthetic data* (`pipeline/benchmark/test_stats.py`): AUC identical to scikit-learn with ties and missing values; planted effects recovered; the 95% bootstrap interval of the macro AUC contained the true value in 96% (no effect) and 95% (planted effect) of 120 simulated replicates of 8 strata of realistic sizes; `analyse.py` runs end to end with permuted labels on the partial ESMFold2 results.
11. *Running time, measured:* the ESMFold2 run with 4 parallel calls proceeds at about 15 designs per minute (about 4 hours for the 3,611 designs); more parallel calls were not tried.
12. *Order of events, stated plainly.* The plan says the analysis script is committed before the full runs. The full ESMFold2 run was started (about 13:50 JST) **before** the analysis script was committed, because the run does not depend on it. No score of that run was compared with a label before the commit; the only looks at its outputs were the technical check of the 24 pilot designs (fields, sizes, timing, with no labels) and a test of `analyse.py` with labels shuffled within each source. The commit with the analysis code is the first one that contains it.

## Artifacts and sources

- Dataset: https://zenodo.org/records/15722219 (Overath et al.; preprint https://www.biorxiv.org/content/10.1101/2025.08.14.670059v1.full; scoring code https://github.com/DigBioLab/de_novo_binder_scoring).
- Local copy of the table: `/media/brandani/data/tools/binder_benchmark/overath/final_dataset.csv` (SHA-256 above).
- Earlier entries this plan builds on: `2026-12-02_af2-initial-guess-check.md`, `2026-12-04_nanobody-controls-esmfold2.md`, `2026-12-04_nanobody-literature-check.md`.
