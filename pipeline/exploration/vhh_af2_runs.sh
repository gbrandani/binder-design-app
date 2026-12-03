#!/bin/bash
# AF2 check of the 8 RFD4 nanobody (VHH) designs of run vhh_8inputs_seed42: target = chain A, binder (VHH) = chain H.
# Three conditions, as for the PD-L1 designs: main (target template + initial guess), no initial guess, shuffled binder sequence.
# Kept exactly as run on 2026-12-03 (do not edit; copy and change instead).
set -u
export PYTHONNOUSERSITE=1
R=/media/brandani/data/tools/rfd4/runs/vhh_8inputs_seed42/out/inference_samples
W=/media/brandani/data/tools/rfd4/work/vhh
PY=/media/brandani/data/tools/af2/overlay/bin/python
S=/media/brandani/data/repos/binder-design-app/pipeline/af2_check.py
mkdir -p "$W"
for mode in main noguess shuffle; do
  case $mode in main) opt="";; noguess) opt="--no-initial-guess";; shuffle) opt="--shuffle-control";; esac
  echo "== $mode $(date -Is)"
  /usr/bin/time -v "$PY" "$S" --target A --binder H $opt --out "$W/af2_vhh_$mode.json" "$R"/*/*_generated.cif \
      > "$W/af2_vhh_$mode.log" 2> "$W/af2_vhh_$mode.time"
  echo "   exit $? $(date -Is)"
done
