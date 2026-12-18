#!/usr/bin/env python3
"""Run a list of target specs through the app's own HTTP API, one job at a time, exactly as a person using the page would (standard library only).

    /home/brandani/anaconda3/envs/esm-env/bin/python -I survey_driver.py --service http://127.0.0.1:8792 --specs DIR --state-dir DIR [--token-env APP_API_TOKEN]

A spec is one JSON file per target in --specs:
    {"id": "t01_x", "priority": 1,                       # lower runs first
     "file": "../structures/5C3T.cif",                    # mmCIF given to the service (relative to the spec file, or absolute)
     "targets": ["A:18-134"],                            # chain:first-last, numbers as in the file (several chains allowed)
     "binder_length": "50-120",
     "conditions": [{"name": "lit", "stage": 1, "hotspot": ["A:54", "A:56-58"] or [], "n": 6, "first_seed": 101, "rule": null}]}
The queue is every (stage, priority, spec, condition) that is not finished yet, lowest stage first. The specs are read again before every job, so a spec that is
added (or a condition that is added to a spec) while the driver runs is picked up. For each condition the driver asks /api/hotspot-atoms for the atoms with the
rule of the page (the default unless the condition names one), sends POST /api/jobs, and polls GET /api/jobs/<id> until the job ends. Nothing is judged, ranked or
filtered here: it only submits and records which job belongs to which condition.

Safety for a shared machine: before each job it waits until the GPU memory in use is below --gpu-idle-mib and, with --other-service, until that service (the
operator's own) has no job running or waiting. A file STOP in --state-dir ends the driver after the current job. State (one JSON line per event) is in
--state-dir/state.jsonl; a restart resumes: a job that was submitted and has not ended is waited for again; a job that the service no longer knows is submitted again.
A job that ended "interrupted" (the service was restarted) is submitted once more for the seeds that have no design. A job that ended "failed" is not repeated: a
failure is a result.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(*a):
    print(now(), *a, flush=True)


def multipart(fields, files):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, value in fields:
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
    for name, filename, data in files:
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


class Service:
    def __init__(self, base, token=None):
        self.base, self.token = base.rstrip("/"), token

    def call(self, method, path, fields=None, files=None, timeout=300):
        """(status, parsed JSON or text). A connection problem raises OSError."""
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        data = None
        if fields is not None or files is not None:
            data, headers["Content-Type"] = multipart(fields or [], files or [])
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, body = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read()
        try:
            return status, json.loads(body)
        except ValueError:
            return status, body.decode("utf-8", "replace")


def gpu_used_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=30).stdout
        return max(int(x) for x in out.split())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def other_service_busy(url):
    """True when the other (operator's own) service has a job running or waiting; False when it is idle or does not answer."""
    if not url:
        return False
    try:
        st, body = Service(url).call("GET", "/api/status", timeout=15)
        w = (body or {}).get("worker") or {}
        return bool(st == 200 and (w.get("running") or w.get("queued")))
    except (OSError, AttributeError):
        return False


def read_specs(specs_dir):
    out = []
    for p in sorted(Path(specs_dir).glob("*.json")):
        try:
            s = json.loads(p.read_text())
            s["_path"] = p
            s["_file"] = (p.parent / s["file"]).resolve()
            out.append(s)
        except (ValueError, KeyError, OSError) as e:
            log(f"spec {p.name} cannot be read ({e!r}); skipped")
    return out


def read_state(path):
    state = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            state.setdefault(r["key"], {}).update(r)
    return state


def save(path, rec):
    with open(path, "a") as f:
        f.write(json.dumps(dict(rec, at=now())) + "\n")


def queue(specs, state):
    todo = []
    for s in specs:
        for c in s.get("conditions", []):
            key = f"{s['id']}/{c['name']}"
            if state.get(key, {}).get("final"):
                continue
            todo.append(((c.get("stage", 1), s.get("priority", 99), s["id"], c["name"]), s, c, key))
    return sorted(todo, key=lambda x: x[0])


def build_hotspots(svc, s, c, data):
    """The atoms the page would send: the residues go to /api/hotspot-atoms, the atoms that the rule flags are sent as chain:label:ATOM,ATOM."""
    if not c.get("hotspot"):
        return []
    rule = c.get("rule")
    if not rule:
        st, rules = svc.call("GET", "/api/hotspot-rules")
        rule = rules["default"]
    fields = [("target", t) for t in s["targets"]] + [("residue", r) for r in c["hotspot"]] + [("rule", rule), ("seed", str(c.get("rule_seed", 1)))]
    st, a = svc.call("POST", "/api/hotspot-atoms", fields=fields, files=[("file", s["_file"].name, data)])
    if st != 200:
        raise ValueError(f"hotspot atoms refused ({st}): {a}")
    return [f"{r['chain']}:{r['label']}:{','.join(x['name'] for x in r['atoms'] if x['flagged'])}" for r in a["residues"] if any(x["flagged"] for x in r["atoms"])]


def submit(svc, s, c, seeds, data):
    hot = build_hotspots(svc, s, c, data)
    fields = [("target", t) for t in s["targets"]] + [("binder_length", s["binder_length"])] + [("seed", str(x)) for x in seeds] + [("hotspot", h) for h in hot] \
        + [("title", f"{s['id']} / {c['name']}"), ("rationale", f"target survey: {s['id']}, condition {c['name']}")]
    st, r = svc.call("POST", "/api/jobs", fields=fields, files=[("file", s["_file"].name, data)])
    if st != 201:
        raise ValueError(f"job refused ({st}): {r}")
    return r["id"], hot


def wait_for_job(svc, job_id, poll):
    while True:
        try:
            st, j = svc.call("GET", f"/api/jobs/{job_id}", timeout=60)
        except OSError as e:
            log(f"service does not answer ({e!r}); waiting")
            time.sleep(30)
            continue
        if st == 404:
            return None
        if st == 200 and j["status"] in ("done", "failed", "stopped", "interrupted"):
            return j
        time.sleep(poll)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--service", default="http://127.0.0.1:8792")
    ap.add_argument("--specs", required=True)
    ap.add_argument("--state-dir", required=True)
    ap.add_argument("--token-env", default=None, help="NAME of an environment variable that holds an API token (for the hosted service); never printed")
    ap.add_argument("--other-service", default=None, help="address of the operator's own service: its jobs go first")
    ap.add_argument("--gpu-idle-mib", type=int, default=2500, help="start a job only when the GPU memory in use is below this (the desktop uses about 0.7 GiB)")
    ap.add_argument("--poll", type=float, default=15.0)
    ap.add_argument("--after-job", default=None, help="a command (no shell) that is run after every job that ended, with the GPU free of design jobs (for example the AF2 pass); its exit status is only logged")
    ap.add_argument("--once", action="store_true", help="run the queue once and leave when it is empty (default: wait for new specs)")
    ap.add_argument("--dry-run", action="store_true", help="only list the queue and the hotspot atoms; submit nothing")
    a = ap.parse_args()
    token = os.environ.get(a.token_env) if a.token_env else None
    if a.token_env and not token:
        sys.exit(f"the environment variable {a.token_env} is not set")
    svc = Service(a.service, token)
    sdir = Path(a.state_dir)
    sdir.mkdir(parents=True, exist_ok=True)
    spath = sdir / "state.jsonl"
    log(f"driver started; service {a.service}; specs {a.specs}; state {spath}")
    idle_logged = 0.0
    while True:
        if (sdir / "STOP").exists():
            log("STOP file found; leaving")
            return
        state = read_state(spath)
        todo = queue(read_specs(a.specs), state)
        if a.dry_run:
            for k, s, c, key in todo:
                data = s["_file"].read_bytes()
                try:
                    print(key, k[:2], "n=", c.get("n"), "hotspot atoms:", build_hotspots(svc, s, c, data))
                except (ValueError, OSError) as e:
                    print(key, "PROBLEM", e)
            return
        if not todo:
            if a.once:
                log("queue empty; leaving")
                return
            time.sleep(60)
            continue
        _, s, c, key = todo[0]
        rec = state.get(key, {})
        # 1. a job that was submitted before and has not ended: wait for it again
        job_id, seeds = rec.get("job_id"), rec.get("seeds") or [c.get("first_seed", 101) + i for i in range(c.get("n", 1))]
        if job_id and not rec.get("final"):
            j = wait_for_job(svc, job_id, a.poll)
            if j is None:
                log(f"{key}: job {job_id} is not known by the service any more; submitting again")
                job_id = None
        if not job_id:
            # 2. wait for the GPU to be free of other users
            while True:
                used, busy = gpu_used_mib(), other_service_busy(a.other_service)
                if (used is None or used < a.gpu_idle_mib) and not busy:
                    break
                if time.time() - idle_logged > 600:
                    log(f"waiting for the GPU: {used} MiB in use, other service busy: {busy}")
                    idle_logged = time.time()
                time.sleep(30)
                if (sdir / "STOP").exists():
                    return
            data = s["_file"].read_bytes()
            try:
                job_id, hot = submit(svc, s, c, seeds, data)
            except (ValueError, OSError) as e:
                log(f"{key}: not submitted: {e}")
                save(spath, dict(key=key, final=True, status="not_submitted", error=str(e)[:500]))
                continue
            save(spath, dict(key=key, job_id=job_id, seeds=seeds, hotspot_args=hot, submitted=now()))
            log(f"{key}: job {job_id} submitted, {len(seeds)} seed(s), hotspot {hot}")
            j = wait_for_job(svc, job_id, a.poll)
            if j is None:
                log(f"{key}: job {job_id} vanished")
                continue
        got = sorted(d["seed"] for d in j.get("designs", []))
        log(f"{key}: job {job_id} {j['status']}: {len(got)} design(s) of {len(seeds)}; failed calls {len(j.get('failed_calls', []))}; {j.get('message') or ''}"[:300])
        retries = rec.get("retries", 0)
        if j["status"] == "interrupted" and retries < 2:
            missing = [x for x in seeds if x not in got]
            if missing:
                save(spath, dict(key=key, job_id=None, seeds=missing, retries=retries + 1, previous=job_id, previous_designs=got))
                continue
        save(spath, dict(key=key, job_id=job_id, final=True, status=j["status"], n_designs=len(got), n_failed_calls=len(j.get("failed_calls", []))))
        if a.after_job and got:
            import shlex
            t0 = time.time()
            try:
                r = subprocess.run(shlex.split(a.after_job), capture_output=True, text=True, timeout=3 * 3600)
                log(f"{key}: after-job command exit {r.returncode} in {time.time() - t0:.0f} s {(r.stderr or '')[-200:]}")
            except (OSError, subprocess.SubprocessError) as e:
                log(f"{key}: after-job command failed: {e!r}")


if __name__ == "__main__":
    main()
