#!/bin/bash
# AF2 checks on RFD4 designs with the existing AF2 overlay (no environment changes).
cd /media/brandani/data/rfd4 || exit 1
export PYTHONNOUSERSITE=1
PY=/media/brandani/data/af2/overlay/bin/python
T2=$(ls runs/t2/out/inference_samples/binder_*/binder_*_generated.cif)
BIG=$(ls runs/size_insulinr/out/inference_samples/*/*_generated.cif runs/size_30_SC2RBD/out/inference_samples/*/*_generated.cif runs/size_24_SpCas9/out/inference_samples/*/*_generated.cif runs/size_28_HER2_AAV/out/inference_samples/*/*_generated.cif)

echo "##### A: shuffled-sequence negative control, ptm, initial guess ON (t2 designs)"
$PY scripts/af2_check.py --target A --binder B --shuffle-control --out work/af2_t2_shuffle.json $T2 2>&1 | grep -E "^\{|device|peak|Error|Traceback" | cut -c1-300

echo "##### B: AF2 multimer v3, initial guess ON (t2 designs)"
$PY scripts/af2_check.py --target A --binder B --multimer --out work/af2_t2_multimer.json $T2 2>&1 | grep -E "^\{|device|peak|Error|Traceback" | cut -c1-300

echo "##### C: ptm, initial guess OFF (t2 designs): can AF2 find the complex by itself?"
$PY scripts/af2_check.py --target A --binder B --no-initial-guess --out work/af2_t2_noguess.json $T2 2>&1 | grep -E "^\{|device|peak|Error|Traceback" | cut -c1-300

echo "##### D: larger targets (benchmark outputs: binder = chain A, target = chain B), ptm, initial guess ON"
$PY scripts/af2_check.py --target B --binder A --out work/af2_big_ptm.json $BIG 2>&1 | grep -E "^\{|device|peak|Error|Traceback" | cut -c1-300
echo ALL_DONE
