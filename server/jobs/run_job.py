"""Run one design job from the command line: an uploaded target -> specification -> guarded design run -> ESMFold2-Fast -> metrics -> job folder.
Standard library only (the heavy steps run in the environments named in config.py). Slice 1 of build step M4 (docs/app-design.md section 13).

Usage (any Python 3; the Biohub key must be in the environment variable named in config.KEY_VAR, it is never printed or written):
    python3 run_job.py --data-dir DIR --job-id NAME --upload FILE --target A:17-131 [--target B:1-146 ...] --binder-length 50-120
                       [--hotspot A:56:CG,OH ...] --seed 101 [--seed 102 ...] [--title TEXT]

A job is made in two steps (slice 2 of M4 uses them separately): create_job() checks the inputs and writes the job folder with status "queued" (nothing heavy runs);
execute_job() runs the seeds and keeps job.json up to date (status, progress, finished designs). The command line does both; the local service calls create_job() when a
job is submitted and starts "run_job.py --data-dir DIR --job-id NAME --execute-only" as a separate process (so that stopping a job is stopping one process group).

Numbers are those of the PDB file (chain, first-last residue, insertion codes allowed); --hotspot is chain:residue:atom names (numbers as in the PDB file too).
One design is made per seed. The target chains are written to the design model's input under the ids B, C, D ... (the model then names the binder A, as in the pilot
runs: docs/logbook/2026-12-09_job-runner-step1.md); the table that maps them back to the upload's chain ids and residue numbers is stored in job.json.

DIR is a data folder in the layout of data/demo: DIR/index.json and DIR/metrics.json (refreshed after every finished job by local_index.py) and DIR/jobs/NAME/.
Job folder DIR/jobs/NAME/ (the record of docs/app-design.md section 3, in the format of data/demo; design paths in job.json are relative to DIR, as in the demo):
    job.json  spec.yaml  designs.tsv  inputs/ (the upload, target_clean.cif)  designs/seed<N>/ (design.pdb, sequence.json, metrics.json, esmfold2.*)
    logs/seed<N>/ (guard, run and time logs of the design run, the ESMFold2 stdout)  work/seed<N>/ (intermediate files: generated.cif, design_info.json, validation/)
The design runs themselves live in <RFD4 tools>/runs/<config.RUNS_UNDER>/<job id>/seed<N>/ (pipeline/run_guarded.sh).
"""
import argparse, csv, datetime, hashlib, json, os, platform, re, shlex, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config, full_log, local_index, spec, structure  # noqa: E402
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


MODEL_CHAINS = "BCDEFGHIJKLMNOPQRSTUVWXYZ"   # chain letters of the target in the model's file; the binder is chain A


def prepare(upload_text, targets, hotspots, length_range, job_id, clean_path):
    """Upload text (mmCIF) + user choices (numbers as in the file) -> (clean mmCIF text, table, spec text, hotspot list in model numbering, warnings, target chains).
    targets: [(upload chain, 'first-last')]; hotspots: [(upload chain, 'number', [atoms])]; clean_path: absolute path the YAML will name.
    A selected range with breaks (residues missing from the file) is cut at its breaks: every continuous segment becomes a chain of the model (B, C, D, ... in the order
    of the file), all in the same rigid group, so the model is never told that residues that are not bonded are bonded. The table keeps the numbers of the file."""
    chains = structure.read_structure(upload_text)
    if len({c for c, _ in targets}) != len(targets):
        raise spec.SpecError("a chain is given twice; one residue range per chain is supported")
    if not 1 <= len(targets) <= 8:
        raise spec.SpecError("between 1 and 8 target chains are supported")
    selection, upload_of, warnings = [], {}, []     # selection: [(model chain, [Residue, ...])]; upload_of: model chain -> upload chain
    for c, rng in targets:
        sel = structure.select(chains, c, rng)
        segments = structure.split_at_breaks(sel)
        first_id = len(selection)
        if first_id + len(segments) > len(MODEL_CHAINS):
            raise spec.SpecError(f"the selection has {first_id + len(segments)} continuous segments, and at most {len(MODEL_CHAINS)} can be given to the design model; choose fewer chains or a shorter range")
        for seg in segments:
            cid = MODEL_CHAINS[len(selection)]
            selection.append((cid, seg))
            upload_of[cid] = c
        if len(segments) > 1:
            breaks = structure.breaks(sel)
            where = ", ".join(f"between {a} and {b}" for a, b, _ in breaks[:8]) + (f" and {len(breaks) - 8} more" if len(breaks) > 8 else "")
            parts = ", ".join(f"{selection[first_id + k][0]} = {s}" for k, s in enumerate(structure.stretches(sel)))
            warnings.append(f"chain {c} {rng}: residues are missing from the file {where}; the selection is given to the design model as {len(segments)} separate chains ({parts})")
    cif, table = structure.write_clean_cif(selection, name=job_id)
    for row in table:
        row["upload_chain"] = upload_of[row["chain"]]
    for row, r in zip(table, [r for _, rs in selection for r in rs]):
        if r.orig_name != r.name:
            row["file_name"] = r.orig_name       # a modified residue: the name in the file (the model got the standard residue named in "name")
    for c in dict.fromkeys(upload_of.values()):   # what was done to the residues of the selection while reading (structure.py): one sentence per chain and kind
        mine = [r for cid, rs in selection if upload_of[cid] == c for r in rs]
        mods = [r for r in mine if r.orig_name != r.name]
        if mods:
            names = ", ".join(f"{r.label} {r.orig_name} as {r.name}" for r in mods[:8]) + (f" and {len(mods) - 8} more" if len(mods) > 8 else "")
            warnings.append(f"chain {c}: {len(mods)} modified residue{'s' if len(mods) > 1 else ''} in the file ({names}) {'are' if len(mods) > 1 else 'is'} given to the design model as the standard residue it comes from; "
                            "the model uses only the backbone atoms and the sequence of the target")
        placed = [r for r in mine if r.o_placed]
        if placed:
            warnings.append(f"chain {c}: the O atom is missing in the file for residue{'s' if len(placed) > 1 else ''} {', '.join(r.label for r in placed[:8])}{' and more' if len(placed) > 8 else ''} and was placed from the other backbone atoms")
    seg_no, count = {}, {}
    for cid, _ in selection:
        count[upload_of[cid]] = count.get(upload_of[cid], 0) + 1
        seg_no[cid] = count[upload_of[cid]]
    for row in table:
        row["segment"] = seg_no[row["chain"]]    # 1, 2, ... for the continuous segments of one chain of the file
    residues_of = dict(selection)
    model_hot = []
    for c, num, atoms in hotspots:
        if c not in upload_of.values():
            raise spec.SpecError(f"hotspot on chain {c!r}, which is not one of the target chains ({', '.join(dict.fromkeys(upload_of.values()))})")
        (n, ic), _ = structure.parse_range(num)
        row = next((r for r in table if r["upload_chain"] == c and r["pdb_number"] == n and r["icode"] == ic), None)
        if row is None:
            raise spec.SpecError(f"hotspot residue {num} of chain {c} is not in the selected target residues")
        res = next(r for r in residues_of[row["chain"]] if (r.number, r.icode) == (n, ic))
        missing = [a for a in atoms if a not in res.atoms]
        if missing:
            raise spec.SpecError(f"residue {row['name']} {num} of chain {c} has no atom named {', '.join(missing)} in the file")
        model_hot.append((row["chain"], row["model_number"], atoms))
    target_chains = [(cid, len(rs)) for cid, rs in selection]
    text = spec.build_yaml(job_id, clean_path, target_chains, length_range, model_hot)
    return cif, table, text, model_hot, warnings, target_chains


# ------------------------------------------------------------------ design and validation steps
def run(cmd, log_path, env=None, cwd=None):
    """Run one program with its output appended to log_path. The command, the variables set for it and its exit status and duration go to the job log (the full log
    of the job needs every step; no secret is in a command line: the Biohub key is passed by the NAME of its variable)."""
    extra = {k: v for k, v in (env or {}).items() if os.environ.get(k) != v}
    say("$ " + " ".join(f"{k}={shlex.quote(v)}" for k, v in extra.items()) + (" " if extra else "") + " ".join(shlex.quote(str(c)) for c in cmd) + f"   (its output: {Path(log_path).name})")
    t0 = time.time()
    with open(log_path, "ab") as log:
        rc = subprocess.run([str(c) for c in cmd], stdout=log, stderr=subprocess.STDOUT, env=env, cwd=cwd).returncode
    say(f"  exit status {rc} after {time.time() - t0:.1f} s")
    return rc


def _version_of(python, packages):
    """{package: version or None} for a Python environment, read from its installed metadata (nothing is imported)."""
    code = ("import importlib.metadata as m, json, sys\nout = {}\nfor n in sys.argv[1:]:\n    try: out[n] = m.version(n)\n    except Exception: out[n] = None\n"
            "print(sys.version.split()[0], json.dumps(out))")
    try:
        r = subprocess.run([str(python), "-I", "-c", code] + list(packages), capture_output=True, text=True, timeout=30)
        v, _, rest = r.stdout.strip().partition(" ")
        return dict(python=v, packages=json.loads(rest))
    except Exception as e:
        return dict(error=f"{type(e).__name__}: {e}")


def environment_info():
    """What the run happened on, for the full log: machine, GPU, versions of the app and of the two Python environments. Best effort: a failed query is recorded as such."""
    def cmd_out(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=15, cwd=str(REPO)).stdout.strip() or None
        except Exception as e:
            return f"not available ({type(e).__name__})"
    sums = REPO / "server" / "SHA256SUMS"
    guard = Path(config.RUN_GUARDED)
    return dict(
        written=now(), app_code_git_commit=cmd_out(["git", "rev-parse", "HEAD"]), app_code_git_dirty=bool(cmd_out(["git", "status", "--porcelain"])) if (REPO / ".git").exists() else None,
        server_sha256sums_sha256=sha256(sums) if sums.is_file() else None, run_guarded_sha256=sha256(guard) if guard.is_file() else None,
        python=sys.version, platform=platform.platform(), machine=platform.machine(), cpu_count=os.cpu_count(),
        gpu=cmd_out(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]),
        biohub_key_variable=config.KEY_VAR, biohub_key_is_set=bool(os.environ.get(config.KEY_VAR)),
        design_environment=dict(interpreter=str(config.RFD4_PY), **_version_of(config.RFD4_PY, ["torch", "atomworks", "biotite", "numpy", "hydra-core", "rfd4-proteina"])),
        validator_environment=dict(interpreter=str(config.FOLD_PY), **_version_of(config.FOLD_PY, ["numpy", "biopython", "requests", "httpx"])),
        folding_model=config.FOLD_MODEL, folding_calls_per_minute=config.FOLD_MAX_PER_MINUTE, design_tools=str(config.RFD4_TOOLS), runs_subfolder=config.RUNS_UNDER,
    )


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
    where = f"logs/{run_dir.name}/time.log"   # the copy of the run's error log in the job folder (see run_one_seed)
    lib = re.search(r"(lib[\w.+-]+\.so[\d.]*): cannot open shared object file", log)
    if lib:
        return f"the design model could not start: the system library {lib.group(1)} is missing in this installation (see {where}); no design was written"
    lines = log.splitlines()
    tb = [i for i, line in enumerate(lines) if line.startswith("Traceback (most recent call last)")]
    if tb:
        # An error line is not indented. A wrapper (a data loader worker, for example) repeats the real error inside an "Original Traceback" block,
        # so the last error line of the last traceback is the cause; when it ends with a colon, the indented lines after it carry the details.
        tail = lines[tb[-1] + 1:]
        errs = [i for i, line in enumerate(tail) if line.strip() and not line[0].isspace() and re.match(r"[A-Za-z_][\w.]*(Error|Exception|Exit|Interrupt)\b", line)]
        if errs:
            k = errs[-1]
            text = tail[k].strip()
            if text.endswith(":"):
                text += " " + " ".join(x.strip() for x in tail[k + 1:k + 4] if x.strip() and x[0].isspace())
            text = re.sub(r"\s+", " ", text)
            hint = ""
            if "[bond_length]" in text:
                hint = " This usually means a break in a chain of the target: residues that are missing from the file."
            return f"the design model stopped with an error ({text[:500]}; see {where}).{hint} No design was written"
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


def run_one_seed(job_dir, job_id, seed, yaml_path, hotspots_given, progress=lambda stage: None):  # job_dir = <data dir>/jobs/<job id>
    """Design, convert, validate, assemble one design. Returns (design record, None) or (None, failure record). progress(stage) is called when a stage starts:
    designing, converting, folding, assembling."""
    did, name = f"seed{seed}", f"{job_id}__seed{seed}"
    work, logs = job_dir / "work" / did, job_dir / "logs" / did
    work.mkdir(parents=True)
    logs.mkdir(parents=True)
    run_name = f"{config.RUNS_UNDER}/{job_id}/{did}"
    run_dir = Path(config.RFD4_TOOLS) / "runs" / run_name
    t0 = time.time()
    say(f"{did}: design run (guarded), run folder {run_dir}")
    progress("designing")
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
    progress("converting")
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
    progress("folding")
    cmd = [config.FOLD_PY, "-I", REPO / "pipeline" / "benchmark" / "run_esmfold2.py", "--manifest", vdir / "manifest.tsv", "--pdb-dir", vdir / "input_pdbs",
           "--out-dir", vdir / "esmfold2", "--subset", "all", "--model", config.FOLD_MODEL, "--key-var", config.KEY_VAR, "--max-per-minute", config.FOLD_MAX_PER_MINUTE]
    run(cmd, logs / "esmfold2_stdout.txt", env=dict(os.environ, PYTHONNOUSERSITE="1"))
    say(f"{did}: assembling the design record")
    progress("assembling")
    gen_file = work / "generation.json"
    gen_file.write_text(json.dumps(generation))
    cmd = [config.FOLD_PY, "-I", HERE / "assemble_design.py", "--work", work, "--name", name, "--out", job_dir / "designs" / did, "--job", job_id, "--design", did,
           "--seed", seed, "--generation", gen_file]
    if run(cmd, logs / "assemble.txt", env=dict(os.environ, PYTHONNOUSERSITE="1")) != 0:
        tail = (logs / "assemble.txt").read_text(errors="replace").strip().splitlines()[-1:]
        raise JobError(f"{did}: {tail[0] if tail else 'assembling failed'} (see {logs})")
    try:
        import design_cif   # here and not at the top: it needs biotite, which the tools that only read job folders do not need
        design_cif.write_for_design(job_dir, did)   # the file the user downloads: the design with the record of the job
    except Exception as e:
        raise JobError(f"{did}: writing design.cif failed: {e}") from None
    return dict(id=did, seed=seed, binder_length=len(info["binder_sequence"]), path=f"jobs/{job_id}/designs/{did}"), None


# ------------------------------------------------------------------ job record
def write_designs_tsv(data_dir, job_dir, designs):
    with open(job_dir / "designs.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["design", "seed"] + METRIC_ORDER)
        for d in designs:
            m = json.loads((data_dir / d["path"] / "metrics.json").read_text())["metrics"]
            w.writerow([d["id"], d["seed"]] + ["" if m[k] is None else m[k] for k in METRIC_ORDER])




# ------------------------------------------------------------------ job record: create, rerun, execute
class InputProblem(ValueError):
    """The inputs cannot be used as given; the message tells the user what to change."""


JOB_ID = re.compile(r"[A-Za-z0-9_]{1,60}")
# Plain-language text of each stage, shown to the user while a job runs (job.json: progress.label).
STAGE_LABELS = dict(preparing="preparing the job", designing="the design model is generating the binder", converting="reading the generated design",
                    folding="ESMFold2-Fast is predicting the complex of the designed binder and the target", assembling="computing the metrics",
                    finished="finished")


def new_job_id():
    """jYYYYMMDD_HHMMSS_mmm_xxxx: local time to the millisecond, then 4 random hex digits. The queue and the job list sort by (created, id), so the milliseconds keep
    two jobs submitted within the same second in the order they came (found by a test: with only random digits the order within a second was arbitrary)."""
    t = time.time()
    return time.strftime("j%Y%m%d_%H%M%S_", time.localtime(t)) + f"{int(t * 1000) % 1000:03d}_" + os.urandom(2).hex()


def require_key():
    if not os.environ.get(config.KEY_VAR):
        raise JobError(f"the environment variable {config.KEY_VAR} (Biohub key) is not set; set it before the run so that no GPU time is spent without a validator")


def create_job(data_dir, job_id, display_name, upload_bytes, targets, hotspots, length_range, seeds, title=None, rationale=None, rerun_of=None, user=None, based_on=None):
    """Check the inputs and write the job folder with status "queued". Nothing heavy runs here (a few milliseconds to a second for a large file).
    targets: ['A:17-131', ...]; hotspots: ['A:56:CG,OH', ...] (the strings of the command line); length_range: '50-120'; seeds: [101, ...].
    user: {"name", "email"} of the person who made the request, or None; it is kept in job.json and written into the design files. based_on: "<job>/<design>" of
    the design file this request was loaded from, or None.
    Raises InputProblem (nothing is left on disk) when the inputs cannot be used. Returns the job record."""
    data_dir = Path(data_dir).resolve()
    job_dir = data_dir / "jobs" / job_id
    if not JOB_ID.fullmatch(job_id):
        raise InputProblem("the job id may contain only letters, digits and underscores (at most 60)")
    if job_dir.exists():
        raise InputProblem(f"a job called {job_id} already exists")
    if not seeds or len(set(seeds)) != len(seeds) or any(not isinstance(x, int) or isinstance(x, bool) or not 0 <= x < 2**31 for x in seeds):
        raise InputProblem("give at least one seed; seeds must be different whole numbers from 0 to 2147483647")
    if len(seeds) > config.MAX_DESIGNS:
        raise InputProblem(f"at most {config.MAX_DESIGNS} designs per job; this request asks for {len(seeds)}")
    if b"\x00" in upload_bytes:
        raise InputProblem("this does not look like a text file (PDB or mmCIF)")
    text = upload_bytes.decode("utf-8", errors="replace")
    shown = re.sub(r"[^A-Za-z0-9._ -]", "_", os.path.basename(display_name or "upload"))[:100] or "upload"
    stored = "upload.cif"   # the user's file name is shown, never used as a path (only mmCIF is accepted: read_structure refuses anything else before this point)
    try:
        tg = []
        for t in targets:
            c, _, rng = t.partition(":")
            if not c or not rng:
                raise spec.SpecError(f"cannot read the target {t!r}; write chain:first-last, for example A:17-131")
            tg.append((c, rng))
        hs = [parse_hotspot_arg(x) for x in hotspots]
        lr = spec.parse_length_range(length_range)
        (job_dir / "inputs").mkdir(parents=True)
        (job_dir / "inputs" / stored).write_bytes(upload_bytes)
        cif, table, yaml_text, model_hot, warnings, target_chains = prepare(text, tg, hs, lr, job_id, str(job_dir / "inputs" / "target_clean.cif"))
    except (structure.StructureError, spec.SpecError) as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise InputProblem(str(e)) from None
    except BaseException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    (job_dir / "inputs" / "target_clean.cif").write_text(cif)
    (job_dir / "spec.yaml").write_text(yaml_text)
    date = datetime.date.today().isoformat()
    job = dict(format_version=1, id=job_id, kind="local", status="queued", created=now(), started=None, finished=None, target=job_id + "_target", variant="recipe",
               title=title or f"{shown}: {', '.join(f'{c} {r}' for c, r in tg)}", recipe=dict(config.RECIPE, hotspots="typed by the user (atoms listed in inputs)"),
               inputs=dict(binder_length_range=f"{lr[0]}-{lr[1]}", target_chains=[dict(id=c, residues=n) for c, n in target_chains],
                           hotspots=[], hotspot_atoms=sum(len(x[2]) for x in model_hot), hotspots_typed=[dict(chain=c, res_id=n, atoms=at) for c, n, at in model_hot],
                           upload=dict(file=shown, stored=f"inputs/{stored}", sha256=hashlib.sha256(upload_bytes).hexdigest()),
                           input_file_sha256=sha256(job_dir / "inputs" / "target_clean.cif"), seeds=list(seeds), designs_per_call=1, target_numbering=table, warnings=warnings),
               settings=config.SETTINGS, versions=dict(config.VERSIONS_DESIGN, validator=f"ESMFold2-Fast through the Biohub API, model name {config.FOLD_MODEL}, run {date}; "
                                                       "one prediction per design, target and binder sequences as one complex, no MSA, no template"),
               designs=[], failed_calls=[], rationale=rationale, rerun_of=rerun_of, user=_clean_user(user), message=None, progress=None,
               demo_note="Run on this machine from an uploaded structure.")
    # the inputs exactly as given, so that the job can be run again (rerun_job)
    jdump(job_dir / "request.json", dict(display_name=shown, stored=stored, targets=list(targets), hotspots=list(hotspots), binder_length=length_range, seeds=list(seeds),
                                         title=title, rationale=rationale, **({"based_on": based_on} if based_on else {})))
    jdump(job_dir / "job.json", job)
    return job


def _clean_user(user):
    """{"name", "email"} with plain short strings, or None."""
    if not user:
        return None
    out = {k: re.sub(r"[\x00-\x1f]", " ", str(user.get(k) or ""))[:200].strip() for k in ("name", "email")}
    return out if any(out.values()) else None


def rerun_job(data_dir, old_id, new_id, user=None):
    """A new job with the inputs of an existing one (for example one that was interrupted). The old job is not touched."""
    data_dir = Path(data_dir).resolve()
    old = data_dir / "jobs" / old_id
    if not JOB_ID.fullmatch(old_id) or not (old / "request.json").exists():
        raise InputProblem(f"no job {old_id} with saved inputs")
    r = json.loads((old / "request.json").read_text())
    return create_job(data_dir, new_id, r["display_name"], (old / "inputs" / r["stored"]).read_bytes(), r["targets"], r["hotspots"], r["binder_length"], r["seeds"],
                      title=r.get("title"), rationale=r.get("rationale"), rerun_of=old_id, user=user, based_on=r.get("based_on"))


def execute_job(data_dir, job_id):
    """Run a job that create_job() wrote (status "queued"): one design per seed, each validated and assembled. job.json is rewritten at every stage
    (status, progress, finished designs), always as a whole file in one step, so that a reader never sees half a file. Returns the final status."""
    data_dir = Path(data_dir).resolve()
    job_dir = data_dir / "jobs" / job_id
    job = json.loads((job_dir / "job.json").read_text())
    if job["status"] != "queued":
        raise JobError(f"job {job_id} has status {job['status']!r}; only a queued job can be run")
    request = json.loads((job_dir / "request.json").read_text())
    seeds, hotspots_given = job["inputs"]["seeds"], bool(request["hotspots"])
    # pid and process group are written so that a restarted service can find and stop a runner that outlived it
    job.update(status="running", started=now(), runner=dict(pid=os.getpid(), pgid=os.getpgid(0)))

    def set_progress(stage, k=None):
        say(f"stage: {STAGE_LABELS[stage]}" + ("" if k is None else f" (call {k + 1} of {len(seeds)}, seed {seeds[k]})"))
        job["progress"] = dict(stage=stage, label=STAGE_LABELS[stage], seed=None if k is None else seeds[k], seed_index=None if k is None else k + 1, seeds_total=len(seeds),
                               stage_started=now(), updated=now())
        jdump(job_dir / "job.json", job)

    try:   # never let the log of the environment stop a job
        (job_dir / "logs").mkdir(exist_ok=True)
        jdump(job_dir / "logs" / "environment.json", environment_info())
    except Exception as e:
        say(f"the environment could not be recorded ({type(e).__name__}: {e})")
    set_progress("preparing")
    inp = job["inputs"]
    chains_text = ", ".join("chain %s (%d residues)" % (c["id"], c["residues"]) for c in inp["target_chains"])
    say(f"job {job_id}: {job['title']}; target {chains_text}; {inp['hotspot_atoms']} hotspot atom{'' if inp['hotspot_atoms'] == 1 else 's'}; "
        f"binder length {inp['binder_length_range']}; {len(seeds)} call{'' if len(seeds) == 1 else 's'}, one design each, seeds {', '.join(map(str, seeds))}")
    designs, failed = [], []
    t0 = time.time()
    try:
        require_key()
        for k, seed in enumerate(seeds):
            t_call = time.time()
            d, f = run_one_seed(job_dir, job_id, seed, str(job_dir / "spec.yaml"), hotspots_given, progress=lambda stage, k=k: set_progress(stage, k))
            say(f"seed{seed}: " + ("a design was made" if d else "no design") + f" ({time.time() - t_call:.1f} s for this call)")
            if d:
                try:
                    say(f"seed{seed}: metrics " + json.dumps(json.loads((job_dir / "designs" / d["id"] / "metrics.json").read_text())["metrics"], sort_keys=True))
                except Exception as e:
                    say(f"seed{seed}: the metrics could not be read back ({type(e).__name__}: {e})")
                designs.append(d)
                job["inputs"]["hotspots"] = json.loads((job_dir / "work" / d["id"] / "design_info.json").read_text())["hotspots"]
            else:
                failed.append(f)
            job.update(designs=designs, failed_calls=failed)
            jdump(job_dir / "job.json", job)
        if designs:
            job.update(status="done", finished=now(), timings=dict(total_s=round(time.time() - t0, 1)))
        else:   # every call failed: the job is failed, with the reason of the calls in its message
            reasons = {f["reason"] for f in failed}
            why = failed[0]["reason"] if len(reasons) == 1 else "the reasons differ; each call is listed below"
            job.update(status="failed", finished=now(), timings=dict(total_s=round(time.time() - t0, 1)),
                       message=f"No design was made: none of the {len(seeds)} calls gave one. " + (f"Reason: {why}" if len(reasons) == 1 else why[0].upper() + why[1:] + "."))
        job["progress"] = dict(stage="finished", label=STAGE_LABELS["finished"], seed=None, seed_index=None, seeds_total=len(seeds), stage_started=now(), updated=now())
        jdump(job_dir / "job.json", job)
        if designs:
            write_designs_tsv(data_dir, job_dir, designs)
    except JobError as e:
        job.update(status="failed", finished=now(), message=str(e))
        jdump(job_dir / "job.json", job)
    except Exception as e:  # a bug: say so in the job and in the log, do not leave the job "running"
        import traceback
        traceback.print_exc()
        job.update(status="failed", finished=now(), message=f"unexpected error in the job runner ({type(e).__name__}: {e}); see logs/job.log")
        jdump(job_dir / "job.json", job)
    local_index.write_index(data_dir)
    if job["status"] == "done":
        say(f"done: {len(designs)} designs, {len(failed)} failed calls, {job['timings']['total_s']} s -> {job_dir}")
    else:
        say(f"job failed after {job.get('timings', {}).get('total_s', '?')} s: {job['message']}")
    try:   # the full log of the job, as a file in the job folder (the service can also make it again on request)
        (job_dir / "logs" / "full_log.txt").write_text(full_log.build(job_dir), encoding="utf-8")
        say("the full log of the job is in logs/full_log.txt")
    except Exception as e:
        say(f"the full log could not be written ({type(e).__name__}: {e})")
    return job["status"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--job-id", required=True)
    ap.add_argument("--execute-only", action="store_true", help="run the already created (queued) job of that id; the other options are not used (the local service does this)")
    ap.add_argument("--upload")
    ap.add_argument("--target", action="append", metavar="CHAIN:FIRST-LAST")
    ap.add_argument("--binder-length", metavar="LOW-HIGH")
    ap.add_argument("--hotspot", action="append", default=[], metavar="CHAIN:RESIDUE:ATOMS")
    ap.add_argument("--seed", action="append", type=int)
    ap.add_argument("--title", default=None)
    ap.add_argument("--rationale", default=None)
    a = ap.parse_args(argv)
    if not a.execute_only:
        missing = [n for n, v in (("--upload", a.upload), ("--target", a.target), ("--binder-length", a.binder_length), ("--seed", a.seed)) if not v]
        if missing:
            ap.error("required: " + ", ".join(missing))
        try:
            require_key()
            upload = Path(a.upload)
            create_job(a.data_dir, a.job_id, upload.name, upload.read_bytes(), a.target, a.hotspot, a.binder_length, a.seed, title=a.title, rationale=a.rationale)
        except (JobError, InputProblem) as e:
            sys.exit(f"problem with the input: {e}")
    sys.exit(0 if execute_job(a.data_dir, a.job_id) == "done" else 1)


if __name__ == "__main__":
    main()
