# Environment recipe: RFD4-Proteina on an 8 GB Turing GPU

What was actually run on 2026-12-02 to create the environment, and how to use it. The dated, reasoned account (decisions, traps, mistakes) is in `../docs/logbook/2026-12-02_environment-install.md`; this file is the short recipe. Nothing in the environment is stored in git.

Files here: `rfd4-env-requirements.txt` (the resolved package list of the environment, a **record, not a recipe**: the install resolves these itself from the code's `pyproject.toml`) and `install_uv.log` (the log of the install step). The header of the requirements file is the only part that was edited after copying.

## Recreate

```bash
B=/path/to/rfd4                      # any location with ~12 GB free (here: a separate data disk; the root disk was nearly full)
export PYTHONNOUSERSITE=1            # never let user-site packages leak into the environment
mkdir -p $B/{uv-cache,hf,tmp,runs}
# code: the RFD4-Proteina repository at $B/src
#   (here a download of main whose content was later identified as commit db115afc6ebd9e00157e22151dda3dea94b8f183, see docs/references.md R1;
#    for a new machine: git clone https://github.com/RosettaCommons/RFD4-Proteina.git, then git checkout that commit)
conda create --solver classic -y -p $B/env --override-channels -c conda-forge python=3.12 pip
# pip 26.2.2 from a hash-pinned URL, as the code's README instructs (a certificate authority that older pips trust was compromised in October 2026); then uv
$B/env/bin/python -m pip install "pip @ https://files.pythonhosted.org/packages/3f/06/3e4420302363fbb71be3c7f35ce042f54bfca330e3e66b3a2e3c4cca579f/pip-26.2.2-py3-none-any.whl#sha256=fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70"
$B/env/bin/python -m pip install "uv>=0.13.4"
cd $B/src && UV_CACHE_DIR=$B/uv-cache TMPDIR=$B/tmp HF_HOME=$B/hf \
  $B/env/bin/uv pip install --python $B/env/bin/python --no-sources --torch-backend cu126 -e '.[all-cuda12]'     # about 1.5 minutes
HF_HOME=$B/hf $B/env/bin/hf download nvidia/RFD4-Proteina config.json model.safetensors --revision a06e2509c7033b010fc43614e9fd840303588502
```

Notes: `--solver classic` because the base conda configuration named a solver plugin that was not installed. A conda prefix environment is used because the system Python has no `ensurepip` (no venv possible). The CUDA 12 route (`cu126`, extra `all-cuda12`) was used and works; the upstream script's CUDA 13 route was not tried. Always verify an install with `uv pip freeze`; do not trust a task's exit status alone.

Result: Python 3.12.16, torch 2.14.1+cu126, numpy 2.5.5, atomworks 3.0.4, rfd4-proteina 0.0.3 (editable). Sizes: environment 8.0 GB, weights 1.7 GB, code 53 MB.

## Run (binder design on the 8 GB Turing GPU)

```bash
B=/path/to/rfd4; cd $B/src
PYTHONNOUSERSITE=1 HF_HOME=$B/hf TMPDIR=$B/tmp DATA_PATH=$B/data_path DISABLE_CUEQUIVARIANCE=true \
  $B/env/bin/rfd4-generate inference_experiment=quickstart inputs=<spec.yaml or benchmark .cif.zst> \
  out_dir=<NEW dir> precision=32 nn.tri_mult_backend=torch nn.attention_type=torch num_replicates=N batch_size=1
```

Preferred: `../pipeline/run_guarded.sh <run_name> <input> [num_replicates=N]`, which runs the same command at low priority and stops it if GPU memory, free RAM or runtime exceed limits, or a `STOP` file appears. Meaning and status of each flag: `../docs/logbook/2026-12-02_first-generation-tests.md` (they work; that they are all necessary is not tested).

`DATA_PATH` is an empty folder here: the quickstart preset takes the checkpoint from the Hugging Face cache. `out_dir` must be new (the guarded script refuses an existing run folder). A cold first start takes about 3 minutes, a warm one about 15 s.

## Chain order differs by input type

An own spec (YAML): target = chain A, binder = chain B. The official benchmark inputs (`data/benchmarks/ppi/ppi_bb_only/*.cif.zst`): binder = chain A, target = B (and C, D). Check before running the AF2 script (`--target` / `--binder`).

## The AF2 check environment (separate)

`pipeline/af2_check.py` runs in a different environment (JAX plus ColabDesign) because RFD4's environment has no JAX or Biopython and pins its own CUDA wheels. Using JAX and ColabDesign inside the RFD4 environment (one environment for both) was not tried; a dry-run resolve suggested a CUDA-library mismatch (12.9 versus 12.6) and no need arose.

**Layout used:** a base environment with JAX, plus a small `venv --system-site-packages` overlay that adds only the two packages the base lacks, so the base stays unmodified.

- Base (a conda environment that already existed, named `jax-env`; **how it was created is not recorded here**): Python 3.11.15, jax 0.10.1, jaxlib 0.10.1, jax-cuda12-plugin 0.10.1, jax-cuda12-pjrt 0.10.1, numpy 2.4.6, scipy 1.17.1, biopython 1.87, absl-py 2.4.0, ml_dtypes 0.5.4, opt_einsum 3.4.0, nvidia-cublas-cu12 12.9.2.10, nvidia-cudnn-cu12 9.23.2.1 (read from the installed environment on 2026-12-03). A from-scratch build of this base on another machine was **not tested**.
- Overlay (recorded 2026-11-11, packages re-listed 2026-12-03): `dm-haiku==0.0.17` and `colabdesign==1.1.1` (PyPI, the only ColabDesign release), which bring chex 0.1.92, dm-tree 0.1.10, immutabledict 4.3.1, jmp 0.0.4, py3Dmol 2.5.5, toolz 1.2.0, wrapt 2.5.2; 77 MB.
- AF2 parameters `alphafold_params_2022-12-06` (DeepMind, Creative Commons Attribution 4.0 according to the `LICENSE` file inside the folder), 5.3 GB.

```bash
A=/path/to/af2                                           # any location with ~6 GB free
BASE_PY=/path/to/python-with-jax                         # Python 3.11 with the base packages above
$BASE_PY -m venv --system-site-packages $A/overlay
export PYTHONNOUSERSITE=1
$A/overlay/bin/python -m pip install dm-haiku==0.0.17 colabdesign==1.1.1
mkdir -p $A/params && cd $A/params
curl -L https://storage.googleapis.com/alphafold/alphafold_params_2022-12-06.tar | tar -x      # ~5.3 GB
```

Use: `pipeline/af2_check.py --data-dir $A` (the folder that **contains** `params/`; the script's default points to the machine it was written on).

Traps found (details in `../docs/logbook/2026-12-02_af2-initial-guess-check.md`):

1. ColabDesign 1.1.1 is older than this JAX: the script applies three small shims before importing it (restoring `jax.tree_*` aliases, the old `jnp.clip` keyword names, `jax.util.wraps`). The package itself is not edited. A newer ColabDesign from GitHub might make them unnecessary; it was not tried.
2. `XLA_PYTHON_CLIENT_PREALLOCATE=false` (set by the script) so JAX does not reserve most of the GPU while a desktop shares it.
3. The Baker lab's own code (`dl_binder_design`) imports PyRosetta (academic licence) and pins an older JAX; it was not installed, so the check uses ColabDesign's `initial_guess` option instead (same operation in the source, identical numbers not verified).

`pipeline/interface_contacts.py` needs Biopython and numpy; they are in the base above.

## Not examined

RFD4's built-in AF2/AF3 refolding oracle needs a container runtime (Apptainer or Docker); none is installed here and no container-free mode was found, so it is not used; the check in `pipeline/af2_check.py` replaces it. AF3 and OpenFold3 on 8 GB were not examined.
