# Building and checking the recommended-recipe input for PD-L1 (no generation)

Date 2026-12-08, desktop (GPU not used), live entry. Part of `2026-12-08_target-set-plan.md`, item "Construction of the recipe input (not yet tested)". That plan is registered and is not edited; this entry is the result of that step.

## Aim

Build, from the shipped benchmark input `ppi_bb_only/pdl1`, the input of the documented recipe for protein binders (backbone-only internal coordinates of the target as one coordinate group, the target sequence and the three hotspots as shipped), and check that the built file differs from the shipped one in exactly the intended way. Also check, with the model's own code, that the internal coordinates are a rigid rotation of the centred group.

## What was done

Reading the shipped input first, with the model's parser (python of the RFD4 environment, `PYTHONNOUSERSITE=1`, `-I`): chain A is the one-residue placeholder of the binder (residue name `50-120`, the length range), chain B is the target (115 residues, numbered 1 to 115). Atoms in the file 925. Absolute coordinates are conditioned on 460 atoms (N, CA, C, O of the 115 target residues), all in coordinate group 0. Sequence is given for the target. Hotspot atoms: B40 CG and OH, B99 CG and SD, B107 CD2 and OH (the three hotspots of the documentation's PD-L1 example, A56, A115 and A123, renumbered by 16). Hydrogen-bond conditioning is 0 everywhere, index conditioning is true everywhere.

Specification (`pipeline/target_set/specs/pdl1_recipe.yaml`): input = the shipped file, `input_as_annotated_cif: true`, `C_CRD: false` on `sel('B/*/*/[N,CA,C,O]')` and `C_CRDGRP: 1` on the same atoms, in this order (as `docs/reference/yaml-json.md` of the RFD4 clone requires).

Build, with the model's own writer, which validates the built structure by default:

```bash
D=/media/brandani/data/tools/rfd4/runs/target_set_layer1/s0_input_check/pdl1
mkdir -p $D && cd /media/brandani/data/third_party/RFD4-Proteina
PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 /media/brandani/data/tools/rfd4/env/bin/python -I scripts/write_condition_spec_cifs.py \
  /media/brandani/data/repos/binder-design-app/pipeline/target_set/specs/pdl1_recipe.yaml --out-dir $D --verbose
```

Check (`pipeline/target_set/check_recipe_input.py`, read before use; it only reads files and prints):

```bash
cd /media/brandani/data/third_party/RFD4-Proteina
PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 /media/brandani/data/tools/rfd4/env/bin/python -I \
  /media/brandani/data/repos/binder-design-app/pipeline/target_set/check_recipe_input.py \
  data/benchmarks/ppi/ppi_bb_only/pdl1.cif.zst $D/pdl1_recipe.cif
```

Output lines about unset environment variables of the AtomWorks library (`CCD_MIRROR_PATH`, `PDB_MIRROR_PATH`) and a deprecation warning of torch were filtered from the screen output with `grep -v`; they do not concern these steps.

## Results

- The writer wrote `pdl1_recipe.cif` and exited with code 0; it printed nothing but the file name.
- The check ran 20 comparisons and all passed [measured, exit code 0]. Built against shipped: the same 925 atoms in the same order and the same file coordinates; no atom with an absolute coordinate condition left (shipped: 460); coordinate group 1 on exactly 460 atoms (4 x 115 residues, the target backbone), the other 465 atoms in group -1, none in group 0; sequence conditioning, hotspot atoms, index conditioning and hydrogen-bond conditioning identical to the shipped file; no internal coordinates stored in the file (they are computed when the input is prepared).
- The model's own step that computes them (`materialize_internal_coords`), run twice on copies of the built input: for each run the 460 group atoms get internal coordinates and no other atom does; all pairwise distances inside the group are unchanged (largest change 6.4e-06 Angstrom); the group is centred on the origin; the result equals the centred original turned by a proper rotation (determinant +1, fit RMSD below 1e-06 Angstrom); the rotation angles of the two runs were 142.3 and 147.9 degrees, i.e. different rotations.
- sha256 (first 16 characters): shipped `ecbf0995d90836f1`, built `42ea3fed15ca8463`; scripts in `pipeline/SHA256SUMS`.

## Problems and how they were solved

- A first read of the shipped file failed because `C_SEQ` was imported from `rfproteina.conditions`; it lives in `atomworks.ml.conditions` (as the documentation's table of imports says). Corrected.
- The first version of the check script left two file handles open (a Python warning); fixed, results unchanged.

## Interpretation and caveats

The recipe input for PD-L1 exists, differs from the shipped file only in the intended coordinate condition, and the internal coordinates computed from it are what the documentation and the preprint describe: the group is moved as one rigid body, not residue by residue and not with noise.

## Gaps (not done or not tested)

- No design was generated from this input; whether the model accepts and uses it in a run is untested. The GPU was not used.
- The writer's validation printed nothing on success; I did not test that it reports an error for a bad input (the documentation says it does).
- Whether each design of a run with several replicates draws its own rotation (in a run the step above is run by the model's data pipeline, not by this script) is not checked.
- Only PD-L1 was built. The other 23 targets have to be checked one by one: chain letters and the number of chains differ between the shipped files (here the target is chain B, not A as in the documentation's example).
- The `ppi_all_atom` and absolute (shipped) variants were not built or run.

## Artifacts and sources

Spec `pipeline/target_set/specs/pdl1_recipe.yaml`; script `pipeline/target_set/check_recipe_input.py`; built input `/media/brandani/data/tools/rfd4/runs/target_set_layer1/s0_input_check/pdl1/pdl1_recipe.cif`; shipped input `/media/brandani/data/third_party/RFD4-Proteina/data/benchmarks/ppi/ppi_bb_only/pdl1.cif.zst` (commit `db115af`); RFD4 docs `reference/yaml-json.md`, `how-to/input_prep/yaml-json.md`, `how-to/faq.md`; code `src/rfproteina/transforms/utils/conditioning_utils.py`, `scripts/write_condition_spec_cifs.py`.
