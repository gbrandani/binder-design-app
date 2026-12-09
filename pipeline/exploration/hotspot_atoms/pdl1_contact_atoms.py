"""PD-L1 / 5O45: which atoms of Tyr56, Met115, Tyr123 (chain A, author numbering) lie within 4.5 A of the peptide chain B?
Compares with the atoms the RFD4 documentation example flags: Y56 [CG,OH], M115 [CG,SD], Y123 [CD2,OH]."""
import sys, numpy as np
from biotite.structure.io import pdbx
cif = pdbx.CIFFile.read(sys.argv[1])
a = pdbx.get_structure(cif, model=1, use_author_fields=True)
a = a[a.element != "H"]
prot = a[(a.chain_id == "A")]
pep = a[(a.chain_id == "B") & ~a.hetero]
print("chain B atoms (non-hetero):", len(pep), "residues:", sorted(set(zip(pep.res_id, pep.res_name)))[:3], "...")
for num in (56, 115, 123):
    r = prot[(prot.res_id == num) & ~prot.hetero]
    name = r.res_name[0]
    print(f"\nchain A residue {num} = {name}")
    for at in r:
        d = np.linalg.norm(pep.coord - at.coord, axis=1).min()
        print(f"  {at.atom_name:4s} min distance to chain B = {d:5.2f} A {'<= 4.5' if d <= 4.5 else ''}")
