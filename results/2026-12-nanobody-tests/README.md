# Nanobody (VHH) tests, 2026-12-03

Generation with the VHH example of the RFD4-Proteina repository on the 8 GB GPU, and the AlphaFold2 check of the designs. The account is in `../../docs/logbook/2026-12-03_nanobody-first-tests.md`; this folder holds the evidence. Design files are not stored here (they stay in `tools/rfd4/runs/*/out/`).

| Path | Content |
| --- | --- |
| `measurements.tsv` | One row per run (`pipeline/summarise_runs.py`, rows of the two nanobody runs) |
| `af2_summary.tsv` | One row per AF2-checked design and condition (`pipeline/summarise_af2.py af2_check/`) |
| `run_records/<run>/` | `time.log` (includes the command), `run.log`, `guard.log`, `DONE` |
| `af2_check/` | JSON, log and `.time` file per condition: `main` (initial guess on), `noguess`, `shuffle`; `vhh_af2_runs.log`; script `pipeline/exploration/vhh_af2_runs.sh` |

Chain order: target = chain A, nanobody = chain H. The two targets are cropped fragments with many jumps in the residue numbering (MZB1: 100 residues, numbering 20-159; PMVK: 128 residues, numbering 10-193); the nanobody framework input has 86 residues, the designed nanobody 118-126. One design per input, seed 42.

## Positive controls (native nanobody-antigen structures)

`controls/` and `controls_af2_summary.tsv`: eight public crystal structures (PDB 9EZU, 9EZV, 9HO4, 9HO5, 9EGN, 9FC2, 9VWO, 8YBP; checksums in `controls/fetch_nanobody_controls.log`) through the same AF2 check, in two variants made by `pipeline/crop_target.py` (`native` = the two protein chains; `crop15` = antigen cropped to the residues within 15 A of the nanobody) and three conditions (`main` = initial guess from the crystal pose, `noguess`, `shuffle`; the shuffled control was run on the native set only). File names: `af2_<variant>_<AB|AC>_<condition>.json`, where AB/AC is the chain pair (antigen A, nanobody B or C). Scripts: `pipeline/exploration/fetch_nanobody_controls.sh`, `nanobody_controls_af2_runs.sh`. The structure files themselves are not stored here.

## Diagnostics and ESMFold2 (2026-12-04)

- `controls_diag/`, `controls_af2_diag_summary.tsv`: the eight native complexes through AF2 again, with the predicted complexes saved and compared with the crystal structures (`pipeline/compare_structures.py`), in three conditions: `ptm_main` (as before), `multimer_main` and `multimer_noguess` (AF2-multimer v3 model 1). Script: `pipeline/exploration/nanobody_controls_diag_runs.sh`.
- `esmfold2/`, `esmfold2_summary.tsv`: ESMFold2 (`esmfold2-fast-2026-05`, client defaults) on the eight native complexes, the four PD-L1 designs (run t2) and the eight nanobody designs, each as given and with a shuffled binder sequence (40 calls, no errors, median 3.6 s). Script: `pipeline/exploration/esmfold2_runs.sh`; the structures it returned are not stored here. Columns of both tables: `binder_fold_rmsd_A` = nanobody alone superposed on the reference nanobody; `binder_placed_rmsd_A` = nanobody after superposing on the antigen only; `fnat` = fraction of reference antigen-nanobody C-alpha pairs closer than 8 A that are also closer than 8 A in the prediction.
- The predicted structures are kept outside the repository (`/media/brandani/data/tools/...` and the Dropbox project folder `test_outputs/2026-12_nanobody-controls/`).
- **Series 2 (same day, later)**: `esmfold2_series2/`, `esmfold2_series2_summary.tsv`: corrected cropped targets and full-length targets for the nanobody designs (fast model, with shuffled control) and the non-fast model on the native complexes and the full-length designs; `esmfold2_series2/fulllength_targets.json` holds the full-length sequences used. The rows `set = vhh` of `esmfold2_summary.tsv` (first series) lost isolated target residues (a bug, fixed; see the logbook entry `2026-12-04_nanobody-controls-esmfold2.md`, Addendum) and are superseded by the `vhhcrop_fast` rows. Scripts: `pipeline/exploration/esmfold2_runs2.sh`, `vhh_fulllength_prepare.py`, `summarise_nanobody_controls2.py`.
