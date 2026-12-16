---
id: settings
title: Settings of the pipeline
order: 12
summary: All settings of the pipeline in one table: the input, the design model, the check and the computing, with the versions that were used.
status: draft
---
The table lists every setting of a job and the versions of the models. The text of the preceding chapters explains the reasons.

| Part | Setting | Value |
| --- | --- | --- |
| Input | Target atoms | backbone atoms N, CA, C and O of every residue of the chosen chains ([[learn:describing-structures]]) |
| Input | Target coordinates | internal coordinates; all chains in one rigid group, centred and rotated once at random before the run |
| Input | Target sequence | the full sequence of the target is given |
| Input | Hotspots | chosen by residue; default atoms: exposed atoms with a SASA of at least 1.0 Å² (probe radius 1.4 Å), at most 3 per residue, the largest SASA first; the atoms can be changed ([[learn:hotspots-in-training]]) |
| Input | Binder length | a range; one whole number is drawn from it for every design, all numbers equally likely, both ends included ([[learn:lengths]]) |
| Input | Seeds | one design per seed; 1 to 20 designs per job ([[learn:generation]]) |
| Design model | Model | RFD4-Proteina [[ref:corley2026]]; code: commit `db115afc6ebd9e00157e22151dda3dea94b8f183` of the RFD4-Proteina repository [[ref:rfd4code]]; weights: `nvidia/RFD4-Proteina`, revision `a06e2509c7033b010fc43614e9fd840303588502` [[ref:rfd4weights]] |
| Design model | Configuration | the `quickstart` experiment configuration of the code: no inline metrics, no `torch.compile` warm-up |
| Design model | Sampling | 60 steps; 180 passes of the network in all: 6 passes for each of the first 5 steps, 5 for each of the next 10, 4 for each of the next 5, 3 for each of the next 10, 2 for each of the next 20 and 1 for each of the last 10 (the medium preset of the code) |
| Design model | Numerics | 32-bit floating point; batch size 1; the torch implementation of attention and of the triangle updates |
| Design model | Not used | guidance by a score, selection among trajectories, non-default sampler settings |
| Check | Predictor | ESMFold2-Fast, model `esmfold2-fast-2026-05`, through the Biohub API with the `esm` package 3.4.1.post1 [[ref:candido2026]] |
| Check | Input to the predictor | the sequences of the target chains and of the binder; no alignment, no template, no starting pose; one prediction per design |
| Check | Output | the numbers of [[learn:metrics]]; no threshold, ranking or filtering |
| Computing | Software | Python 3.12, PyTorch 2.14.1 (CUDA 12.6), AtomWorks 3.0.4 [[ref:atomworks]]; all pinned packages are listed in `env/rfd4-env-requirements.txt` of the repository |
| Computing | Memory | with 32-bit numbers and one design at a time, designs of up to about 530 residues in total (target plus binder) were generated on a graphics card with 8 GB; for a target of 438 residues, two of four calls ran out of memory |
| Computing | Time | 60 to 98 s per design for PD-L1 (binders of 71 to 113 residues) on that card; the time grows with the total number of residues |
