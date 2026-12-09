"""For each shipped RFD4 PPI benchmark input: which atoms of which target residues are flagged as hotspots (backbone N,CA,C,O versus side chain)."""
import glob, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
from atomworks.io import parse
from rfproteina.utils.parse_presets import ANNOTATED_CIF
from rfproteina.conditions import C_HOT
BB = {"N", "CA", "C", "O"}
root = sys.argv[1]
tot = dict(res=0, atoms=0, bb=0, sc=0, res_bb_only=0, res_sc_only=0, res_mixed=0)
rows = []
for f in sorted(glob.glob(os.path.join(root, "*.cif.zst"))):
    aa = parse(f, config=ANNOTATED_CIF)["assemblies"]["1"][0]
    hot = np.asarray(C_HOT.annotation(aa, default="generate")).astype(bool)
    per = {}
    for c, r, n, a in zip(aa.chain_id[hot], aa.res_id[hot], aa.res_name[hot], aa.atom_name[hot]):
        per.setdefault((str(c), int(r), str(n)), []).append(str(a))
    nb = sum(a in BB for v in per.values() for a in v); ns = sum(a not in BB for v in per.values() for a in v)
    kinds = [("bb" if all(a in BB for a in v) else "sc" if not any(a in BB for a in v) else "mixed") for v in per.values()]
    rows.append((os.path.basename(f).replace(".cif.zst", ""), len(per), int(hot.sum()), nb, ns, kinds.count("bb"), kinds.count("sc"), kinds.count("mixed")))
    tot["res"] += len(per); tot["atoms"] += int(hot.sum()); tot["bb"] += nb; tot["sc"] += ns
    tot["res_bb_only"] += kinds.count("bb"); tot["res_sc_only"] += kinds.count("sc"); tot["res_mixed"] += kinds.count("mixed")
print("target\thotspot_residues\thotspot_atoms\tbackbone_atoms\tsidechain_atoms\tres_backbone_only\tres_sidechain_only\tres_mixed")
for r in rows: print("\t".join(map(str, r)))
print("TOTAL", tot)
