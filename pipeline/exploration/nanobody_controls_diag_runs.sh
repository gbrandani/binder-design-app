#!/bin/bash
# Diagnostics for the failed AF2 check on native nanobody-antigen complexes (follows nanobody_controls_af2_runs.sh; uses its "native" files).
# Same eight complexes, three conditions, and the predicted complexes are SAVED this time (af2_check.py --save-dir, added 2026-12-04):
#   ptm_main        AF2 model_1_ptm, target template + initial guess (the earlier "main" condition, repeated with saving)
#   multimer_main   AF2-multimer v3 model 1, template + initial guess
#   multimer_noguess AF2-multimer v3 model 1, template only
# Kept exactly as run on 2026-12-04 (do not edit; copy and change instead).
set -u
export PYTHONNOUSERSITE=1
W=/media/brandani/data/tools/af2/work/nbcontrols
D=/media/brandani/data/tools/af2/work/nbcontrols_diag
PY=/media/brandani/data/tools/af2/overlay/bin/python
REPO=/media/brandani/data/repos/binder-design-app
mkdir -p "$D" "$D/pdb"
export AF2_WORKDIR="$D/pdb"
for grp in AB AC; do
  case $grp in AB) B=B; ids="9EZU 9EZV 9EGN 9FC2 9VWO 8YBP";; AC) B=C; ids="9HO4 9HO5";; esac
  files=""; for i in $ids; do files="$files $W/native/$i.cif"; done
  for mode in ptm_main multimer_main multimer_noguess; do
    case $mode in ptm_main) opt="";; multimer_main) opt="--multimer";; multimer_noguess) opt="--multimer --no-initial-guess";; esac
    echo "== $grp $mode $(date -Is)"
    /usr/bin/time -v "$PY" "$REPO/pipeline/af2_check.py" --target A --binder $B $opt --save-dir "$D/pred_${mode}" --out "$D/af2_native_${grp}_${mode}.json" $files \
        > "$D/af2_native_${grp}_${mode}.log" 2> "$D/af2_native_${grp}_${mode}.time"
    echo "   exit $? $(date -Is)"
  done
done
