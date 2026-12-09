"""How many atoms of a chosen hotspot residue are 'exposed' (atom SASA >= 1.0 A^2, probe 1.4 A, same call as RFD4's
src/rfproteina/transforms/hotspot_sampling.py), split backbone / side chain?
mode pdl1: PD-L1 5O45 chain A residues 56,115,123 (author numbering): exposed atoms vs atoms within 4.5 A of peptide chain B.
mode bench: the 24 shipped RFD4 PPI inputs (ppi_all_atom): for the residues that carry a hotspot flag, exposed atoms vs flagged atoms."""
import sys, glob, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
from biotite.structure import sasa
BB = {"N", "CA", "C", "O"}
THR = 1.0

def split(names, mask):
    n = np.asarray(names)[mask]
    return int(sum(x in BB for x in n)), int(sum(x not in BB for x in n))

if sys.argv[1] == "pdl1":
    from biotite.structure.io import pdbx
    a = pdbx.get_structure(pdbx.CIFFile.read(sys.argv[2]), model=1, use_author_fields=True)
    a = a[a.element != "H"]
    A = a[(a.chain_id == "A") & ~a.hetero]
    pep = a[(a.chain_id == "B") & ~a.hetero]
    s = sasa(A, probe_radius=1.4)
    for num in (56, 115, 123):
        m = A.res_id == num
        exp = m & (s >= THR)
        near = np.array([np.linalg.norm(pep.coord - c, axis=1).min() <= 4.5 for c in A.coord])
        print(f"{A.res_name[m][0]}{num}: heavy atoms {m.sum()} | exposed (bb,sc) {split(A.atom_name, exp)} "
              f"| within 4.5 A of peptide (bb,sc) {split(A.atom_name, m & near)} "
              f"| exposed AND within 4.5 (bb,sc) {split(A.atom_name, exp & near)} | exposed atoms: {','.join(A.atom_name[exp])}")
else:
    from atomworks.io import parse
    from rfproteina.utils.parse_presets import ANNOTATED_CIF
    from rfproteina.conditions import C_HOT
    tot = dict(res=0, flagged=0, flagged_exposed=0, exp_bb=0, exp_sc=0, flagged_bb=0, flagged_sc=0)
    print("target\tchain:res(name)\tflagged_atoms\tflagged_exposed\texposed_bb\texposed_sc")
    for f in sorted(glob.glob(os.path.join(sys.argv[2], "*.cif.zst"))):
        aa = parse(f, config=ANNOTATED_CIF)["assemblies"]["1"][0]
        hot = np.asarray(C_HOT.annotation(aa, default="generate")).astype(bool)
        if not hot.any():
            continue
        ok = np.isfinite(aa.coord).all(axis=1) & ~np.isin(aa.element, ["H", "D"])
        for ch in np.unique(aa.chain_id[hot]):
            sel = ok & (aa.chain_id == ch)
            s = np.full(len(aa), np.nan); s[sel] = sasa(aa[sel], probe_radius=1.4)
            for r in np.unique(aa.res_id[hot & (aa.chain_id == ch)]):
                m = sel & (aa.chain_id == ch) & (aa.res_id == r)
                fl = hot & m; ex = m & (s >= THR)
                eb, es = split(aa.atom_name, ex); fb, fs = split(aa.atom_name, fl)
                tot["res"] += 1; tot["flagged"] += int(fl.sum()); tot["flagged_exposed"] += int((fl & ex).sum())
                tot["exp_bb"] += eb; tot["exp_sc"] += es; tot["flagged_bb"] += fb; tot["flagged_sc"] += fs
                print(f"{os.path.basename(f)[:-8]}\t{ch}:{r}({aa.res_name[m][0]})\t{int(fl.sum())}\t{int((fl & ex).sum())}\t{eb}\t{es}")
    print("TOTAL", tot)
