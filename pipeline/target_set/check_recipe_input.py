"""Check an input built with the recommended recipe against the shipped benchmark input it was built from.
See docs/logbook/2026-12-08_target-set-plan.md ("Construction of the recipe input").

Usage (python of the RFD4 environment, PYTHONNOUSERSITE=1 and -I):
    python check_recipe_input.py SHIPPED.cif.zst BUILT.cif [--target-chain B]     # several chains: --target-chain B,C,D

Reads both files with the model's own parser and prints what differs. Then runs the model's own step that computes the internal
coordinates (materialize_internal_coords) twice on the built input and checks that the group is only moved as a rigid body:
all pairwise distances inside the group unchanged, group centred on the origin, a proper rotation (determinant +1), and a different
rotation each time. Nothing is written. The exit code is 1 if a check fails.
"""
import argparse, hashlib, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
from atomworks.io import parse
from atomworks.ml.conditions import C_CRD, C_SEQ, C_IDX
from rfproteina.utils.parse_presets import ANNOTATED_CIF
from rfproteina.conditions import C_CRDGRP, C_HOT, C_HB, C_INTCRD
from rfproteina.transforms.utils.conditioning_utils import materialize_internal_coords

ap = argparse.ArgumentParser()
ap.add_argument("shipped"); ap.add_argument("built"); ap.add_argument("--target-chain", default="B", help="chain id of the target; several chains as a comma-separated list, e.g. B,C,D")
a = ap.parse_args()
def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()
print("shipped", a.shipped, sha(a.shipped)[:16]); print("built  ", a.built, sha(a.built)[:16])
load = lambda p: parse(p, config=ANNOTATED_CIF)["assemblies"]["1"][0]
S, B = load(a.shipped), load(a.built)
fails = []
def check(name, ok, detail=""):
    print(("ok    " if ok else "FAIL  ") + name + (("  " + detail) if detail else ""))
    if not ok: fails.append(name)

key = lambda aa: [(str(c), int(r), str(n)) for c, r, n in zip(aa.chain_id, aa.res_id, aa.atom_name)]
check("same atoms in the same order", key(S) == key(B), f"{len(S)} atoms")
check("file coordinates unchanged", np.allclose(S.coord, B.coord, equal_nan=True))
tgt = lambda aa: np.isin(aa.chain_id, a.target_chain.split(","))
bb = lambda aa: tgt(aa) & np.isin(aa.atom_name, ["N", "CA", "C", "O"])
crd = lambda aa: np.isfinite(C_CRD.annotation(aa, default="generate")).all(axis=1)
grp = lambda aa: np.asarray(C_CRDGRP.annotation(aa, default="generate"))
check("shipped: absolute coordinates on exactly the target backbone atoms, group 0", crd(S).sum() == bb(S).sum() and (crd(S) == bb(S)).all() and (grp(S)[crd(S)] == 0).all(), f"{int(crd(S).sum())} atoms")
check("built: no atom with an absolute coordinate condition left", crd(B).sum() == 0)
check("built: coordinate group 1 on exactly the target backbone atoms", (grp(B) == 1).sum() == bb(B).sum() and (grp(B) == 1)[bb(B)].all(), f"{int((grp(B) == 1).sum())} atoms = 4 x {int(bb(B).sum() // 4)} residues")
check("built: no atom in group 0, other groups", set(np.unique(grp(B)).tolist()) <= {-1, 1}, str({int(k): int(v) for k, v in zip(*np.unique(grp(B), return_counts=True))}))
seq = lambda aa: [str(x) for x in C_SEQ.annotation(aa, default="generate")]
check("sequence conditioning identical", seq(S) == seq(B))
hot = lambda aa: np.asarray(C_HOT.annotation(aa, default="generate")).astype(bool)
check("hotspot atoms identical", (hot(S) == hot(B)).all(), str([(c, r, n) for (c, r, n), h in zip(key(B), hot(B)) if h]))
check("index conditioning identical", [str(x) for x in C_IDX.annotation(S, default="generate")] == [str(x) for x in C_IDX.annotation(B, default="generate")])
check("hydrogen-bond conditioning identical", (np.asarray(C_HB.annotation(S, default="generate")) == np.asarray(C_HB.annotation(B, default="generate"))).all())
check("built: internal coordinate targets not yet stored (made at input preparation)", not np.isfinite(np.asarray(C_INTCRD.annotation(B, default="generate"))).any())

m = grp(B) == 1
orig = B.coord[m].copy()
rots = []
for trial in (1, 2):
    X = materialize_internal_coords(B.copy())
    P = np.asarray(C_INTCRD.annotation(X, default="generate"))
    check(f"trial {trial}: internal coordinates stored for exactly the group atoms", np.isfinite(P[m]).all() and not np.isfinite(P[~m]).any())
    Q = P[m]; c = orig - orig.mean(0)
    d = lambda Y: np.linalg.norm(Y[:, None] - Y[None], axis=-1)
    check(f"trial {trial}: all pairwise distances inside the group unchanged", np.abs(d(Q) - d(orig)).max() < 1e-3, f"max change {np.abs(d(Q) - d(orig)).max():.2e} A over {len(Q)} atoms")
    check(f"trial {trial}: group centred on the origin", np.abs(Q.mean(0)).max() < 1e-3, f"mean {np.round(Q.mean(0), 5).tolist()}")
    U, _, Vt = np.linalg.svd(c.T @ Q); R = (U @ Vt).T
    rmsd = float(np.sqrt(((c @ R.T - Q) ** 2).sum(1).mean()))
    check(f"trial {trial}: it is a proper rotation of the centred group (determinant +1, no reflection)", abs(np.linalg.det(R) - 1) < 1e-4 and rmsd < 1e-3, f"fit RMSD {rmsd:.2e} A, rotation angle {np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))):.1f} degrees")
    rots.append(R)
check("the two trials used different rotations", np.abs(rots[0] - rots[1]).max() > 1e-3)
print("RESULT:", "all checks passed" if not fails else f"{len(fails)} check(s) FAILED: {fails}")
sys.exit(1 if fails else 0)
