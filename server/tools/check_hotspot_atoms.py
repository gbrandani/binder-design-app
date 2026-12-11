"""Check of the hotspot-atom code of the service (server/jobs/hotspot_atoms.py) against the measurement of docs/logbook/2026-12-09_hotspot-atoms.md, Measurement 3:
in the PD-L1 structure 5O45 (chain A) the exposed atoms (atom SASA >= 1.0 A^2, probe 1.4 A, target alone) of residues 56, 115 and 123 were
TYR56 CB,CD2,CE2,CZ,OH; MET115 O,CB,CG,SD; TYR123 O,CD1,CE1,CE2,CZ,OH (15 atoms). This script computes them with the code the service uses and compares.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/tools/check_hotspot_atoms.py 5O45.pdb      (the PDB file of 5O45, chain A residues 17-145)

Prints each rule's flagged atoms and "MATCH" or "DIFFERENT" for the exposed atoms; exit status 1 if different.
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
import hotspot_atoms as ha  # noqa: E402
import structure  # noqa: E402

EXPECTED = {"56": ("TYR", "CB,CD2,CE2,CZ,OH"), "115": ("MET", "O,CB,CG,SD"), "123": ("TYR", "O,CD1,CE1,CE2,CZ,OH")}


def main(path):
    data = Path(path).read_bytes()
    print("input:", path, "sha256", hashlib.sha256(data).hexdigest())
    chains = structure.read_structure(data.decode())
    first, last = chains["A"][0].label, chains["A"][-1].label
    print(f"chain A runs from {first} to {last} in the file; target given to the code: A:{first}-{last}")
    same = True
    for rule in [r["id"] for r in ha.RULES]:
        out = ha.hotspot_atoms(chains, [("A", f"{first}-{last}")], [("A", n) for n in EXPECTED], rule, 7)
        for r in out["residues"]:
            exposed = sorted(a["name"] for a in r["atoms"] if a["exposed"])
            want = sorted(EXPECTED[r["label"]][1].split(","))
            flagged = [a["name"] for a in r["atoms"] if a["flagged"]]
            if rule == "exposed_all":
                same &= exposed == want and r["name"] == EXPECTED[r["label"]][0]
            print(f"{rule:16s} {r['name']}{r['label']:>4s}  exposed {','.join(exposed):28s} flagged {','.join(flagged)}")
    print("exposed atoms equal to the logbook measurement:", "MATCH" if same else "DIFFERENT")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
