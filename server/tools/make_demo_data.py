"""Build the demo data of the app from the S0 pilot of the target-set plan (generation and ESMFold2-Fast validation).

Usage (python of the RFD4 environment, PYTHONNOUSERSITE=1 and -I; numpy, atomworks and biotite are needed):
    python make_demo_data.py <s0_manifest.tsv> <s0_runs_dir> <validation_dir> <s0_designs.tsv> <profile.tsv> <out_dir>

Inputs (all produced earlier, see docs/logbook/2026-12-08_s0-pilot-generation.md and 2026-12-08_s0-validation.md):
  s0_manifest.tsv   the 32 generation calls (target, variant, seed, input file, sha256 of the input)
  s0_runs_dir       raw run folders (design files, logs)
  validation_dir    manifest.tsv, input_pdbs/ (designs as PDB, no personal information), esmfold2/ (results.jsonl, structures/, arrays/)
  s0_designs.tsv    per call: time, GPU memory, design-side numbers (hotspots touched, contacts)
  profile.tsv       failure profile of the 28 designs (esm_* columns are the ESMFold2-Fast metrics)

Output: <out_dir>/ with index.json, metrics.json (copy of server/metrics.json), jobs/<job>/job.json and jobs/<job>/designs/<design>/{design.pdb, sequence.json, metrics.json,
esmfold2.cif.gz, esmfold2.json, esmfold2_pae.u8}, and SHA256SUMS. A job is one target and one way of giving it (recipe = backbone as
internal coordinates, absolute = backbone as absolute coordinates). Only ESMFold2-Fast numbers are used (the app's validator); the AF2
results of the pilot stay in the logbook. Refuses to write into an existing <out_dir>.

PAE is stored as unsigned 8-bit values with a step of 0.125 A (largest storable value 31.875 A; the largest value in the data is below it,
checked here), row-major, residues in the order of esmfold2.json["residues"] (target chains first, binder last). This is the only lossy
step: the largest rounding error is 0.0625 A.
"""
import csv, gzip, hashlib, json, os, re, shutil, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
from atomworks.io import parse
from rfproteina.utils.parse_presets import ANNOTATED_CIF
from rfproteina.conditions import C_HOT

manifest_path, runs_dir, vdir, designs_tsv, profile_tsv, out_dir = sys.argv[1:7]
HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(out_dir):
    sys.exit(f"{out_dir} exists; not overwriting")
PAE_STEP = 0.125

def read_tsv(p):
    with open(p) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def num(x):
    return None if x in ("", None) else (int(x) if re.fullmatch(r"-?\d+", x) else float(x))

manifest = read_tsv(manifest_path)
calls = {(r["target"], r["variant"], r["seed"]): r for r in read_tsv(designs_tsv)}
prof = {r["design"]: r for r in read_tsv(profile_tsv)}
vman = {r["binder_id"]: r for r in read_tsv(os.path.join(vdir, "manifest.tsv"))}
esm = {}
with open(os.path.join(vdir, "esmfold2", "results.jsonl")) as fh:
    for line in fh:
        j = json.loads(line)
        esm[j["design"]] = j
targets_text = json.load(open(os.path.join(HERE, "demo_targets.json")))["targets"]

# constants recorded in the logbook (2026-12-08_target-set-plan.md amendment 1, 2026-12-08_s0-pilot-generation.md); the number of steps is read from a resolved configuration
cfg_text = open(os.path.join(runs_dir, "resolved_config_recipe_pdl1_seed101.yaml")).read()
nsteps = sorted(set(int(x) for x in re.findall(r"nsteps:\s*(\d+)", cfg_text)))
assert nsteps == [60], nsteps
SETTINGS = dict(preset="quickstart (no inline metrics, no torch.compile warm-up)", precision="fp32", attention="torch implementation", batch_size=1,
                sampling_steps=60, recycling="180 trunk passes (schedule 5x6, 10x5, 5x4, 10x3, 20x2, 10x1)",
                source="resolved configuration of the runs and docs/logbook/2026-12-08_target-set-plan.md, amendment 1")
VERSIONS = dict(design_model="RFD4-Proteina, clone commit db115afc6ebd", checkpoint_revision="a06e2509c7033b010fc43614e9fd840303588502",
                checkpoint_sha256="5b549dd61adb2f6c6b5cb95bda13f40f5e31556b4e6c755edc0ca6f011c68fb0",
                validator="ESMFold2-Fast through the Biohub API, model name esmfold2-fast-2026-05, run 2026-12-08; one prediction per design, target and binder sequences as one complex, no MSA, no template")
RECIPES = {
    "recipe": dict(label="Target given as backbone, internal coordinates (the documented default)", atoms_given="backbone atoms N, CA, C, O of every target residue",
                   coordinates="internal: the target is given as one rigid group; its placement in the output is arbitrary", target_sequence_given=True,
                   hotspots="as in the benchmark input"),
    "absolute": dict(label="Target given as backbone, absolute coordinates (the benchmark input as shipped)", atoms_given="backbone atoms N, CA, C, O of every target residue",
                     coordinates="absolute: the target stays in the frame of the input", target_sequence_given=True, hotspots="as in the benchmark input"),
}

os.makedirs(out_dir)
files = []
def put(path, data):
    full = os.path.join(out_dir, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb" if isinstance(data, bytes) else "w") as fh:
        fh.write(data)
    files.append(path)
def copy(src, path):
    full = os.path.join(out_dir, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    shutil.copyfile(src, full)
    files.append(path)
def jdump(o):
    return json.dumps(o, indent=1, ensure_ascii=False) + "\n"

# per target: chains, hotspots (from any design file of the target), binder length range (from the input file)
target_info = {}
for m in manifest:
    t = m["target"]
    if t in target_info:
        continue
    inp = parse(m["input"], config=ANNOTATED_CIF)["assemblies"]["1"][0]
    rng = str(inp.res_name[inp.chain_id == "A"][0])
    run = os.path.basename(m["run_name"])
    cifs = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(runs_dir, run, "out")) for f in fs if f.endswith("_generated.cif")]
    if not cifs:
        continue
    aa = parse(cifs[0], config=ANNOTATED_CIF)["assemblies"]["1"][0]
    aa = aa[aa.element != "H"]
    tch = [c for c in dict.fromkeys(aa.chain_id.tolist()) if c != "A"]
    hot = np.asarray(C_HOT.annotation(aa, default="generate")).astype(bool) & np.isin(aa.chain_id, tch)
    hs = {}
    for c, r, n, a in zip(aa.chain_id[hot], aa.res_id[hot], aa.res_name[hot], aa.atom_name[hot]):
        hs.setdefault((str(c), int(r), str(n)), []).append(str(a))
    chains = [dict(id=c, residues=int(((aa.chain_id == c) & (aa.atom_name == "CA")).sum())) for c in tch]
    target_info[t] = dict(binder_length_range=rng, chains=chains, hotspots=[dict(chain=k[0], res_id=k[1], res_name=k[2], atoms=v) for k, v in sorted(hs.items())],
                          hotspot_atoms=int(hot.sum()))

jobs = []
for (t, v) in dict.fromkeys((m["target"], m["variant"]) for m in manifest):
    rows = [m for m in manifest if m["target"] == t and m["variant"] == v]
    job_id = f"{t}__{v}"
    designs, failed = [], []
    for m in rows:
        seed = m["seed"]
        call = calls[(t, v, seed)]
        name = f"{t}__{v}__seed{seed}"
        if call["status"] != "design written":
            log = ""
            for lf in ("run.log", "time.log"):
                lp = os.path.join(runs_dir, os.path.basename(m["run_name"]), lf)
                if os.path.exists(lp):
                    with open(lp, errors="replace") as fh:
                        log += fh.read()
            oom = re.search(r"torch\.OutOfMemoryError: CUDA out of memory\. Tried to allocate ([\d.]+ MiB)\. GPU 0 has a total capacity of ([\d.]+ GiB)", log)
            reason = (f"out of GPU memory during the run (the run log reports a CUDA out-of-memory error when asking for {oom.group(1)} on a GPU of {oom.group(2)}); no design was written"
                      if oom else "no design written; the cause was not found in the run logs")
            failed.append(dict(seed=int(seed), reason=reason, wall_s=num(call["wall_s"]), binder_length="not recorded"))
            continue
        vm = vman[name]
        p = prof[name]
        did = f"seed{seed}"
        dpath = f"jobs/{job_id}/designs/{did}"
        copy(os.path.join(vdir, "input_pdbs", vm["pdb"]), f"{dpath}/design.pdb")
        copy(os.path.join(vdir, "esmfold2", "structures", name + ".cif.gz"), f"{dpath}/esmfold2.cif.gz")
        tseqs = dict(zip(vm["target_chains"].split(","), vm["target_seq"].split("/")))
        put(f"{dpath}/sequence.json", jdump(dict(binder=vm["binder_seq"], target_chains=tseqs)))
        # PAE and per-residue confidence in the order of the predicted complex (target chains first, binder last)
        a = np.load(os.path.join(vdir, "esmfold2", "arrays", name + ".npz"))
        pae = a["pae"].astype(float)
        n = len(vm["binder_seq"]) + sum(len(s) for s in tseqs.values())
        assert pae.shape == (n, n) and a["plddt"].shape == (n,), (name, pae.shape, n)
        assert pae.max() <= 255 * PAE_STEP and pae.min() >= 0, (name, pae.max())
        q = np.rint(pae / PAE_STEP).astype(np.uint8)
        assert np.abs(q * PAE_STEP - pae).max() <= PAE_STEP / 2 + 1e-9
        put(f"{dpath}/esmfold2_pae.u8", q.tobytes())
        order = [(c, s) for c, s in tseqs.items()] + [("A", vm["binder_seq"])]
        # residue numbers as in design.pdb, read back from the file
        resnum = {}
        with open(os.path.join(vdir, "input_pdbs", vm["pdb"])) as fh:
            for line in fh:
                if line.startswith("ATOM") and line[12:16].strip() == "CA":
                    resnum.setdefault(line[21], []).append(int(line[22:26]))
        residues = [[c, resnum[c][i], aa1] for c, s in order for i, aa1 in enumerate(s)]
        assert len(residues) == n
        put(f"{dpath}/esmfold2.json", jdump(dict(model=esm[name]["model"], residues=residues, plddt=[round(float(x), 3) for x in a["plddt"].astype(float)],
                                                   pae=dict(file="esmfold2_pae.u8", shape=[n, n], dtype="uint8", step_angstrom=PAE_STEP, row_major=True, order="residues of this file in order"))))
        g = lambda k: num(p["esm_" + k])
        metrics = dict(plddt_binder=g("plddt_binder"), binder_fold_rmsd=g("binder_fold"), binder_placement_rmsd=g("binder_placed"), target_rmsd=g("target_rmsd"),
                       ipae_mean=g("ipae_mean"), ipae_min_pair=g("ipae_min_pair"), ipsae_d0res=g("ipsae_d0res_min"), ipsae_d0chn=g("ipsae_d0chn_min"),
                       ipsae_d0dom=g("ipsae_d0dom_min"), iptm=g("iptm"), ptm=g("ptm"), epitope_recovery=g("epitope_recovery"),
                       contact_residues_designed=num(p["design_contact_residues"]), contact_residues_predicted=g("pred_contact_residues"),
                       binder_length=int(vm["A_length"]), hotspot_atoms_total=num(call["n_hotspot_atoms"]), hotspot_atoms_within_4p5_designed=num(call["hotspot_within_4p5"]),
                       design_contact_target_atoms=num(call["contact_target_atoms_4p5"]), design_min_distance=num(call["min_binder_target_dist"]))
        put(f"{dpath}/metrics.json", jdump(dict(job=job_id, design=did, seed=int(seed), validator="ESMFold2-Fast", metrics=metrics,
                                                  generation=dict(wall_s=num(call["wall_s"]), gpu_peak_MiB=num(call["gpu_peak_MiB"]), total_tokens=num(call["total_tokens"])))))
        designs.append(dict(id=did, seed=int(seed), binder_length=int(vm["A_length"]), path=dpath))
    ti = target_info[t]
    job = dict(format_version=1, id=job_id, kind="demo", target=t, variant=v, title=f"{targets_text[t]['title']}: {RECIPES[v]['label']}", recipe=RECIPES[v],
               inputs=dict(binder_length_range=ti["binder_length_range"], target_chains=ti["chains"], hotspots=ti["hotspots"], hotspot_atoms=ti["hotspot_atoms"],
                           input_file_sha256=rows[0]["input_sha256"], seeds=[int(r["seed"]) for r in rows], designs_per_call=1),
               settings=SETTINGS, versions=VERSIONS, designs=designs, failed_calls=failed, rationale=targets_text[t].get("rationale"),
               demo_note="Pre-computed: real outputs of earlier runs (2026-12-08). Nothing is computed in the demo.")
    put(f"jobs/{job_id}/job.json", jdump(job))
    jobs.append(dict(id=job_id, target=t, variant=v, n_designs=len(designs), n_failed_calls=len(failed), path=f"jobs/{job_id}/job.json"))

tg = []
for t, ti in target_info.items():
    tg.append(dict(id=t, title=targets_text[t]["title"], text=targets_text[t]["text"], pdb_ids=targets_text[t]["pdb_ids"], references=targets_text[t]["references"],
                   text_status="draft, not reviewed by the operator", **ti))
copy(os.path.join(HERE, "..", "metrics.json"), "metrics.json")  # the metrics dictionary, so that the data folder is self-contained
put("index.json", jdump(dict(format_version=1, kind="demo", banner="Demo. Nothing is computed here. The results shown are real outputs of earlier runs for four targets.",
                             source="S0 pilot of docs/logbook/2026-12-08_target-set-plan.md (generation) and 2026-12-08_s0-validation.md (ESMFold2-Fast)",
                             validator=dict(name="ESMFold2-Fast", model="esmfold2-fast-2026-05", run="2026-12-08"),
                             builder=dict(script="server/tools/make_demo_data.py", script_sha256=sha256(os.path.abspath(__file__))), targets=tg, jobs=jobs)))
lines = [f"{sha256(os.path.join(out_dir, f))}  {f}" for f in sorted(files)]
with open(os.path.join(out_dir, "SHA256SUMS"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
print(len(jobs), "jobs,", sum(j["n_designs"] for j in jobs), "designs,", sum(j["n_failed_calls"] for j in jobs), "failed calls,", len(files), "files,",
      round(sum(os.path.getsize(os.path.join(out_dir, f)) for f in files) / 1e6, 1), "MB ->", out_dir)
