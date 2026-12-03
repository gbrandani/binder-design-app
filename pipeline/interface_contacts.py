#!/usr/bin/env python3
"""Residue counts and binder-to-target contacts of a designed complex (mmCIF).

Usage (needs Biopython; the AF2 overlay python has it, the RFD4 environment does not):
    PYTHONNOUSERSITE=1 <python> -I interface_contacts.py <design.cif> <binder_chain>

For every chain it prints the number of residues and the start of the sequence. For every other chain it prints the
minimum heavy-atom distance to the binder (Angstrom) and the number of binder-target atom pairs closer than 5 A.
Chain order depends on the input type: official benchmark inputs give binder = A; own YAML specs give binder = B
(see docs/logbook). This script does not guess; the binder chain is an argument.
"""
import sys

import numpy as np
from Bio.PDB import MMCIFParser, PPBuilder


def main():
    path, binder = sys.argv[1], sys.argv[2]
    chains = {c.id: c for c in MMCIFParser(QUIET=True).get_structure("d", path)[0]}
    for k, c in chains.items():
        seq = "".join(str(p.get_sequence()) for p in PPBuilder().build_peptides(c))
        n = len([r for r in c if r.id[0] == " "])
        print(k, "residues:", n, "seq:", seq[:60] + ("..." if len(seq) > 60 else ""))
    b = np.array([a.coord for a in chains[binder].get_atoms()])
    for k, c in chains.items():
        if k == binder:
            continue
        t = np.array([a.coord for a in c.get_atoms()])
        d = np.linalg.norm(b[:, None, :] - t[None, :, :], axis=-1)
        print("binder %s vs chain %s: min dist %.2f A | atom pairs < 5 A: %d" % (binder, k, d.min(), int((d < 5).sum())))


if __name__ == "__main__":
    main()
