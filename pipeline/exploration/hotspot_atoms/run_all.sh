#!/usr/bin/env bash
# Re-runs the measurements of docs/logbook/2026-12-09_hotspot-atoms.md and writes their output to
# results/2026-12-hotspot-atoms/. CPU only, a few minutes. Needs: the RFD4 environment (docs/references.md R1, env/README.md),
# the pinned RFD4 clone, and 5O45.cif downloaded from RCSB (R12).
# Usage: run_all.sh <RFD4 clone> <RFD4 env python> <5O45.cif> <output folder>
set -euo pipefail
CLONE=${1:?RFD4 clone}; PY=${2:?python of the RFD4 environment}; CIF=${3:?5O45.cif}; OUT=${4:?output folder}
HERE=$(cd "$(dirname "$0")" && pwd); mkdir -p "$OUT"
run() { # name, script args...
  local name=$1; shift
  { echo "# $(date -u +%Y-%m-%dT%H:%MZ)  python $*"; echo "# clone commit: $(git -C "$CLONE" rev-parse HEAD 2>/dev/null || echo 'no git history (see docs/references.md R1)')"
    echo "# input sha256: $(sha256sum "$CIF" | cut -c1-64)  $(basename "$CIF")"; cd / ; PYTHONNOUSERSITE=1 "$PY" -I "$@" 2>&1 | grep -v -i "warn\|^  (\|Environment variable"; } > "$OUT/$name.txt"
}
run flagged_atoms_bb_only  "$HERE/hotspot_atoms_survey.py" "$CLONE/data/benchmarks/ppi/ppi_bb_only"
run flagged_atoms_all_atom "$HERE/hotspot_atoms_survey.py" "$CLONE/data/benchmarks/ppi/ppi_all_atom"
run pdl1_contacts_5O45     "$HERE/pdl1_contact_atoms.py" "$CIF"
run pdl1_exposure_5O45     "$HERE/hotspot_exposure.py" pdl1 "$CIF"
run exposure_benchmark     "$HERE/hotspot_exposure.py" bench "$CLONE/data/benchmarks/ppi/ppi_all_atom"
run pick_rules_pdl1       "$HERE/hotspot_pick_rules.py" pdl1 "$CIF"
run pick_rules_benchmark  "$HERE/hotspot_pick_rules.py" bench "$CLONE/data/benchmarks/ppi/ppi_all_atom"
echo "written to $OUT"
