"""Write the files of one design in the job-record format of data/demo (python of the ESMFold2 client environment, PYTHONNOUSERSITE=1 and -I).

Usage:
    python assemble_design.py --work <dir> --name <validation name> --out <designs/seedN> --job <job id> --design <design id> --seed <n> --generation <json file>

<dir> holds what the earlier steps wrote: design.pdb and design_info.json (convert_design.py), and validation/ (manifest.tsv, input_pdbs/, esmfold2/ with
results.jsonl, structures/<name>.cif.gz, arrays/<name>.npz: what pipeline/benchmark/run_esmfold2.py wrote). Writes, in <out>:
    design.pdb, esmfold2.cif.gz, sequence.json, esmfold2_pae.u8, esmfold2.json, metrics.json
in exactly the format and with exactly the code of the per-design part of server/tools/make_demo_data.py (PAE stored as unsigned 8-bit values with a step of 0.125 A,
the only lossy step, largest rounding error 0.0625 A; metrics from the PAE as stored by the validation runner, 16-bit floats). Refuses to write into an existing <out>.
"""
import argparse, gzip, json, os, shutil, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from metrics import read_design, read_prediction, structure_metrics  # noqa: E402

PAE_STEP = 0.125


def main():
    ap = argparse.ArgumentParser()
    for k in ("work", "name", "out", "job", "design", "generation"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; not overwriting")
    with open(os.path.join(a.work, "design_info.json")) as fh:
        info = json.load(fh)
    with open(a.generation) as fh:
        generation = json.load(fh)
    vdir = os.path.join(a.work, "validation")
    res = None
    with open(os.path.join(vdir, "esmfold2", "results.jsonl")) as fh:
        for line in fh:
            j = json.loads(line)
            if j["design"] == a.name:
                res = j
    if res is None:
        sys.exit(f"no ESMFold2 result for {a.name}")
    if "error" in res:
        sys.exit(f"ESMFold2 call failed: {res['error']}")

    pdb = os.path.join(a.work, "design.pdb")
    tchains = list(info["target_chains"])
    ref_t, ref_b = read_design(pdb, tchains, "A")
    pred_path = os.path.join(vdir, "esmfold2", "structures", a.name + ".cif.gz")
    arrays = np.load(os.path.join(vdir, "esmfold2", "arrays", a.name + ".npz"))
    pae, plddt = arrays["pae"].astype(float), arrays["plddt"].astype(float)
    n = len(ref_t) + len(ref_b)
    if pae.shape != (n, n) or plddt.shape != (n,):
        sys.exit(f"{a.name}: PAE shape {pae.shape}, pLDDT shape {plddt.shape}, expected {n} residues")
    if not (pae.min() >= 0 and pae.max() <= 255 * PAE_STEP):
        sys.exit(f"{a.name}: PAE values outside 0 to {255 * PAE_STEP}")
    m = structure_metrics(ref_t, ref_b, read_prediction(pred_path), pae)

    os.makedirs(a.out)
    shutil.copyfile(pdb, os.path.join(a.out, "design.pdb"))
    shutil.copyfile(pred_path, os.path.join(a.out, "esmfold2.cif.gz"))
    with open(os.path.join(a.out, "sequence.json"), "w") as fh:
        fh.write(json.dumps(dict(binder=info["binder_sequence"], target_chains=info["target_chains"]), indent=1, ensure_ascii=False) + "\n")
    q = np.rint(pae / PAE_STEP).astype(np.uint8)
    assert np.abs(q * PAE_STEP - pae).max() <= PAE_STEP / 2 + 1e-9
    with open(os.path.join(a.out, "esmfold2_pae.u8"), "wb") as fh:
        fh.write(q.tobytes())
    # residue numbers as in design.pdb, read back from the file; chains in the order of the predicted complex (target chains first, binder last)
    resnum = {}
    with open(pdb) as fh:
        for line in fh:
            if line.startswith("ATOM") and line[12:16].strip() == "CA":
                resnum.setdefault(line[21], []).append(int(line[22:26]))
    order = [(c, s) for c, s in info["target_chains"].items()] + [("A", info["binder_sequence"])]
    residues = [[c, resnum[c][i], aa1] for c, s in order for i, aa1 in enumerate(s)]
    assert len(residues) == n
    with open(os.path.join(a.out, "esmfold2.json"), "w") as fh:
        fh.write(json.dumps(dict(model=res["model"], residues=residues, plddt=[round(float(x), 3) for x in plddt],
                                 pae=dict(file="esmfold2_pae.u8", shape=[n, n], dtype="uint8", step_angstrom=PAE_STEP, row_major=True,
                                          order="residues of this file in order")), indent=1, ensure_ascii=False) + "\n")
    metrics = dict(plddt_binder=res["plddt_binder"], binder_fold_rmsd=m["binder_fold_rmsd"], binder_placement_rmsd=m["binder_placement_rmsd"],
                   target_rmsd=m["target_rmsd"], ipae_mean=m["ipae_mean"], ipae_min_pair=m["ipae_min_pair"], ipsae_d0res=m["ipsae_d0res"],
                   ipsae_d0chn=m["ipsae_d0chn"], ipsae_d0dom=m["ipsae_d0dom"], iptm=res["iptm"], ptm=res["ptm"], epitope_recovery=m["epitope_recovery"],
                   contact_residues_designed=m["contact_residues_designed"], contact_residues_predicted=m["contact_residues_predicted"],
                   binder_length=len(info["binder_sequence"]), hotspot_atoms_total=info["hotspot_atoms_total"],
                   hotspot_atoms_within_4p5_designed=info["hotspot_atoms_within_4p5_designed"],
                   design_contact_target_atoms=info["design_contact_target_atoms"], design_min_distance=info["design_min_distance"])
    with open(os.path.join(a.out, "metrics.json"), "w") as fh:
        fh.write(json.dumps(dict(job=a.job, design=a.design, seed=a.seed, validator="ESMFold2-Fast", metrics=metrics, generation=generation),
                            indent=1, ensure_ascii=False) + "\n")
    print(f"{a.design}: {len(metrics)} metrics, {len(os.listdir(a.out))} files -> {a.out}")


if __name__ == "__main__":
    main()
