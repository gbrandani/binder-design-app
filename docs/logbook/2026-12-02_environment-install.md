# Install the RFD4-Proteina environment

**Retroactive entry**, written on 2026-12-03 from the install log (`env/install_uv.log`), the saved command lines of the session and the source tree that was installed. Times are JST.

## Aim

Find out whether RFD4-Proteina can run on this desktop (Intel i7-9700K, 31 GiB RAM, NVIDIA RTX 2080 SUPER 8192 MiB, Turing, compute capability 7.5, driver 580.178.04, Ubuntu 24.04.5 LTS, kernel 7.0.0-44; collected 2026-12-03), for binder design only (target + hotspot in, binder out). The authors list Blackwell, Hopper, Ada and Ampere GPUs as tested; a Turing card is not on that list `[verified: README of the code]`.

## Decisions taken before installing

- **Separate environment.** RFD4 pins its own torch and CUDA wheels and numpy 2. The existing environments of this machine were left untouched (one of them must keep numpy 1.26.4 for another project).
- **Location: the data disk** (`/media/brandani/data/rfd4`), not the root SSD, because the root disk was 96% full and reporting unreadable blocks. This was first done without asking the operator; the operator asked why, agreed, and the choice was kept.
- **Install route: the documented cu126 route** (`docs/installation.rst` line 98 of the code: `uv pip install --no-sources --torch-backend cu126 -e '.[all-cuda12]'`; line 219 explains that `--no-sources` makes uv ignore `[tool.uv.sources]` of `pyproject.toml`). The upstream script `scripts/setup_venv.sh` builds a venv with `cu132` and `all-cuda13`; that was **not tried** (a venv could not be created, see problem 2).

## What was done

Layout: `B=/media/brandani/data/rfd4` with `src/` (code), `env/` (environment), `hf/` (weights cache), `uv-cache/`, `tmp/`, `runs/`.

1. **Code.** A copy of the repository snapshot `RFD4-Proteina-main` (a zip of the main branch, not a git checkout, so **no commit hash is recorded**; `pyproject.toml` says version 0.0.3), 53 MB on disk:
   ```bash
   set -e; export PYTHONNOUSERSITE=1; B=/media/brandani/data/rfd4
   mkdir -p "$B"/{uv-cache,hf,tmp,runs}
   cp -a /home/brandani/Dropbox/projects/protein_design/RFD4-Proteina-main "$B/src"
   ```
2. **Conda prefix environment, Python 3.12** (first attempt failed, see problem 1):
   ```bash
   /home/brandani/anaconda3/bin/conda create --solver classic -y -q -p "$B/env" --override-channels -c conda-forge python=3.12 pip
   ```
3. **pip pinned to 26.2.2 and uv installed**, as the README of the code instructs (a certificate authority that older pips trust was compromised in October 2026 `[verified: README of the code, lines 113-118]`):
   ```bash
   PYTHONNOUSERSITE=1 $B/env/bin/python -m pip install -q "pip @ https://files.pythonhosted.org/packages/3f/06/3e4420302363fbb71be3c7f35ce042f54bfca330e3e66b3a2e3c4cca579f/pip-26.2.2-py3-none-any.whl#sha256=fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70"
   PYTHONNOUSERSITE=1 $B/env/bin/python -m pip install -q "uv>=0.13.4"
   ```
4. **Install RFD4 with torch for CUDA 12.6** (log: `env/install_uv.log`, 15:21:04 to 15:22:27; "Resolved 163 packages", "Installed 161 packages in 9.31s" (the difference was not examined), real exit code 0):
   ```bash
   export PYTHONNOUSERSITE=1 UV_CACHE_DIR=$B/uv-cache TMPDIR=$B/tmp HF_HOME=$B/hf
   cd $B/src && $B/env/bin/uv pip install --python $B/env/bin/python --no-sources --torch-backend cu126 -e '.[all-cuda12]'
   ```
5. **Weights**, at the revision pinned by the code (`configs/inference.yaml` line 30, `hf_ckpt_revision`):
   ```bash
   B=/media/brandani/data/rfd4; export PYTHONNOUSERSITE=1 HF_HOME=$B/hf TMPDIR=$B/tmp
   $B/env/bin/hf download nvidia/RFD4-Proteina config.json model.safetensors --revision a06e2509c7033b010fc43614e9fd840303588502
   ```

## Result

Python 3.12.16, torch 2.14.1+cu126 (CUDA 12.6), numpy 2.5.5, atomworks 3.0.4, biotite 1.6.0, rfd4-proteina 0.0.3 (editable from `src/`); full list in `env/rfd4-env-requirements.txt`. Sizes `[measured: du -sh]`: environment 8.0 GB, weights 1.7 GB, code 53 MB. Whether the model runs is shown in the next entry.

## Problems and how they were solved

1. **`conda create` failed** with "non-default solver backend not recognized". Cause: the base conda configuration (`~/.condarc`) sets `solver: libmamba`, but the conda-libmamba-solver plugin is not installed `[checked in the session by listing the conda packages; output not saved]`. Fix: `--solver classic`. The base configuration was left unchanged.
2. **`python3.12 -m venv` is impossible here**: the system Python has no `ensurepip`, and installing it needs apt with sudo. Hence a conda prefix environment instead of the venv assumed by the upstream script.
3. **A background step reported "exit 0" although nothing had been installed.** A trailing `echo` in the wrapper masked the real exit status and the pip/uv step had been skipped; it was noticed because `env/bin/uv` did not exist. Fix: ran the step again, capturing the status with `rc=$?` into the log (`REAL exit code: 0`). Lesson: always verify the result of an install (`uv pip freeze`), not only the task status.
4. Installing **without asking** where to put the environment (point above) was an unrequested decision; it is recorded here so that it can be revisited.

## Gaps

- The exact output of the conda commands (libmamba check, `conda create`) was printed to the terminal and not saved.
- Whether the default settings (bf16 mixed precision, cuEquivariance kernels) fail on this GPU was **not tested**; the settings used later were chosen after reading the code (see next entry).
- The code snapshot has no commit hash. If reproducibility to the commit is needed, clone the repository and record the hash (to do).

## Artifacts and sources

`env/install_uv.log`, `env/rfd4-env-requirements.txt`; RFD4-Proteina code and documentation (`docs/references.md`, entries R1 and R2); weights (entry R3).
