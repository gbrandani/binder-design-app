"""Read an uploaded protein structure (PDB or mmCIF), let the user pick chains and residues in the numbering they see in PDB files and viewers,
and write a clean mmCIF for the design model. Standard library only.

Why this exists (measured 2026-12-09, docs/logbook/2026-12-09_job-runner-step1.md):
  - the design model reads residue numbers in its YAML as mmCIF label_seq_id, which is NOT the number in a PDB file (5O45 chain A: label 1-129, PDB 17-145);
  - its own reader refused the plain RCSB PDB file of 5O45 (an assertion about chain B, which we did not even need).
So the app reads the upload itself, keeps only the chosen chains and residues, numbers them 1..n per chain, and keeps the table
(chain, PDB number, insertion code, residue name, model number) so that everything can be shown to the user in PDB numbers.

What is read: the first model; ATOM records only (no waters, ligands, ions: HETATM are ignored); hydrogens dropped; the first alternative location of an atom.
A residue that is not one of the 20 standard amino acids and lies inside a selection stops the job with a message (nothing is guessed).
Breaks in a chain (the C atom of a residue more than 2.0 A from the N atom of the next one: residues that are missing from the file) are found by breaks().
The design model refuses a chain with a break (measured 2026-12-16 with 4BHU chain C, five missing residues: "bond_length ... exceed the polymerization limit of 2.0 A"),
so a selection is cut at its breaks (split_at_breaks): each continuous segment is given to the model as its own chain, in the same rigid group, and the table keeps
the numbers of the file (decided with the operator 2026-12-16: most PDB files have such breaks and must still be accepted). The upload preview lists the breaks of each chain.
"""
import math
import re

AA3 = {"ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL"}
AA1 = {"ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
       "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V"}
BOND_MAX = 2.0  # C to N distance (A) above which two consecutive residues are not bonded; a peptide bond is 1.33 A, and the design model refuses a chain with a longer bond (its limit is 2.0 A)


class StructureError(ValueError):
    """A problem with the upload or with the selection; the message is meant for the user."""


class Residue:
    __slots__ = ("chain", "number", "icode", "name", "atoms")

    def __init__(self, chain, number, icode, name):
        self.chain, self.number, self.icode, self.name = chain, number, icode, name
        self.atoms = {}  # atom name -> (x, y, z, element)

    @property
    def label(self):  # the number as the user writes it: 56 or 52A
        return f"{self.number}{self.icode}"


# ---------------------------------------------------------------- reading
_CIF_TOKEN = re.compile(r"""'(?:[^']|'(?=\S))*'(?=\s|$)|"(?:[^"]|"(?=\S))*"(?=\s|$)|\S+""")


def _cif_tokens(line):
    return [t[1:-1] if len(t) > 1 and t[0] in "'\"" and t[-1] == t[0] else t for t in _CIF_TOKEN.findall(line)]


def _element(name, given=""):
    e = (given or "").strip().upper()
    if e:
        return e
    n = name.strip().lstrip("0123456789")
    return n[:1].upper()


def _add(chains, order, chain, number, icode, name, atom, xyz, element):
    key = (chain, number, icode, name)
    if key not in order:
        order[key] = Residue(chain, number, icode, name)
        chains.setdefault(chain, []).append(order[key])
    res = order[key]
    if atom not in res.atoms and element not in ("H", "D"):  # first alternative location wins; hydrogens dropped
        res.atoms[atom] = (*xyz, element)


def _read_pdb(text):
    chains, order, model = {}, {}, 0
    for ln in text.splitlines():
        rec = ln[:6]
        if rec.startswith("MODEL"):
            model += 1
            if model > 1:
                break
        elif rec.startswith("ENDMDL"):
            break
        elif rec == "ATOM  ":
            try:
                chain = ln[21].strip() or "_"
                number = int(ln[22:26])
                xyz = (float(ln[30:38]), float(ln[38:46]), float(ln[46:54]))
            except ValueError:
                raise StructureError(f"cannot read this line of the PDB file: {ln[:60]!r}")
            _add(chains, order, chain, number, ln[26].strip(), ln[17:20].strip(), ln[12:16].strip(), xyz, _element(ln[12:16], ln[76:78] if len(ln) >= 78 else ""))
    return chains


def _read_cif(text):
    lines = text.splitlines()
    cols, rows_start = None, None
    for i, ln in enumerate(lines):
        if ln.strip() == "loop_":
            j = i + 1
            names = []
            while j < len(lines) and lines[j].startswith("_"):
                names.append(lines[j].split()[0])
                j += 1
            if names and names[0].startswith("_atom_site."):
                cols, rows_start = [n.split(".", 1)[1] for n in names], j
                break
    if cols is None:
        raise StructureError("no atom table (_atom_site loop) found in this mmCIF file")
    ix = {c: k for k, c in enumerate(cols)}
    for need in ("group_PDB", "Cartn_x", "Cartn_y", "Cartn_z"):
        if need not in ix:
            raise StructureError(f"the mmCIF atom table has no column {need}")
    pick = lambda r, *names: next((r[ix[n]] for n in names if n in ix and r[ix[n]] not in (".", "?")), "")
    chains, order, first_model = {}, {}, None
    for ln in lines[rows_start:]:
        if ln.startswith(("#", "loop_", "_")):
            break
        r = _cif_tokens(ln)
        if len(r) != len(cols) or r[ix["group_PDB"]] != "ATOM":
            continue
        model = r[ix["pdbx_PDB_model_num"]] if "pdbx_PDB_model_num" in ix else "1"
        first_model = first_model or model
        if model != first_model:
            break
        chain = pick(r, "auth_asym_id", "label_asym_id") or "_"
        number = int(pick(r, "auth_seq_id", "label_seq_id"))
        icode = pick(r, "pdbx_PDB_ins_code")
        atom = pick(r, "auth_atom_id", "label_atom_id")
        name = pick(r, "auth_comp_id", "label_comp_id")
        xyz = (float(r[ix["Cartn_x"]]), float(r[ix["Cartn_y"]]), float(r[ix["Cartn_z"]]))
        _add(chains, order, chain, number, icode, name, atom, xyz, _element(atom, pick(r, "type_symbol")))
    return chains


def read_structure(text):
    """Returns {chain id: [Residue, ...]} for the first model, ATOM records only. Chain ids are those of the file (author chain ids)."""
    if "_atom_site." in text:
        chains = _read_cif(text)
    elif any(l.startswith("ATOM  ") for l in text.splitlines()):
        chains = _read_pdb(text)
    else:
        raise StructureError("this does not look like a PDB or mmCIF file: no ATOM records found")
    if not chains:
        raise StructureError("no protein atoms (ATOM records) found")
    return chains


def describe(chains):
    """One line of facts per chain, for the upload preview. labels: the residue numbers as in the file, in file order (insertion codes kept).
    breaks: the places where the chain is not continuous, as the position (0-based, in labels) of the residue before the break."""
    out = []
    for c, rs in chains.items():
        std = [r for r in rs if r.name in AA3]
        out.append({"chain": c, "residues": len(rs), "standard_residues": len(std), "first": rs[0].label, "last": rs[-1].label,
                    "sequence": "".join(AA1.get(r.name, "X") for r in rs), "labels": [r.label for r in rs],
                    "breaks": [{"after": i, "a": rs[i].label, "b": rs[i + 1].label, "distance": d} for i, d in breaks_at(rs)]})
    return out


# ---------------------------------------------------------------- selecting
def parse_range(text):
    """'17-131' or '52A-60' or '56' -> ((17, ''), (131, '')). Numbers as in the PDB file; a negative first number is written '-5--1'."""
    m = re.fullmatch(r"\s*(-?\d+)([A-Za-z]?)\s*(?:-\s*(-?\d+)([A-Za-z]?))?\s*", text)
    if not m:
        raise StructureError(f"cannot read the residue range {text!r}; write it like 17-131 (numbers as in the PDB file)")
    a = (int(m.group(1)), m.group(2).upper())
    b = (int(m.group(3)), m.group(4).upper()) if m.group(3) is not None else a
    return a, b


def select(chains, chain, rng):
    """The residues of `chain` from the first to the last number of `rng` (both included, in file order)."""
    if chain not in chains:
        raise StructureError(f"chain {chain!r} is not in the file (chains: {', '.join(chains)})")
    (n0, i0), (n1, i1) = parse_range(rng) if isinstance(rng, str) else rng
    rs = chains[chain]
    start = next((k for k, r in enumerate(rs) if (r.number, r.icode) == (n0, i0)), None)
    stop = next((k for k, r in enumerate(rs) if (r.number, r.icode) == (n1, i1)), None)
    if start is None or stop is None or stop < start:
        raise StructureError(f"residues {rng} of chain {chain} are not all in the file (chain {chain} runs from {rs[0].label} to {rs[-1].label} in the file)")
    sel = rs[start:stop + 1]
    bad = [r for r in sel if r.name not in AA3]
    if bad:
        raise StructureError(f"chain {chain} {rng} contains residue(s) that are not standard amino acids ({', '.join(f'{r.name} {r.label}' for r in bad[:5])}); choose another range")
    miss = [r for r in sel if not {"N", "CA", "C", "O"} <= set(r.atoms)]
    if miss:
        raise StructureError(f"chain {chain} {rng}: backbone atoms missing in {', '.join(f'{r.name} {r.label}' for r in miss[:5])}")
    return sel


def breaks_at(residues):
    """[(position, distance)] for consecutive residues that are not bonded: the C atom of residue k more than BOND_MAX from the N atom of residue k + 1.
    A pair with a missing C or N atom is not judged here (a selection with missing backbone atoms is refused by select())."""
    out = []
    for k, (a, b) in enumerate(zip(residues, residues[1:])):
        if "C" in a.atoms and "N" in b.atoms:
            d = math.dist(a.atoms["C"][:3], b.atoms["N"][:3])
            if d > BOND_MAX:
                out.append((k, round(d, 2)))
    return out


def breaks(residues):
    """The same for a selection: [(label_a, label_b, distance)]."""
    return [(residues[k].label, residues[k + 1].label, d) for k, d in breaks_at(residues)]


def stretches(residues):
    """The continuous stretches of a selection as 'first-last' in the numbers of the file: ['43-58', '60-81', ...]."""
    return [f"{p[0].label}-{p[-1].label}" if len(p) > 1 else p[0].label for p in split_at_breaks(residues)]


def split_at_breaks(residues):
    """The continuous segments of a selection, in file order: a list of lists of residues (one list when there is no break)."""
    cuts = [k + 1 for k, _ in breaks_at(residues)]
    parts, lo = [], 0
    for hi in cuts + [len(residues)]:
        parts.append(residues[lo:hi])
        lo = hi
    return parts


# ---------------------------------------------------------------- writing
_COLS = ["group_PDB", "id", "type_symbol", "label_atom_id", "label_alt_id", "label_comp_id", "label_asym_id", "label_entity_id", "label_seq_id",
         "pdbx_PDB_ins_code", "Cartn_x", "Cartn_y", "Cartn_z", "occupancy", "B_iso_or_equiv", "auth_seq_id", "auth_comp_id", "auth_asym_id", "auth_atom_id", "pdbx_PDB_model_num"]


def write_clean_cif(selection, name="target"):
    """selection: [(chain, [Residue, ...]), ...] -> (mmCIF text, table). Chains keep their ids; residues are numbered 1..n per chain (label_seq_id, which is what the
    design model's YAML uses); the original number is kept in auth_seq_id. table: one dict per residue with the original and the model number."""
    lines = [f"data_{re.sub(r'[^A-Za-z0-9_]', '_', name)}", "#", "loop_"] + [f"_atom_site.{c}" for c in _COLS]
    table, atom_id = [], 0
    for entity, (chain, residues) in enumerate(selection, start=1):
        for k, r in enumerate(residues, start=1):
            table.append({"chain": chain, "pdb_number": r.number, "icode": r.icode, "name": r.name, "model_number": k})
            for aname, (x, y, z, el) in r.atoms.items():
                atom_id += 1
                lines.append(" ".join([
                    "ATOM", str(atom_id), el, f'"{aname}"' if "'" in aname else aname, ".", r.name, chain, str(entity), str(k), r.icode or "?",
                    f"{x:.3f}", f"{y:.3f}", f"{z:.3f}", "1.00", "0.00", str(r.number), r.name, chain, f'"{aname}"' if "'" in aname else aname, "1"]))
    lines.append("#")
    return "\n".join(lines) + "\n", table


if __name__ == "__main__":  # python3 structure.py FILE   -> the chains of an upload
    import json
    import sys
    for d in describe(read_structure(open(sys.argv[1]).read())):
        print(json.dumps({k: (v if k != "sequence" else v[:40] + ("..." if len(v) > 40 else "")) for k, v in d.items()}))
