#!/bin/bash
# Run the designs of a manifest (make_s0_manifest.py) one after the other, each one in its own guarded call.
# Usage:  run_s0.sh <manifest.tsv>      (DRY=1 prints the commands only)
# Each call: pipeline/run_guarded.sh <run_name> <input> seed=<seed> num_replicates=1   (the guard limits and the fixed settings of
# run_guarded.sh apply: fp32, torch attention and triangle updates, batch size 1, quickstart preset = no metrics, no torch.compile
# warm-up, the model's default recycling schedule). A run folder that already exists is skipped, so the script can be started again
# after an interruption. A failed or killed design does not stop the script. Stop between designs: touch $B/STOP_DRIVER.
B=${B:-/media/brandani/data/tools/rfd4}
HERE=$(cd "$(dirname "$0")" && pwd)
M=$1; [ -f "$M" ] || { echo "usage: $0 <manifest.tsv>"; exit 2; }
LOG=$B/runs/target_set_layer1/s0/progress.log
mkdir -p "$(dirname "$LOG")"
tail -n +2 "$M" | while IFS=$'\t' read -r name target variant input sha seed; do
    [ -e "$B/STOP_DRIVER" ] && { echo "$(date +%T) STOP_DRIVER present, stopping before $name" | tee -a "$LOG"; break; }
    if [ -e "$B/runs/$name" ]; then echo "$(date +%T) skip (exists) $name" | tee -a "$LOG"; continue; fi
    if [ "$(sha256sum "$input" | cut -d' ' -f1)" != "$sha" ]; then echo "$(date +%T) INPUT CHANGED, skipping $name" | tee -a "$LOG"; continue; fi
    if [ -n "$DRY" ]; then echo "DRY: $HERE/../run_guarded.sh $name $input seed=$seed num_replicates=1"; continue; fi
    echo "$(date +%T) start $name" | tee -a "$LOG"
    "$HERE/../run_guarded.sh" "$name" "$input" seed="$seed" num_replicates=1 > /dev/null 2>&1
    echo "$(date +%T) end   $name $(cat "$B/runs/$name/DONE" 2>/dev/null)" | tee -a "$LOG"
done
echo "$(date +%T) driver finished" | tee -a "$LOG"
