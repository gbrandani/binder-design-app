# Positive controls for the AF2 check: native nanobody-antigen structures

Live entry, 2026-12-03. Records: `results/2026-12-nanobody-tests/controls/`. Follows `2026-12-03_nanobody-first-tests.md` (0 of 8 RFD4 nanobody designs passed; no positive control).

## Aim
Does `pipeline/af2_check.py` pass real nanobody-antigen complexes? If even the crystal structures fail, a failing design says nothing.

## What was done
- RCSB search (full text "nanobody", X-ray, resolution at most 2.5 A, exactly two protein chains, released after 2022-06-01): 110 hits; eight chosen for a spread of antigens and sizes: 9EZU, 9EZV, 9HO4, 9HO5, 9EGN, 9FC2, 9VWO, 8YBP (`pipeline/exploration/fetch_nanobody_controls.sh`; checksums in the log). Deposition dates (from the entry files) range from 2024-02 to 2025-07, later than the AF2 parameters' training data as far as I recall `[unverified]`. Chains by length and sequence start: antigen A, nanobody B (C in 9HO4 and 9HO5). 9EGN resolves only a 42-residue antigen fragment.
- `pipeline/crop_target.py` made two clean variants of each (no waters or ligands): the full chains, and the antigen cropped to residues within 15 A of the nanobody (numbering jumps, like the RFD4 inputs). `pipeline/exploration/nanobody_controls_af2_runs.sh`: the AF2 check with the crystal pose as template and initial guess (`main`), initial guess off, and shuffled nanobody sequence (native variant only).

## Results (`controls_af2_summary.tsv`)
- **0 of 8 pass in every condition and both variants** (interface PAE 25-28 A). With the initial guess on and the full native complex: nanobody RMSD to the crystal pose 10.3-58.4 A, nanobody pLDDT 0.32-0.77. Shuffled sequences: pLDDT 0.25-0.33.
- Cropping the antigen (with numbering jumps) makes no systematic difference (RMSD 16-60 A, interface PAE 25-27 A, 0/8).
- For comparison, 4 of 4 RFD4 PD-L1 binders passed with the same script (`2026-12-02_af2-initial-guess-check.md`), with RMSD 0.9-3.6 A.

## Interpretation and caveats
- **As configured (single sequence, no MSA, AF2 ptm model 1, 3 recycles), the check cannot validate nanobody-antigen complexes:** crystal structures given as their own initial guess are moved far away. So the 0/8 of the RFD4 nanobody designs is uninformative, and the cropped-target hypothesis is not needed to explain it (the full native complexes fail as well).
- **Not separated yet:** (a) AF2 single-sequence limitation for immunoglobulin folds and CDR loops versus (b) a problem in how this script or ColabDesign handles these inputs. Not examined: the predicted structures were not saved, so it is not known whether the nanobody misfolds or is merely docked elsewhere; AF2-multimer, more recycles, an MSA and the Baker-lab code were not tried.
- Eight structures, one pose each: this says the check fails here, not how often.

## Gaps
Possible next diagnostics: save and inspect the predicted structures; `--multimer`; compare with a natural non-antibody complex; ESMFold2 on the same sets.
