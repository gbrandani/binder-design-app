#!/bin/bash
# ESMFold2 (Biohub API, model esmfold2-fast-2026-05, client defaults: 20 trunk loops, 100 sampling steps) on the same inputs as the AF2 checks:
#   native   the eight native nanobody-antigen crystal structures (positive controls)
#   pdl1     the four RFD4 PD-L1 binder designs of run t2 (passed the AF2 check)
#   vhh      the eight RFD4 nanobody designs of run vhh_8inputs_seed42 (target = the cropped target of the input)
# each as given and with the binder sequence shuffled (negative control). Sent: the two sequences per input, nothing else.
# Key from the environment variable BIOHUB_API_KEY_KU (never printed). Kept exactly as run on 2026-12-04 (do not edit; copy and change instead).
set -u
export PYTHONNOUSERSITE=1
PY=/media/brandani/data/tools/esmfold2/env/bin/python
S=/media/brandani/data/repos/binder-design-app/pipeline/esmfold2_check.py
N=/media/brandani/data/tools/af2/work/nbcontrols/native
R=/media/brandani/data/tools/rfd4/runs
D=/media/brandani/data/tools/esmfold2/work/controls
mkdir -p "$D"
run() {  # name target binder files...
  local name=$1 t=$2 b=$3; shift 3
  for mode in main shuffle; do
    [ $mode = shuffle ] && opt="--shuffle-control" || opt=""
    echo "== $name $mode $(date -Is)"
    "$PY" "$S" --target $t --binder $b $opt --save-dir "$D/pred_${name}_${mode}" --out "$D/esmfold2_${name}_${mode}.json" "$@" > "$D/esmfold2_${name}_${mode}.log" 2>&1
    echo "   exit $? $(date -Is)"
  done
}
run native_AB A B $N/9EZU.cif $N/9EZV.cif $N/9EGN.cif $N/9FC2.cif $N/9VWO.cif $N/8YBP.cif
run native_AC A C $N/9HO4.cif $N/9HO5.cif
run pdl1 A B $R/t2/out/inference_samples/*/*_generated.cif
run vhh A H $R/vhh_8inputs_seed42/out/inference_samples/*/*_generated.cif
