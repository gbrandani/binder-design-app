# First nanobody (VHH) tests: generation and the AF2 check

Live entry, 2026-12-03, one machine (RTX 2080 SUPER, 8 GB). Records: `results/2026-12-nanobody-tests/`.

## Aim
Find out (1) whether the nanobody example of the RFD4-Proteina repository runs on the 8 GB GPU, and (2) whether our AlphaFold2 check (`pipeline/af2_check.py`) can judge nanobody designs reliably.

## What was done
- The example (`examples/antibody_design/`, config `vhh`) gives 8 inputs: two cropped targets (MZB1, chain A, 100 residues; PMVK, 128 residues) times four nanobody frameworks (chain H, 86 residues, loops removed). `pipeline/run_guarded.sh` got an optional `CONFIG_ARGS` to select this config; the example's metrics need the AF3 oracle (container), so `'~metrics'` was used.
- Pilot (one input): `CONFIG_ARGS="--config-path $SRC/examples/antibody_design --config-name vhh" pipeline/run_guarded.sh vhh_pilot_mzb1_caplacizumab <input> compile_lengths=null '~metrics' num_replicates=1 seed=42`. All 8 inputs (directory as input), same overrides, run `vhh_8inputs_seed42`. The script adds `precision=32 nn.tri_mult_backend=torch nn.attention_type=torch batch_size=1`.
- AF2 check: `pipeline/exploration/vhh_af2_runs.sh` (target A, binder H; initial guess on, off, and shuffled binder sequence).

## Results
- **Generation works on 8 GB** (`measurements.tsv`): 8 designs in 1084 s (132 s per design, `high/front_loaded` recycling, 218-254 residues in total), whole-GPU peak 4609 MiB, host RAM 5.5 GB. Designed nanobodies have 118-126 residues; 9-17 nanobody residues lie within 8 A of the target.
- **Same input and seed give the same design:** the pilot design and the corresponding design of the 8-input run are identical (sequence and coordinates).
- **AF2 check: 0 of 8 pass** (interface PAE below 10 A) with the initial guess on (24.0-28.1 A; pLDDT 0.30-0.76; RMSD to the design 20.9-56.2 A). Initial guess off: 0/8; shuffled sequences: 0/8 (`af2_summary.tsv`). Time 3.7-3.9 minutes per condition for 8 designs, 1.0 GiB JAX memory.

## Interpretation and caveats
- **This does not show that the designs are bad, nor that AF2 cannot judge nanobodies.** One design per input, no filtering, no positive control. Without a case that must pass, 0/8 cannot be interpreted.
- **A possible artefact (unverified):** the targets are cropped fragments with many jumps in the residue numbering, and the failures show the same signature (nanobody RMSD of 20-56 A, interface PAE 24-28 A even with the initial guess) as the SpCas9 and HER2/AAV designs of 2026-12-02, which also had cropped targets. The shuffled-sequence control looks the same as the real designs here (interface PAE 26-28 A), which is why the real-design result carries no information yet.
- pLDDT is lower than for the PD-L1 binders (0.30-0.76 against 0.84-0.92), so part of the failure may be real.

## Gaps
Positive controls (eight native nanobody-antigen crystal structures from the PDB, released after 2022-06; `pipeline/exploration/fetch_nanobody_controls.sh`, `nanobody_controls_af2_runs.sh`, `pipeline/crop_target.py`) were downloaded and started after the tests above; their results go into a follow-up entry. No test with a contiguously renumbered target yet, ESMFold2 not yet tried (client environment created, no call made), the example's AF3/OpenFold3 scoring not run (container not available here).
