"""Writes server/jobs/modified_residues.json: for every modified amino acid of the PDB chemical component dictionary (CCD) the standard amino acid it
is derived from, and the heavy-atom names of the 20 standard amino acids. The app (server/jobs/structure.py) uses it to read modified residues
(selenomethionine MSE, N-dimethyl-lysine MLY, phosphoserine SEP, ...) of a target as the standard residue they come from.

Source: the CCD copy that comes with biotite (biotite/structure/info/components.bcif); the file records the biotite version and the CCD release date
it was made from. Rules: the component is an L-peptide-linking component (D-amino acids are not included), and its field mon_nstd_parent_comp_id is exactly one
of the 20 standard amino acids. Components with no parent in the CCD (selenocysteine SEC, pyrrolysine PYL, unknown UNK) are not in the table.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/tools/make_modified_residues.py          writes the file
    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/tools/make_modified_residues.py --check  reads the CCD again and compares (exit 1 if different)
"""
import json
import os
import sys

import biotite
import biotite.structure.info as info
import biotite.structure.info.ccd as ccd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "jobs", "modified_residues.json")
AA3 = ["ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL"]
# atoms that are named differently in the modified residue than in its parent (the element is another one): modified residue, atom -> atom of the parent
RENAME = {"MSE": {"SE": "SD"}}


def build():
    c = ccd.get_ccd()
    cc = c["chem_comp"]
    ids, typ, par, name = (cc["id"].as_array(str), cc["type"].as_array(str), cc["mon_nstd_parent_comp_id"].as_array(str), cc["name"].as_array(str))
    modified = {}
    for i, t, p, n in zip(ids, typ, par, name):
        parents = [x.strip() for x in str(p).split(",") if x.strip() and x.strip() != "?"]
        if t.upper().startswith("L-PEPTIDE") and "LINKING" in t.upper() and len(parents) == 1 and parents[0] in AA3 and i not in AA3:
            modified[i] = [parents[0], n]
    atoms = {}
    for r in AA3:
        a = info.get_from_ccd("chem_comp_atom", r)
        names, el = a["atom_id"].as_array(str), a["type_symbol"].as_array(str)
        atoms[r] = [x for x, e in zip(names, el) if e not in ("H", "D")]
    return dict(source=f"PDB chemical component dictionary, the copy shipped with biotite {biotite.__version__}",
                rule="L-peptide linking, mon_nstd_parent_comp_id is exactly one of the 20 standard amino acids; D-amino acids and components without a parent are left out",
                rename=RENAME, atoms=atoms, modified=dict(sorted(modified.items())))


if __name__ == "__main__":
    data = build()
    text = json.dumps(data, indent=0, sort_keys=False, separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        same = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == text
        print("ok: modified_residues.json is what the CCD gives" if same else "DIFFERENT from what the CCD gives")
        sys.exit(0 if same else 1)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {os.path.normpath(OUT)}: {len(data['modified'])} modified residues, {len(data['atoms'])} standard residues, {len(text)} bytes")
