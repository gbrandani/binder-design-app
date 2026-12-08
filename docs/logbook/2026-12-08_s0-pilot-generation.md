# S0 pilot of the target-set plan: generation of 32 designs (4 targets, recipe and shipped absolute inputs)

Date 2026-12-08, desktop (RTX 2080 SUPER 8 GB), live entry. Plan: `2026-12-08_target-set-plan.md`, amendment 1 (committed before the first design, commit `ac91e46`). Only generation and a check of the files; the validators (ESMFold2-Fast, AF2) were **not** run on these designs.

## Aim

Test the whole chain on four targets with the documented recipe (backbone-only internal coordinates, "recipe") and with the shipped absolute inputs ("absolute"): does generation run, how long does it take, how much GPU memory does it need, what is the largest target that fits, and do the output files agree with the inputs. No claim about the quality of designs.

## What was done (exact commands, scripts, inputs)

Inputs: the four recipe inputs built and checked as in `2026-12-08_recipe-input-check-pdl1.md` (PD-L1) with `pipeline/target_set/make_recipe_spec.py`, the model's writer and `check_recipe_input.py` (CD45, BHRF1, TNFalpha: chain B, and B, C, D for the trimer; all checks passed; the check script was extended to several chains and the PD-L1 check was repeated with it, same result). The `absolute` inputs are the shipped `ppi_bb_only` files as they are. Manifest `pipeline/target_set/s0_manifest.tsv` (sha256 `9677c7f3...a8097`, with the sha256 of every input; the driver refuses a design whose input file changed), 4 targets x 2 variants x seeds 101 to 104 = 32 calls.

```bash
cd pipeline/target_set && PYTHONNOUSERSITE=1 ./run_s0.sh s0_manifest.tsv      # started 11:39:15, driver finished 12:51:08 (71 min 53 s)
# per call (pipeline/run_guarded.sh): rfd4-generate inference_experiment=quickstart inputs=<file> out_dir=<run>/out precision=32 \
#   nn.tri_mult_backend=torch nn.attention_type=torch batch_size=1 seed=<seed> num_replicates=1       (guard: GPU 7900 MiB, RAM, 3000 s)
cd <RFD4 clone> && PYTHONNOUSERSITE=1 <env>/bin/python -I <repo>/pipeline/target_set/summarise_s0.py <runs>/target_set_layer1/s0 s0_manifest.tsv <repo>/results/2026-12-target-set
```

Settings, versions and the resolved configuration are in the plan amendment (clone `db115afc6ebd`, checkpoint revision `a06e2509...`, `model.safetensors` sha256 `5b549dd6...`, 60 steps, recycling schedule of 180 passes). Each run folder holds `run.log`, `time.log`, `guard.log` (GPU memory twice a second) and `out/inference_metrics/per_example_metrics.csv` (seed, checkpoint, settings of that call). Raw runs: `/media/brandani/data/tools/rfd4/runs/target_set_layer1/s0/`. Tables: `results/2026-12-target-set/s0_designs.tsv` (one row per call), `s0_pairs.tsv`, `s0_progress.log` (copy of the driver log).

## Results

- **28 of 32 calls wrote a design; 4 ended with exit code 1** (TNFalpha, seeds 101 and 104, both variants). The error in `run.log` is `torch.OutOfMemoryError: CUDA out of memory` (tried to allocate 594 MiB and 862 MiB for the recipe runs; total capacity of the card 7.57 GiB), about 20 s after the start. The guard did not stop any run (`reason=none` in all 32).
- **Time and memory** (`s0_designs.tsv`; whole-GPU memory includes the desktop, about 0.34 to 0.44 GB):

| Target (target residues) | binder residues | tokens | wall time per design | peak GPU memory |
| --- | --- | --- | --- | --- |
| CD45 (88) | 116 to 187 | 204 to 275 | 73 to 145 s | 3317 to 4277 MiB |
| PD-L1 (115) | 71 to 113 | 186 to 228 | 60 to 98 s | 3147 to 3588 MiB |
| BHRF1 (157) | 92 to 116 | 249 to 273 | 111 to 136 s | 3840 to 3988 MiB |
| TNFalpha (3 x 146 = 438) | 71 and 89 (two designs per variant) | 509 and 527 | 415 and 451 s | 7282 and 7685 MiB |

- **Binder length depends on the seed and the shipped length range, not on the variant:** the same seed gave the same length in `recipe` and `absolute` for every pair (CD45, range 80 to 200: 187, 146, 116, 172; PD-L1 and TNFalpha, range 50 to 120: 113, 89, 71, 104 for seeds 101 to 104; BHRF1, range 80 to 120: 116, 102, 92, 111). For the four TNFalpha calls that failed no file was written; their lengths are **inferred** as 113 (seed 101) and 104 (seed 104) from this pattern [reading, not measured]. If so, TNFalpha with 438 target residues fits on this card with a binder of up to about 89 residues (527 tokens) and not with 104 (542 tokens), consistent with the earlier single run (529 tokens, 7698 MiB).
- **Same seed does not give the same design in the two variants:** for the 14 pairs the binder sequence identity is 4.5% to 16.4% and the binder C-alpha RMSD after superposing the target is 14.7 to 36.8 A (`s0_pairs.tsv`). Only the length is shared.
- **Target as returned in the design file (backbone N, CA, C, O of the target chains against the shipped input, `target_bb_rmsd_*`):**
  - `absolute`: without superposition 0.16 to 0.55 A (the same value for all four seeds of a target: PD-L1 0.545, CD45 0.309, BHRF1 0.26, TNFalpha 0.161 and 0.165), after superposition 0.07 to 0.16 A. The target stays in the frame of the input.
  - `recipe`: without superposition 12 to 32 A (the placement in the output frame is arbitrary, as intended), after superposition 0.16 to 0.23 A for CD45, PD-L1 and BHRF1 and 0.36 to 0.42 A for TNFalpha. **The shape is returned to a few tenths of an Angstrom but not exactly** (a bit-exact copy would give 0).
- **Hotspot atoms within 4.5 A of a binder atom in the design itself** (the training definition of a hotspot; counts, not validated; four designs per cell): CD45 recipe 6, 5, 4, 5 of 7 and absolute 5, 5, 3, 6; PD-L1 recipe 6, 4, 5, 5 of 6 and absolute 4, 6, 2, 4; BHRF1 recipe 18, 17, 18, 20 of 23 and absolute 18, 18, 16, 12; TNFalpha (12 hotspot atoms on two chains) recipe 1 and 5, absolute 4 and 3. Largest hotspot distance per design 4.0 to 10.1 A (BHRF1 absolute seed 104: 10.1 A and only 43 target atoms in contact against 105 to 163 for its seeds 101 to 103). No difference between the variants can be claimed from four designs.
- **Outbound traffic:** each call sent two GET requests to `https://huggingface.co/api/agent-harnesses` (`run.log`); no design data is in the URL. Not investigated further.

## Problems and how they were solved

- **Monitor error.** The monitor on the progress log (awk filter) delivered no events during 30 minutes although the first design had finished after 2.5 minutes; the cause was not found. The driver's own completion notice was used instead. No effect on the runs.
- **Out of memory at start for the largest target** (above): expected from the plan; recorded, not repeated.
- A file-handle warning in `summarise_s0.py`; fixed, tables regenerated with identical content.

## Interpretation and caveats

- The chain works end to end for generation: the recipe inputs are accepted by the model and give designs with the target backbone shape intact to a few tenths of an Angstrom. Whether the designs are good is not known: the validators have not been run.
- The size limit is real: for TNFalpha somewhere between a quarter and 45% of the length range (binders longer than the 89 that fitted and up to 120; the two failures are inferred at 104 and 113, so the border lies between 89 and 104 and the figure is rough) cannot be run on this card. In S1 this target needs a stated rule (for example a length cap, or exclusion with the error recorded); this is for the operator to decide.
- Four designs per cell cannot show a difference between `recipe` and `absolute`; the pilot was for the chain, the times and the memory.
- The shape returned in the output differs from the input by 0.07 to 0.4 A even for the absolute variant, which should be pinned; the reason (idealisation by the decoder, writer, or something else) was not investigated. My note's earlier reading that the original shape is "restored" exactly was too strong and was corrected.
- Only one GPU, one machine, default settings.

## Gaps (not done or not tested)

- No validation of the designs (ESMFold2-Fast needs sending the designed sequences to the Biohub service; AF2 is local); not started, pending the operator's go-ahead.
- Lengths of the four failed TNFalpha designs not measured.
- Why a monitor on the log stayed silent; why the output backbone is not an exact copy.
- Whether the seed determines the initial noise as well as the length (the designs differ between variants, which is expected from different inputs, so this cannot be told from these data).

## Artifacts and sources

`pipeline/target_set/` (`make_recipe_spec.py`, `check_recipe_input.py`, `make_s0_manifest.py`, `run_s0.sh`, `summarise_s0.py`, `s0_manifest.tsv`, `specs/*.yaml`; sha256 in `pipeline/SHA256SUMS`); `results/2026-12-target-set/s0_designs.tsv`, `s0_pairs.tsv`, `s0_progress.log`; raw runs on the data disk (above); earlier measurements for comparison: `2026-12-02_size-scaling-benchmarks.md`, `2026-12-03_guarded-run-438-residues.md`.
