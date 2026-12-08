"""Failure profile F1 to F6 of designs, from the saved outputs of the two validators (plan: docs/logbook/2026-12-04_hotspot-and-failure-modes-plan.md, table of F1 to F6).

Usage (python of the ESMFold2 client environment: numpy and Biopython; PYTHONNOUSERSITE=1 and -I):
    python failure_profile.py <validation_dir> <out.tsv>
<validation_dir> holds manifest.tsv, input_pdbs/ (the designs), af2/ and esmfold2/ (results.jsonl, structures/, arrays/ of pipeline/benchmark/run_af2.py and run_esmfold2.py).

One row per design, columns prefixed af2_ and esm_. Every number is continuous; no threshold and no verdict is applied. Definitions:
  F1 plddt_binder      mean pLDDT of the binder residues (0 to 1) as reported by the runner.
  F2 binder_fold       C-alpha RMSD (A) of the predicted binder to the designed binder after superposing the binder on itself.
  F3 binder_placed     C-alpha RMSD (A) of the predicted binder to the designed binder after superposing the TARGET C-alpha atoms of prediction and design.
  F4 target_rmsd       C-alpha RMSD (A) of the predicted target to the designed target after superposing the target on itself (the same fit as in F3).
  F5 ipae_mean         mean of the two cross blocks of the PAE matrix (A), as the runners report it (recomputed from the saved matrix);
     ipae_min_pair     the smallest single entry of the two cross blocks (A); the preprint's own minimum interface PAE (from AF3) is not defined
                       precisely in the text we read, so this is our definition, noisy because it is one entry;
     ipsae_d0res_min, ipsae_d0chn_min, ipsae_d0dom_min   ipSAE (cutoff 10 A), the smaller of the two directions (pipeline/benchmark/ipsae.py);
     iptm             as reported by the runner.
  F6 epitope_recovery  fraction of the target residues that touch the binder in the DESIGN (any heavy atom within 4.5 A of any binder heavy atom) that
                       also touch the binder in the PREDICTION (same rule). Empty if the design has no such residue.
Residues are matched by order: the first B_length residues of a structure are the target (in the file order of the design), the rest the binder.
For AF2 the saved complex is read from structures/<id>.pdb.gz (target first, then binder), for ESMFold2 from structures/<id>.cif.gz.
"""
import csv, gzip, io, json, os, sys
import numpy as np
from Bio.PDB import MMCIFParser, PDBParser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "benchmark"))
import ipsae

vdir, out_path = sys.argv[1:3]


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
    bxyz = np.concatenate([heavy(r) for r in bres])
    out = set()
    for i, r in enumerate(tres):
        d = np.linalg.norm(heavy(r)[:, None] - bxyz[None], axis=-1)
        if (d <= cutoff).any():
            out.add(i)
    return out


def load_pred(path, kind):
    op = gzip.open(path, "rt")
    text = op.read()
    op.close()
    parser = PDBParser(QUIET=True) if kind == "pdb" else MMCIFParser(QUIET=True)
    return residues(parser.get_structure("p", io.StringIO(text))[0])


with open(os.path.join(vdir, "manifest.tsv")) as fh:
    manifest = list(csv.DictReader(fh, delimiter="\t"))


def read_results(tag):
    d = {}
    p = os.path.join(vdir, tag, "results.jsonl")
    if os.path.exists(p):
        with open(p) as fh:
            for line in fh:
                j = json.loads(line)
                d[j["design"]] = j
    return d


res = {"af2": read_results("af2"), "esm": read_results("esmfold2")}
rows = []
for m in manifest:
    name, nt, nb = m["binder_id"], int(m["B_length"]), int(m["A_length"])
    row = dict(design=name, target=m["target"], variant=m["variant"], seed=m["seed"], binder_len=nb, target_len=nt)
    ref = residues(PDBParser(QUIET=True).get_structure("d", os.path.join(vdir, "input_pdbs", m["pdb"]))[0])
    # design residues in the order target chains then binder, as the runners use them
    by_chain = {}
    for r in ref:
        by_chain.setdefault(r.get_parent().id, []).append(r)
    ref_t = [r for c in m["target_chains"].split(",") for r in by_chain[c]]
    ref_b = by_chain[m["binder_chain"]]
    assert len(ref_t) == nt and len(ref_b) == nb, (name, len(ref_t), nt, len(ref_b), nb)
    ca = lambda rs: np.array([r["CA"].coord for r in rs])
    d_contacts = contact_set(ref_t, ref_b)
    row["design_contact_residues"] = len(d_contacts)
    for tag, kind, sub in (("af2", "pdb", "af2"), ("esm", "cif", "esmfold2")):
        r = res[tag].get(name)
        pre = tag + "_"
        if r is None or "error" in r:
            row[pre + "status"] = "no result" if r is None else "error: " + r["error"][:80]
            continue
        row[pre + "status"] = "ok"
        pred = load_pred(os.path.join(vdir, sub, "structures", name + (".pdb.gz" if kind == "pdb" else ".cif.gz")), kind)
        assert len(pred) == nt + nb, (name, tag, len(pred), nt + nb)
        pt, pb = pred[:nt], pred[nt:]
        f = kabsch(ca(pt), ca(ref_t))
        row[pre + "plddt_binder"] = r["plddt_binder"]
        row[pre + "binder_fold"] = round(rmsd(kabsch(ca(pb), ca(ref_b))(ca(pb)), ca(ref_b)), 3)
        row[pre + "binder_placed"] = round(rmsd(f(ca(pb)), ca(ref_b)), 3)
        row[pre + "target_rmsd"] = round(rmsd(f(ca(pt)), ca(ref_t)), 3)
        a = np.load(os.path.join(vdir, sub, "arrays", name + ".npz"))
        pae = a["pae"].astype(float)
        cross = np.concatenate([pae[:nt, nt:].ravel(), pae[nt:, :nt].ravel()])
        row[pre + "ipae_mean"] = round(float((pae[:nt, nt:].mean() + pae[nt:, :nt].mean()) / 2), 3)
        row[pre + "ipae_min_pair"] = round(float(cross.min()), 3)
        ip = ipsae.ipsae_target_binder(pae, nt)
        for k in ("d0res", "d0chn", "d0dom"):
            row[pre + f"ipsae_{k}_min"] = round(ip[f"ipsae_{k}_min"], 4)
        row[pre + "iptm"] = r.get("iptm", r.get("i_ptm"))
        row[pre + "ptm"] = r.get("ptm")
        p_contacts = contact_set(pt, pb)
        row[pre + "pred_contact_residues"] = len(p_contacts)
        row[pre + "epitope_recovery"] = round(len(d_contacts & p_contacts) / len(d_contacts), 3) if d_contacts else ""
        row[pre + "sec"] = r.get("sec")
    rows.append(row)
cols = list(dict.fromkeys(k for r in rows for k in r))
if os.path.exists(out_path):
    sys.exit(f"{out_path} exists; not overwriting")
with open(out_path, "w") as fh:
    w = csv.DictWriter(fh, cols, delimiter="\t", restval="")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "designs,", sum(r.get("af2_status") == "ok" for r in rows), "with AF2,", sum(r.get("esm_status") == "ok" for r in rows), "with ESMFold2 ->", out_path)
