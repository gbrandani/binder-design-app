#!/bin/bash
# AF2 check of eight native nanobody-antigen crystal structures (positive controls; fetch_nanobody_controls.sh).
# Two variants of each complex (pipeline/crop_target.py): "native" = the two protein chains only, "crop15" = antigen cropped to the
# residues within 15 A of the nanobody (numbering jumps, like the cropped targets of the RFD4 nanobody example).
# Conditions: main (target template + initial guess from the crystal pose), noguess, shuffle (shuffled nanobody sequence; native set only).
# Kept exactly as run on 2026-12-03 (do not edit; copy and change instead).
set -u
export PYTHONNOUSERSITE=1
IN=/media/brandani/data/tools/af2/inputs/nanobody_pdb
W=/media/brandani/data/tools/af2/work/nbcontrols
PY=/media/brandani/data/tools/af2/overlay/bin/python
REPO=/media/brandani/data/repos/binder-design-app
mkdir -p "$W/native" "$W/crop15" "$W/pdb_native" "$W/pdb_crop15"
for spec in "9EZU A B" "9EZV A B" "9HO4 A C" "9HO5 A C" "9EGN A B" "9FC2 A B" "9VWO A B" "8YBP A B"; do
  set -- $spec
  "$PY" "$REPO/pipeline/crop_target.py" "$IN/$1/$1.cif.gz" "$W/native/$1.cif" --target "$2" --binder "$3" --radius 0
  "$PY" "$REPO/pipeline/crop_target.py" "$IN/$1/$1.cif.gz" "$W/crop15/$1.cif" --target "$2" --binder "$3" --radius 15
done
for set in native crop15; do
  export AF2_WORKDIR="$W/pdb_$set"
  for grp in AB AC; do
    case $grp in AB) B=B; ids="9EZU 9EZV 9EGN 9FC2 9VWO 8YBP";; AC) B=C; ids="9HO4 9HO5";; esac
    files=""; for i in $ids; do files="$files $W/$set/$i.cif"; done
    for mode in main noguess shuffle; do
      [ "$set" = crop15 ] && [ "$mode" = shuffle ] && continue
      case $mode in main) opt="";; noguess) opt="--no-initial-guess";; shuffle) opt="--shuffle-control";; esac
      echo "== $set $grp $mode $(date -Is)"
      /usr/bin/time -v "$PY" "$REPO/pipeline/af2_check.py" --target A --binder $B $opt --out "$W/af2_${set}_${grp}_${mode}.json" $files \
          > "$W/af2_${set}_${grp}_${mode}.log" 2> "$W/af2_${set}_${grp}_${mode}.time"
      echo "   exit $? $(date -Is)"
    done
  done
done
