# Nanobody (VHH) tests, 2026-12-03

Generation with the VHH example of the RFD4-Proteina repository on the 8 GB GPU, and the AlphaFold2 check of the designs. The account is in `../../docs/logbook/2026-12-03_nanobody-first-tests.md`; this folder holds the evidence. Design files are not stored here (they stay in `tools/rfd4/runs/*/out/`).

| Path | Content |
| --- | --- |
| `measurements.tsv` | One row per run (`pipeline/summarise_runs.py`, rows of the two nanobody runs) |
| `af2_summary.tsv` | One row per AF2-checked design and condition (`pipeline/summarise_af2.py af2_check/`) |
| `run_records/<run>/` | `time.log` (includes the command), `run.log`, `guard.log`, `DONE` |
| `af2_check/` | JSON, log and `.time` file per condition: `main` (initial guess on), `noguess`, `shuffle`; `vhh_af2_runs.log`; script `pipeline/exploration/vhh_af2_runs.sh` |

Chain order: target = chain A, nanobody = chain H. The two targets are cropped fragments with many jumps in the residue numbering (MZB1: 100 residues, numbering 20-159; PMVK: 128 residues, numbering 10-193); the nanobody framework input has 86 residues, the designed nanobody 118-126. One design per input, seed 42.
