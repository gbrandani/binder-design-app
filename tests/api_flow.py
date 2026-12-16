"""Replay of what the page does, as a client of the local service's web API, with no browser (operator, 2026-12-11: the actions of the page must map to
what the scripts do, and the backend must be testable on its own).

Every step below is one call that the New job page and the job page make (web/js/backend.js, web/js/newjob.js, web/js/live.js), in the same order, with the
same form fields; the hotspot strings are built from the flagged atoms in the same way as the page does (chain:residue:atom,atom).

    # against a running service (server/start.sh), a real job: upload a structure, the rule's atoms, start, follow the stages, read the results
    python3 tests/api_flow.py --base http://127.0.0.1:8765 --upload 5o45.cif --target A:17-131 --residue A:56 --residue A:115 --residue A:123 \\
        --binder-length 50-120 --designs 1 --first-seed 101 --out /tmp/flow_out

    # without GPU, network or key: starts tests/live_server.py (the real service with a stand-in runner) and replays against it, including the refusals
    python3 tests/api_flow.py --self-test        (the test service runs in APP_SERVICE_PYTHON, default: esm-env, which has FastAPI and uvicorn)

The client itself uses the standard library only (any Python 3). Each check prints "ok" or "FAIL"; the exit code is 1 if any check failed. The key is never needed here and never printed:
the service reads it from its own environment.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = {"ok": 0, "fail": 0}


def check(cond, text):
    RESULTS["ok" if cond else "fail"] += 1
    print(("ok    " if cond else "FAIL  ") + text, flush=True)
    return bool(cond)


def multipart(fields, files):
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields:
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (name, data) in files:
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={b}"


class Client:
    def __init__(self, base):
        self.base = base.rstrip("/")

    def call(self, method, path, fields=(), files=(), raw=False):
        data, headers = None, {}
        if method == "POST":
            data, ctype = multipart(list(fields), list(files))
            headers["Content-Type"] = ctype
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                return r.status, (body.decode(errors="replace") if raw else json.loads(body))
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                return e.code, json.loads(body)
            except ValueError:
                return e.code, body


def jobs_of(r):
    """The list of jobs from the answer of GET /api/jobs (a list)."""
    return r if isinstance(r, list) else r.get("jobs", [])


def hotspot_strings(atoms_response):
    """As the page does (newjob.js hotspotArgs): for each residue the flagged atoms, residues without a flagged atom left out."""
    out = []
    for r in atoms_response["residues"]:
        names = [a["name"] for a in r["atoms"] if a["flagged"]]
        if names:
            out.append(f"{r['chain']}:{r['label']}:{','.join(names)}")
    return out


def flow(c, upload, targets, residues, rule, rule_seed, binder_length, n_designs, first_seed, title, rationale, timeout, out, stub):
    name, data = Path(upload).name, Path(upload).read_bytes()
    f = ("file", (name, data))
    # 1. what the page asks first
    s, st = c.call("GET", "/api/status")
    check(s == 200 and "worker" in st, f"status: the service answers ({st.get('service') if isinstance(st, dict) else st})")
    s, cfg = c.call("GET", "/web/config.json")
    check(s == 200 and cfg.get("backend") == "http", "the page's config.json tells it to use the service")
    # 2. the file is read (the page shows the chains table)
    s, ins = c.call("POST", "/api/inspect", files=[f])
    check(s == 200 and ins.get("chains"), f"inspect: the file has {len(ins.get('chains', [])) if s == 200 else '?'} chain(s)")
    have = {ch["chain"]: ch for ch in ins.get("chains", [])}
    for t in targets:
        ch = t.split(":")[0]
        check(ch in have, f"inspect: the chosen chain {ch} is in the file")
    # 3. the rules, then the atoms of the typed residues under the chosen rule
    s, rules = c.call("GET", "/api/hotspot-rules")
    check(s == 200 and any(r["id"] == rule for r in rules.get("rules", [])), f"hotspot rules: '{rule}' is offered (default: {rules.get('default')})")
    hot = []
    if residues:
        fields = [("target", t) for t in targets] + [("residue", r) for r in residues] + [("rule", rule), ("seed", str(rule_seed))]
        s, atoms = c.call("POST", "/api/hotspot-atoms", fields=fields, files=[f])
        if check(s == 200, f"hotspot atoms: every atom of {len(residues)} residue(s) listed with its exposed surface"):
            hot = hotspot_strings(atoms)
            check(all(a["sasa"] >= 0 for r in atoms["residues"] for a in r["atoms"]), "hotspot atoms: every atom has a surface area")
            check(all(a["exposed"] for r in atoms["residues"] for a in r["atoms"] if a["flagged"]), "hotspot atoms: only exposed atoms are flagged by the rule")
            print("      flagged:", "; ".join(hot) or "none")
    # 4. start
    fields = [("target", t) for t in targets] + [("binder_length", binder_length)] + [("seed", str(first_seed + k)) for k in range(n_designs)] + [("hotspot", h) for h in hot]
    if title:
        fields.append(("title", title))
    if rationale:
        fields.append(("rationale", rationale))
    s, job = c.call("POST", "/api/jobs", fields=fields, files=[f])
    if not check(s == 201 and job.get("id"), f"start: the job is accepted ({job})"):
        return None
    jid = job["id"]
    s, rec = c.call("GET", f"/api/jobs/{jid}")
    check(s == 200 and rec["status"] in ("queued", "running", "done"), f"job record: status {rec.get('status')}")
    check(rec["inputs"].get("hotspots") is not None and rec["inputs"].get("binder_length_range") == binder_length, "job record: the inputs are the ones sent")
    # 5. follow it as the job page does (it asks again every few seconds)
    t0, last, seen = time.time(), None, []
    while time.time() - t0 < timeout:
        s, rec = c.call("GET", f"/api/jobs/{jid}")
        stage = (rec.get("progress") or {}).get("label") or rec["status"]
        if stage != last:
            print(f"      {time.time() - t0:6.1f} s  {rec['status']:<11} {stage}", flush=True)
            seen.append(stage)
            last = stage
        if rec["status"] in ("done", "failed", "interrupted"):
            break
        time.sleep(1.0 if stub else 3.0)
    check(rec["status"] == "done", f"the job ends as done (it ended as {rec['status']}{': ' + rec['message'] if rec.get('message') else ''})")
    s, log = c.call("GET", f"/api/jobs/{jid}/log?lines=20", raw=True)
    check(s == 200, "the log can be read")
    s, listing = c.call("GET", "/api/jobs")
    check(s == 200 and any(j["id"] == jid for j in jobs_of(listing)), "the job is in the list of jobs")
    if rec["status"] != "done":
        return rec
    # 6. the results as the results page reads them
    if stub:
        check(rec.get("designs") == [], "stand-in runner: no designs, as designed")
        return rec
    check(len(rec["designs"]) == n_designs, f"results: {len(rec['designs'])} design(s) of {n_designs} asked for")
    s, mdict = c.call("GET", "/data/metrics.json")
    ids = [m["id"] for m in mdict["metrics"]] if s == 200 else []
    check(len(ids) > 0, f"the metric dictionary is served ({len(ids)} metrics)")
    s, index = c.call("GET", "/data/index.json")
    check(s == 200 and any(j["id"] == jid for j in index["jobs"]), "the finished job is in the data index (the Jobs page reads it)")
    rows = []
    for d in rec["designs"]:
        base = f"/data/jobs/{jid}/designs/{d['id']}"
        s, m = c.call("GET", base + "/metrics.json")
        if not check(s == 200, f"design {d['id']}: metrics.json is served"):
            continue
        missing = [i for i in ids if i not in m["metrics"]]
        check(not missing, f"design {d['id']}: all {len(ids)} metrics present" + (f" (missing: {', '.join(missing)})" if missing else ""))
        for fname in ("design.pdb", "design.cif", "esmfold2.cif.gz", "esmfold2.json", "sequence.json"):
            s, body = c.call("GET", f"{base}/{fname}", raw=True)
            check(s == 200, f"design {d['id']}: {fname} is served")
            if fname == "design.cif" and s == 200:
                # the file the user downloads must say what was requested, and the service must be able to read that record back
                s2, back = c.call("POST", "/api/design-file", files=[("file", ("design.cif", body.encode()))])
                check(s2 == 200 and back.get("can_run_again") is True and back["info"]["job_id"] == jid and back["info"]["design_id"] == d["id"],
                      f"design {d['id']}: the record inside design.cif is read back (job, design, request and target file)")
                check(s2 == 200 and back["request"]["targets"] == list(targets), f"design {d['id']}: the request in the file has the targets that were asked for")
        rows.append((d["id"], d["binder_length"], m["metrics"]))
        if out:
            (Path(out) / f"{jid}_{d['id']}_metrics.json").write_text(json.dumps(m, indent=1))
    if rows:
        show = [i for i in ("plddt_binder", "binder_fold_rmsd", "binder_placement_rmsd", "ipae_mean", "ipsae_d0res") if i in ids] or ids[:4]
        print("      " + "design".ljust(10) + "length".rjust(7) + "".join(i[:16].rjust(18) for i in show))
        for did, L, m in rows:
            vals = []
            for i in show:
                v = m.get(i)
                vals.append(("n/a" if v is None else f"{v:.3f}" if isinstance(v, (int, float)) else str(v)).rjust(18))
            print("      " + did.ljust(10) + str(L).rjust(7) + "".join(vals))
    if out:
        (Path(out) / f"{jid}_job.json").write_text(json.dumps(rec, indent=1))
    return rec


def refusals(c, upload):
    """What the page shows as a plain sentence: inputs the service refuses (nothing is written, nothing is queued)."""
    f = ("file", (Path(upload).name, Path(upload).read_bytes()))
    cases = [
        ("a residue range outside the chain", [("target", "A:1-9999"), ("binder_length", "50-60"), ("seed", "1")]),
        ("a chain that is not in the file", [("target", "Z:10-13"), ("binder_length", "50-60"), ("seed", "1")]),
        ("a binder length that is not a range", [("target", "A:10-13"), ("binder_length", "lots"), ("seed", "1")]),
        ("no seed", [("target", "A:10-13"), ("binder_length", "50-60")]),
    ]
    s0, before = c.call("GET", "/api/jobs")
    n0 = len(jobs_of(before)) if s0 == 200 else None
    for what, fields in cases:
        s, r = c.call("POST", "/api/jobs", fields=fields, files=[f])
        check(s in (400, 422) and isinstance(r, dict) and len(str(r.get("detail", ""))) > 10, f"refused with a message: {what} ({s}: {str(r.get('detail'))[:70] if isinstance(r, dict) else r})")
    s, after = c.call("GET", "/api/jobs")
    check(s == 200 and len(jobs_of(after)) == n0, "nothing was queued by the refused requests")
    s, r = c.call("POST", "/api/inspect", files=[("file", ("x.cif", b"this is not a structure"))])
    check(s in (400, 422) and isinstance(r, dict), f"a file that is not a structure is refused with a message ({s})")


def self_test():
    sys.path.insert(0, str(HERE))
    from test_jobs import make_cif  # noqa: E402
    # the test service needs FastAPI and uvicorn: the Python of the service (APP_SERVICE_PYTHON, as in server/start.sh), else the one running this script
    py = os.environ.get("APP_SERVICE_PYTHON") or ("/home/brandani/anaconda3/envs/esm-env/bin/python" if os.path.exists("/home/brandani/anaconda3/envs/esm-env/bin/python") else sys.executable)
    srv = subprocess.Popen([py, "-I", str(HERE / "live_server.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        line = ""
        while not line.startswith("PORT "):  # warnings of the libraries may come first
            line = srv.stdout.readline()
            if not line:
                raise SystemExit(f"the test service did not start (Python used: {py}); set APP_SERVICE_PYTHON to a Python with FastAPI and uvicorn")
        port, upload = line.split()[1], line.split()[3]
        c = Client(f"http://127.0.0.1:{port}")
        print(f"self-test: the service of tests/live_server.py on port {port} (stand-in runner, no GPU, no Biohub call)")
        rec = flow(c, upload, ["A:10-13"], ["A:11"], "exposed_top3", 1, "50-60", 2, 101, "self-test job", "a rationale", 60, None, True)
        # a job without a hotspot
        flow(c, upload, ["A:10-13"], [], "exposed_top3", 1, "50-60", 1, 5, None, None, 60, None, True)
        refusals(c, upload)
        # a runner that dies: the job ends as failed, with a message
        c.call("POST", "/_test/mode", fields=[("mode", "crash")])
        s, job = c.call("POST", "/api/jobs", fields=[("target", "A:10-13"), ("binder_length", "50-60"), ("seed", "9")], files=[("file", ("u.cif", Path(upload).read_bytes()))])
        end = time.time() + 30
        while time.time() < end:
            s, r = c.call("GET", f"/api/jobs/{job['id']}")
            if r["status"] in ("failed", "done", "interrupted"):
                break
            time.sleep(0.5)
        check(r["status"] == "failed" and r.get("message"), f"a runner that dies: the job ends as failed with a message ({r.get('message', '')[:60]})")
        s, again = c.call("POST", f"/api/jobs/{job['id']}/rerun")
        check(s == 201 and again["id"] != job["id"], "Run again: a new job from the same inputs")
        c.call("POST", "/_test/mode", fields=[("mode", "ok")])
        # the order of the queue: jobs submitted one after the other run in that order
        ids = []
        for k in range(3):
            s, j = c.call("POST", "/api/jobs", fields=[("target", "A:10-13"), ("binder_length", "50-60"), ("seed", str(20 + k))], files=[("file", ("u.cif", Path(upload).read_bytes()))])
            ids.append(j["id"])
        end = time.time() + 60
        while time.time() < end and any(c.call("GET", f"/api/jobs/{i}")[1]["status"] not in ("done", "failed") for i in ids):
            time.sleep(0.5)
        s, listing = c.call("GET", "/api/jobs")
        order = [j["id"] for j in jobs_of(listing)]
        check(ids == sorted(ids) and [i for i in order if i in ids] == ids[::-1], "three jobs submitted in a row: ids in submission order, the list shows the newest first")
    finally:
        srv.stdin.close()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()


def main():
    ap = argparse.ArgumentParser(description="Replay what the page does against the local service's API.")
    ap.add_argument("--self-test", action="store_true", help="start tests/live_server.py (stand-in runner) and replay against it")
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--upload")
    ap.add_argument("--target", action="append", metavar="CHAIN:FIRST-LAST")
    ap.add_argument("--residue", action="append", default=[], metavar="CHAIN:NUMBER")
    ap.add_argument("--rule", default="exposed_top3")
    ap.add_argument("--rule-seed", type=int, default=1)
    ap.add_argument("--binder-length", default="50-120")
    ap.add_argument("--designs", type=int, default=1)
    ap.add_argument("--first-seed", type=int, default=101)
    ap.add_argument("--title")
    ap.add_argument("--rationale")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds to wait for the job")
    ap.add_argument("--out", help="folder where the job record and the metrics of each design are saved")
    a = ap.parse_args()
    if a.self_test:
        self_test()
    else:
        if not (a.upload and a.target):
            ap.error("--upload and --target are required (or use --self-test)")
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
        flow(Client(a.base), a.upload, a.target, a.residue, a.rule, a.rule_seed, a.binder_length, a.designs, a.first_seed, a.title, a.rationale, a.timeout, a.out, False)
    print(f"\n{RESULTS['ok']} ok, {RESULTS['fail']} failed")
    sys.exit(1 if RESULTS["fail"] else 0)


if __name__ == "__main__":
    main()
