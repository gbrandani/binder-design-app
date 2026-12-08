# S0 pilot of the target-set plan: validation of the 28 designs (ESMFold2-Fast, AF2 initial guess, failure profile)

Date 2026-12-08 (runs 14:09 to 14:18 JST), desktop (RTX 2080 SUPER 8 GB). Live entry. Plan: `2026-12-08_target-set-plan.md` (amendment 1: "validation of the S0 designs is a separate later step, reported separately"); the quantities F1 to F6 are those of `2026-12-04_hotspot-and-failure-modes-plan.md`. Previous step: `2026-12-08_s0-pilot-generation.md`. The operator approved the step on 2026-12-08 ("yes to all 1-3 recommendations" after the report of the generation, whose first item was this validation, including that the designed sequences are sent to the Biohub service).

## What was run

Inputs: the 28 designs written by the S0 generation (32 calls, 4 TNFalpha calls without a design). Nothing was filtered. All numbers below are continuous; no threshold or verdict is applied; counts in the text are descriptions, not pass rates.

1. `pipeline/target_set/make_validation_inputs.py <s0_manifest.tsv> <runs_dir> <out_dir>` (python of the RFD4 environment): reads each `*_generated.cif`, writes `input_pdbs/<id>.pdb` (chain A = binder, chains B or B,C,D = target; protein atoms, hydrogens removed; B-factor and occupancy columns reset because the design file's values do not fit the PDB format) and `manifest.tsv` (sequences taken from the C-alpha residues; no residue-number gaps in any target). The manifest has the columns that the benchmark runners read. sha256 of `manifest.tsv`: `0560fdbc3d167d84454e33ffdb7f550cb6b7189d9e46a01baf82fe1b1a21f6c8`.
2. `pipeline/benchmark/run_esmfold2.py --manifest manifest.tsv --pdb-dir input_pdbs --out-dir esmfold2 --subset all` (ESMFold2 client environment, esm 3.4.1.post1; model name `esmfold2-fast-2026-05`; one call per design, one worker, at most 30 calls per minute; key from the environment variable `BIOHUB_API_KEY_KU`, never printed). A dry run first printed what would be sent (target chain lengths and binder length per design). **What left the machine:** the amino-acid sequences of the target chains and of the binder of each of the 28 designs, the model name and the folding settings (`include_pae`, `include_pair_chains_iptm`), with the operator's key. 14:10:03 to 14:12:44 (165 s), 28 results, 0 errors.
3. `pipeline/benchmark/run_af2.py --manifest manifest.tsv --pdb-dir input_pdbs --out-dir af2 --subset all` (ColabDesign 1.1.1, jax 0.10.1, the AF2 environment; model 1 ptm, single sequence, target as template, **the design pose as initial guess**, 3 recycles, one prediction; same settings as `af2_check.py`). 14 distinct shapes compiled once each. 14:09:41 to 14:18:07 (559 s including compilation), 28 results, 0 errors, peak JAX memory 1.41 GiB. It ran at the same time as step 2 (different resources: network and GPU).
4. `pipeline/target_set/failure_profile.py <validation_dir> <out.tsv>` (ESMFold2 client environment, Biopython 1.88): F1 to F6 for both predictors from the saved structures and PAE matrices; `summarise_profile.py` prints the tables. Output: `results/2026-12-target-set/s0_validation_profile.tsv` (sha256 `45d520b5fa46b79ddccecd59f42131fb53eb7cc2f07a3d83e3d9d84de16c5bb8`) and `s0_validation_tables.md` (sha256 `a58fa809964b611061192ccfd93ba15cf04b39e22eedc528790005dcf5343989`). Raw outputs (predicted complexes, PAE matrices, logs) on the data disk: `/media/brandani/data/tools/rfd4/runs/target_set_layer1/s0_validation/` (about 15 MB).

Choices made while building this step (not in the plan; the operator can revisit them):

- **The target in the validators is the target as written in the design file**, not the shipped input. The design file's target differs from the shipped one by 0.07 to 0.42 Å after superposition (S0 generation entry). It is both the AF2 template and the reference for the target RMSD. Using the shipped structure instead would change these values slightly.
- **Definition of "minimum interface PAE"** (`ipae_min_pair`): the smallest single entry of the two cross blocks of the PAE matrix. The preprint's text that we read names "min-iPAE" (from AF3) without a formula, so this is our definition; it is one entry and therefore noisy.
- Epitope recovery (F6) is computed in each structure's own frame from heavy-atom contacts within 4.5 Å, as defined in the hotspot plan.

## Results (28 designs; the full table is in `s0_validation_tables.md`)

Medians over all 28 designs (E = ESMFold2-Fast, A = AF2 initial guess):

| quantity | E | A |
| --- | --- | --- |
| binder pLDDT (0 to 1) | 0.86 | 0.92 |
| binder fold RMSD (Å) | 0.62 | 0.68 |
| mean interface PAE (Å) | 15.9 | 25.9 |
| designs with mean interface PAE below 10 Å | 10 | 7 |
| designs with mean interface PAE at least 20 Å | 12 | 18 |
| designs with the binder within 5 Å of the design after superposing the target | 11 | 9 |
| designs with binder fold RMSD below 2 Å | 25 | 22 |

- **The two predictors agree in rank but not in level:** Spearman correlation over the 28 designs 0.66 (interface PAE), 0.65 (ipTM), 0.52 (binder pLDDT), 0.68 (binder placement RMSD). ESMFold2 has the lower mean interface PAE in 16 of 28. Every design with an interface PAE below 10 Å in AF2 has one in ESMFold2 too (7 of 7); three designs have it only in ESMFold2 (`pdl1__recipe__seed102`, `pdl1__recipe__seed104`, `29_BHRF1__absolute__seed101`).
- **By target** (descriptive; 4 designs per variant, 2 for TNFalpha):
  - BHRF1: 6 of 8 designs (recipe seeds 101 to 103, absolute seeds 101 to 103) have mean interface PAE between 4 and 11 Å in both predictors and binder placement within 5 Å. The two exceptions are seed 104 of each variant: recipe seed 104 has a binder fold RMSD of 6.9 Å in ESMFold2 and 5.4 Å in AF2 and interface PAE of 17 to 19 Å; absolute seed 104 has the lowest ESMFold2 binder pLDDT of all designs (0.65) and a placement of 45 to 49 Å.
  - PD-L1: mixed; ESMFold2 gives interface PAE 3.6 to 7.3 Å for three recipe designs and one absolute design, AF2 for two of them.
  - CD45: both predictors give interface PAE of 13 Å or more for all 8 designs (AF2 22.9 Å or more); one design (`absolute seed 103`) is placed within 5 Å by AF2 although its interface PAE is 22.9 Å.
  - TNFalpha (4 designs): interface PAE 27.0 to 29.6 Å in both predictors, binder placement 7 to 57 Å.
- **Recipe against absolute:** with 4 designs per cell no difference between the two ways of giving the target can be read from these numbers, and none is claimed. The target (not the input variant) is the visible source of variation.
- **Interface PAE saturates:** failed designs sit between 22 and 29 Å in AF2, close to the largest value the AF2 output can take (about 31 Å, the scale factor used by the runners); within that range the number carries little information about how wrong the placement is.
- **Disagreement between predictors on single designs:** `pdl1__recipe__seed104`: ESMFold2 interface PAE 3.6 Å, ipTM 0.92, placement 1.4 Å, epitope recovery 1.00; AF2 interface PAE 27.2 Å, binder moved 41 Å from the design pose, binder pLDDT 0.90. The designed sequence folds as designed in both, but only ESMFold2 places it on the target. Not examined further.
- **The binder folds as designed in most designs even where the complex is not recovered:** for CD45 ESMFold2 gives binder fold RMSD 0.3 to 1.2 Å and pLDDT 0.80 to 0.87 for all 8 designs while the placement is 17 to 51 Å.
- **Epitope recovery can be high with a wrong pose:** `05_CD45__recipe__seed104` has epitope recovery 1.00 in ESMFold2 with placement RMSD 17 Å (a large binder, 172 residues, touching the same residues in a different orientation). F6 alone does not say that the pose is recovered.
- **TNFalpha (target = trimer):** ESMFold2 returns ipTM 0.68 to 0.72 together with interface PAE 27 to 30 Å. ipTM is an average over chain pairs and the target has three chains; whether the trimer interfaces explain this is a hypothesis, not tested (the service returned no per-pair ipTM although it was requested). In one design (`recipe seed 103`) ESMFold2 arranged the three target chains differently from the input (target RMSD 22 Å, the other three designs 1.0 Å).
- **Same direction as the earlier pilot:** ESMFold2 gives the lower interface PAE more often (here 16 of 28 designs; the earlier pilot, 24 designs of another set, 19 of 24) and AF2 the higher binder pLDDT (here median 0.92 against 0.86).

## Caveats

- 28 designs from 3 targets (4 designs per cell) and one from-trimer target: this describes the pipeline on these inputs and does not support statements about the design model, about the input variants or about the predictors in general.
- AF2 is given the design pose as initial guess, ESMFold2 sees only sequences; AF2 pose quantities are therefore not independent of the design (as in the plans).
- No experimental result exists for these designs. A design with high confidence is not shown to bind; one with low confidence is not shown not to.
- Seeds were fixed (101 to 104), one design per call; the designs are one draw each.
- ESMFold2: the model served under the name `esmfold2-fast-2026-05` was not checked beyond the name.

## Gaps and next

- Look at single designs (the PD-L1 disagreement, CD45 absolute seed 103, BHRF1 seed 104 both variants) in a viewer; not done.
- TNFalpha per-pair ipTM; why the service returned none for `pair_chains_iptm`.
- Decide: designs per target and time budget for S1; whether to build the recipe input for the other 20 targets; how to treat TNFalpha in S1 (operator decision 2026-12-08: outside the shared distributions, listed separately, reason recorded).
- Optional: the two-design batch test for the binder length (code says each design draws its own length; not run).

## Artifacts

`pipeline/target_set/make_validation_inputs.py`, `failure_profile.py`, `summarise_profile.py` (sha256 in `pipeline/SHA256SUMS`); `pipeline/benchmark/run_esmfold2.py` and `run_af2.py` (unchanged); `results/2026-12-target-set/s0_validation_profile.tsv`, `s0_validation_tables.md`; raw outputs on the data disk as above.
