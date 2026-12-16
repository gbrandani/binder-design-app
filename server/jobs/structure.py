"""Read an uploaded protein structure (mmCIF only), let the user pick chains and residues in the numbering they see in PDB entries and viewers,
and write a clean mmCIF for the design model. Standard library only (the table of modified residues is the JSON file modified_residues.json next to this module).

Why this exists (measured 2026-12-09, docs/logbook/2026-12-09_job-runner-step1.md):
  - the design model reads residue numbers in its YAML as mmCIF label_seq_id, which is NOT the number in a PDB entry (5O45 chain A: label 1-129, PDB 17-145);
  - its own reader refused the plain RCSB PDB file of 5O45 (an assertion about chain B, which we did not even need).
So the app reads the upload itself, keeps only the chosen chains and residues, numbers them 1..n per chain, and keeps the table
(chain, number in the file, insertion code, residue name, model number) so that everything can be shown to the user in the numbers of the file.

Only mmCIF is read (decided with the operator 2026-12-16: one format to explain, the one that RCSB and AlphaFold give; a PDB-format file is refused with a
message that says how to get the mmCIF file). What is read: the first model; the polymer residues, that is the ATOM records and the HETATM records that are
part of a chain (modified residues: selenomethionine MSE, N-dimethyl-lysine MLY, phosphoserine SEP, ...); no waters, ligands, ions, sugars; hydrogens dropped;
the first alternative location of an atom; for a residue that has two names in two alternative locations the first name.
What the design model gets of a target residue is the backbone N, CA, C, O and the sequence (RECIPE in config.py), so:
  - a modified residue is read as the standard amino acid it comes from (the file's own table _pdbx_struct_mod_residue, else the PDB chemical component
    dictionary in modified_residues.json); its side-chain atoms that the standard residue does not have are dropped, the selenium of MSE becomes the sulphur SD;
  - a residue whose O atom is missing gets one placed from the other backbone atoms (the peptide plane); a residue without N, CA or C, or that is not a known
    amino acid, is left out like a residue that is missing from the file (the chain is then cut there, see below); every such step is reported in the notes;
  - missing side-chain atoms do not matter for the target; they limit only the atoms offered as hotspot atoms (hotspot_atoms.py).
Breaks in a chain (the C atom of a residue more than 2.0 A from the N atom of the next one: residues that are missing from the file) are found by breaks().
The design model refuses a chain with a break (measured 2026-12-16 with 4BHU chain C: "bond_length ... exceed the polymerization limit of 2.0 A"; the five breaks
there were wrong: the five modified residues had been dropped), so a selection is cut at its breaks (split_at_breaks): each continuous segment is given to the
model as its own chain, in the same rigid group, and the table keeps the numbers of the file. The upload preview lists the breaks and notes of each chain.
"""
import json
import math
import os
import re

AA3 = {"ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL"}
AA1 = {"ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
       "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V"}
BOND_MAX = 2.0  # C to N distance (A) above which two consecutive residues are not bonded; a peptide bond is 1.33 A, and the design model refuses a chain with a longer bond (its limit is 2.0 A)

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modified_residues.json"), encoding="utf-8") as _f:
    _TABLE = json.load(_f)
MODIFIED = _TABLE["modified"]  # residue name in the PDB chemical component dictionary -> [standard amino acid it comes from, its name]
PARENT_ATOMS = _TABLE["atoms"]  # standard amino acid -> its heavy-atom names
RENAME = _TABLE["rename"]       # modified residue -> {atom name -> atom name of the standard residue} (MSE: SE -> SD)
# names of protonation states and disulfide cysteines used by force fields (Amber, CHARMM); not in the PDB dictionary
ALIASES = {"HID": "HIS", "HIE": "HIS", "HIP": "HIS", "HSD": "HIS", "HSE": "HIS", "HSP": "HIS", "CYX": "CYS", "CYM": "CYS", "LYN": "LYS", "ASH": "ASP", "GLH": "GLU"}
BACKBONE = ("N", "CA", "C")


class StructureError(ValueError):
    """A problem with the upload or with the selection; the message is meant for the user."""


class Residue:
    __slots__ = ("chain", "number", "icode", "name", "atoms", "orig_name", "hetero", "o_placed")

    def __init__(self, chain, number, icode, name):
        self.chain, self.number, self.icode, self.name = chain, number, icode, name
        self.orig_name = name  # the name in the file; name is the standard amino acid given to the design model (they differ for a modified residue)
        self.hetero = False    # the atoms were HETATM records
        self.o_placed = False  # the O atom was missing in the file and was placed
        self.atoms = {}  # atom name -> (x, y, z, element)

    @property
    def label(self):  # the number as the user writes it: 56 or 52A
        return f"{self.number}{self.icode}"


class Chains(dict):
    """{chain id: [Residue, ...]}; .notes: {chain id: [dict(kind, label, name, text), ...]} what was done while reading (modified residue read as its standard residue,
    O atom placed, residue left out); .dropped: {chain id: number of residues} for the chains that have no usable residue left (they are not in the dict itself)."""

    def __init__(self):
        super().__init__()
        self.notes = {}
        self.dropped = {}


# ---------------------------------------------------------------- reading
_CIF_TOKEN = re.compile(r"""'(?:[^']|'(?=\S))*'(?=\s|$)|"(?:[^"]|"(?=\S))*"(?=\s|$)|\S+""")


def _cif_tokens(line):
    return [t[1:-1] if len(t) > 1 and t[0] in "'\"" and t[-1] == t[0] else t for t in _CIF_TOKEN.findall(line)]


def _body_tokens(lines, j, limit=None):
    """Tokens of the lines from j on, until a line that starts an item, a loop, a data block or a comment (a ;text block is one token). Returns (tokens, next j)."""
    toks = []
    while j < len(lines) and (limit is None or len(toks) < limit):
        ln = lines[j]
        if ln.startswith(";"):
            block = [ln[1:]]
            j += 1
            while j < len(lines) and not lines[j].startswith(";"):
                block.append(lines[j])
                j += 1
            toks.append("\n".join(block).strip())
            j += 1
            continue
        if ln.startswith(("_", "loop_", "#", "data_")):
            break
        toks.extend(_cif_tokens(ln))
        j += 1
    return toks, j


def _cif_category(text, category):
    """The rows of one mmCIF category (for example 'pdbx_struct_mod_residue') as dicts, from a loop or from the one-row form."""
    lines, prefix, out, i = text.splitlines(), f"_{category}.", [], 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip() == "loop_" and i + 1 < len(lines) and lines[i + 1].startswith(prefix):
            names, j = [], i + 1
            while j < len(lines) and lines[j].startswith("_"):
                names.append(lines[j].split()[0][len(prefix):])
                j += 1
            toks, j = _body_tokens(lines, j)
            out.extend(dict(zip(names, toks[k:k + len(names)])) for k in range(0, len(toks) - len(names) + 1, len(names)))
            i = j
            continue
        if ln.startswith(prefix):
            row, j = {}, i
            while j < len(lines) and lines[j].startswith(prefix):
                parts = lines[j].split(None, 1)
                key = parts[0][len(prefix):]
                if len(parts) > 1:
                    row[key], j = (_cif_tokens(parts[1]) or [""])[0], j + 1
                else:
                    toks, j = _body_tokens(lines, j + 1, 1)
                    row[key] = toks[0] if toks else ""
            out.append(row)
            i = j
            continue
        i += 1
    return out


def _element(name, given=""):
    e = (given or "").strip().upper()
    if e:
        return e
    n = name.strip().lstrip("0123456789")
    return n[:1].upper()


def _add(chains, order, chain, number, icode, name, atom, xyz, element, hetero=False):
    key = (chain, number, icode)
    res = order.get(key)
    if res is None:
        res = order[key] = Residue(chain, number, icode, name)
        res.hetero = hetero
        chains.setdefault(chain, []).append(res)
    elif res.orig_name != name:
        return  # a second name at the same position (two names in two alternative locations): the first one is kept
    if atom not in res.atoms and element not in ("H", "D"):  # first alternative location wins; hydrogens dropped
        res.atoms[atom] = (*xyz, element)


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
    chains, order, first_model = Chains(), {}, None
    for ln in lines[rows_start:]:
        if ln.startswith(("#", "loop_", "_")):
            break
        r = _cif_tokens(ln)
        group = r[ix["group_PDB"]] if len(r) == len(cols) else ""
        if group not in ("ATOM", "HETATM"):
            continue
        if group == "HETATM" and "label_seq_id" in ix and r[ix["label_seq_id"]] in (".", "?"):
            continue  # not part of a polymer chain: water, ligand, ion, sugar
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
        _add(chains, order, chain, number, icode, name, atom, xyz, _element(atom, pick(r, "type_symbol")), group == "HETATM")
    return chains


def _unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _place_o(r, next_n):
    """Position of the O atom of residue r from its N, CA, C and the N atom of the next residue (None at the end of a chain): O lies in the peptide plane, C-O = 1.231 A,
    on the bisector of the angles at C (CA-C-O 120.8 deg and N-C-O 122.7 deg in a planar peptide group). At a chain end the next N is placed with ideal geometry."""
    n, ca, c = r.atoms["N"][:3], r.atoms["CA"][:3], r.atoms["C"][:3]
    if next_n is None:  # ideal N of the next residue: C-N 1.329 A, CA-C-N 116.2 deg, N-CA-C-N 180 deg (psi = 180)
        u = _unit(_sub(c, ca))
        w = _unit(_sub(n, ca))
        dot = sum(a * b for a, b in zip(w, u))
        perp = _unit(tuple(wc - dot * uc for wc, uc in zip(w, u)))  # in the N-CA-C plane, pointing to the side of N
        ang = math.radians(116.2)
        next_n = tuple(c[k] + 1.329 * (math.cos(math.pi - ang) * u[k] - math.sin(math.pi - ang) * perp[k]) for k in range(3))
    d = _unit(tuple(a + b for a, b in zip(_unit(_sub(c, ca)), _unit(_sub(c, next_n)))))
    return tuple(c[k] + 1.231 * d[k] for k in range(3))


def _bonded(a, b):
    return "C" in a.atoms and "N" in b.atoms and math.dist(a.atoms["C"][:3], b.atoms["N"][:3]) <= BOND_MAX


def _nice(name):
    """'N-DIMETHYL-LYSINE' -> 'N-dimethyl-lysine', 'SELENOMETHIONINE' -> 'selenomethionine' (a leading locant letter N, O or S stays a capital)."""
    s = name.strip().lower()
    return s[0].upper() + s[1:] if re.match(r"[nos](\(\d+\))?-", s) else s


def _full_name(comp, file_names):
    return _nice(file_names.get(comp) or (MODIFIED.get(comp) or ["", ""])[1])


def _normalise(chains, text):
    """Reads modified residues as their standard residue, places missing O atoms, leaves out what the model cannot use. Fills chains.notes."""
    file_parent, file_name = {}, {}
    for row in _cif_category(text, "pdbx_struct_mod_residue"):
        comp, parent = row.get("auth_comp_id") or row.get("label_comp_id") or "", row.get("parent_comp_id", "")
        if comp and parent in PARENT_ATOMS:
            file_parent[comp] = parent
            if row.get("details") not in (None, "", ".", "?"):
                file_name[comp] = row["details"]
    for chain in list(chains):
        notes, kept = [], []
        for r in chains[chain]:
            std = r.orig_name in PARENT_ATOMS
            if not std:
                parent = file_parent.get(r.orig_name) or ALIASES.get(r.orig_name) or (MODIFIED.get(r.orig_name) or [None])[0]
                if parent and all(a in r.atoms for a in BACKBONE):
                    ren = RENAME.get(r.orig_name, {})
                    r.atoms = {ren.get(a, a): v for a, v in r.atoms.items() if ren.get(a, a) in PARENT_ATOMS[parent] or a == "OXT"}
                    r.name = parent
                    what = _full_name(r.orig_name, file_name)
                    notes.append(dict(kind="modified", label=r.label, name=r.orig_name, parent=parent,
                                      text=f"residue {r.label} is {r.orig_name}{' (' + what + ')' if what else ''} in the file; it is read as {parent}"))
                elif r.hetero and not all(a in r.atoms for a in BACKBONE):
                    continue  # a ligand that the file counts to the chain: not an amino acid, not reported
                elif all(a in r.atoms for a in BACKBONE):
                    notes.append(dict(kind="left_out", label=r.label, name=r.orig_name,
                                      text=f"residue {r.label} ({r.orig_name}) is not a known amino acid; it is left out, like a residue that is missing from the file"))
                    continue
                # an ATOM residue without a backbone that is not an amino acid (a nucleotide): kept as it is, a selection with it is refused (select)
            elif not all(a in r.atoms for a in BACKBONE):
                notes.append(dict(kind="left_out", label=r.label, name=r.orig_name,
                                  text=f"residue {r.label} ({r.orig_name}) has no N, CA or C atom in the file; it is left out, like a residue that is missing from the file"))
                continue
            kept.append(r)
        for k, r in enumerate(kept):
            if r.name in PARENT_ATOMS and "O" not in r.atoms and all(a in r.atoms for a in BACKBONE):
                nxt = kept[k + 1] if k + 1 < len(kept) and _bonded(r, kept[k + 1]) else None
                if nxt is None and "OXT" in r.atoms:  # the end of a chain: the two oxygens of the carboxylate are equivalent
                    r.atoms["O"] = r.atoms["OXT"]
                    how = "taken from the OXT atom"
                else:
                    r.atoms["O"] = (*_place_o(r, nxt.atoms["N"][:3] if nxt else None), "O")
                    how = "placed from the other backbone atoms" + ("" if nxt else " (at the end of a chain only approximately: the error is about 1 A)")
                r.o_placed = True
                notes.append(dict(kind="o_placed", label=r.label, name=r.name, text=f"residue {r.label} ({r.name}): the O atom is missing in the file; it is {how}"))
        chains[chain] = kept
        if notes:
            chains.notes[chain] = notes
    for c in [c for c, rs in chains.items() if not rs]:
        chains.dropped[c] = len(chains.notes.get(c, []))
        del chains[c]
    return chains


def read_structure(text):
    """Returns Chains: {chain id: [Residue, ...]} for the first model (chain ids are those of the file, the author chain ids), with .notes."""
    if "_atom_site." not in text:
        if any(l.startswith(("ATOM  ", "HETATM", "HEADER", "CRYST1", "MODEL ")) for l in text.splitlines()[:200]):
            raise StructureError("this is a PDB-format file; the app reads only mmCIF (.cif) files. Get the mmCIF file of the entry (at rcsb.org: Download Files, PDBx/mmCIF; "
                                 "at the AlphaFold Database: the mmCIF link) or convert your file to mmCIF first (server/tools/pdb_to_cif.py does it)")
        raise StructureError("this does not look like an mmCIF file: no atom table (_atom_site) found; the app reads only mmCIF (.cif) files")
    chains = _normalise(_read_cif(text), text)
    if not chains:
        if chains.dropped:
            raise StructureError("no residue of this file can be given to the design model: none has the backbone atoms N, CA and C of an amino acid that the app knows "
                                 "(a file with only C-alpha atoms, or with unknown residues only, cannot be used)")
        raise StructureError("no protein residues found in this mmCIF file")
    return chains


def dropped_chains(chains):
    """[dict(chain, residues, text)] for the chains of the file that have no usable residue (for the upload preview)."""
    return [dict(chain=c, residues=n, text=f"chain {c} has no residue that can be given to the design model (unknown residues only, or no backbone atoms); it is not offered")
            for c, n in getattr(chains, "dropped", {}).items()]


def describe(chains):
    """One line of facts per chain, for the upload preview. labels: the residue numbers as in the file, in file order (insertion codes kept).
    breaks: the places where the chain is not continuous, as the position (0-based, in labels) of the residue before the break.
    notes: what was done while reading (modified residues read as their standard residue, O atoms placed, residues left out)."""
    out = []
    for c, rs in chains.items():
        std = [r for r in rs if r.name in AA3]
        out.append({"chain": c, "residues": len(rs), "standard_residues": len(std), "first": rs[0].label, "last": rs[-1].label,
                    "sequence": "".join(AA1.get(r.name, "X") for r in rs), "labels": [r.label for r in rs],
                    "breaks": [{"after": i, "a": rs[i].label, "b": rs[i + 1].label, "distance": d} for i, d in breaks_at(rs)],
                    "notes": getattr(chains, "notes", {}).get(c, [])})
    return out


# ---------------------------------------------------------------- selecting
def parse_range(text):
    """'17-131' or '52A-60' or '56' -> ((17, ''), (131, '')). Numbers as in the file; a negative first number is written '-5--1'."""
    m = re.fullmatch(r"\s*(-?\d+)([A-Za-z]?)\s*(?:-\s*(-?\d+)([A-Za-z]?))?\s*", text)
    if not m:
        raise StructureError(f"cannot read the residue range {text!r}; write it like 17-131 (numbers as in the file)")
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
        raise StructureError(f"chain {chain} {rng} contains residue(s) that are not amino acids ({', '.join(f'{r.orig_name} {r.label}' for r in bad[:5])}); "
                             "the app designs binders to protein targets: choose a protein chain")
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
