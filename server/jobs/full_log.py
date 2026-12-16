"""The full log of one job: one plain-text file with everything that is known about the job, for inspection, reproducibility and diagnosis.

    python3 server/jobs/full_log.py <job folder>        print the full log of a job folder
    full_log.build(job_dir) -> str                      the same, as text (the service sends it as a download)

It is built from the files of the job folder (so it can be made for any job, also one that was run by an earlier version, and again while a job is running):
the request as the person gave it, how the target was checked and renumbered, the exact input of the design model, the recipe, settings and versions, the
environment of the run, the timeline of the runner (every step and every command with its exit status), then for each call the complete logs of every program
(design model, guard, conversion, ESMFold2 client, assembly) and the small data files (design_info, generation, manifest, validator results, metrics, sequences),
the list of all files with size and SHA-256, and the whole job record.

Written so that it can be handed to a person or to a language model that has never seen the app: the first lines say what the file is and how it is arranged.
No secret is written: the Biohub key is never in a job folder, and the value of any environment variable whose name contains KEY, TOKEN, SECRET or PASSWORD
is replaced by "[removed]" wherever it would appear. The e-mail address of the person who made the job is left out (the name is kept).
Only the standard library is used.
"""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

FORMAT = 1
MAX_FILE_BYTES = 400_000     # a log longer than this shows its first and its last part, and says how much is left out (none of the logs of a normal job comes near it)
TEXT_FILES = ("job.log",)    # read first, in this order, from logs/
CALL_LOGS = ("guard_stdout.txt", "run.log", "time.log", "guard.log", "convert.txt", "esmfold2_stdout.txt", "assemble.txt", "DONE")
CALL_DATA = ("design_info.json", "generation.json", "validation/manifest.tsv", "validation/esmfold2/results.jsonl")
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.I)


def _redactor():
    values = sorted({v for k, v in os.environ.items() if SECRET_NAME.search(k) and len(v) >= 8}, key=len, reverse=True)

    def redact(text):
        for v in values:
            text = text.replace(v, "[removed]")
        return text
    return redact


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _clip(text):
    b = text.encode("utf-8", errors="replace")
    if len(b) <= MAX_FILE_BYTES:
        return text
    half = MAX_FILE_BYTES // 2
    head = b[:half].decode("utf-8", errors="ignore")
    tail = b[-half:].decode("utf-8", errors="ignore")
    return f"{head}\n[... {len(b) - 2 * half} bytes left out of the middle of this file; the file itself is complete in the job folder ...]\n{tail}"


def _title(text, level=1):
    bar = "=" * 100 if level == 1 else "-" * 100
    return f"\n{bar}\n{text}\n{bar}\n"


def _block(job_dir, rel, redact, note=""):
    """The content of one text file of the job folder between two marker lines; says so when the file does not exist."""
    p = job_dir / rel
    if not p.is_file():
        return f"[{rel}: no such file in the job folder{(' (' + note + ')') if note else ''}]\n"
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return f"[{rel}: could not be read ({e})]\n"
    body = redact(_clip(text))
    if body and not body.endswith("\n"):
        body += "\n"
    return f">>> {rel}  ({p.stat().st_size} bytes, sha256 {_sha256(p)})\n{body if body else '(empty file)' + chr(10)}<<< end of {rel}\n"


def _json(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=False)


def _line(obj):
    return json.dumps(obj, ensure_ascii=False)


def _load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _public(job):
    """The job record without the e-mail address of the person (the name stays)."""
    job = json.loads(json.dumps(job))
    if isinstance(job.get("user"), dict):
        job["user"].pop("email", None)
    return job


def _summary(job):
    ins = job.get("inputs", {})
    seeds = ins.get("seeds", [])
    lines = [
        f"job id:            {job.get('id')}",
        f"title:             {job.get('title')}",
        f"state:             {job.get('status')}" + ("  (no design was made)" if job.get("status") == "done" and not job.get("designs") else ""),
        f"message:           {job.get('message')}",
        f"created:           {job.get('created')}",
        f"started:           {job.get('started')}",
        f"finished:          {job.get('finished')}",
        f"total run time:    {(job.get('timings') or {}).get('total_s')} s",
        f"made by:           {(job.get('user') or {}).get('name') or 'not recorded'}",
        f"run again of:      {job.get('rerun_of')}",
        f"target chains:     {', '.join('chain %s (%s residues)' % (c['id'], c['residues']) for c in ins.get('target_chains', []))}",
        f"hotspot atoms:     {ins.get('hotspot_atoms')}",
        f"binder length:     {ins.get('binder_length_range')}",
        f"calls (seeds):     {len(seeds)}: {', '.join(map(str, seeds))}   (one design per call)",
        f"designs made:      {len(job.get('designs', []))}",
        f"calls without one: {len(job.get('failed_calls', []))}",
    ]
    for d in job.get("designs", []):
        lines.append(f"  design {d.get('id')}: binder length {d.get('binder_length')}")
    for f in job.get("failed_calls", []):
        lines.append(f"  call seed {f.get('seed')} failed after {f.get('wall_s')} s: {f.get('reason')}")
    if ins.get("warnings"):
        lines.append("warnings at the check of the inputs: " + "; ".join(ins["warnings"]))
    return "\n".join(lines) + "\n"


def _numbering(job):
    rows = (job.get("inputs") or {}).get("target_numbering") or []
    if not rows:
        return "(no table)\n"
    out = ["upload_chain\tpdb_number\ticode\tresidue\tmodel_chain\tmodel_number\tsegment"]
    for r in rows:
        out.append(f"{r.get('upload_chain')}\t{r.get('pdb_number')}\t{r.get('icode') or ''}\t{r.get('name')}\t{r.get('chain')}\t{r.get('model_number')}\t{r.get('segment', '')}")
    return "\n".join(out) + "\n"


def _inventory(job_dir):
    out = ["bytes\tsha256\tpath"]
    for p in sorted(job_dir.rglob("*")):
        if p.is_file():
            try:
                out.append(f"{p.stat().st_size}\t{_sha256(p)}\t{p.relative_to(job_dir).as_posix()}")
            except OSError as e:
                out.append(f"?\t?\t{p.relative_to(job_dir).as_posix()} ({e})")
    return "\n".join(out) + "\n"


def build(job_dir):
    """The full log of the job folder `job_dir` as text."""
    job_dir = Path(job_dir)
    redact = _redactor()
    job = _load(job_dir / "job.json") or {}
    out = []
    w = out.append
    w("BINDER DESIGN APP: FULL LOG OF ONE JOB\n")
    w(f"format {FORMAT}; written {time.strftime('%Y-%m-%dT%H:%M:%S%z')}; job folder name: {job_dir.name}\n\n")
    w("What this file is: everything the app knows about one job, in one text file, for inspection, reproducibility and diagnosis. It is made from the files of the job\n"
      "folder when it is asked for, so it can be made again, also while the job runs. Nothing is summarised away: the logs of the programs are included whole\n"
      "(a log longer than %d bytes shows its start and its end, and says so). Binary files (structures, arrays) are not included; they are listed in section 10 with\n"
      "their size and SHA-256. No secret is in this file (the Biohub key is never stored in a job folder; the values of environment variables named KEY, TOKEN,\n"
      "SECRET or PASSWORD are replaced by [removed]); the e-mail address of the person who made the job is left out.\n\n" % MAX_FILE_BYTES)
    w("How it is arranged (each section starts with a line of '=' characters and a number):\n"
      "  1 summary of the job and of each call            6 environment of the run (machine, GPU, versions of the app)\n"
      "  2 the request as the person gave it              7 timeline: every step and command of the runner, with times and exit status\n"
      "  3 how the target was checked and renumbered      8 the calls, one after the other: complete logs of every program and data files\n"
      "  4 the exact input of the design model (YAML)     9 the validator results and metrics of every design\n"
      "  5 recipe, settings and versions as recorded      10 all files of the job folder with size and SHA-256; 11 the whole job record\n"
      "Markers: '>>> path' ... '<<< end of path' enclose the content of one file of the job folder. Times are local to the machine that ran the job.\n"
      "Known limit: the settings in section 5 are those the app records for the design model; the model's own resolved configuration is not captured separately.\n")

    w(_title("1. SUMMARY"))
    w(redact(_summary(job)))

    w(_title("2. THE REQUEST, as the person gave it (residue numbers are those of the uploaded file)"))
    w(redact(_block(job_dir, "request.json", redact)))
    up = (job.get("inputs") or {}).get("upload") or {}
    if up:
        w(f"uploaded file: name {up.get('file')}, stored as {up.get('stored')}, sha256 {up.get('sha256')}\n")

    w(_title("3. HOW THE TARGET WAS CHECKED AND RENUMBERED"))
    ins = job.get("inputs") or {}
    w("The chosen residues of the upload are written to inputs/target_clean.cif; each chain is given a new letter (the binder is chain A) and its residues are numbered\n"
      "1, 2, 3, ... in the order of the file. A chosen range with residues missing in the middle (a break: the C atom of a residue more than 2.0 A from the N atom of the next)\n"
      "is cut at its breaks and every continuous segment is a chain of its own in the same coordinate group; the warnings below say where. The table maps the numbers of\n"
      "the upload (chain and number) to the chain, segment and number the design model uses.\n")
    w(f"sha256 of the file given to the design model: {ins.get('input_file_sha256')}\n")
    w(f"hotspot atoms (model numbering): {_line(ins.get('hotspots_typed'))}\n")
    w(f"hotspots as recorded after the run: {_line(ins.get('hotspots'))}\n")
    w(f"warnings: {_line(ins.get('warnings'))}\n\n")
    w(_numbering(job))

    w(_title("4. THE EXACT INPUT OF THE DESIGN MODEL (spec.yaml)"))
    w(_block(job_dir, "spec.yaml", redact))

    w(_title("5. RECIPE, SETTINGS AND VERSIONS, as recorded in the job"))
    for key in ("recipe", "settings", "versions"):
        w(f"{key}: {_json(job.get(key))}\n")

    w(_title("6. ENVIRONMENT OF THE RUN"))
    w(_block(job_dir, "logs/environment.json", redact, "written by the runner when the job starts; a job run by an earlier version of the app has none"))

    w(_title("7. TIMELINE of the runner (logs/job.log: every step and every command, with the time and the exit status)"))
    w(_block(job_dir, "logs/job.log", redact))

    w(_title("8. THE CALLS, one design model call per seed"))
    seeds = [d.name for d in sorted((job_dir / "logs").glob("seed*"), key=lambda p: (len(p.name), p.name)) if d.is_dir()] if (job_dir / "logs").is_dir() else []
    failed = {str(f.get("seed")): f for f in job.get("failed_calls", [])}
    made = {d.get("id"): d for d in job.get("designs", [])}
    if not seeds:
        w("(no call has started)\n")
    for name in seeds:
        seed = name[4:]
        w(_title(f"call {name}", 2))
        if name in made:
            w(f"result: a design was made (binder length {made[name].get('binder_length')}).\n")
        elif seed in failed:
            f = failed[seed]
            w(f"result: NO DESIGN. After {f.get('wall_s')} s. Reason as shown to the person: {redact(str(f.get('reason')))}\n")
        else:
            w("result: not finished (the job is still running, or it stopped during this call).\n")
        for lf in CALL_LOGS:
            if (job_dir / "logs" / name / lf).is_file():
                w("\n" + _block(job_dir, f"logs/{name}/{lf}", redact))
        for rel in CALL_DATA:
            if (job_dir / "work" / name / rel).is_file():
                w("\n" + _block(job_dir, f"work/{name}/{rel}", redact))

    w(_title("9. VALIDATOR RESULTS AND METRICS OF EVERY DESIGN (designs/<seed>/)"))
    any_design = False
    for name in sorted(made, key=lambda n: (len(n), n)):
        any_design = True
        for rel in ("sequence.json", "metrics.json", "esmfold2.json"):
            w("\n" + _block(job_dir, f"designs/{name}/{rel}", redact))
    if not any_design:
        w("(no design was made)\n")

    w(_title("10. ALL FILES OF THE JOB FOLDER (size, sha256, path relative to the job folder)"))
    w(_inventory(job_dir))

    w(_title("11. THE WHOLE JOB RECORD (job.json)"))
    w(redact(_json(_public(job))) + "\n")
    w("\nEND OF THE FULL LOG\n")
    return "".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    sys.stdout.write(build(sys.argv[1]))
