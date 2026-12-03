# First generation tests (PD-L1, 1 and 4 designs)

**Retroactive entry**, written on 2026-12-03 from the run records in `results/2026-12-initial-tests/run_records/t1` and `t2`, the saved command lines of the session and the code's documentation. Times are JST.

## Aim

Check that RFD4-Proteina produces a binder design at all on the 8 GB Turing GPU, and measure time and memory for one design and for a batch of four.

## What was done

**Input.** The spec of the code's own quickstart (`docs/quickstart.rst` lines 64-75), saved unchanged as `run_records/t1/binder.yaml`:

```yaml
binder:
  input: /media/brandani/data/rfd4/src/docs/examples/inputs/5o45_cropped.cif.zst
  contig: "50-120, /0, A17-131"
  conditions: {C_CRDGRP: {1: [{select: "sel('A/*/*/[N,CA,C,O]')"}]},
               C_SEQ: {true: [{select: "sel('A')"}]}}
```

Reading of the spec (from `docs/how-to/input_prep/yaml-json.md`, not re-verified here): a binder of 50 to 120 residues, a chain break (`/0`), then target residues A17-131 of the structure file (115 residues of PD-L1); `C_CRDGRP` gives the target backbone as fixed geometry; `C_SEQ` tells the model the target sequence. **This spec has no hotspot.** A hotspot (`C_HOT`) is used by the benchmark inputs of the next entry; a hotspot specification of our own has **not been tested yet**.

**Command** (run 1, `t1`; run 2, `t2`, adds `num_replicates=4 batch_size=4` and a copy of the same spec), with a 1 s `nvidia-smi` memory sampler running alongside:

```bash
B=/media/brandani/data/rfd4; R=$B/runs/t1
export PYTHONNOUSERSITE=1 HF_HOME=$B/hf TMPDIR=$B/tmp DATA_PATH=$B/data_path DISABLE_CUEQUIVARIANCE=true
cd $B/src
( while true; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)" >> $R/gpu.log; sleep 1; done ) & S=$!
date +%T > $R/start.txt
/usr/bin/time -v $B/env/bin/rfd4-generate inference_experiment=quickstart inputs=$R/binder.yaml out_dir=$R/out \
    precision=32 nn.tri_mult_backend=torch nn.attention_type=torch > $R/run.log 2> $R/time.log
rc=$?; kill $S; echo "exit $rc" >> $R/run.log; date +%T > $R/end.txt
```

**What the settings mean** (read from the code):

| Setting | Why | Status |
| --- | --- | --- |
| `inference_experiment=quickstart` | The code's first-run preset (`configs/inference_experiment/quickstart.yaml`): no metrics (no refolding oracle needed), no `torch.compile` warm-up, one design per replicate | `[verified: preset file]` |
| `precision=32` | The default is `bf16-mixed` (`configs/inference.yaml` line 61). The RTX 2080 SUPER (Turing) has no native bfloat16; the operator's setup notes record a throughput measurement on this GPU of 9.5 TFLOPS in fp32, 45.9 in fp16 and 6.2 in emulated bf16 | Chosen **before** the first run. The throughput numbers come from an earlier session whose script and output were not saved here, so they **cannot be re-checked**; running with the default bf16 was **not tried** |
| `nn.tri_mult_backend=torch nn.attention_type=torch` | Plain PyTorch implementations instead of the default fused kernels (both default to `null` in `configs/inference.yaml` lines 58-59) | Chosen in advance; **not tested** against the default |
| `DISABLE_CUEQUIVARIANCE=true` | Environment variable that disables the optional cuEquivariance kernels (`src/rfproteina/__init__.py` line 23; `src/rfproteina/nn/modules/triangle.py` lines 30-42). In the triangle-multiplication code the fused kernel is only chosen for bf16 input and otherwise "the torch backend" is used (`openfold_modules/triangular_multiplicative_update.py` lines 63-77), so with `precision=32` this variable may be redundant | Chosen in advance as a precaution; whether it is **necessary** was not tested |
| `DATA_PATH=$B/data_path` | An empty folder. The quickstart takes the checkpoint from the Hugging Face cache (`hf_ckpt_path`), so no native checkpoint files are needed | `[verified: preset comment]` |

## Results (`measurements.tsv`; raw: `run_records/t1`, `t2`)

| Run | Designs | Binder lengths (residues) | Sampling | Wall | Peak GPU (whole GPU) | Max host RAM |
| --- | --- | --- | --- | --- | --- | --- |
| `t1` | 1 | 71 | 60 s | 262 s | 3406 MiB | 5.6 GiB |
| `t2` | 4 (one batch) | 63, 101, 88, 109 | 305 s | 325 s | 6460 MiB | 5.5 GiB |

- `t1` wall time minus sampling is about 200 s: the first run on this machine, with a cold file cache (the sampler shows the GPU memory rising at 15:27:29, three minutes after the start at 15:24:16). `t2` had 20 s of overhead.
- A batch of four took 305 s, i.e. 76 s per design, against 60 s for one design: **batching gave no speed-up here** and needed 3 GB more memory.
- GPU memory is the **whole GPU** as `nvidia-smi` reports it, including the desktop (437 to 487 MiB before the job started).
- Both runs ended with exit status 0 and "Generation complete" in `run.log`. The designs are `out/inference_samples/*/*_generated.cif` (not stored in this repository, see `.gitignore`).
- The logs contain warnings that were not investigated: environment variables `CCD_MIRROR_PATH` and `PDB_MIRROR_PATH` not set (atomworks), `torch.jit.script` deprecated, and "Expandable segment sentinel insertion copied annotation values without explicit re-derivation". The runs completed; whether any of them affects the designs was **not checked**.

## Interpretation and caveats

- The pipeline runs on this GPU for a 115-residue target. Whether the designs are *good* is not established here; the AlphaFold2 check of the `t2` designs is in `2026-12-02_af2-initial-guess-check.md`.
- One target, one sample of 1 and 4 designs: nothing about success rates can be said.
- Chain order of the output for an own spec: **target = chain A, binder = chain B**. Benchmark inputs (next entry) give the reverse (binder = A). Scripts take the binder chain as an argument; check it before trusting a result.

## Gaps

- The first minutes of the very first run (including any aborted attempt before `t1`) are not recorded. `t1` is the first run whose logs exist.
- Default settings (bf16, fused kernels) were never tried, so the claim "the fp32/torch settings are required" is **unverified**; they are known to work. Whether fp32 changes the quality of the designs compared with the bf16 the authors used is **not tested**.
- The default recycling strategy is `thinking_medium` (`configs/inference.yaml` line 8); the quickstart preset does not change it. The numbers of trunk passes and sampling steps that this strategy implies (180 and 60 according to the operator's setup notes) were not re-checked here.

## Artifacts and sources

`results/2026-12-initial-tests/run_records/t1/`, `t2/` (spec, `time.log`, `run.log`, `gpu.log`, start and end times); `measurements.tsv`; `docs/quickstart.rst`, `configs/inference.yaml`, `configs/inference_experiment/quickstart.yaml` of the code (`docs/references.md` R1).
