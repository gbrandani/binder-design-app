# Running the pipeline on sets of targets: plan for layer 1 (the design model's own protein-binder benchmark) and outline for layer 3 (curated targets for the intended users)

Date 2026-12-08, desktop (RTX 2080 SUPER 8 GB), live entry. **Status: registered by the commit that adds this file, made on the operator's instruction of 2026-12-08; the operator decided the input recipe (see "Inputs") and has not reviewed the rest of the text in detail (nothing recorded to that effect). Nothing in it has been run.** The commit hash is the registration of the plan. Anything done differently afterwards goes into a "Deviations" section at the end. Companions: `2026-12-04_binder-benchmark-plan.md` (validators on experimentally tested designs) and `2026-12-04_hotspot-and-failure-modes-plan.md` (continuous metrics, failure profile F1 to F6, hotspot study). The metrics, the failure profile and the rule "continuous metrics first" are those of the hotspot plan and are not redefined here.

## Aim

Learn, for a fixed list of targets, what the pipeline (design model, then the two validators) does: the full distributions of the continuous metrics and of the failure profile, the time and the GPU memory per design, and which targets cannot be run on this GPU. The purpose is practical (what to expect and what to advise users of the pipeline), not a claim about the design model. This is a descriptive study; no hypothesis is tested.

Out of scope: experimental binding (no labels exist for these designs); comparing design models; the effect of the requested hotspot (hotspot plan, part B, which builds on this one).

## Layers

| Layer | Content | Why | Status |
| --- | --- | --- | --- |
| 1 | The 24 protein targets of the design model's shipped benchmark `data/benchmarks/ppi` (RFD4-Proteina, pinned clone, commit `db115af`) | Inputs and hotspots exist; the model's authors report results on them; gives the time per design and the spread | this plan |
| 2 | Structures whose complex was deposited on or after 2024-01-01 and has no earlier homologous complex | the clean "unseen" test | later, own plan |
| 3 | A curated list of about 40 targets chosen for the intended users (the list is kept outside this repository) | realism for the intended use | outline below, own registration |

## Layer 1

**Targets (measured 2026-12-08 from `ppi_all_atom/`; "residues" counts all residues of the file, which includes one placeholder residue for the binder chain, as PD-L1 has 115 target residues and 116 in the file):**
01_PD1 116, 04_IFNAR2 104, 05_CD45 89, 12_Claudin1 189, 13_BBF14 112, 14_CrSAS6 146, 15_DerF7 197, 18_DerF21 119, 23_BetV1 160, 24_SpCas9 221, 26_CbAgo 98, 28_HER2_AAV 238, 29_BHRF1 158, 30_SC2RBD 195, 33_TrkA 102, 35_H1 283, 36_VEGFA 189, 37_IL17A 214, 38_TNFalpha 439, il2ra 123, il7ra 194, insulinr 151, pdl1 116, tie2 189.
**Hotspots as shipped:** 2 to 23 atoms on 1 to 9 residues per target; 13_BBF14 and 14_CrSAS6 carry no hotspot column (no hotspot). Their number is within what the model saw in training (count drawn from a geometric distribution with p = 0.2, capped at 10% of the eligible atoms; no hotspot in 5% of training examples; RFD4-Proteina docs, `docs/reference/annotations.md`).

**Procedure (fixed here):**

- **S0 pilot.** Three targets (smallest, one near the median, largest that fits the 8 GB limit), 4 designs each, default settings, to measure time and memory per design and to test the whole chain (generate, convert, validate, record). Nothing from S0 enters the distributions of S1. The number of designs per target in S1 and the settings are fixed in an amendment to this plan, committed before S1 starts, from the S0 numbers: the budget is the number of GPU hours the operator accepts, and the arithmetic (designs x seconds per design) is written in the amendment.
- **S1 main run.** All 24 targets, the same number of designs per target, one random seed per design recorded, one design per call (batch size 1; batching gave no speed-up on this GPU). Target order randomised (seed recorded) so that no target is run only at the end. A target that does not fit in memory is listed with the error and left out of the distributions; it is not dropped silently.
- **Validation of every design:** ESMFold2-Fast through the API and AF2 initial guess locally, as in the benchmark plan, and the failure profile F1 to F6 for both. All designs are kept; none is filtered out.
- **Inputs (decided by the operator on 2026-12-08).** Two separate choices exist. (a) *Which atoms of the target are given:* backbone only (N, CA, C, O) or all atoms; the target sequence is given in both. (b) *How the target's coordinates are given:* **absolute** (in the global frame of the design; what the shipped `ppi_*` inputs carry) or **internal** (`C_CRDGRP`: the shape of the target is given, its placement is free). The preprint (SI S8.4.1) reports that internal-coordinate conditioning reduced binders that resemble the target (9.4% to 2.3% for backbone-only, 11.1% to 1.6% for all-atom) and gave clustered pass rates of 11.77% (backbone-only) and 12.15% (all-atom), against 10.63% and 9.58% with absolute coordinates, and recommends backbone-only internal-coordinate conditioning as the default for protein binders; the code documentation (`docs/concepts/conditioning.md`, `docs/how-to/input_prep/yaml-json.md`) says the same and adds that the benchmark CIFs keep their absolute conditions and are not converted automatically. *Correction (2026-12-08):* an earlier version of this draft said backbone-only is "closer to what a user who uploads a structure would give"; that was my assumption, not supported by the preprint or the docs, and it is removed.
  - **Recipe for S0 and S1 (decided):** the documented default: backbone-only internal coordinates of the target (one coordinate group for the whole target), the full target sequence, the hotspots as shipped.
  - **Comparison with absolute coordinates (decided in principle, details proposed):** on a handful of targets the shipped absolute variant is run as well, because without it we cannot tell how the way the coordinates are given changes the result, nor whether our construction of the internal-coordinate input works (operator's reason). *Proposal, to be confirmed by the operator before S0 generation:* the same three S0 targets, 4 designs each, with the shipped `ppi_bb_only` input (absolute coordinates of the same backbone atoms, so that only the way the coordinates are given differs); possibly `ppi_all_atom` (absolute, all atoms) on one target. These designs are validated like all others and are reported separately; they do not enter the S1 distributions.
  - **Construction of the recipe input (not yet tested):** start from the shipped annotated file of `ppi_bb_only`, clear the absolute coordinate condition of the target atoms (`C_CRD: false`), then assign them to coordinate group 1 (`C_CRDGRP`), keeping the shipped sequence and hotspot conditions (documented in `docs/reference/yaml-json.md`, "Index and coordinate group fields"). Check before generating: read the input back with the model's parser and compare with the shipped file (atoms with absolute coordinates: none left; atoms in group 1: 4 per target residue; residues with sequence given and hotspot atoms: as shipped); run the model's input validation; record the resolved specification and the sha256 of the files. Reading the shipped PD-L1 files with the model's parser [measured 2026-12-08]: `ppi_bb_only` has 460 atoms with an absolute coordinate (N, CA, C, O of 115 residues) all in coordinate group 0, `ppi_all_atom` has 909 atoms, both have 6 hotspot atoms; neither has an internal-coordinate group.
- **Design settings:** the model's defaults (recycling strategy, sampler) as shipped in the pinned clone, unless S0 shows that they cannot run on this GPU; the resolved configuration of every run is saved with the run. The paper's "high thinking" setting is a possible later comparison.

**Per design the run record holds:** target id, sha256 of the input file, the resolved configuration, the seed, versions (clone commit, environment, checkpoint sha256), time, peak GPU memory, and the paths of the design and of the validator outputs. Raw outputs go on the data disk (`/media/brandani/data/tools/rfd4/runs/target_set_layer1/`), scripts in `pipeline/` with their sha256 in `pipeline/SHA256SUMS`, small summary tables and figures in `results/2026-12-target-set/`.

**Contamination flag per target (a column, not a filter):** the PDB identifier(s) of the target structure (from the README of the shipped inputs and the files; unresolved ones listed as such), the deposition date from the RCSB (only public identifiers are sent), and the position relative to the training cutoffs: design model 2024-01-01 for experimental structures (SI S1 of the RFD4-Proteina preprint; its training also uses predicted monomers from AFDB and predicted dimers, so a natural monomer is never fully unseen), AF2 [verified in the benchmark plan: 2018-04-30 for earlier models, not stated for the exact model used; multimer v3 2021-09-30], ESMFold2 about September 2021 [model card; the model served by the API name is not verified]. The model's authors do not state that the 24 targets are held out (nothing found in the main text or SI); whether each target predates 2024 is checked for each target and recorded.

## Outputs (descriptive, continuous)

- Per target: the distributions (median, quartiles, deciles, and the extremes shown, not trimmed) of each profile quantity of the hotspot plan, with the number of designs; the time and memory per design.
- Across targets: how the quantities vary with target size, with the number of hotspot atoms, and with the contamination flag (plots; no test).
- Any pass rate (for example at the criteria of the preprint: binder RMSD at most 2.5 Å after aligning on the target, binder pTM at least 0.80, minimum interface PAE at most 1.5 Å) is given only as a summary beside the distributions, and is **not comparable** with the preprint's numbers because the preprint refolds with AF3 and we use AF2 and ESMFold2-Fast.

## What this can and cannot show (stated in advance)

- Predicted success is not binding. No experimental label exists for these designs.
- Layer 1 targets come from benchmarks built by the method's authors, and most structures predate the training cutoff; the results are likely optimistic for such targets and say little about unseen ones (layer 2).
- One GPU, one validator call per design, default settings: a description of this machine and this setup, not of the method in general.
- Two service dependencies as in the benchmark plan (Biohub API model version and rate limits).

## Layer 3 outline (own registration later)

A curated list of about 40 targets for the intended users, kept outside this repository. What the registration will have to fix: the selection criteria (size limit of this GPU, availability and resolution of a structure, kind of target, relevance for the users), who reviews the list, how each target's hotspot is specified (a typed residue range converted to atoms; the conversion is tested on layer 1 first), and the same run record and outputs as layer 1.

## Open points (not decided)

- Settings beyond defaults; the exact set of targets for the absolute-coordinate comparison (proposal above); whether the construction of the recipe input passes the check above.
- The number of designs per target and the time budget (from S0).
- The PDB identifiers of the targets that the README does not name (to be read from the shipped files and checked against the RCSB).
- Whether the preprint's weights licence allows publishing results and settings in a public repository (unchecked; the repository is private).
