"""Which 3 atoms of a hotspot residue? Compare ways of picking at most k=3 of the EXPOSED atoms (atom SASA >= 1.0 A^2, probe 1.4 A, as in
RFD4's own hotspot sampler) with what is known about the residue. Descriptive; nothing is chosen or tested here.

mode bench <ppi_all_atom folder>: for every residue that carries a hotspot flag in the 24 shipped RFD4 PPI inputs, the atoms the authors flagged (F)
   against the picks of each rule. Reported: precision = picked atoms that the authors flagged / picked atoms; recall = flagged AND exposed atoms
   that were picked / flagged AND exposed atoms. Random picking is computed exactly (not simulated): an exposed atom is picked with probability k / n_exposed.
mode pdl1 <5O45.cif>: PD-L1 residues 56, 115, 123 (author numbering) against the real peptide (chain B): a pick is 'right' if the atom is within 4.5 A of the peptide.

Rules: all (every exposed atom), top3 (3 exposed atoms with the largest SASA, ties by atom order), random3 (3 exposed atoms at random),
sc_top3 (top3 among the exposed side-chain atoms only), sc_random3, tip3 (the 3 exposed atoms farthest from CA).
"""
import sys, glob, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
from biotite.structure import sasa

BB = {"N", "CA", "C", "O"}
THR, K = 1.0, 3


def picks(names, s, coord, exposed):
    """dict rule -> (list of picked indices, list of probabilities) over the residue's atoms; random rules return inclusion probabilities instead of picks"""
    idx = np.where(exposed)[0]
    sc = np.array([i for i in idx if names[i] not in BB], int)
    ca = coord[list(names).index("CA")] if "CA" in names else coord.mean(0)
    order = lambda ii: sorted(ii, key=lambda i: (-s[i], i))
    out = {"all": ({int(i): 1.0 for i in idx})}
    out["top3"] = {int(i): 1.0 for i in order(idx)[:K]}
    out["random3"] = {int(i): min(K, len(idx)) / len(idx) for i in idx} if len(idx) else {}
    out["sc_top3"] = {int(i): 1.0 for i in order(sc)[:K]}
    out["sc_random3"] = {int(i): min(K, len(sc)) / len(sc) for i in sc} if len(sc) else {}
    far = sorted(idx, key=lambda i: (-np.linalg.norm(coord[i] - ca), i))[:K]
    out["tip3"] = {int(i): 1.0 for i in far}
    return out


RULES = ["all", "top3", "random3", "sc_top3", "sc_random3", "tip3"]


def report(rows, title, truth_name):
    """rows: list of (picks dict rule -> {atom: prob}, truth set of atom indices (exposed ones))"""
    print(f"\n{title}: {len(rows)} residues")
    print(f"{'rule':<11}{'picked atoms':>13}{'of them ' + truth_name:>22}{'precision':>11}{'recall':>8}")
    for r in RULES:
        npick = sum(sum(p[r].values()) for p, t in rows)
        hit = sum(sum(pr for a, pr in p[r].items() if a in t) for p, t in rows)
        tru = sum(len(t) for p, t in rows)
        print(f"{r:<11}{npick:>13.1f}{hit:>22.1f}{hit / npick:>11.2f}{hit / tru:>8.2f}")


if sys.argv[1] == "pdl1":
    from biotite.structure.io import pdbx
    a = pdbx.get_structure(pdbx.CIFFile.read(sys.argv[2]), model=1, use_author_fields=True)
    a = a[a.element != "H"]
    A = a[(a.chain_id == "A") & ~a.hetero]
    pep = a[(a.chain_id == "B") & ~a.hetero]
    s_all = sasa(A, probe_radius=1.4)
    rows = []
    for num in (56, 115, 123):
        m = np.where(A.res_id == num)[0]
        names, s, coord = list(A.atom_name[m]), s_all[m], A.coord[m]
        exp = s >= THR
        near = {i for i, c in enumerate(coord) if np.linalg.norm(pep.coord - c, axis=1).min() <= 4.5}
        p = picks(names, s, coord, exp)
        print(f"{A.res_name[m][0]}{num}: exposed atoms by SASA: " + ", ".join(f"{names[i]} {s[i]:.1f}" + ("*" if i in near else "") for i in np.argsort(-s) if exp[i]) + "   (* = within 4.5 A of the peptide)")
        rows.append((p, {i for i in near if exp[i]}))
    report(rows, "PD-L1 5O45, residues 56, 115, 123", "touching peptide")
else:
    from atomworks.io import parse
    from rfproteina.utils.parse_presets import ANNOTATED_CIF
    from rfproteina.conditions import C_HOT
    rows = []
    for f in sorted(glob.glob(os.path.join(sys.argv[2], "*.cif.zst"))):
        aa = parse(f, config=ANNOTATED_CIF)["assemblies"]["1"][0]
        hot = np.asarray(C_HOT.annotation(aa, default="generate")).astype(bool)
        if not hot.any():
            continue
        ok = np.isfinite(aa.coord).all(axis=1) & ~np.isin(aa.element, ["H", "D"])
        for ch in np.unique(aa.chain_id[hot]):
            sel = ok & (aa.chain_id == ch)
            s_all = np.full(len(aa), np.nan); s_all[sel] = sasa(aa[sel], probe_radius=1.4)
            for r in np.unique(aa.res_id[hot & (aa.chain_id == ch)]):
                m = np.where(sel & (aa.chain_id == ch) & (aa.res_id == r))[0]
                names, s, coord = list(aa.atom_name[m]), s_all[m], aa.coord[m]
                exp = s >= THR
                if exp.sum() == 0:
                    continue
                flagged = {i for i in range(len(m)) if hot[m[i]] and exp[i]}
                rows.append((picks(names, s, coord, exp), flagged))
    report(rows, "24 shipped inputs, residues with a flag and at least one exposed atom", "flagged by authors")
    n_exp = [len(p["all"]) for p, t in rows]
    print(f"exposed atoms per residue: mean {np.mean(n_exp):.1f}; residues with at most 3 exposed atoms (all rules then equal 'all'): {sum(n <= K for n in n_exp)} of {len(rows)}")
