"""Check that the job runner's per-design code gives exactly what the demo data holds, for the 28 designs of the S0 pilot.

Two parts, because the two pieces of code need two environments (docs/logbook/2026-12-09_job-runner-step1.md):
    python check_runner_equals_demo.py convert <demo_dir> <s0_runs_dir> <validation_dir>      (python of the RFD4 environment, -I, PYTHONNOUSERSITE=1)
    python check_runner_equals_demo.py metrics <demo_dir> <validation_dir>                    (python of the ESMFold2 client environment, -I, PYTHONNOUSERSITE=1)
    python check_runner_equals_demo.py assemble <demo_dir> <validation_dir>                   (same environment)

convert: server/jobs/convert_design.py is run on the design file of every S0 run; the PDB it writes must be byte-identical to input_pdbs/<id>.pdb of the
validation folder and to design.pdb of the demo; the sequences must equal sequence.json; the four design-side numbers and the hotspot list must equal metrics.json / job.json.
metrics: server/jobs/metrics.py is run on the demo's design.pdb, its esmfold2.cif.gz and the ORIGINAL PAE of the validation folder; the 11 numbers it returns must
equal those of metrics.json (compared at the stored precision, exact equality of the stored value).
assemble: server/jobs/assemble_design.py is run on a work folder rebuilt from the demo's own design.pdb and design-side numbers and the validation folder; the six files it
writes must be byte-identical to the demo's. Exit status 1 if anything differs. Reads files only (assemble writes to a temporary folder).
"""
import json, os, sys, tempfile

mode, demo = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "jobs"))


def rj(path):
    with open(path) as fh:
        return json.load(fh)


def rb(path):
    with open(path, "rb") as fh:
        return fh.read()


index = rj(os.path.join(demo, "index.json"))
bad, n = [], 0


def check(name, a, b):
    global n
    n += 1
    if a != b:
        bad.append(f"{name}: runner {a!r} vs demo {b!r}")


for jref in index["jobs"]:
    job = rj(os.path.join(demo, jref["path"]))
    for d in job["designs"]:
        name = f"{job['target']}__{job['variant']}__seed{d['seed']}"
        ddir = os.path.join(demo, d["path"])
        dm = rj(os.path.join(ddir, "metrics.json"))["metrics"]
        if mode == "convert":
            runs_dir, vdir = sys.argv[3:5]
            from convert_design import convert
            cifs = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(runs_dir, name, "out")) for f in fs if f.endswith("_generated.cif")]
            assert len(cifs) == 1, (name, cifs)
            with tempfile.TemporaryDirectory() as tmp:
                info = convert(cifs[0], os.path.join(tmp, "d.pdb"))
                mine = rb(os.path.join(tmp, "d.pdb"))
            check(name + " design.pdb equals validation input", mine, rb(os.path.join(vdir, "input_pdbs", name + ".pdb")))
            check(name + " design.pdb equals demo", mine, rb(os.path.join(ddir, "design.pdb")))
            seq = rj(os.path.join(ddir, "sequence.json"))
            check(name + " binder sequence", info["binder_sequence"], seq["binder"])
            check(name + " target sequences", info["target_chains"], seq["target_chains"])
            for k in ("hotspot_atoms_total", "hotspot_atoms_within_4p5_designed", "design_contact_target_atoms", "design_min_distance"):
                check(f"{name} {k}", info[k], dm[k])
            check(name + " hotspot list", info["hotspots"], job["inputs"]["hotspots"])
        elif mode == "assemble":
            import shutil, subprocess
            vdir = sys.argv[3]
            seq = rj(os.path.join(ddir, "sequence.json"))
            gen = rj(os.path.join(ddir, "metrics.json"))["generation"]
            with tempfile.TemporaryDirectory() as tmp:
                work = os.path.join(tmp, "work")
                os.makedirs(work)
                shutil.copyfile(os.path.join(ddir, "design.pdb"), os.path.join(work, "design.pdb"))
                os.symlink(os.path.abspath(vdir), os.path.join(work, "validation"))
                with open(os.path.join(work, "design_info.json"), "w") as fh:
                    json.dump(dict(binder_sequence=seq["binder"], target_chains=seq["target_chains"],
                                   **{k: dm[k] for k in ("hotspot_atoms_total", "hotspot_atoms_within_4p5_designed", "design_contact_target_atoms", "design_min_distance")}), fh)
                with open(os.path.join(tmp, "gen.json"), "w") as fh:
                    json.dump(gen, fh)
                out = os.path.join(tmp, "out")
                subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "jobs", "assemble_design.py"), "--work", work, "--name", name, "--out", out,
                                "--job", job["id"], "--design", d["id"], "--seed", str(d["seed"]), "--generation", os.path.join(tmp, "gen.json")],
                               check=True, capture_output=True)
                for f in ("design.pdb", "esmfold2.cif.gz", "sequence.json", "esmfold2_pae.u8", "esmfold2.json", "metrics.json"):
                    check(f"{name} {f}", rb(os.path.join(out, f)), rb(os.path.join(ddir, f)))
        else:
            vdir = sys.argv[3]
            import numpy as np
            from metrics import read_design, read_prediction, structure_metrics
            seq = rj(os.path.join(ddir, "sequence.json"))
            ref_t, ref_b = read_design(os.path.join(ddir, "design.pdb"), list(seq["target_chains"]), "A")
            pred = read_prediction(os.path.join(ddir, "esmfold2.cif.gz"))
            pae = np.load(os.path.join(vdir, "esmfold2", "arrays", name + ".npz"))["pae"].astype(float)
            mine = structure_metrics(ref_t, ref_b, pred, pae)
            for k, v in mine.items():
                check(f"{name} {k}", v, dm[k])
if bad:
    print(f"{len(bad)} of {n} comparisons differ:")
    print("\n".join(bad[:40]))
    sys.exit(1)
print(f"{n} comparisons, all equal ({mode}, {sum(len(rj(os.path.join(demo, j['path']))['designs']) for j in index['jobs'])} designs)")
