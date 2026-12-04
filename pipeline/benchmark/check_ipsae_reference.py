"""Compare ipsae.py of this folder with the reference script of Dunbrack's lab (https://github.com/DunbrackLab/IPSAE, MIT licence).

Usage (python with numpy and biopython; run with -I and PYTHONNOUSERSITE=1):
    python check_ipsae_reference.py --run-dir runs/esmfold2_pilot --reference /path/to/ipsae.py --work-dir /path/to/new_empty_folder

For the first designs of a run (written by run_esmfold2.py) that have ONE target chain, the saved PAE matrix and complex are converted
to the inputs of the reference script (JSON with "pae" and "plddt", and a PDB file), the reference script is run with PAE cutoff 10 and
distance cutoff 10, and its values (ipSAE with d0res, ipSAE_d0chn, ipSAE_d0dom; both directions and the "max" row) are compared with
ipsae.ipsae_target_binder. The reference script is downloaded code: read it before running (it imports only sys, os, math, json, numpy).
Designs with several target chains are skipped: the reference scores chain pairs, ipsae.py scores the target as one block.
The reference prints 6 decimals, so differences up to 5e-7 are rounding.
"""
import argparse, gzip, io, json, os, subprocess, sys
import numpy as np
from Bio.PDB import MMCIFParser, PDBIO

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ipsae

ap = argparse.ArgumentParser()
ap.add_argument("--run-dir", required=True)
ap.add_argument("--reference", required=True, help="path of the reference ipsae.py")
ap.add_argument("--work-dir", required=True, help="new folder for the converted inputs and the reference outputs")
ap.add_argument("--n", type=int, default=3)
args = ap.parse_args()
os.makedirs(args.work_dir, exist_ok=False)

rows = [json.loads(l) for l in open(os.path.join(args.run_dir, "results.jsonl"))]
picked = [r for r in rows if "error" not in r and r["n_target_chains"] == 1][: args.n]
worst = 0.0
for i, r in enumerate(picked):
    name = f"case{i}"
    a = np.load(os.path.join(args.run_dir, "arrays", r["design"] + ".npz"))
    pae = a["pae"].astype(float)
    s = MMCIFParser(QUIET=True).get_structure("p", io.StringIO(gzip.open(os.path.join(args.run_dir, "structures", r["design"] + ".cif.gz"), "rt").read()))
    pio = PDBIO()
    pio.set_structure(s)
    pio.save(os.path.join(args.work_dir, name + ".pdb"))
    json.dump({"pae": pae.tolist(), "plddt": (a["plddt"].astype(float) * 100).tolist()}, open(os.path.join(args.work_dir, name + ".json"), "w"))
    subprocess.run([sys.executable, "-I", os.path.abspath(args.reference), name + ".json", name + ".pdb", "10", "10"], cwd=args.work_dir, check=True, capture_output=True)
    lines = [l.split() for l in open(os.path.join(args.work_dir, name + "_10_10.txt")).read().splitlines() if l.strip() and not l.startswith("Chn1")]
    ref = {(l[0], l[1], l[4]): (float(l[5]), float(l[6]), float(l[7])) for l in lines}  # (ipSAE d0res, d0chn, d0dom); chain A = target, B = binder
    mine = ipsae.ipsae_target_binder(pae, int(r["target_len"]), 10.0)
    diffs = []
    for tag, key in (("tb", ("A", "B", "asym")), ("bt", ("B", "A", "asym"))):
        diffs.append(max(abs(x - y) for x, y in zip((mine[f"ipsae_d0res_{tag}"], mine[f"ipsae_d0chn_{tag}"], mine[f"ipsae_d0dom_{tag}"]), ref[key])))
    diffs.append(max(abs(x - y) for x, y in zip((mine["ipsae_d0res_max"], mine["ipsae_d0chn_max"], mine["ipsae_d0dom_max"]), ref[("A", "B", "max")])))
    worst = max(worst, max(diffs))
    print(f"{name} ({r['design'][:30]}, {pae.shape[0]} tokens): max |difference| target->binder {diffs[0]:.1e}, binder->target {diffs[1]:.1e}, max row {diffs[2]:.1e}")
print(f"largest difference: {worst:.1e}")
