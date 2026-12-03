#!/usr/bin/env python3
"""Make a clean copy of a binder-target complex for the AF2 check: keep only the two protein chains (no waters or ligands) and
optionally crop the target to the residues that have any atom within RADIUS angstrom of the binder (an epitope patch, like the
cropped targets of the RFD4 nanobody example). Residue numbering and chain ids are kept, so a crop leaves jumps in the numbering.
Usage: crop_target.py in.cif[.gz] out.cif --target A --binder B [--radius 15]   (radius 0 = no crop)
Needs Biopython (it is in the AF2 environment)."""
import argparse, gzip, io
from Bio.PDB import MMCIFParser, MMCIFIO, NeighborSearch, Select

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--target", required=True); ap.add_argument("--binder", required=True)
ap.add_argument("--radius", type=float, default=0.0)
a = ap.parse_args()

opener = gzip.open if a.inp.endswith(".gz") else open
with opener(a.inp, "rt") as fh:
    s = MMCIFParser(QUIET=True).get_structure("x", io.StringIO(fh.read()))
model = s[0]
isaa = lambda r: r.id[0] == " "                      # standard residues only (drops waters and ligands)
binder_atoms = [at for r in model[a.binder] if isaa(r) for at in r]
keep = {(a.binder, r.id) for r in model[a.binder] if isaa(r)}
ns = NeighborSearch(binder_atoms)
n_target = n_kept = 0
for r in model[a.target]:
    if not isaa(r): continue
    n_target += 1
    if a.radius <= 0 or any(ns.search(at.coord, a.radius) for at in r):
        keep.add((a.target, r.id)); n_kept += 1

class Sel(Select):
    def accept_chain(self, chain): return chain.id in (a.target, a.binder)
    def accept_residue(self, res): return (res.get_parent().id, res.id) in keep
    def accept_atom(self, atom): return atom.get_altloc() in (" ", "A")

io_ = MMCIFIO(); io_.set_structure(s); io_.save(a.out, Sel())
print(f"{a.inp}: target {a.target} {n_kept}/{n_target} residues kept (radius {a.radius}), binder {a.binder} {sum(1 for k in keep if k[0]==a.binder)} residues -> {a.out}")
