"""Compare predicted binder-target complexes with the reference (crystal) complexes: is the binder folded right, is it placed right?

Usage (python with biopython + numpy, e.g. the ESMFold2 client environment; PYTHONNOUSERSITE=1):
    python compare_structures.py --target A  ref1.cif pred1.(pdb|cif)  ref2.cif pred2.(pdb|cif) ...

Arguments after the options are pairs: reference file, predicted file. In the reference, --target names the target chain and the
other chain is the binder. In the predicted file the first chain is the target and the second the binder (true for the files written
by af2_check.py --save-dir and esmfold2_check.py --save-dir). Residues are matched by position (same sequence, same resolved
residues); a length mismatch stops the script.

Per pair, all on C-alpha atoms:
  target_rmsd    target after superposing the predicted target on the reference target        (is the antigen right?)
  binder_fold    binder after superposing the predicted binder on the reference binder alone  (is the nanobody folded right?)
  binder_placed  binder after superposing on the TARGET only                                  (is it in the right place on the antigen?)
  fnat           fraction of the reference target-binder residue pairs (C-alpha distance below 8 A) that are also below 8 A
                 in the prediction                                                            (is the interface the right one?)
  n_contacts     number of such reference pairs
"""
import argparse, gzip, io, json, os
import numpy as np
from Bio.PDB import MMCIFParser, PDBParser, PPBuilder

ap = argparse.ArgumentParser()
ap.add_argument("pairs", nargs="+", help="ref1 pred1 ref2 pred2 ...")
ap.add_argument("--target", default="A", help="target chain id in the reference files (the other chain is the binder)")
ap.add_argument("--contact", type=float, default=8.0, help="C-alpha distance (A) that defines a contact")
ap.add_argument("--out", default=None)
args = ap.parse_args()
assert len(args.pairs) % 2 == 0, "give pairs: reference predicted"


def structure(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as fh:
        text = fh.read()
    parser = PDBParser(QUIET=True) if path.endswith((".pdb", ".pdb.gz")) else MMCIFParser(QUIET=True)
    return parser.get_structure("s", io.StringIO(text))[0]


def ca(chain):
    return np.array([r["CA"].coord for pp in PPBuilder().build_peptides(chain) for r in pp if "CA" in r])


def fit(mobile, fixed):
    """rotation and translation (Kabsch) that place `mobile` on `fixed`; returns a function applying them"""
    mm, mf = mobile.mean(0), fixed.mean(0)
    u, _, vt = np.linalg.svd((mobile - mm).T @ (fixed - mf))
    rot = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    return lambda x: (x - mm) @ rot + mf


def rmsd(a, b):
    return float(np.sqrt(((a - b) ** 2).sum(-1).mean()))


rows = []
for ref_path, pred_path in zip(args.pairs[::2], args.pairs[1::2]):
    ref, pred = structure(ref_path), structure(pred_path)
    rchains = {c.id: c for c in ref}
    rb_id = [i for i in rchains if i != args.target][0]
    rt, rb = ca(rchains[args.target]), ca(rchains[rb_id])
    pchains = list(pred)
    pt, pb = ca(pchains[0]), ca(pchains[1])
    assert len(rt) == len(pt) and len(rb) == len(pb), f"{pred_path}: lengths ref {len(rt)}/{len(rb)} vs pred {len(pt)}/{len(pb)}"
    f_t = fit(pt, rt)
    d_ref = np.linalg.norm(rt[:, None] - rb[None], axis=-1) < args.contact
    d_pred = np.linalg.norm(pt[:, None] - pb[None], axis=-1) < args.contact
    row = dict(entry=os.path.basename(ref_path).split(".")[0], target_rmsd=round(rmsd(f_t(pt), rt), 2),
               binder_fold=round(rmsd(fit(pb, rb)(pb), rb), 2), binder_placed=round(rmsd(f_t(pb), rb), 2),
               fnat=round(float((d_ref & d_pred).sum() / max(d_ref.sum(), 1)), 2), n_contacts=int(d_ref.sum()),
               target_len=len(rt), binder_len=len(rb))
    rows.append(row)
    print(json.dumps(row), flush=True)
if args.out:
    json.dump(rows, open(args.out, "w"), indent=1)
