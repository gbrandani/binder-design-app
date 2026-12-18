#!/usr/bin/env bash
# AF2 check (initial guess, target as template) of every finished design of the survey service. Resumable: designs that are in results.jsonl are skipped.
#   af2_pass.sh [DATA_ROOT]      DATA_ROOT default /media/brandani/data/tools/rfd4/runs/course_targets
# Known binders (positive controls) can be added: put manifest_rows.tsv and input_pdbs/ in $ROOT/af2/controls (folder or symlink); they are checked in the same pass.
# Run it only when no design job is on the GPU (the driver calls it between jobs): AF2 needs up to about 2.5 GiB and the design model up to 7.7 GiB.
set -u
ROOT="${1:-/media/brandani/data/tools/rfd4/runs/course_targets}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$ROOT/af2/inputs" "$ROOT/af2/out" "$ROOT/af2/jax_cache"
/home/brandani/anaconda3/envs/esm-env/bin/python -I "$REPO/pipeline/target_survey/make_af2_inputs.py" --data-dir "$ROOT/data" --out-dir "$ROOT/af2/inputs" \
  --controls-dir "$ROOT/af2/controls" || exit 1
PYTHONNOUSERSITE=1 /media/brandani/data/tools/af2/overlay/bin/python -I "$REPO/pipeline/benchmark/run_af2.py" --manifest "$ROOT/af2/inputs/manifest.tsv" \
  --pdb-dir "$ROOT/af2/inputs/input_pdbs" --out-dir "$ROOT/af2/out" --subset all --jax-cache "$ROOT/af2/jax_cache" >> "$ROOT/af2/af2_pass.log" 2>&1
rc=$?
echo "af2 pass exit $rc" >> "$ROOT/af2/af2_pass.log"
# refresh the result tables (validation folder = links to the AF2 inputs and outputs; the profile script does not overwrite, so remove the old table first)
mkdir -p "$ROOT/validation" "$ROOT/results"
ln -sfn ../af2/inputs/manifest.tsv "$ROOT/validation/manifest.tsv"; ln -sfn ../af2/inputs/input_pdbs "$ROOT/validation/input_pdbs"; ln -sfn ../af2/out "$ROOT/validation/af2"
rm -f "$ROOT/results/af2_profile.tsv"
PY=/home/brandani/anaconda3/envs/esm-env/bin/python
$PY -I "$REPO/pipeline/target_set/failure_profile.py" "$ROOT/validation" "$ROOT/results/af2_profile.tsv" >> "$ROOT/af2/af2_pass.log" 2>&1
$PY -I "$REPO/pipeline/target_survey/summarise_survey.py" --root "$ROOT" --out "$ROOT/results/designs.tsv" --groups "$ROOT/results/groups.tsv" --af2-profile "$ROOT/results/af2_profile.tsv" >> "$ROOT/af2/af2_pass.log" 2>&1
$PY -I "$REPO/pipeline/target_survey/analyse_survey.py" --results "$ROOT/results" >> "$ROOT/af2/af2_pass.log" 2>&1
exit $rc
