# References, versions and licences

Every tool, model, weight file and method used here, with where it comes from. Status tags as in `logbook/README.md`: `[verified]` = checked against the named source on the date given; `[unverified]` = stated by a secondary source or not checked.

**Numbers.** Each entry has a number (R1, R2 ...). Help pages list the numbers of the sources they draw on and link to them. Which statement rests on which source, and how far it was checked, is kept outside this repository, in the operator's project folder; our own measurements are in `logbook/`. For preprints, the SI is cited as `R2 SI` with its section.

## Models and code

**R1. RFD4-Proteina, code and documentation.**
Repository: https://github.com/RosettaCommons/RFD4-Proteina. Documentation: https://rfd4-proteina.org/latest/. Version used: 0.0.3 (`pyproject.toml`), taken from a **download of the main branch without git history**. Identified afterwards (2026-12-03) as commit `db115afc6ebd9e00157e22151dda3dea94b8f183` of `main` (2026-11-24, "Preserve legacy paper URL with bioRxiv redirect (#114)", 26 commits after tag `v0.0.3`; the version string is still 0.0.3): every file tracked by that commit is byte-identical in the snapshot `[verified: scratch-index comparison of the snapshot against all 519 commits of main; the 12 tracked files that the snapshot's own `.gitignore` hides (images, test structures) compared one by one by hash]`. Files that exist only in the snapshot and are ignored by its `.gitignore` (our own run output folders) were not compared. To get the same code: `git clone --branch main --single-branch https://github.com/RosettaCommons/RFD4-Proteina.git && git checkout db115afc6ebd9e00157e22151dda3dea94b8f183`. Licence: BSD 3-Clause, copyright 2026 Institute for Protein Design, University of Washington `[verified: LICENSE file, 2026-12-03]`. Pages used: `docs/quickstart.rst`, `docs/installation.rst`, `docs/how-to/input_prep/yaml-json.md`, `configs/inference.yaml`, `configs/inference_experiment/quickstart.yaml`.

**R2. RFD4-Proteina paper (cite this when the model is used).**
Corley N., Didi K., Kazman M. W., Brent R. I. and others (2026). *Biomolecular design through latent reasoning with RFD4-Proteina.* bioRxiv, DOI 10.64898/2026.11.12.766037, https://www.biorxiv.org/content/10.64898/2026.11.12.766037v1 `[verified: citation block of the code README]`. A preprint (not peer reviewed). Citation updates: https://rfd4-proteina.org/#citations.
**Supplementary information (SI)** is a separate file of the same preprint; cite it as `R2 SI` with the section (e.g. `R2 SI S8.4.1`) and, for a number, the line of the text extraction (`pdftotext` of the PDF, kept with the literature of the operator, outside this repository; lines refer to that extraction, the PDF has the page numbers). The main text is cited as `R2 main` with the line of its extraction. Both PDFs are dated "this version posted November 15, 2026" `[verified: first line of both extractions, 2026-12-09]`.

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

## Structures used as examples

**R12. PDB entry 5O45 (human PD-L1 with a macrocyclic peptide inhibitor).**
Magiera-Mularz K. et al. (2017). *Bioactive Macrocyclic Inhibitors of the PD-1/PD-L1 Immune Checkpoint.* Angew. Chem. Int. Ed. 56, 13732, DOI 10.1002/anie.201707707; entry title "Structure of human PD-L1 in complex with inhibitor", released 2017-09-20 `[verified: data.rcsb.org/rest/v1/core/entry/5O45, queried 2026-12-09]`. Files downloaded 2026-12-09 from files.rcsb.org (`5O45.cif`, `5O45.pdb`). Used as the PD-L1 example (RFD4 documentation example and benchmark input `pdl1`, R1) and for our contact measurements (`docs/logbook/2026-12-09_hotspot-atoms.md`). In the file, chain A is PD-L1 and chain B the peptide `[verified: our script output, same entry]`.

## Validation service

**R13. ESMFold2 (Biohub), used through the `esm` Python package.**
Paper: Candido S., Hayes T., Derry A., Rao R., Lin Z., Verkuil R. and others, Rives A. (2026). *Language Modeling Materializes a World Model of Protein Biology.* bioRxiv, https://doi.org/10.64898/2026.06.03.729735, posted June 4, 2026 (a preprint, not peer reviewed) `[verified: title page of the PDF the operator supplied, 2026-12-09]`. Read so far: ESMFold2-Fast has 24 folding layers instead of 48 and no MSA input; the training and evaluation date cutoffs are 2021-09-30 and 2023-01-13 (appendix A.2.9.2); ESMFold2 ipTM as an interaction score for protein pairs has AUROC 0.828 on a held-out set (appendix A.4.4.3); the designs of the paper were ranked by ESMFold2 ipTM `[verified: read 2026-12-09]`. **Not yet read:** inference defaults, confidence calibration and the design appendix in detail; the terms of use of the service.
Client: `esm==3.4.1.post1` (`env/esmfold2-env-requirements.txt`); model identifier used for all results: `esmfold2-fast-2026-05` (field `model` of every line of our `results.jsonl` files `[verified: counted 2026-12-09, 3,629 + 24 + 200 + 28 lines]`). Rate limit: the service refused 18 of 3,629 calls of our full run with HTTP 429, "usage cap of 40 requests during the last minute" `[verified: results.jsonl of that run, 2026-12-09]`.

## Libraries whose source we read

**R14. AtomWorks 3.0.4** (https://github.com/RosettaCommons/atomworks `[verified: package metadata]`; installed in the RFD4 environment, `env/rfd4-env-requirements.txt`). Used by RFD4 to read structures and to expand binder length ranges (`atomworks/ml/utils/expandable_segment.py`, function `realize_expandable_segments`, line 575 `[verified: file and line, 2026-12-09]`).

## Background papers and data used by the Learn page (added 2026-12-11)

**R15. Vaswani et al. 2017, Attention Is All You Need (the transformer).**
Vaswani A., Shazeer N., Parmar N., Uszkoreit J., Jones L., Gomez A. N., Kaiser L., Polosukhin I. (2017). *Attention Is All You Need.* arXiv:1706.03762, https://arxiv.org/abs/1706.03762 (NeurIPS 2017) `[verified: the arXiv record found by search, 2026-12-11; the author list is from memory of the paper and is not shown on the pages]`. Cited for the idea of attention that the figure of the Learn page draws; the figure is our schematic, not a figure of the paper.

**R16. Ho, Jain and Abbeel 2020, Denoising Diffusion Probabilistic Models.**
Ho J., Jain A., Abbeel P. (2020). *Denoising Diffusion Probabilistic Models.* arXiv:2006.11239, https://arxiv.org/abs/2006.11239 (NeurIPS 2020) `[verified: the arXiv record found by search, 2026-12-11]`. Cited for the idea of learning to remove noise step by step.

**R17. Lipman et al. 2023, Flow Matching for Generative Modeling.**
Lipman Y., Chen R. T. Q., Ben-Hamu H., Nickel M., Le M. (2023). *Flow Matching for Generative Modeling.* arXiv:2210.02747, https://arxiv.org/abs/2210.02747 (ICLR 2023) `[verified: the arXiv record found by search, 2026-12-11; the venue is from memory]`. Cited for the idea of learning a velocity that carries noise to a sample. Whether RFD4-Proteina is trained exactly as in this paper is not claimed on the pages; what the page says about the model comes from R2.

**R18. Meta-analysis of 3,766 experimentally characterised binders, and its data (the reference set of the benchmark).**
*Predicting Experimental Success in De Novo Binder Design: A Meta-Analysis of 3,766 Experimentally Characterised Binders.* bioRxiv, DOI 10.1101/2025.08.14.670059 (a preprint). Data: Zenodo record 15722219, https://zenodo.org/records/15722219, published 2025-08-14, version 1.0.0, CC-BY-4.0 (file `final_dataset.csv`, SHA-256 in `logbook/2026-12-04_binder-benchmark-plan.md`) `[verified: the Zenodo record and the title of the preprint found by search, 2026-12-11; the author list was not confirmed, the plan calls the collection "Overath et al."]`. Our use: `logbook/2026-12-04_binder-benchmark-plan.md` and `logbook/2026-12-09_benchmark-reference.md`.

**R19. AlphaProteo (the source of the example hotspots of PD-L1, BHRF1 and TNF-alpha).**
Zambaldi V., La D., Chu A. E., Patani H., Danson A. E., Kwan T. O. C., Frerix T., Schneider R. G., Saxton D., Thillaisundaram A., Wu Z., et al. (2024). *De novo design of high-affinity protein binders with AlphaProteo.* arXiv:2409.08022, https://arxiv.org/abs/2409.08022 `[verified: PDF read 2026-12-16, Table S1 and the target descriptions]`. Used for: hotspots "at the binding site of a natural interaction partner" (BHRF1: BH3 helix; PD-L1: PD-1, with the definitions of RFdiffusion; TNF-alpha: a polar region between two subunits, where the native receptor binds, chosen as a very difficult target). Table S1 lists the natural partner of TNF-alpha as "None", which does not agree with the text; the rationale of the example uses the text.

**R20. Proteina-Complexa (the benchmark that supplies the hotspots of the examples).**
Didi K., Zhang Z., Zhou G., Reidenbach D., Cao Z., Cha S., Geffner T., Dallago C., Tang J., Bronstein M. M., Steinegger M., et al. (2026). *Scaling Atomistic Protein Binder Design with Generative Pretraining and Test-Time Compute.* ICLR 2026, arXiv:2603.27950 `[verified: PDF read 2026-12-16, Appendix E and Table 4]`. Used for: the hotspot and cropping of each target "from the relevant papers" (Table 4: PD-L1 5O45 A17-132, hotspots A56, A115, A123; BHRF1 2WH6 A2-158, hotspots A65, A74, A77, A82, A85, A93; TNF-alpha 1TNF trimer, hotspots A113 and C73; CD45 d1 domain, hotspot A1). The preprint of the design model (R2, supplement S8.1) states that its 24 protein-binding targets were collated from this benchmark and the RFdiffusion3 benchmark. That the example files carry these hotspots was checked by the residue numbers: each list is the list of Table 4 shifted by one constant offset per target (16 for PD-L1, 1 for BHRF1, 11 for TNF-alpha, the chain order B, D of the example file against A, C of 1TNF); the residue names were not compared with the PDB entries. For CD45 the hotspot is residue 1 of the fragment.

**R21. BindCraft (the source of the CD45 target).**
Pacesa M., Nickel L., Schellhaas C., Schmidt J., et al. (2025). *BindCraft: one-shot design of functional protein binders.* bioRxiv, DOI 10.1101/2024.09.30.615802 (version 3, 2025-04-25) `[verified: full text read 2026-12-16]`. Used for: CD45 chosen as a receptor "lacking well-characterized binding sites" with an extracellular domain of four immunoglobulin-like domains (d1 to d4); binders were designed against single domains and pairs of adjacent domains.

## Software environment (as installed 2026-12-02/03)

Python 3.12.16, torch 2.14.1+cu126, numpy 2.5.5, atomworks 3.0.4, biotite 1.6.0 for RFD4 (full list: `env/rfd4-env-requirements.txt`); Python 3.11, jax 0.10.1, dm-haiku 0.0.17, colabdesign 1.1.1 for the AF2 check. Hardware: NVIDIA RTX 2080 SUPER 8192 MiB (Turing, compute capability 7.5), driver 580.178.04, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic.
