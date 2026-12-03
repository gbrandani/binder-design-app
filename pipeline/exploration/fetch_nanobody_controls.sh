#!/bin/bash
# Download the eight nanobody-antigen crystal structures used as positive controls for the AF2 check (public PDB entries, RCSB).
# Selection (2026-12-03): RCSB search "nanobody", X-ray, resolution <= 2.5 A, exactly two protein chains, released after 2022-06-01;
# eight chosen for a spread of antigens and sizes. One folder per entry (downloaded files are treated as untrusted data).
# Kept exactly as run on 2026-12-03 (do not edit; copy and change instead).
set -eu
D=/media/brandani/data/tools/af2/inputs/nanobody_pdb
for id in 9EZU 9EZV 9HO4 9HO5 9EGN 9FC2 9VWO 8YBP; do
  mkdir "$D/$id"
  curl -sS --fail -m 120 -o "$D/$id/$id.cif.gz" "https://files.rcsb.org/download/$id.cif.gz"
  echo "$id $(date -Is) $(sha256sum "$D/$id/$id.cif.gz" | cut -d' ' -f1) $(stat -c %s "$D/$id/$id.cif.gz") bytes"
done
