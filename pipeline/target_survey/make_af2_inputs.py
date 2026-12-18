#!/usr/bin/env python3
"""Turn the finished designs of the jobs of a service data folder into the inputs of pipeline/benchmark/run_af2.py (manifest.tsv + input_pdbs/).

    /home/brandani/anaconda3/envs/esm-env/bin/python -I make_af2_inputs.py --data-dir DIR/data --out-dir DIR/af2/inputs [--only-job JOB]

Reads jobs/<job>/job.json and jobs/<job>/designs/<design>/design.pdb (chain A = the binder, the other chains = the target as the design model wrote it); writes
<out-dir>/input_pdbs/<job>__<design>.pdb (a copy, protein atoms) and <out-dir>/manifest.tsv with the columns of run_af2.py. The manifest is rebuilt from scratch on every call
(the AF2 runner skips designs that are already in its results.jsonl). The job folders are only read. The target name and the condition come from the job title "<target> / <condition>".
"""
import argparse, csv, json, os, shutil, sys
import numpy as np
import biotite.structure as struc
import biotite.structure.io.pdb as pdbio

ONE = dict(ALA="A", ARG="R", ASN="N", ASP="D", CYS="C", GLN="Q", GLU="E", GLY="G", HIS="H", ILE="I", LEU="L", LYS="K", MET="M", PHE="F", PRO="P", SER="S", THR="T", TRP="W", TYR="Y", VAL="V")
COLS = ["binder_id", "pdb", "target_chains", "binder_chain", "target_seq", "binder_seq", "A_length", "B_length", "in_pilot", "in_shuffle_control", "target", "variant", "seed", "target_gap_count"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--only-job", default=None)
    ap.add_argument("--controls-dir", default=None, help="folder with manifest_rows.tsv (same columns as the manifest) and input_pdbs/: extra rows (e.g. known binders) appended to the manifest")
    a = ap.parse_args()
    jobs_dir = os.path.join(a.data_dir, "jobs")
    pdb_out = os.path.join(a.out_dir, "input_pdbs")
    os.makedirs(pdb_out, exist_ok=True)
    rows = []
    for job in sorted(os.listdir(jobs_dir)):
        if a.only_job and job != a.only_job:
            continue
        jf = os.path.join(jobs_dir, job, "job.json")
        if not os.path.exists(jf):
            continue
        j = json.load(open(jf))
        title = j.get("title") or ""
        target, _, cond = [x.strip() for x in title.partition(" / ")]
        for d in j.get("designs", []):
            src = os.path.join(jobs_dir, job, "designs", d["id"], "design.pdb")
            if not os.path.exists(src):
                continue
            at = pdbio.PDBFile.read(src).get_structure(model=1)
            at = at[struc.filter_amino_acids(at) & (at.element != "H")]
            chains = list(dict.fromkeys(at.chain_id.tolist()))
            if "A" not in chains:
                print(f"{job}/{d['id']}: no chain A; skipped", file=sys.stderr)
                continue
            tch = [c for c in chains if c != "A"]
            seqs, gaps = {}, 0
            for c in ["A"] + tch:
                ca = at[(at.chain_id == c) & (at.atom_name == "CA")]
                seqs[c] = "".join(ONE.get(str(n), "X") for n in ca.res_name)
                if c != "A":
                    gaps += int((np.diff(ca.res_id) != 1).sum())
            name = f"{job}__{d['id']}"
            shutil.copyfile(src, os.path.join(pdb_out, name + ".pdb"))
            rows.append(dict(binder_id=name, pdb=name + ".pdb", target_chains=",".join(tch), binder_chain="A", target_seq="/".join(seqs[c] for c in tch), binder_seq=seqs["A"],
                             A_length=len(seqs["A"]), B_length=sum(len(seqs[c]) for c in tch), in_pilot=1, in_shuffle_control=0, target=target, variant=cond, seed=d.get("seed", ""), target_gap_count=gaps))
    if a.controls_dir and os.path.exists(os.path.join(a.controls_dir, "manifest_rows.tsv")):
        for r in csv.DictReader(open(os.path.join(a.controls_dir, "manifest_rows.tsv")), delimiter="\t"):
            shutil.copyfile(os.path.join(a.controls_dir, "input_pdbs", r["pdb"]), os.path.join(pdb_out, r["pdb"]))
            rows.append(r)
    tmp = os.path.join(a.out_dir, "manifest.tsv.new")
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS, delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, os.path.join(a.out_dir, "manifest.tsv"))
    print(len(rows), "designs in", os.path.join(a.out_dir, "manifest.tsv"))


if __name__ == "__main__":
    main()
