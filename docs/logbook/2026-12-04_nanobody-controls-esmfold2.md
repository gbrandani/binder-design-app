# Nanobody controls, part 2: AF2 diagnostics and ESMFold2

Live entry, 2026-12-04. Follows `2026-12-03_nanobody-positive-controls.md` (the AF2 check passed 0 of 8 native nanobody-antigen crystal structures). Records: `results/2026-12-nanobody-tests/controls_diag/`, `esmfold2/`, tables `controls_af2_diag_summary.tsv` and `esmfold2_summary.tsv`.

## Aim
1. Find out why AF2 fails on the native complexes: is the nanobody misfolded, or folded but put in the wrong place? Does AF2-multimer do better?
2. Run the same complexes (and the PD-L1 and nanobody designs) through a second, independent predictor, ESMFold2 through the Biohub API, as a possible second validator.

## What was done
- `pipeline/af2_check.py` got an option `--save-dir` (default off) to save the predicted complexes. `pipeline/exploration/nanobody_controls_diag_runs.sh` ran the eight native complexes in three conditions (AF2 ptm with initial guess, AF2-multimer with initial guess, AF2-multimer template only).
- `pipeline/compare_structures.py` compares each prediction with the crystal structure (C-alpha atoms; definitions in its docstring and in the results README). It was checked on synthetic data (a rigidly moved copy gives 0.00, a binder shifted by 5 A gives 5.00); it was not otherwise validated.
- ESMFold2: environment `tools/esmfold2/env` (see `env/README.md`). `pipeline/esmfold2_check.py` folds target and binder sequence as a two-chain complex (single sequence, no template, no initial guess; model `esmfold2-fast-2026-05`, client defaults 20 trunk loops and 100 sampling steps). `--dry-run` first (nothing sent), then one call (9EZU, 3.6 s), then `pipeline/exploration/esmfold2_runs.sh`: 40 calls (8 native + 4 PD-L1 + 8 nanobody designs, each as given and with a shuffled binder sequence). What was sent: the two amino-acid sequences per call (public PDB sequences, designs from public benchmark targets). The key was read from the environment variable `BIOHUB_API_KEY_KU` and never printed. The sequences are those of the resolved residues, the same as in the AF2 runs, so a few unresolved loops of the crystal antigens are missing; for the nanobody designs the target is the cropped target of the input (fragments joined).

## Results (numbers from the two summary tables)
**AF2 on the native complexes (0 of 8 pass in all three conditions).** The antigen is reproduced almost exactly (target RMSD 0.2-1.0 A, it is the template). The nanobody is not: nanobody-alone RMSD 1.8-15.8 A with AF2 ptm (pLDDT 0.32-0.77), 10.1-16.1 A with multimer and initial guess (pLDDT 0.25-0.32), 12.5-18.0 A with multimer and no initial guess. Contacts recovered (fnat) at most 0.33. Multimer is not better; it is worse.

**ESMFold2 on the native complexes.** The nanobody folds correctly in all eight (nanobody-alone RMSD 0.4-2.8 A) and the antigen in seven (0.4-3.0 A; 9VWO 14.3 A). Placement is right for 9HO5 (fnat 1.00, binder RMSD 3.2 A), 9VWO (0.86; the antigen itself is off) and partly 9EZU (0.43, 8.3 A); wrong for 9EZV, 9HO4, 9EGN, 9FC2 and 8YBP (fnat 0.00). Interface PAE below 10 A (the AF2 pass line, applied here only for comparison) for five complexes (9EZU, 9EZV, 9HO5, 9VWO, 8YBP), of which two (9EZV, 8YBP) have the wrong interface: ESMFold2 is confident and wrong there. Shuffled nanobody sequences: ipTM 0.07-0.14, interface PAE 24.5-28.9 A, all fail.

**ESMFold2 on the PD-L1 designs (all four passed the AF2 check).** ipTM 0.76-0.92, interface PAE 3.5-5.1 A, all four pass; binder fold 0.35-1.59 A. Placement agrees with the design for three (RMSD 0.7, 1.5, 2.4 A) and not for binder_0 (18.0 A, fnat 0.22) although ESMFold2 is confident (ipTM 0.85): AF2 reproduced that design (0.9 A), ESMFold2 puts the binder elsewhere. Shuffled: interface PAE 20.7-24.4 A.

**ESMFold2 on the eight nanobody designs (AF2: 0 of 8).** All eight refold into the designed nanobody fold (binder-alone RMSD 0.4-2.5 A). The complex is not supported for seven (ipTM 0.09-0.17, interface PAE 23-27 A); one (pmvk_3CH4 with the caplacizumab framework) has ipTM 0.77, interface PAE 12.0 A, fnat 0.89, binder RMSD 7.1 A. The refolded cropped targets differ from the designed ones by 3.9-12.1 A.

## Interpretation and caveats
- **AF2 as configured cannot validate nanobody complexes, and the reason is the nanobody fold itself.** Given the right antigen as template, single-sequence AF2 does not fold the nanobody (1.8-15.8 A, low pLDDT), so the interface cannot be right. This points to the single-sequence limitation (no MSA) for immunoglobulin loops rather than a handling problem of our script (the antigen and the PD-L1 designs are handled correctly) `[inference; not tested: AF2 with an MSA, more recycles, other model parameters]`.
- **ESMFold2 folds nanobodies well but is not a validated check either.** Placement was right for 2 of 8 native complexes (3 counting a partial one), and its confidence does not separate right from wrong (ipTM 0.81 and 0.87 on two complexes with fnat 0.00). Eight structures say little about rates.
- **Training data.** The controls were deposited between 2024-02 and 2025-07 (PDB entry records). The Biohub model card, as found by a web search summary (mirrors also seen), gives a September 2021 data cutoff for ESMFold2 and ESMFold2-Fast `[unverified: not read on the primary page by me]`, so the exact entries were not in the training set; related antibodies and antigens may well have been.
- **The two predictors disagree on one PD-L1 design** (binder_0). Without experiment, neither is right by default; a disagreement is a reason to look, not a verdict.
- **The nanobody-design comparison is weak for ESMFold2:** the targets are cropped fragments joined together, which is not a natural sequence (refolded target RMSD 3.9-12.1 A), so the low ipTM may come from the target. A full-length target sequence was not tried.
- The accuracy claims in the model card (at least AlphaFold3 on antibody-antigen complexes) are the authors' own and were not checked here.

## Gaps
Full-length target sequences for the nanobody designs; ESMFold2 with MSA or the non-fast model (names found in the client: `esmfold2-2026-05`, `esmfold2-2026-05-cutoff-2025`); several seeds; a natural non-antibody control set for ESMFold2; AF2 with an MSA; credit cost of the calls (not shown by the client; not checked). The Biohub terms for many users sharing one key were not found.

## Artifacts
`results/2026-12-nanobody-tests/` (`controls_diag/`, `esmfold2/`, the two tables); scripts `pipeline/esmfold2_check.py`, `compare_structures.py`, `exploration/nanobody_controls_diag_runs.sh`, `esmfold2_runs.sh`, `summarise_nanobody_controls.py` (checksums in `pipeline/SHA256SUMS`); model card: https://huggingface.co/biohub/esmfold2-fast (as returned by a web search; not opened).
