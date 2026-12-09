"""Write the specification file (YAML) for the design model: the recipe for protein binders of docs/how-to/binder-in-10-lines.md.
Standard library only. Every value that goes into the text is checked first (chain ids, numbers, atom names, lengths), because the values come from users:
nothing else than letters, digits and a few fixed characters can reach the file.

The recipe: the target backbone atoms (N, CA, C, O) as internal coordinates in one coordinate group (the documented default for protein binders),
the full target sequence given, and the hotspot atoms given. Residue numbers here are the model's numbers (label_seq_id of the clean file written
by structure.write_clean_cif), not the numbers of the uploaded PDB file.
"""
import re

_CHAIN = re.compile(r"^[A-Za-z0-9]$")
_ATOM = re.compile(r"^[A-Z][A-Z0-9']{0,3}$")
_NAME = re.compile(r"^[A-Za-z0-9_]{1,60}$")
MAX_BINDER = 400


class SpecError(ValueError):
    """A problem with the settings; the message is meant for the user."""


def parse_length_range(text):
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", str(text))
    if not m:
        raise SpecError(f"cannot read the binder length {text!r}; write a range like 50-120, or one number")
    lo = int(m.group(1)); hi = int(m.group(2)) if m.group(2) else lo
    return check_length_range(lo, hi)


def check_length_range(lo, hi):
    if not (isinstance(lo, int) and isinstance(hi, int) and 1 <= lo <= hi <= MAX_BINDER):
        raise SpecError(f"the binder length must satisfy 1 <= low <= high <= {MAX_BINDER} (got {lo}-{hi})")
    return lo, hi


def build_yaml(name, cif_path, target_chains, length_range, hotspots):
    """name: design key; cif_path: absolute path of the clean mmCIF; target_chains: [(chain id, number of residues)];
    length_range: (low, high); hotspots: [(chain id, model residue number, [atom names])]. Returns the YAML text."""
    if not _NAME.match(name):
        raise SpecError("the job name may contain only letters, digits and underscores")
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+", str(cif_path)):
        raise SpecError("unsafe path for the structure file")
    lo, hi = check_length_range(*length_range)
    if not target_chains:
        raise SpecError("no target chain given")
    ids = [c for c, _ in target_chains]
    if len(set(ids)) != len(ids):
        raise SpecError("a chain is given twice")
    for c, n in target_chains:
        if not _CHAIN.match(c) or not (isinstance(n, int) and n >= 1):
            raise SpecError(f"bad target chain {c!r} / {n!r}")
    contig = ", ".join([f"{lo}-{hi}"] + [f"/0, {c}1-{n}" for c, n in target_chains])
    backbone = ", ".join('{select: "sel(\'%s/*/*/[N,CA,C,O]\')"}' % c for c in ids)
    seq = ", ".join('{select: "sel(\'%s\')"}' % c for c in ids)
    hot = []
    for c, num, atoms in hotspots:
        n_res = dict(target_chains).get(c)
        if n_res is None:
            raise SpecError(f"hotspot on chain {c!r}, which is not a target chain")
        if not (isinstance(num, int) and 1 <= num <= n_res):
            raise SpecError(f"hotspot residue {num} is outside chain {c} (1 to {n_res})")
        if not atoms or not all(_ATOM.match(a) for a in atoms):
            raise SpecError(f"bad hotspot atom names {atoms!r}")
        hot.append('{select: "sel(\'%s/*/%d/[%s]\')"}' % (c, num, ",".join(atoms)))
    lines = [f"{name}:", f"  input: {cif_path}", f'  contig: "{contig}"', "  conditions:",
             f"    C_CRDGRP: {{1: [{backbone}]}}", f"    C_SEQ: {{true: [{seq}]}}"]
    if hot:
        lines.append(f"    C_HOT: {{true: [{', '.join(hot)}]}}")
    return "\n".join(lines) + "\n"
