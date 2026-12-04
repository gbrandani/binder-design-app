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
