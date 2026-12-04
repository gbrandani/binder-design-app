# Pipeline scripts

All scripts are plain files you can read before running. Paths inside them point to the machine they were written on (`/media/brandani/data/...`); change `B=` or the arguments for another machine.

| Script | What it does | Needs |
| --- | --- | --- |
| `run_guarded.sh` | Runs `rfd4-generate` for one input at low priority and **kills it** if whole-GPU memory exceeds a limit (default 7900 MiB), free RAM drops below 3000 MiB, runtime exceeds 3000 s, `nvidia-smi` stops answering, or the file `.../rfd4/STOP` exists. Logs to `guard.log`. Optional `CONFIG_ARGS` selects another config (default: the quickstart preset; used for the nanobody example). Refuses an existing run folder. Only the "never triggered" case has been exercised. | RFD4 environment (`../env/`) |
| `af2_check.py` | AlphaFold2 check of RFD4 designs: target as template, initial guess, binder sequence only, no MSA. Prints and writes pLDDT, interface PAE (Angstrom) and binder RMSD per design. Options `--multimer`, `--save-dir` (save the predicted complexes; added 2026-12-04), `--no-initial-guess`, `--shuffle-control`, `--target A[,B,C]`, `--binder X`. | JAX + ColabDesign environment (see `../env/README.md`), AF2 parameters |
| `summarise_runs.py` | Builds one table (`measurements.tsv`) from run folders: peak GPU memory, wall time, sampling time, host RAM, exit status, residues per chain. Reads raw logs only; leaves a column empty when the log lacks the value. | Python 3 (standard library) |
| `summarise_af2.py` | Tabulates the JSON files of `af2_check.py` (`af2_summary.tsv`) with pass/fail at interface PAE below 10 A. | Python 3 (standard library) |
| `interface_contacts.py` | Residue counts per chain and binder-to-target minimum distance and contact counts for a design file. | Python with Biopython and numpy (not in the RFD4 environment) |
| `crop_target.py` | Clean copy of a binder-target complex for the AF2 check: only the two protein chains, optionally the target cropped to the residues within a radius of the binder (numbering kept, so a crop leaves gaps like the cropped targets of the RFD4 nanobody example). Used for the nanobody positive controls. | Biopython (AF2 environment) |
| `esmfold2_check.py` | ESMFold2 (Biohub API) refolding check of binder-target complexes: folds the two sequences as a complex (single sequence, no template) and reports pLDDT, pTM, ipTM, interface PAE and the binder RMSD to the input. `--model` selects the variant (default: the fast one); `--target-seq-json` folds a full-length target; `--dry-run` shows what would be sent without sending. Key read from an environment variable, never printed. | ESMFold2 client environment |
| `compare_structures.py` | Compares predicted complexes with reference ones: target RMSD, binder fold RMSD (binder alone), binder placement RMSD (after aligning on the target) and the fraction of reference contacts recovered. Works on the files saved by `af2_check.py --save-dir` and `esmfold2_check.py --save-dir`. | Biopython |
| `benchmark/` | The binder benchmark (plan: `../docs/logbook/2026-12-04_binder-benchmark-plan.md`). `make_manifest.py` builds the list of designs from the dataset table and the design files (cleaning, strata, pilot and control sets by fixed seeds; verifies every file against the table). `run_esmfold2.py` (Biohub API) and `run_af2.py` (same settings as `af2_check.py`, one compilation per shape) run a subset of the manifest, append one line per design to `results.jsonl` and can be restarted; they save the predicted complex and the PAE matrix. `ipsae.py` computes ipSAE from a PAE matrix, `stats.py` holds the statistics, `analyse.py` runs the analyses of the plan (`--permute-labels` is the code test), `test_stats.py` checks the statistics and ipSAE on synthetic data. `check_ipsae_reference.py` compares `ipsae.py` with the reference script on saved outputs. | ESMFold2 client environment for everything except `run_af2.py` (AF2 environment) |
| `exploration/` | The scripts of the first tests (`size_tests.sh`, `size_tests2.sh`, `af2_runs.sh`, `vhh_af2_runs.sh`, `fetch_nanobody_controls.sh`, `nanobody_controls_af2_runs.sh`, `nanobody_controls_diag_runs.sh`, `esmfold2_runs.sh`, `esmfold2_runs2.sh`, `vhh_fulllength_prepare.py`; `summarise_nanobody_controls.py` and `summarise_nanobody_controls2.py` build tables), **kept exactly as they were run** (checksums in `SHA256SUMS`, equal to the originals; the same file explains that `af2_check.py` is the final version, edited during the first day). Do not edit; copy and change instead. | |

Typical use:

```bash
# one guarded design run (binder design for one target file or spec)
pipeline/run_guarded.sh my_run /path/to/target_spec.yaml num_replicates=2
# check its designs (own spec: target = chain A, binder = chain B)
PYTHONNOUSERSITE=1 /path/to/af2/overlay/bin/python pipeline/af2_check.py --target A --binder B --out af2.json runs/my_run/out/inference_samples/*/*_generated.cif
# summarise
python3 -I pipeline/summarise_runs.py runs > measurements.tsv
python3 -I pipeline/summarise_af2.py . > af2_summary.tsv
```

Every run should end up as a logbook entry (`../docs/logbook/README.md`).
