#!/bin/bash
# Reference distributions of the ESMFold2-Fast metrics (deviation 20 of docs/logbook/2026-12-04_binder-benchmark-plan.md).
# Usage:  run_reference.sh test|real <benchmark folder> <output folder> [descriptive]
#   the optional word 'descriptive' runs only reference_distributions.py (analyse.py is not run again)
#   <benchmark folder> holds overath/final_dataset.csv and runs/ (manifest.tsv, esmfold2_full, esmfold2_control)
#   test: labels shuffled within each source (code test, outputs marked RANDOM LABELS); real: the experimental labels.
# Python: the ESMFold2 client environment (numpy, pandas, scipy, scikit-learn), isolated mode.
set -euo pipefail
MODE=$1; B=$2; OUT=$3; ONLY=${4:-all}
PY=/media/brandani/data/tools/esmfold2/env/bin/python
HERE=$(cd "$(dirname "$0")" && pwd)
export PYTHONNOUSERSITE=1
mkdir -p "$OUT"
HDR="$OUT/header_$MODE.txt"; [ "$ONLY" = all ] || HDR="$OUT/header_${MODE}_$ONLY.txt"
{
  echo "# $(date -u +%FT%TZ) mode=$MODE benchmark=$B"
  echo "# sha256 $(sha256sum "$HERE/analyse.py" "$HERE/reference_distributions.py" "$HERE/ipsae.py" "$HERE/stats.py" | sed 's#/.*/##' | tr '\n' ' ')"
  echo "# manifest $(sha256sum "$B/runs/manifest.tsv" | cut -d' ' -f1)  esmfold2_full results.jsonl $(sha256sum "$B/runs/esmfold2_full/results.jsonl" | cut -d' ' -f1)  control $(sha256sum "$B/runs/esmfold2_control/results.jsonl" | cut -d' ' -f1)"
} | tee "$HDR"
if [ "$MODE" = test ]; then
  EXTRA_A="--permute-labels 1 --boot 100 --draws 500"; EXTRA_D="--permute-labels 1"
else
  EXTRA_A="--boot 2000 --draws 10000"; EXTRA_D=""
fi
if [ "$ONLY" = all ]; then
  echo "# $PY -I analyse.py --manifest .. --table .. --esm-dir .. --esm-control .. --out-dir $OUT/analyse_esmfold2_only_$MODE $EXTRA_A" | tee -a "$HDR"
  $PY -I "$HERE/analyse.py" --manifest "$B/runs/manifest.tsv" --table "$B/overath/final_dataset.csv" --esm-dir "$B/runs/esmfold2_full" --esm-control "$B/runs/esmfold2_control" \
      --out-dir "$OUT/analyse_esmfold2_only_$MODE" $EXTRA_A
fi
echo "# $PY -I reference_distributions.py --manifest .. --esm-dir .. --esm-control .. --out-dir $OUT/descriptive_$MODE $EXTRA_D" | tee -a "$HDR"
$PY -I "$HERE/reference_distributions.py" --manifest "$B/runs/manifest.tsv" --esm-dir "$B/runs/esmfold2_full" --esm-control "$B/runs/esmfold2_control" \
    --out-dir "$OUT/descriptive_$MODE" $EXTRA_D
