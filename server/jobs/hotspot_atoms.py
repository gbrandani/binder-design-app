"""Which atoms of a hotspot residue are exposed, and which of them a rule flags (the hotspot atom rule of docs/app-design.md section 5, step 2).

Needs biotite and numpy (the service environment has them; the job runner itself does not need this module).

What is computed. The target is the part of the upload that the user chose (the residues given to the design model). For each target chain, alone, the
solvent-accessible surface area (SASA) of every heavy atom is computed with biotite (probe radius 1.4 A, biotite's default points and radii). An atom is
*exposed* when its SASA is at least 1.0 A^2, the threshold of the authors' own hotspot sampler (docs/logbook/2026-12-09_hotspot-atoms.md, which also
measured the same call). A rule then chooses which exposed atoms of each hotspot residue are flagged:

    exposed_top3      the exposed atoms, at most 3 per residue, largest exposed surface first (ties: file order)   [default, decided 2026-12-09]
    exposed_all       every exposed atom
    sidechain_top3    the exposed side-chain atoms (not N, CA, C, O), at most 3 per residue, largest exposed surface first
    exposed_random3   3 of the exposed atoms per residue, chosen at random from a seed (the seed is shown and recorded)

The user can then change the flagged atoms by hand (the page lets them tick any atom), which is the most general rule. Nothing here judges a choice.
"""
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import structure  # noqa: E402

THRESHOLD = 1.0
PROBE = 1.4
K = 3
BACKBONE = ("N", "CA", "C", "O")
RULES = [
    dict(id="exposed_top3", label="exposed atoms, at most 3 per residue, largest surface first",
         text="Every atom whose surface area exposed to solvent is at least 1.0 Å² is a candidate; at most 3 per residue are flagged, those with the largest exposed surface first."),
    dict(id="exposed_all", label="all exposed atoms", text="Every atom whose exposed surface area is at least 1.0 Å² is flagged."),
    dict(id="sidechain_top3", label="exposed side-chain atoms, at most 3 per residue, largest surface first",
         text="As the first rule, but the backbone atoms N, CA, C and O are never flagged."),
    dict(id="exposed_random3", label="3 exposed atoms per residue chosen at random (seed shown)",
         text="Three of the exposed atoms of each residue are drawn at random from the seed you give; the same seed gives the same atoms."),
]
DEFAULT_RULE = RULES[0]["id"]


def _sasa(residues):
    """residues: [structure.Residue] of one chain -> {(residue index, atom name): SASA in A^2}."""
    import numpy as np
    from biotite.structure import AtomArray, sasa
    atoms = [(k, name, a) for k, r in enumerate(residues) for name, a in r.atoms.items()]
    arr = AtomArray(len(atoms))
    arr.coord = np.array([a[:3] for _, _, a in atoms], dtype=np.float32)
    arr.atom_name = np.array([n for _, n, _ in atoms])
    arr.res_name = np.array([residues[k].name for k, _, _ in atoms])
    arr.res_id = np.array([k + 1 for k, _, _ in atoms])
    arr.chain_id = np.array(["A"] * len(atoms))
    arr.element = np.array([a[3] for _, _, a in atoms])
    arr.hetero = np.zeros(len(atoms), dtype=bool)
    try:
        values, radii = sasa(arr, probe_radius=PROBE), "ProtOr (biotite default)"
    except Exception:  # an atom name the ProtOr table does not know (for example OXT): radii by element instead
        values, radii = sasa(arr, probe_radius=PROBE, vdw_radii="Single"), "by element (biotite 'Single'; an atom name was not in the ProtOr table)"
    return {(k, n): float(v) for (k, n, _), v in zip(atoms, values)}, radii


def _flag(rule, atoms, chain, label, seed):
    """atoms: [dict(name, sasa, backbone, exposed)] in file order -> list of the names flagged by the rule."""
    exposed = [a for a in atoms if a["exposed"]]
    by_surface = lambda xs: sorted(xs, key=lambda a: -a["sasa"])  # stable: ties keep the file order
    if rule == "exposed_all":
        chosen = exposed
    elif rule == "exposed_top3":
        chosen = by_surface(exposed)[:K]
    elif rule == "sidechain_top3":
        chosen = by_surface([a for a in exposed if not a["backbone"]])[:K]
    elif rule == "exposed_random3":
        chosen = random.Random(f"{seed}:{chain}:{label}").sample(exposed, min(K, len(exposed)))
    else:
        raise structure.StructureError(f"unknown rule {rule!r}; the rules are {', '.join(r['id'] for r in RULES)}")
    names = {a["name"] for a in chosen}
    return [a["name"] for a in atoms if a["name"] in names]  # file order


def hotspot_atoms(chains, targets, residues, rule=DEFAULT_RULE, seed=1):
    """chains: structure.read_structure(upload); targets: [(chain, 'first-last')] the chosen target; residues: [(chain, 'number or first-last')] the hotspot residues.
    Returns dict(rule, seed, threshold, probe, radii, residues=[dict(chain, label, name, atoms=[dict(name, sasa, backbone, exposed, flagged)], n_exposed, ca=[x, y, z],
    side_chain_in_file, side_chain_expected)]). Only the atoms that are in the file can be offered; the SASA of a residue with a cut-off side chain is computed from the atoms that are there."""
    target_res, sasa_by = {}, {}
    radii_used = set()
    for c, rng in targets:
        target_res[c] = structure.select(chains, c, rng)
        values, radii = _sasa(target_res[c])
        sasa_by[c] = values
        radii_used.add(radii)
    out = []
    for c, rng in residues:
        if c not in target_res:
            raise structure.StructureError(f"hotspot on chain {c!r}, which is not one of the target chains ({', '.join(target_res)})")
        want = structure.select({c: chains[c]}, c, rng)  # the residues named, standard amino acids with a full backbone
        for r in want:
            k = next((i for i, t in enumerate(target_res[c]) if t is r), None)
            if k is None:
                raise structure.StructureError(f"hotspot residue {r.label} of chain {c} is not in the selected target residues")
            atoms = [dict(name=n, sasa=round(sasa_by[c][(k, n)], 2), backbone=n in BACKBONE, exposed=sasa_by[c][(k, n)] >= THRESHOLD) for n in r.atoms]
            flagged = set(_flag(rule, atoms, c, r.label, seed))
            for a in atoms:
                a["flagged"] = a["name"] in flagged
            expected = [a for a in structure.PARENT_ATOMS.get(r.name, []) if a not in BACKBONE and a != "OXT"]   # the side-chain atoms of this standard residue
            out.append(dict(chain=c, label=r.label, name=r.name, atoms=atoms, n_exposed=sum(a["exposed"] for a in atoms), ca=[round(x, 3) for x in r.atoms["CA"][:3]],
                            side_chain_in_file=sum(a in r.atoms for a in expected), side_chain_expected=len(expected)))   # fewer in the file than expected: the side chain is cut off there
    return dict(rule=rule, seed=seed, threshold=THRESHOLD, probe=PROBE, radii="; ".join(sorted(radii_used)), residues=out)
