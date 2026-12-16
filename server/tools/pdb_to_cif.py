"""Converts a PDB-format file to mmCIF, so that it can be given to the app (the app reads mmCIF only; decided 2026-12-16). Standard library only.

    python3 -I server/tools/pdb_to_cif.py in.pdb [out.cif]      (out.cif: the name of the input with .cif)

What is written: the first model; every ATOM and HETATM record as a row of _atom_site (hydrogens are kept; the app drops them when it reads the file); the modified-residue
records MODRES as the category _pdbx_struct_mod_residue (the app reads the standard residue from it). A HETATM residue that has the backbone atoms N, CA and C
is written as part of its chain (a modified amino acid such as selenomethionine MSE); waters and other HETATM residues are written as non-polymer rows, which the app ignores.
label_seq_id counts the polymer residues of each chain from 1; auth_seq_id and the insertion code are the numbers of the PDB file.
Not done: the sequence records (SEQRES), disulfide and other link records, symmetry; the app does not use them.
"""
import os
import re
import sys

COLS = ["group_PDB", "id", "type_symbol", "label_atom_id", "label_alt_id", "label_comp_id", "label_asym_id", "label_entity_id", "label_seq_id", "pdbx_PDB_ins_code",
        "Cartn_x", "Cartn_y", "Cartn_z", "occupancy", "B_iso_or_equiv", "auth_seq_id", "auth_comp_id", "auth_asym_id", "auth_atom_id", "pdbx_PDB_model_num"]
WATER = {"HOH", "WAT", "DOD", "H2O"}


def q(s):
    s = s.strip() or "?"
    return f'"{s}"' if ("'" in s or " " in s) else s


def convert(text):
    atoms, mod = [], []
    for ln in text.splitlines():
        rec = ln[:6]
        if rec == "ENDMDL":
            break
        if rec in ("ATOM  ", "HETATM"):
            try:
                atoms.append(dict(group="ATOM" if rec == "ATOM  " else "HETATM", name=ln[12:16].strip(), alt=ln[16].strip(), comp=ln[17:20].strip(), chain=ln[21].strip() or "A",
                                  num=int(ln[22:26]), icode=ln[26].strip(), xyz=(float(ln[30:38]), float(ln[38:46]), float(ln[46:54])),
                                  occ=ln[54:60].strip() or "1.00", b=ln[60:66].strip() or "0.00", el=(ln[76:78].strip() if len(ln) >= 78 else "") or re.sub(r"[^A-Za-z]", "", ln[12:16].strip())[:1]))
            except ValueError:
                raise SystemExit(f"cannot read this line: {ln[:60]!r}")
        elif rec == "MODRES":
            mod.append((ln[12:15].strip(), ln[16].strip(), ln[18:22].strip(), ln[22].strip(), ln[24:27].strip(), ln[29:70].strip()))
    if not atoms:
        raise SystemExit("no ATOM records found: this does not look like a PDB-format file")
    residues = {}
    for a in atoms:
        residues.setdefault((a["chain"], a["num"], a["icode"], a["comp"]), set()).add(a["name"])
    seq, count, polymer = {}, {}, {}
    for key, names in residues.items():   # in file order (dicts keep it)
        chain = key[0]
        poly = key[3] not in WATER and ({"N", "CA", "C"} <= names or any(a["group"] == "ATOM" for a in atoms if (a["chain"], a["num"], a["icode"], a["comp"]) == key))
        polymer[key] = poly
        if poly:
            count[chain] = count.get(chain, 0) + 1
            seq[key] = count[chain]
    out = ["data_converted", "#"]
    if mod:
        out += ["loop_"] + [f"_pdbx_struct_mod_residue.{c}" for c in ("id", "auth_asym_id", "auth_comp_id", "auth_seq_id", "PDB_ins_code", "parent_comp_id", "details")]
        out += [" ".join([str(k), c, r, str(n), i or "?", p, q(d)]) for k, (r, c, n, i, p, d) in enumerate(mod, start=1)]
        out.append("#")
    out += ["loop_"] + [f"_atom_site.{c}" for c in COLS]
    for k, a in enumerate(atoms, start=1):
        key = (a["chain"], a["num"], a["icode"], a["comp"])
        poly = polymer[key]
        group = a["group"] if poly or a["group"] == "HETATM" else "HETATM"
        out.append(" ".join([group, str(k), a["el"], q(a["name"]), a["alt"] or ".", a["comp"], a["chain"], "1" if poly else "2", str(seq[key]) if poly else ".", a["icode"] or "?",
                             f"{a['xyz'][0]:.3f}", f"{a['xyz'][1]:.3f}", f"{a['xyz'][2]:.3f}", a["occ"], a["b"], str(a["num"]), a["comp"], a["chain"], q(a["name"]), "1"]))
    out.append("#")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        raise SystemExit(__doc__)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + ".cif"
    with open(src, encoding="utf-8", errors="replace") as f:
        text = convert(f.read())
    with open(dst, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {dst}")
