# A guarded run with the 438-residue target (TNFalpha, trimer)

**Retroactive entry**, written on 2026-12-03 from `results/2026-12-initial-tests/run_records/size_38_TNFalpha/`, the saved script `pipeline/run_guarded.sh`, the AF2 result `af2_tnfa_ptm.json` and `pipeline/interface_contacts.py`. Times are JST (machine local time).

## Aim

The previous day the operator had declined this run ("let's not push things too much"). On 2026-12-03 the operator asked for it again, on the condition that the process is watched and killed if it threatens to block the computer. The aim: find out whether the largest official benchmark target (a trimer of three 146-residue chains, 438 residues, plus a binder of about 90 residues, 529 tokens in total) runs on the 8 GB GPU, without risking the desktop.

## What was done

**Guard script** `pipeline/run_guarded.sh`: runs the same `rfd4-generate` command as before (same fp32/torch settings, `batch_size=1`) at lower CPU priority (`nice -n 10`), samples whole-GPU memory and available host RAM every 0.5 s into `guard.log`, and **kills the job** if any of these holds: GPU memory above `GPU_LIMIT_MIB` (default 7900 of 8192 MiB), available RAM below `MIN_AVAIL_MIB` (3000), runtime above `MAX_SECONDS` (3000), or the file `/media/brandani/data/rfd4/STOP` exists (manual switch: `touch` it from any terminal, e.g. a text console if the desktop freezes). It writes a `DONE` file when finished.

Command exactly as run (2026-12-03 10:05:39; from the saved session record), started as a background task so that it could be watched and stopped:

```bash
/media/brandani/data/rfd4/scripts/run_guarded.sh size_38_TNFalpha /media/brandani/data/rfd4/src/data/benchmarks/ppi/ppi_bb_only/38_TNFalpha.cif.zst num_replicates=1 > /media/brandani/data/rfd4/runs/size_38_guard_stdout.txt 2>&1
```

One design (`num_replicates=1`, `batch_size=1`, the latter set inside the script).

## Results

| Quantity | Value | Source |
| --- | --- | --- |
| Exit status | 0, "Generation complete" | `time.log`, `run.log` |
| Wall time / sampling time | 7:24 (444 s) / 7:03 (423 s) | `time.log`, `run.log` |
| Peak whole-GPU memory | 7698 MiB of 8192 MiB (limit set in the guard: 7900) | `guard.log` |
| Memory over time | 7697-7698 MiB from t = 22 s to the end (plateau, see the caveat in the previous entry) | `guard.log` |
| Lowest available host RAM | 19443 MiB of about 31 GiB total | `guard.log` |
| Max host RSS of the process | 5.7 GB | `time.log` |
| Guard action | none (it never had to kill) | `guard.log`, no kill message |
| Design | binder chain A 91 residues; target chains B, C, D 146 each | CIF, `interface_contacts.py` |

The margin to the guard's GPU limit was 202 MiB (and 494 MiB to the 8192 MiB of the card). Desktop responsiveness was not measured; the operator reported afterwards that the desktop stayed responsive during the run (an observation, not a measurement).

**Which chains does the binder touch?** `pipeline/interface_contacts.py` on the design:

```bash
PYTHONNOUSERSITE=1 /media/brandani/data/af2/overlay/bin/python -I pipeline/interface_contacts.py \
    runs/size_38_TNFalpha/out/inference_samples/38_TNFalpha/38_TNFalpha_generated.cif A
```

```
binder A vs chain B: min dist 2.94 A | atom pairs < 5 A: 46
binder A vs chain C: min dist 16.67 A | atom pairs < 5 A: 0
binder A vs chain D: min dist 2.63 A | atom pairs < 5 A: 253
```

The binder contacts two of the three subunits (B and D), as expected for a binder at an interface between subunits, and does not contact C. The binder sequence is dominated by S, T, V, L, I (low complexity: `ITLSVPASVSVSSGSFLSLSVTASSSLSSISSVTLTLPSGSTLSGSITSSSSTSFSVSFS...`). This is an observation only; its cause and whether it matters were not investigated.

**AF2 check** (target chains B, C, D; binder A; ptm, initial guess on; `af2_check.py --target B,C,D --binder A`): **fails**: pLDDT 0.60, interface PAE 27.8 A, binder RMSD to the design 12.6 A; first prediction 70.8 s, next 55.5 s (`af2_summary.tsv`). One design, so this is one data point.

## Interpretation and caveats

- It fits and finishes in a safe way, at the edge of the card: 529 tokens is the largest case tried. Comfortable use is better placed lower (in the discussion that followed, the operator accepted about 450 residues as comfortable and 550 as the hard limit for the app; that is a decision, not a result of this run).
- The design is of low quality by the check and by sequence composition. With one design of one target nothing follows about 438-residue targets in general.
- The target is a trimer with identical chains; whether the binder is designed against the intended interface was not checked beyond the contact counts above.

## Gaps

- The guard has been used once, on a run that stayed inside its limits. Its kill paths (GPU limit, RAM limit, time limit, STOP file) were **never exercised**, so they are untested.
- The operator's question about how to reach a text console and kill the process if the PC freezes was answered in the session; that answer is not part of this record.

## Artifacts and sources

`results/2026-12-initial-tests/run_records/size_38_TNFalpha/` (`guard.log`, `run.log`, `time.log`), `measurements.tsv`, `af2_check/af2_tnfa_ptm.json`; `pipeline/run_guarded.sh`, `pipeline/interface_contacts.py`.
