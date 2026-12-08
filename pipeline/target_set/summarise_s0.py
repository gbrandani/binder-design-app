"""Tabulate the S0 pilot of the target-set plan from the raw run folders (docs/logbook/2026-12-08_target-set-plan.md, amendment 1).

Usage (python of the RFD4 environment, PYTHONNOUSERSITE=1 and -I):
    python summarise_s0.py <s0_runs_dir> <manifest.tsv> <out_dir>

Writes <out_dir>/s0_designs.tsv (one row per call) and <out_dir>/s0_pairs.tsv (recipe against absolute, same target and seed).
Per design, from the files only (no predictor, no network): status and exit code, time and GPU memory (from pipeline/summarise_runs.py),
binder length and sequence, and three checks of the output against the input:
  target_bb_rmsd_raw / _aligned: C-alpha, N, C, O of the target as written in the design against the shipped input, without and with a
      rigid superposition (the shape given as internal coordinates should come back unchanged, the placement need not);
  hotspots: for each hotspot atom of the input the distance to the nearest binder atom; counts within 4.5 A (the training definition of a
      hotspot) and the largest distance;
  contacts: number of target heavy atoms within 4.5 A of any binder heavy atom, and the smallest binder-target distance.
Pairs: same target and seed, recipe against absolute: binder sequence identity (same length only) and binder C-alpha RMSD after
superposing the target backbone.
"""
import csv, os, subprocess, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
from atomworks.io import parse
from rfproteina.utils.parse_presets import ANNOTATED_CIF
from rfproteina.conditions import C_HOT

runs_dir, manifest, out_dir = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(out_dir, exist_ok=True)
three = dict(ALA="A", ARG="R", ASN="N", ASP="D", CYS="C", GLN="Q", GLU="E", GLY="G", HIS="H", ILE="I", LEU="L", LYS="K", MET="M", PHE="F",
             PRO="P", SER="S", THR="T", TRP="W", TYR="Y", VAL="V")
def kabsch(P, Q):  # rotation and translation that move P onto Q
    pc, qc = P.mean(0), Q.mean(0); U, _, Vt = np.linalg.svd((P - pc).T @ (Q - qc)); d = np.sign(np.linalg.det(U @ Vt))
    R = U @ np.diag([1, 1, d]) @ Vt; return lambda X: (X - pc) @ R + qc
rmsd = lambda A, B: float(np.sqrt(((A - B) ** 2).sum(1).mean()))
BB = ["N", "CA", "C", "O"]

# time and memory from the logs (summarise_runs.py of the pipeline)
tab = subprocess.run(["python3", "-I", os.path.join(HERE, "..", "summarise_runs.py"), runs_dir], capture_output=True, text=True, check=True).stdout.splitlines()
hdr = tab[0].split("\t"); logs = {}
for line in tab[1:]:
    r = dict(zip(hdr, line.split("\t"))); logs[os.path.basename(r["run"].rstrip("/"))] = r

shipped_cache = {}
def shipped(path):
    if path not in shipped_cache:
        aa = parse(path, config=ANNOTATED_CIF)["assemblies"]["1"][0]; shipped_cache[path] = aa
    return shipped_cache[path]

rows, designs = [], {}
with open(manifest) as fh:
    manifest_rows = list(csv.DictReader(fh, delimiter="\t"))
for m in manifest_rows:
    run = os.path.basename(m["run_name"]); R = os.path.join(runs_dir, run)
    L = logs.get(run, {}); done = "no DONE file"
    if os.path.exists(os.path.join(R, "DONE")):
        with open(os.path.join(R, "DONE")) as fh:
            done = fh.read().strip()
    row = dict(run=run, target=m["target"], variant=m["variant"], seed=m["seed"], done=done, exit_status=L.get("exit_status", ""), wall_s=L.get("wall_s", ""),
               sampling_s=L.get("sampling_progress_s", ""), gpu_peak_MiB=L.get("gpu_peak_MiB", ""), total_tokens=L.get("total_tokens", ""))
    cifs = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(R, "out")) for f in fs if f.endswith("_generated.cif")]
    row["status"] = "design written" if cifs else "no design"
    if cifs:
        aa = parse(cifs[0], config=ANNOTATED_CIF)["assemblies"]["1"][0]; inp = shipped(m["input"] if m["variant"] == "absolute" else m["input"])
        binder = aa[aa.chain_id == "A"]; ca = binder[binder.atom_name == "CA"]
        seq = "".join(three.get(str(n), "X") for n in ca.res_name)
        tgt_chains = [c for c in dict.fromkeys(aa.chain_id.tolist()) if c != "A"]
        key = lambda x: [(str(c), int(r), str(n)) for c, r, n in zip(x.chain_id, x.res_id, x.atom_name)]
        ti = inp[np.isin(inp.chain_id, tgt_chains) & np.isin(inp.atom_name, BB)]; to = aa[np.isin(aa.chain_id, tgt_chains) & np.isin(aa.atom_name, BB)]
        ki = {k: i for i, k in enumerate(key(ti))}; ko = key(to)
        idx_o = [i for i, k in enumerate(ko) if k in ki]; idx_i = [ki[ko[i]] for i in idx_o]
        P, Q = to.coord[idx_o], ti.coord[idx_i]
        row.update(binder_len=len(ca), binder_seq=seq, target_bb_atoms=len(idx_o), target_bb_rmsd_raw=round(rmsd(P, Q), 3), target_bb_rmsd_aligned=round(rmsd(kabsch(P, Q)(P), Q), 3))
        tgt = aa[np.isin(aa.chain_id, tgt_chains) & (aa.element != "H")]; bh = binder[binder.element != "H"]
        D = np.linalg.norm(tgt.coord[:, None] - bh.coord[None], axis=-1)
        hot = np.asarray(C_HOT.annotation(aa, default="generate")).astype(bool) & np.isin(aa.chain_id, tgt_chains)
        hd = np.linalg.norm(aa.coord[hot][:, None] - bh.coord[None], axis=-1).min(1) if hot.any() else np.array([])
        row.update(contact_target_atoms_4p5=int((D.min(1) <= 4.5).sum()), min_binder_target_dist=round(float(D.min()), 2), n_hotspot_atoms=int(hot.sum()),
                   hotspot_within_4p5=int((hd <= 4.5).sum()), hotspot_dist_median=round(float(np.median(hd)), 2) if len(hd) else "", hotspot_dist_max=round(float(hd.max()), 2) if len(hd) else "")
        designs[(m["target"], m["variant"], m["seed"])] = (seq, ca.coord, to.coord[idx_o], [ko[i] for i in idx_o])
    rows.append(row)
cols = ["run", "target", "variant", "seed", "status", "done", "exit_status", "wall_s", "sampling_s", "gpu_peak_MiB", "total_tokens", "binder_len", "binder_seq",
        "target_bb_atoms", "target_bb_rmsd_raw", "target_bb_rmsd_aligned", "contact_target_atoms_4p5", "min_binder_target_dist", "n_hotspot_atoms", "hotspot_within_4p5",
        "hotspot_dist_median", "hotspot_dist_max"]
with open(os.path.join(out_dir, "s0_designs.tsv"), "w") as fh:
    w = csv.DictWriter(fh, cols, delimiter="\t", extrasaction="ignore", restval=""); w.writeheader(); w.writerows(rows)
pairs = []
for (t, v, s), (seq, ca, bbp, keys) in designs.items():
    if v != "recipe" or (t, "absolute", s) not in designs: continue
    seq2, ca2, bbp2, keys2 = designs[(t, "absolute", s)]
    p = dict(target=t, seed=s, binder_len_recipe=len(seq), binder_len_absolute=len(seq2))
    if len(seq) == len(seq2) and keys == keys2:
        f = kabsch(bbp, bbp2)
        p.update(seq_identity=round(sum(a == b for a, b in zip(seq, seq2)) / len(seq), 3), binder_ca_rmsd_after_target_superposition=round(rmsd(f(ca), ca2), 2))
    pairs.append(p)
with open(os.path.join(out_dir, "s0_pairs.tsv"), "w") as fh:
    w = csv.DictWriter(fh, ["target", "seed", "binder_len_recipe", "binder_len_absolute", "seq_identity", "binder_ca_rmsd_after_target_superposition"], delimiter="\t", restval=""); w.writeheader(); w.writerows(pairs)
print(len(rows), "calls,", sum(r["status"] == "design written" for r in rows), "designs,", len(pairs), "pairs")
