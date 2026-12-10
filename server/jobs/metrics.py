"""The ESMFold2 side of the 19 metrics of one design, from files (python of the ESMFold2 client environment: numpy and Biopython; PYTHONNOUSERSITE=1 and -I).

The definitions are those of pipeline/target_set/failure_profile.py (F1 to F6, same order of operations, same rounding); they are written out as functions here
so that one design can be scored without the S0 folder layout. server/tools/check_runner_equals_demo.py checks that for the 28 designs of the S0 pilot this
module gives exactly the numbers stored in data/demo. Every number is continuous; no threshold and no verdict is applied. See server/metrics.json for the
wording shown to users. Residues are matched by order: the target chains first (in the order given), then the binder.

PAE: as the benchmark runners did, the matrix is stored as 16-bit floats before it is used; scores are computed from the stored values.
"""
import gzip, io, os, sys
import numpy as np
from Bio.PDB import MMCIFParser, PDBParser

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline", "benchmark"))
import ipsae  # noqa: E402


def residues(model):
    return [r for c in model for r in c if r.id[0] == " " and "CA" in r]


def kabsch(mobile, fixed):
    mm, mf = mobile.mean(0), fixed.mean(0)
    u, _, vt = np.linalg.svd((mobile - mm).T @ (fixed - mf))
    rot = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    return lambda x: (x - mm) @ rot + mf


def rmsd(a, b):
    return float(np.sqrt(((a - b) ** 2).sum(-1).mean()))


def heavy(res):
    return np.array([a.coord for a in res if a.element != "H"])


def contact_set(tres, bres, cutoff=4.5):
    """indices of the target residues with any heavy atom within `cutoff` of any binder heavy atom"""
    bxyz = np.concatenate([heavy(r) for r in bres])
    out = set()
    for i, r in enumerate(tres):
        d = np.linalg.norm(heavy(r)[:, None] - bxyz[None], axis=-1)
        if (d <= cutoff).any():
            out.add(i)
    return out


def read_design(pdb_path, target_chains, binder_chain):
    """(target residues in the order of target_chains, binder residues) of the design PDB file written by convert_design.py"""
    ref = residues(PDBParser(QUIET=True).get_structure("d", pdb_path)[0])
    by_chain = {}
    for r in ref:
        by_chain.setdefault(r.get_parent().id, []).append(r)
    return [r for c in target_chains for r in by_chain[c]], by_chain[binder_chain]


def read_prediction(cif_gz_path):
    with gzip.open(cif_gz_path, "rt") as fh:
        return residues(MMCIFParser(QUIET=True).get_structure("p", io.StringIO(fh.read()))[0])


def structure_metrics(ref_t, ref_b, pred, pae):
    """ref_t, ref_b: residues of the design (target, binder); pred: residues of the predicted complex, target first then binder; pae: matrix in the same
    order (already rounded as stored). Returns the metrics that need the structures and the PAE, rounded as in failure_profile.py."""
    nt, nb = len(ref_t), len(ref_b)
    if len(pred) != nt + nb:
        raise ValueError(f"the predicted complex has {len(pred)} residues, the design {nt + nb}")
    pae = np.asarray(pae, float)
    if pae.shape != (nt + nb, nt + nb):
        raise ValueError(f"the PAE matrix has shape {pae.shape}, expected {(nt + nb, nt + nb)}")
    ca = lambda rs: np.array([r["CA"].coord for r in rs])
    pt, pb = pred[:nt], pred[nt:]
    d_contacts = contact_set(ref_t, ref_b)
    f = kabsch(ca(pt), ca(ref_t))
    out = dict(
        binder_fold_rmsd=round(rmsd(kabsch(ca(pb), ca(ref_b))(ca(pb)), ca(ref_b)), 3),
        binder_placement_rmsd=round(rmsd(f(ca(pb)), ca(ref_b)), 3),
        target_rmsd=round(rmsd(f(ca(pt)), ca(ref_t)), 3))
    cross = np.concatenate([pae[:nt, nt:].ravel(), pae[nt:, :nt].ravel()])
    out["ipae_mean"] = round(float((pae[:nt, nt:].mean() + pae[nt:, :nt].mean()) / 2), 3)
    out["ipae_min_pair"] = round(float(cross.min()), 3)
    ip = ipsae.ipsae_target_binder(pae, nt)
    for k in ("d0res", "d0chn", "d0dom"):
        out[f"ipsae_{k}"] = round(ip[f"ipsae_{k}_min"], 4)
    p_contacts = contact_set(pt, pb)
    out["contact_residues_designed"] = len(d_contacts)
    out["contact_residues_predicted"] = len(p_contacts)
    out["epitope_recovery"] = round(len(d_contacts & p_contacts) / len(d_contacts), 3) if d_contacts else None
    return out
