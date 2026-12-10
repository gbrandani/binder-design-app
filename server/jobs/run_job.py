"""Run one design job from the command line: an uploaded target -> specification -> guarded design run -> ESMFold2-Fast -> metrics -> job folder.
Standard library only (the heavy steps run in the environments named in config.py). Slice 1 of build step M4 (docs/app-design.md section 13).

Usage (any Python 3; the Biohub key must be in the environment variable named in config.KEY_VAR, it is never printed or written):
    python3 run_job.py --data-dir DIR --job-id NAME --upload FILE --target A:17-131 [--target B:1-146 ...] --binder-length 50-120
                       [--hotspot A:56:CG,OH ...] --seed 101 [--seed 102 ...] [--title TEXT]

Numbers are those of the PDB file (chain, first-last residue, insertion codes allowed); --hotspot is chain:residue:atom names (numbers as in the PDB file too).
One design is made per seed. The target chains are written to the design model's input under the ids B, C, D ... (the model then names the binder A, as in the pilot
runs: docs/logbook/2026-12-09_job-runner-step1.md); the table that maps them back to the upload's chain ids and residue numbers is stored in job.json.

DIR is a data folder in the layout of data/demo: DIR/index.json and DIR/metrics.json (refreshed after every finished job by local_index.py) and DIR/jobs/NAME/.
Job folder DIR/jobs/NAME/ (the record of docs/app-design.md section 3, in the format of data/demo; design paths in job.json are relative to DIR, as in the demo):
    job.json  spec.yaml  designs.tsv  inputs/ (the upload, target_clean.cif)  designs/seed<N>/ (design.pdb, sequence.json, metrics.json, esmfold2.*)
    logs/seed<N>/ (guard, run and time logs of the design run, the ESMFold2 stdout)  work/seed<N>/ (intermediate files: generated.cif, design_info.json, validation/)
The design runs themselves live in <RFD4 tools>/runs/<config.RUNS_UNDER>/<job id>/seed<N>/ (pipeline/run_guarded.sh).
"""
import argparse, csv, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config, local_index, spec, structure  # noqa: E402
from config import REPO  # noqa: E402

METRIC_ORDER = ["plddt_binder", "binder_fold_rmsd", "binder_placement_rmsd", "target_rmsd", "ipae_mean", "ipae_min_pair", "ipsae_d0res", "ipsae_d0chn", "ipsae_d0dom",
                "iptm", "ptm", "epitope_recovery", "contact_residues_designed", "contact_residues_predicted", "binder_length", "hotspot_atoms_total",
                "hotspot_atoms_within_4p5_designed", "design_contact_target_atoms", "design_min_distance"]


class JobError(RuntimeError):
    """A failure with a message for the user."""


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def jdump(path, obj):
    tmp = str(path) + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def say(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ------------------------------------------------------------------ input side
def parse_hotspot_arg(text):
    m = re.fullmatch(r"([A-Za-z0-9]):(-?\d+[A-Za-z]?):([A-Z][A-Z0-9']{0,3}(?:,[A-Z][A-Z0-9']{0,3})*)", text.strip())
    if not m:
        raise spec.SpecError(f"cannot read the hotspot {text!r}; write chain:residue:atoms, for example A:56:CG,OH")
    return m.group(1), m.group(2), m.group(3).split(",")


def prepare(upload_text, targets, hotspots, length_range, job_id, clean_path):
    """Upload text + user choices (PDB numbering) -> (clean mmCIF text, table, spec text, hotspot list in model numbering, gap warnings).
    targets: [(upload chain, 'first-last')]; hotspots: [(upload chain, 'number', [atoms])]; clean_path: absolute path the YAML will name."""
    chains = structure.read_structure(upload_text)
    if len({c for c, _ in targets}) != len(targets):
        raise spec.SpecError("a chain is given twice; one residue range per chain is supported")
    if not 1 <= len(targets) <= 8:
        raise spec.SpecError("between 1 and 8 target chains are supported")
    selection, new_ids, warnings = [], {}, []
    for k, (c, rng) in enumerate(targets):
        sel = structure.select(chains, c, rng)
        new_ids[c] = chr(ord("B") + k)
        selection.append((new_ids[c], sel))
        for a, b, d in structure.gaps(sel):
            warnings.append(f"chain {c}: residues {a} and {b} are {d} A apart (a gap in the structure)")
    cif, table = structure.write_clean_cif(selection, name=job_id)
    by_new = {t: c for c, t in new_ids.items()}
    for row in table:
        row["upload_chain"] = by_new[row["chain"]]
    model_hot = []
    for c, num, atoms in hotspots:
        if c not in new_ids:
            raise spec.SpecError(f"hotspot on chain {c!r}, which is not one of the target chains ({', '.join(new_ids)})")
        (n, ic), _ = structure.parse_range(num)
        row = next((r for r in table if r["upload_chain"] == c and r["pdb_number"] == n and r["icode"] == ic), None)
        if row is None:
            raise spec.SpecError(f"hotspot residue {num} of chain {c} is not in the selected target residues")
        res = next(r for r in dict(selection)[new_ids[c]] if (r.number, r.icode) == (n, ic))
        missing = [a for a in atoms if a not in res.atoms]
        if missing:
            raise spec.SpecError(f"residue {row['name']} {num} of chain {c} has no atom named {', '.join(missing)} in the file")
        model_hot.append((new_ids[c], row["model_number"], atoms))
    target_chains = [(new_ids[c], len(dict(selection)[new_ids[c]])) for c, _ in targets]
    text = spec.build_yaml(job_id, clean_path, target_chains, length_range, model_hot)
    return cif, table, text, model_hot, warnings, target_chains


# ------------------------------------------------------------------ design and validation steps
def run(cmd, log_path, env=None, cwd=None):
    with open(log_path, "ab") as log:
        return subprocess.run([str(c) for c in cmd], stdout=log, stderr=subprocess.STDOUT, env=env, cwd=cwd).returncode


def design_failure_reason(run_dir):
    log = ""
    for lf in ("run.log", "time.log"):
        p = run_dir / lf
        if p.exists():
            log += p.read_text(errors="replace")
    oom = re.search(r"torch\.OutOfMemoryError: CUDA out of memory\. Tried to allocate ([\d.]+ [MG]iB)\. GPU 0 has a total capacity of ([\d.]+ GiB)", log)
    if oom:
        return f"out of GPU memory during the run (the run log reports a CUDA out-of-memory error when asking for {oom.group(1)} on a GPU of {oom.group(2)}); no design was written"
    guard = re.search(r"GUARD KILL: (.*)", log)
    if guard:
        return f"the run was stopped by the safety guard ({guard.group(1).strip()}); no design was written"
    return "no design written; the cause was not found in the run logs"


def generation_info(runs_parent, seed):
    out = subprocess.run(["python3", "-I", str(REPO / "pipeline" / "summarise_runs.py"), str(runs_parent)], capture_output=True, text=True, check=True).stdout.splitlines()
    hdr = out[0].split("\t")
    for line in out[1:]:
        r = dict(zip(hdr, line.split("\t")))
        if os.path.basename(r["run"].rstrip("/")) == f"seed{seed}":
            num = lambda x: None if x in ("", None) else (int(x) if re.fullmatch(r"-?\d+", x) else float(x))
            return dict(wall_s=num(r["wall_s"]), gpu_peak_MiB=num(r["gpu_peak_MiB"]), total_tokens=num(r["total_tokens"]))
    return dict(wall_s=None, gpu_peak_MiB=None, total_tokens=None)


def run_one_seed(job_dir, job_id, seed, yaml_path, hotspots_given):  # job_dir = <data dir>/jobs/<job id>
    """Design, convert, validate, assemble one design. Returns (design record, None) or (None, failure record)."""
    did, name = f"seed{seed}", f"{job_id}__seed{seed}"
    work, logs = job_dir / "work" / did, job_dir / "logs" / did
    work.mkdir(parents=True)
    logs.mkdir(parents=True)
    run_name = f"{config.RUNS_UNDER}/{job_id}/{did}"
    run_dir = Path(config.RFD4_TOOLS) / "runs" / run_name
    t0 = time.time()
    say(f"{did}: design run (guarded), run folder {run_dir}")
    rc = run([config.RUN_GUARDED, run_name, yaml_path, f"seed={seed}", "num_replicates=1"], logs / "guard_stdout.txt", env=dict(os.environ, B=config.RFD4_TOOLS))
    for lf in ("run.log", "time.log", "guard.log", "DONE"):
        if (run_dir / lf).exists():
            shutil.copyfile(run_dir / lf, logs / lf)
    cifs = sorted(run_dir.glob("out/inference_samples/*/*_generated.cif"))
    if len(cifs) != 1:
        reason = design_failure_reason(run_dir)
        say(f"{did}: {reason}")
        return None, dict(seed=seed, reason=reason, wall_s=round(time.time() - t0, 1), binder_length="not recorded")
    shutil.copyfile(cifs[0], work / "generated.cif")
    generation = generation_info(run_dir.parent, seed)
    say(f"{did}: design written ({generation['wall_s']} s on the GPU machine); converting")
    cmd = [config.RFD4_PY, "-I", HERE / "convert_design.py", work / "generated.cif", work / "design.pdb", work / "design_info.json"] + ([] if hotspots_given else ["--no-hotspots"])
    if run(cmd, logs / "convert.txt", env=dict(os.environ, PYTHONNOUSERSITE="1")) != 0:
        raise JobError(f"{did}: converting the design failed; see {logs / 'convert.txt'}")
    # validation inputs in the layout of the benchmark runner
    info = json.loads((work / "design_info.json").read_text())
    vdir = work / "validation"
    (vdir / "input_pdbs").mkdir(parents=True)
    shutil.copyfile(work / "design.pdb", vdir / "input_pdbs" / f"{name}.pdb")
    cols = ["binder_id", "pdb", "target_chains", "binder_chain", "target_seq", "binder_seq", "A_length", "B_length", "in_pilot", "in_shuffle_control"]
    with open(vdir / "manifest.tsv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, delimiter="\t")
        w.writeheader()
        w.writerow(dict(binder_id=name, pdb=f"{name}.pdb", target_chains=",".join(info["target_chains"]), binder_chain="A",
                        target_seq="/".join(info["target_chains"].values()), binder_seq=info["binder_sequence"], A_length=len(info["binder_sequence"]),
                        B_length=sum(len(s) for s in info["target_chains"].values()), in_pilot=1, in_shuffle_control=0))
    say(f"{did}: ESMFold2-Fast call (Biohub, model {config.FOLD_MODEL})")
    cmd = [config.FOLD_PY, "-I", REPO / "pipeline" / "benchmark" / "run_esmfold2.py", "--manifest", vdir / "manifest.tsv", "--pdb-dir", vdir / "input_pdbs",
           "--out-dir", vdir / "esmfold2", "--subset", "all", "--model", config.FOLD_MODEL, "--key-var", config.KEY_VAR, "--max-per-minute", config.FOLD_MAX_PER_MINUTE]
    run(cmd, logs / "esmfold2_stdout.txt", env=dict(os.environ, PYTHONNOUSERSITE="1"))
    say(f"{did}: assembling the design record")
    gen_file = work / "generation.json"
    gen_file.write_text(json.dumps(generation))
    cmd = [config.FOLD_PY, "-I", HERE / "assemble_design.py", "--work", work, "--name", name, "--out", job_dir / "designs" / did, "--job", job_id, "--design", did,
           "--seed", seed, "--generation", gen_file]
    if run(cmd, logs / "assemble.txt", env=dict(os.environ, PYTHONNOUSERSITE="1")) != 0:
        tail = (logs / "assemble.txt").read_text(errors="replace").strip().splitlines()[-1:]
        raise JobError(f"{did}: {tail[0] if tail else 'assembling failed'} (see {logs})")
    return dict(id=did, seed=seed, binder_length=len(info["binder_sequence"]), path=f"jobs/{job_id}/designs/{did}"), None


# ------------------------------------------------------------------ job record
def write_designs_tsv(data_dir, job_dir, designs):
    with open(job_dir / "designs.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["design", "seed"] + METRIC_ORDER)
        for d in designs:
            m = json.loads((data_dir / d["path"] / "metrics.json").read_text())["metrics"]
            w.writerow([d["id"], d["seed"]] + ["" if m[k] is None else m[k] for k in METRIC_ORDER])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--job-id", required=True)
    ap.add_argument("--upload", required=True)
    ap.add_argument("--target", action="append", required=True, metavar="CHAIN:FIRST-LAST")
    ap.add_argument("--binder-length", required=True, metavar="LOW-HIGH")
    ap.add_argument("--hotspot", action="append", default=[], metavar="CHAIN:RESIDUE:ATOMS")
    ap.add_argument("--seed", action="append", type=int, required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--rationale", default=None)
    a = ap.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z0-9_]{1,60}", a.job_id):
        sys.exit("the job id may contain only letters, digits and underscores (at most 60)")
    if not os.environ.get(config.KEY_VAR):
        sys.exit(f"the environment variable {config.KEY_VAR} (Biohub key) is not set; set it before the run so that no GPU time is spent without a validator")
    data_dir = Path(a.data_dir).resolve()
    job_dir = data_dir / "jobs" / a.job_id
    if job_dir.exists():
        sys.exit(f"{job_dir} exists; not overwriting")
    try:
        targets = []
        for t in a.target:
            c, _, rng = t.partition(":")
            if not c or not rng:
                raise spec.SpecError(f"cannot read the target {t!r}; write chain:first-last, for example A:17-131")
            targets.append((c, rng))
        hotspots = [parse_hotspot_arg(h) for h in a.hotspot]
        length_range = spec.parse_length_range(a.binder_length)
        upload = Path(a.upload)
        (job_dir / "inputs").mkdir(parents=True)
        shutil.copyfile(upload, job_dir / "inputs" / upload.name)
        cif, table, yaml_text, model_hot, warnings, target_chains = prepare(upload.read_text(errors="replace"), targets, hotspots, length_range, a.job_id,
                                                                            str(job_dir / "inputs" / "target_clean.cif"))
    except (structure.StructureError, spec.SpecError) as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        sys.exit(f"problem with the input: {e}")
    (job_dir / "inputs" / "target_clean.cif").write_text(cif)
    (job_dir / "spec.yaml").write_text(yaml_text)
    for w in warnings:
        say("warning: " + w)
    date = datetime.date.today().isoformat()
    job = dict(format_version=1, id=a.job_id, kind="local", status="running", created=now(), finished=None, target=a.job_id + "_target",
               variant="recipe", title=a.title or f"{upload.name}: {', '.join(f'{c} {r}' for c, r in targets)}", recipe=dict(config.RECIPE, hotspots="typed by the user (atoms listed in inputs)"),
               inputs=dict(binder_length_range=f"{length_range[0]}-{length_range[1]}", target_chains=[dict(id=c, residues=n) for c, n in target_chains],
                           hotspots=[], hotspot_atoms=sum(len(x[2]) for x in model_hot), hotspots_typed=[dict(chain=c, res_id=n, atoms=at) for c, n, at in model_hot],
                           upload=dict(file=upload.name, sha256=sha256(upload)), input_file_sha256=sha256(job_dir / "inputs" / "target_clean.cif"), seeds=a.seed, designs_per_call=1,
                           target_numbering=table, warnings=warnings),
               settings=config.SETTINGS, versions=dict(config.VERSIONS_DESIGN, validator=f"ESMFold2-Fast through the Biohub API, model name {config.FOLD_MODEL}, run {date}; "
                                                       "one prediction per design, target and binder sequences as one complex, no MSA, no template"),
               designs=[], failed_calls=[], rationale=a.rationale, demo_note="Run on this machine from an uploaded structure.")
    jdump(job_dir / "job.json", job)
    designs, failed = [], []
    t0 = time.time()
    try:
        for seed in a.seed:
            d, f = run_one_seed(job_dir, a.job_id, seed, str(job_dir / "spec.yaml"), bool(hotspots))
            if d:
                designs.append(d)
                job["inputs"]["hotspots"] = json.loads((job_dir / "work" / d["id"] / "design_info.json").read_text())["hotspots"]
            else:
                failed.append(f)
            job.update(designs=designs, failed_calls=failed)
            jdump(job_dir / "job.json", job)
    except JobError as e:
        job.update(status="failed", finished=now(), error=str(e))
        jdump(job_dir / "job.json", job)
        sys.exit(f"job failed: {e}")
    job.update(status="done", finished=now(), timings=dict(total_s=round(time.time() - t0, 1)))
    jdump(job_dir / "job.json", job)
    if designs:
        write_designs_tsv(data_dir, job_dir, designs)
    local_index.write_index(data_dir)
    say(f"done: {len(designs)} designs, {len(failed)} failed calls, {job['timings']['total_s']} s -> {job_dir}")


if __name__ == "__main__":
    main()
