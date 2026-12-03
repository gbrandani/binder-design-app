# Initial tests, 2026-12-02 and 2026-12-03

Raw records and tables of the first runs of the pipeline on an RTX 2080 SUPER (8 GB). The account of what was done and why is in `../../docs/logbook/`; this folder holds the evidence. The designs themselves (structure files) are **not** stored here; they stay with the machine that made them (`runs/*/out/`).

| Path | Content | Made by |
| --- | --- | --- |
| `measurements.tsv` | One row per run: input, residues per chain, peak GPU memory, wall and sampling time, host RAM, exit status | `python3 -I pipeline/summarise_runs.py <runs dir>` (raw logs only) |
| `af2_summary.tsv` | One row per AF2-checked design: pLDDT, interface PAE (A), RMSD to the design, pass/fail, seconds | `python3 -I pipeline/summarise_af2.py af2_check/` (JSON files only) |
| `run_records/<run>/` | `time.log` (`/usr/bin/time -v`, includes the command), `run.log`, `gpu.log` (1 sample per second) or `guard.log` (2 per second, guarded run), `start.txt`/`end.txt`, and for `t1` the spec `binder.yaml` | the run scripts |
| `af2_check/` | One JSON file per AF2 check set (`af2_t2_ptm`, `_multimer`, `_noguess`, `_shuffle`, `af2_big_ptm`, `af2_h1_ptm`, `af2_tnfa_ptm`), `af2_runs.log`, `*.time` | `pipeline/af2_check.py`, `pipeline/exploration/af2_runs.sh` |

## Reading the tables

- GPU memory is the whole GPU as `nvidia-smi` reports it (the desktop uses about 0.45 GB) and is a plateau that may exceed the real need.
- `size_35_H1` is an aborted run (stopped from outside; no exit status). It is kept as a record; the rerun is `size_35_H1_b`.
- Chain order: own spec (`t1`, `t2`) target = A, binder = B; benchmark inputs binder = A. The `chain_residues` column lists chains in file order, so check which is the binder.
- Sample sizes are 1 to 4 designs per row: these are measurements of these runs, not estimates of success rates.
- Times in the raw logs are machine local time (JST); the session record used UTC.

`af2_summary.tsv` regenerates exactly from the files in this folder (checked 2026-12-03). `measurements.tsv` regenerates from `run_records/` only for the time, memory and exit-status columns; the residue-per-chain columns need the design files, which are not stored here. Regenerate everything from the original run folders (outside the repository, on the machine that ran them):

```bash
python3 -I pipeline/summarise_runs.py /media/brandani/data/tools/rfd4/runs > results/2026-12-initial-tests/measurements.tsv
python3 -I pipeline/summarise_af2.py results/2026-12-initial-tests/af2_check > results/2026-12-initial-tests/af2_summary.tsv
```
