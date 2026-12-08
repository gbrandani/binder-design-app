# References, versions and licences

Every tool, model, weight file and method used here, with where it comes from. Status tags as in `logbook/README.md`: `[verified]` = checked against the named source on the date given; `[unverified]` = stated by a secondary source or not checked.

## Models and code

**R1. RFD4-Proteina, code and documentation.**
Repository: https://github.com/RosettaCommons/RFD4-Proteina. Documentation: https://rfd4-proteina.org/latest/. Version used: 0.0.3 (`pyproject.toml`), taken from a **download of the main branch without git history**. Identified afterwards (2026-12-03) as commit `db115afc6ebd9e00157e22151dda3dea94b8f183` of `main` (2026-11-24, "Preserve legacy paper URL with bioRxiv redirect (#114)", 26 commits after tag `v0.0.3`; the version string is still 0.0.3): every file tracked by that commit is byte-identical in the snapshot `[verified: scratch-index comparison of the snapshot against all 519 commits of main; the 12 tracked files that the snapshot's own `.gitignore` hides (images, test structures) compared one by one by hash]`. Files that exist only in the snapshot and are ignored by its `.gitignore` (our own run output folders) were not compared. To get the same code: `git clone --branch main --single-branch https://github.com/RosettaCommons/RFD4-Proteina.git && git checkout db115afc6ebd9e00157e22151dda3dea94b8f183`. Licence: BSD 3-Clause, copyright 2026 Institute for Protein Design, University of Washington `[verified: LICENSE file, 2026-12-03]`. Pages used: `docs/quickstart.rst`, `docs/installation.rst`, `docs/how-to/input_prep/yaml-json.md`, `configs/inference.yaml`, `configs/inference_experiment/quickstart.yaml`.

**R2. RFD4-Proteina paper (cite this when the model is used).**
Corley N., Didi K., Kazman M. W., Brent R. I. and others (2026). *Biomolecular design through latent reasoning with RFD4-Proteina.* bioRxiv, DOI 10.64898/2026.11.12.766037, https://www.biorxiv.org/content/10.64898/2026.11.12.766037v1 `[verified: citation block of the code README]`. A preprint (not peer reviewed). Citation updates: https://rfd4-proteina.org/#citations.

**R3. RFD4-Proteina weights.**
Hugging Face `nvidia/RFD4-Proteina`, files `config.json` and `model.safetensors` (1.7 GB), revision `a06e2509c7033b010fc43614e9fd840303588502` (the revision pinned by `configs/inference.yaml`) `[verified]`. Licence: the Hugging Face model card and the NVIDIA model page state BSD-3-Clause for code and weights, with optional third-party assets separate; the NVIDIA container page (NGC) states "NVIDIA Community Model License" `[unverified: the model card text is not in the local cache; read it before deploying]`.

**R4. RFdiffusion (background).**
Watson J. L. et al. (2023). *De novo design of protein structure and function with RFdiffusion.* Nature, DOI 10.1038/s41586-023-06415-8 `[verified: DOI]`. Not used directly; the predecessor of the design method.

## Validation method

**R5. Bennett et al. 2023 (the method followed for the check).**
Bennett N. R. et al. (2023). *Improving de novo protein binder design with deep learning.* Nature Communications, DOI 10.1038/s41467-023-38328-5 `[verified: DOI and text of the AF2-initial-guess passages]`. Source of: AF2 with target template, initial guess (`prev_pos` set to the designed positions), single sequence without MSA, and the success criterion of interface PAE below 10.

**R6. ColabDesign 1.1.1.**
https://github.com/sokrypton/ColabDesign (installed from PyPI as `colabdesign==1.1.1`). Used for the AF2 model with the `initial_guess` flag; the flag's source (`colabdesign/af/design.py` lines 166-168) sets `prev_pos` to the input positions `[verified: source read]`. Licence: not recorded in the installed package `[unverified: check the repository]`. Needs three compatibility shims with the installed JAX (see `pipeline/af2_check.py`).

**R7. AlphaFold2 parameters.**
`alphafold_params_2022-12-06.tar` from DeepMind (`params_model_*.npz`, including `model_1_ptm` and `model_1_multimer_v3`). Licence: Creative Commons Attribution 4.0 International `[verified: LICENSE file in the parameter folder]`.

**R8. AlphaFold2 paper.**
Jumper J. et al. (2021). *Highly accurate protein structure prediction with AlphaFold.* Nature 596, 583-589, DOI 10.1038/s41586-021-03819-2 `[verified: PubMed record, 2026-12-03]`.

**R9. dl_binder_design (reference implementation of R5, not installed).**
https://github.com/nrbennet/dl_binder_design: the Baker lab's AF2 initial-guess scripts (needs PyRosetta). Our check uses R6 instead; agreement with R9 is not verified.

## Hosting

**R10. Hugging Face documentation and forum, consulted 2026-12-03.** Listed with each finding in `logbook/2026-12-03_hosting-research.md`.

## Front-end library

**R11. 3Dmol.js 3.0.0** (Rego N, Koes D. *3Dmol.js: molecular visualization with WebGL.* Bioinformatics 31(8), 1322-1324, 2015). BSD-3-Clause; npm package `3dmol` 3.0.0, tarball sha256 `d1b5e401c24d97816c5d2d7b381b735ed5ada38cc1aae5a6e836a0d707ac953c`; the file `3Dmol-min.js` is vendored unchanged in `web/vendor/3dmol/` with its licence. The licences of the packages bundled inside it (pako, upng-js, iobuffer, netcdfjs) have not been checked individually `[open]`. The citation was written from memory and has not been checked against the journal `[unverified]`.

## Software environment (as installed 2026-12-02/03)

Python 3.12.16, torch 2.14.1+cu126, numpy 2.5.5, atomworks 3.0.4, biotite 1.6.0 for RFD4 (full list: `env/rfd4-env-requirements.txt`); Python 3.11, jax 0.10.1, dm-haiku 0.0.17, colabdesign 1.1.1 for the AF2 check. Hardware: NVIDIA RTX 2080 SUPER 8192 MiB (Turing, compute capability 7.5), driver 580.178.04, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic.
