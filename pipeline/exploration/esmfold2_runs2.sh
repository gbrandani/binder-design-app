#!/bin/bash
# Second ESMFold2 series (follows esmfold2_runs.sh; run 2026-12-04, after the fixes described in the logbook entry):
#   vhhcrop_fast  the eight RFD4 nanobody designs with the CROPPED target (all 100 / 128 residues; the first series lost isolated residues)
#   vhhfull_fast  the same designs with the FULL-LENGTH target of the PDB entry (7AAH 166 aa, 3CH4 202 aa; vhh_fulllength_prepare.py)
#   each as given and with the binder sequence shuffled, model esmfold2-fast-2026-05
#   native_std, vhhfull_std  the eight native complexes and the full-length nanobody designs with the NON-FAST model esmfold2-2026-05
#   (no MSA given; as given only, no shuffled control)
# Key from the environment variable BIOHUB_API_KEY_KU (never printed). Kept exactly as run (do not edit; copy and change instead).
set -u
export PYTHONNOUSERSITE=1
PY=/media/brandani/data/tools/esmfold2/env/bin/python
S=/media/brandani/data/repos/binder-design-app/pipeline/esmfold2_check.py
N=/media/brandani/data/tools/af2/work/nbcontrols/native
R=/media/brandani/data/tools/rfd4/runs/vhh_8inputs_seed42/out/inference_samples
J=/media/brandani/data/tools/esmfold2/work/fulllength/fulllength_targets.json
D=/media/brandani/data/tools/esmfold2/work/controls2
mkdir -p "$D"
run() {  # name model modes target binder extra-options -- files...
  local name=$1 model=$2 modes=$3 t=$4 b=$5 extra=$6; shift 6
  for mode in $modes; do
    [ $mode = shuffle ] && opt="--shuffle-control" || opt=""
    echo "== $name $mode $(date -Is)"
    "$PY" "$S" --target $t --binder $b --model $model $extra $opt --save-dir "$D/pred_${name}_${mode}" --out "$D/esmfold2_${name}_${mode}.json" "$@" > "$D/esmfold2_${name}_${mode}.log" 2>&1
    echo "   exit $? $(date -Is)"
  done
}
FAST=esmfold2-fast-2026-05; STD=esmfold2-2026-05
run vhhcrop_fast $FAST "main shuffle" A H "" $R/*/*_generated.cif
run vhhfull_fast $FAST "main shuffle" A H "--target-seq-json $J" $R/*/*_generated.cif
run native_AB_std $STD "main" A B "" $N/9EZU.cif $N/9EZV.cif $N/9EGN.cif $N/9FC2.cif $N/9VWO.cif $N/8YBP.cif
run native_AC_std $STD "main" A C "" $N/9HO4.cif $N/9HO5.cif
run vhhfull_std $STD "main" A H "--target-seq-json $J" $R/*/*_generated.cif
