# Move to the tools/ and third_party/ layout, and the RFD4 commit

Live entry, 2026-12-03, one machine.

## Aim
The data disk is not backed up, so everything on it has to be reproducible. Folder convention agreed with the operator: `repos/` (own repositories), `third_party/` (others' code pinned to a commit), `tools/<tool>/` (environment, weights, runs). Old layout: `rfd4/`, `rfd3/`, `af2/` directly under the data disk, and the RFD4 code as an unversioned download.

## What was done
- **RFD4 code.** `git clone --branch main --single-branch https://github.com/RosettaCommons/RFD4-Proteina.git` into `third_party/`. The old download is byte-identical, for every tracked file, to commit `db115afc6ebd9e00157e22151dda3dea94b8f183` (method in `docs/references.md` R1).
- **Moved as files** (instant renames): weights, run outputs, logs, work folders, the AF2 parameters, and the `dl_binder_design` clone.
- **Environments rebuilt, not moved** (they contain absolute paths): RFD4 by the recipe in `env/README.md` at the new prefix (30 s with a warm uv cache); AF2 overlay by the recipe in `env/README.md`; RFD3 overlay from the exact package list of the old overlay.
- `pipeline/run_guarded.sh` and `pipeline/af2_check.py` now take their folders from `B=`/`SRC=` and `AF2_DATA_DIR`/`AF2_WORKDIR` (defaults: new locations); the prediction code is unchanged (`pipeline/SHA256SUMS` updated).

## Results
- RFD4 package list: identical to `env/rfd4-env-requirements.txt` except four packages that had a newer patch release since 2026-12-02 (boto3, botocore, regex, wandb); pinned back by hand. The recipe now installs with the recorded list as constraints (dry run resolved the same 163 packages; a full install with it was not run).
- RFD4 runs from the rebuilt environment (guarded script, PD-L1 benchmark input, 2 designs each; `tools/rfd4/runs/move_check_pdl1*`): exit 0 both times; whole-GPU peak 3833 MiB (225 residues, 71 s per design, first run in the new environment) and 3230 MiB (185 residues, 38 s per design). Earlier run `size_pdl1`: 3395 MiB at 215 residues, 54 s per design. The designs differ in size from run to run, so this is a consistency check, not a benchmark.
- AF2 check of the four `t2` designs with the rebuilt overlay: pLDDT identical to 3 digits, interface PAE within 0.1 A of the stored values (4.6, 9.0, 5.3, 8.9 against 4.7, 9.0, 5.3, 8.8), same pass/fail.
- RFD3 (not used by this repository; kept on the machine): one-design test exit 0.

## Problems and decisions
- A plain move would have broken the environments (absolute paths in script headers and `pyvenv.cfg`), hence the rebuild.
- Running RFD4 inside the clone writes ignored files (`__pycache__`, `hydra_outputs`); tracked files stay clean (`git status`).
- The old copies (`rfd4/env`, `rfd4/src`, `rfd3/overlay`, `af2/overlay`; 8.9 GB) were deleted at the end of the day with the operator's approval, after checking that no process used them and that nothing in the new locations referred to their paths; the three tools passed an import check again afterwards. The emptied old folders were removed.

## Gaps
No full install with `-c` was run. The first run after the rebuild was slower than the second; cold start versus size was not separated by a controlled test.
