"""A local service for the browser test of the live pages (tests/browser_check.mjs, part "live"): the real service (server/service/app.py) on a temporary data
folder, with the stand-in runner of test_worker.py instead of the GPU pipeline, and no Biohub call.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I tests/live_server.py

Prints one line "PORT <n> UPLOAD <path> DESIGN <path>" when it is ready (UPLOAD: a small structure file the test can choose in the page; DESIGN: a design file of the app, made by A. User, that holds a request), then serves until it is stopped.
With the argument --auth the service is the hosted version: the sign-in is on (server/service/auth.py) against a stand-in for Hugging Face that runs in this process,
and the line also carries "PROVIDER <n>" (the stand-in's port). POST http://127.0.0.1:<n>/_test/profile with field name = prof | stranger | named chooses who the
stand-in signs in. The list of allowed people: the e-mail address prof@example.org (if Hugging Face says it is verified) and the user name teacher.
Test-only routes: POST /_test/mode with form field mode = ok | hang | crash sets what the stand-in runner does for the jobs submitted from then on.
POST /_test/make-running (job, n), /_test/add-design (job) and /_test/end-job (job, status) make a job that looks as if it were running, let its designs arrive one by one and end it,
so that the page that follows a running job can be tested (the designs come from the fixture job).
The temporary folder holds one finished job ("jfixture") made from a demo job, so that the results page of a job of this computer can be looked at.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "server" / "service"))
sys.path.insert(0, str(REPO / "server" / "jobs"))
os.environ.setdefault("BIOHUB_API_KEY_KU", "test-value-not-a-key")
import uvicorn  # noqa: E402
from fastapi import Form  # noqa: E402

import app as service  # noqa: E402
from test_jobs import make_cif  # noqa: E402
from test_worker import STUB  # noqa: E402
import test_design_cif  # noqa: E402
import design_cif  # noqa: E402

FIXTURE_FROM = "05_CD45__recipe"
FIXTURE = "jfixture"


def make_fixture(data):
    """A finished job of this computer: a demo job copied under a new id, marked local, with a numbering table as an uploaded target has."""
    src = REPO / "data" / "demo" / "jobs" / FIXTURE_FROM
    dst = data / "jobs" / FIXTURE
    shutil.copytree(src, dst)
    j = json.loads((dst / "job.json").read_text())
    for d in j["designs"]:
        d["path"] = d["path"].replace(FIXTURE_FROM, FIXTURE)
    j.update(id=FIXTURE, kind="local", status="done", created="2026-12-10T10:00:00+09:00", finished="2026-12-10T10:05:00+09:00", progress=None, message=None,
             target=FIXTURE + "_target", title="Fixture job (copy of a demo job)", demo_note="Run on this machine from an uploaded structure.")
    j["inputs"]["target_numbering"] = [dict(chain=c["id"], pdb_number=100 + k, icode="", name="XXX", model_number=k, upload_chain="A") for c in j["inputs"]["target_chains"] for k in range(1, c["residues"] + 1)]
    (dst / "job.json").write_text(json.dumps(j))


PROFILES = {"prof": dict(sub="1", preferred_username="prof", name="Prof X", email="prof@example.org", email_verified=True),
            "stranger": dict(sub="3", preferred_username="stranger", name="Some One", email="stranger@example.org", email_verified=True),
            "named": dict(sub="4", preferred_username="teacher", name="T. Eacher", email="t@example.org", email_verified=False)}


def start_provider():
    """A stand-in for Hugging Face: discovery, authorize (approves at once), token (checks the code, the PKCE verifier and the client secret) and userinfo."""
    import base64
    import hashlib
    import http.server
    import threading
    import urllib.parse
    state = dict(profile="prof", challenges={}, port=None)

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body=b"", headers=()):
            self.send_response(code)
            for k, v in headers:
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def js(self, code, obj):
            self.send(code, json.dumps(obj).encode(), [("Content-Type", "application/json")])

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            q = dict(urllib.parse.parse_qsl(u.query))
            me = f"http://127.0.0.1:{state['port']}"
            if u.path == "/.well-known/openid-configuration":
                return self.js(200, dict(authorization_endpoint=me + "/oauth/authorize", token_endpoint=me + "/oauth/token", userinfo_endpoint=me + "/oauth/userinfo"))
            if u.path == "/oauth/authorize":
                if q.get("response_type") != "code" or q.get("code_challenge_method") != "S256" or "email" not in q.get("scope", "").split():
                    return self.send(400, b"bad request")
                state["challenges"]["good-code"] = q["code_challenge"]
                back = q["redirect_uri"] + "?" + urllib.parse.urlencode(dict(code="good-code", state=q["state"]))
                return self.send(302, b"", [("Location", back)])
            if u.path == "/oauth/userinfo":
                if self.headers.get("Authorization") != "Bearer tok-" + state["profile"]:
                    return self.js(401, {})
                return self.js(200, PROFILES[state["profile"]])
            self.send(404)

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n)
            if self.path == "/_test/profile":
                state["profile"] = dict(urllib.parse.parse_qsl(body.decode()))["name"]
                return self.js(200, dict(profile=state["profile"]))
            if self.path == "/oauth/token":
                form = dict(urllib.parse.parse_qsl(body.decode()))
                want = state["challenges"].get(form.get("code"))
                got = base64.urlsafe_b64encode(hashlib.sha256(form.get("code_verifier", "").encode()).digest()).rstrip(b"=").decode()
                basic = "Basic " + base64.b64encode(b"test-client:test-secret").decode()
                if self.headers.get("Authorization") != basic or not want or want != got:
                    return self.js(400, dict(error="invalid_grant"))
                return self.js(200, dict(access_token="tok-" + state["profile"], token_type="bearer"))
            self.send(404)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    state["port"] = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, state["port"]


def main():
    use_auth = "--auth" in sys.argv
    tmp = Path(tempfile.mkdtemp(prefix="live-test-"))
    data = tmp / "data"
    (data / "jobs").mkdir(parents=True)
    make_fixture(data)
    upload = tmp / "upload.cif"
    upload.write_text(make_cif())
    # a design file of this app, as a user would send it on: the request and the target file inside (UPLOAD above), made by a named person
    src = test_design_cif.make_job(tmp / "src", user=dict(name="A. User", email="user@example.org"), upload=make_cif().encode(),
                                   request=dict(display_name="upload.cif", stored="upload.cif", targets=["A:10-13"], hotspots=["A:10:CA"], binder_length="50-60", seeds=[101, 102],
                                                title=None, rationale="a rationale written by the user"))
    design = tmp / "design.cif"
    design.write_text(design_cif.write_for_design(src, "seed101").read_text())
    mode = {"value": "ok"}
    auth, provider_port = None, None
    if use_auth:
        import auth as authmod
        provider, provider_port = start_provider()
        auth = authmod.HfAuth("test-client", "test-secret", provider_url=f"http://127.0.0.1:{provider_port}", allowed_emails=["prof@example.org"], allowed_users=["teacher"], log=lambda *a: None,
                            api_token=os.environ.get("LIVE_API_TOKEN"))   # a made-up token for a test that sends the Authorization header (none set: no way in with a header)
    app = service.create_app(data, command=lambda jid: [sys.executable, "-c", STUB, str(data), jid, mode["value"]], grace_s=2.0, auth=auth, deployment="hosted" if use_auth else "local")

    @app.post("/_test/mode")
    def set_mode(mode_value: str = Form(alias="mode")):
        mode["value"] = mode_value
        return {"mode": mode_value}

    def read_job(jid):
        return json.loads((data / "jobs" / jid / "job.json").read_text())

    def write_job(jid, j):
        tmp_file = data / "jobs" / jid / "job.json.tmp"
        tmp_file.write_text(json.dumps(j))
        os.replace(tmp_file, data / "jobs" / jid / "job.json")

    @app.post("/_test/make-running")
    def make_running(job_id: str = Form(alias="job"), n: int = Form(0)):
        """A job of this computer that the worker does not own, shown as running with n finished designs (copied from the fixture job): the test then adds designs and ends it."""
        dst = data / "jobs" / job_id
        shutil.copytree(data / "jobs" / FIXTURE, dst)
        j = read_job(job_id)
        entries = j["designs"]
        for d in entries:
            d["path"] = d["path"].replace(FIXTURE, job_id)
        j.update(id=job_id, status="running", started="2026-12-16T10:00:00+09:00", finished=None, title="Live fixture", target=job_id + "_target", designs=entries[:n], message=None,
                 progress=dict(stage="design", label="the design model is generating the binder", seed=entries[min(n, len(entries) - 1)]["seed"], seed_index=n + 1, seeds_total=len(entries),
                               stage_started="2026-12-16T10:03:00+09:00", updated="2026-12-16T10:03:00+09:00"))
        for d in entries[n:]:   # only the finished designs have files yet; add-design brings the others
            shutil.rmtree(data / "jobs" / job_id / "designs" / d["id"])
        write_job(job_id, j)
        return {"designs": n}

    @app.post("/_test/add-design")
    def add_design(job_id: str = Form(alias="job")):
        """Finish the next call of a job: the next design of the fixture joins the job (its files first, then its entry in job.json, as the runner does). Works for any job of the test."""
        j = read_job(job_id)
        pool = [dict(d, path=d["path"].replace(FIXTURE, job_id).replace("05_CD45__recipe", job_id)) for d in read_job(FIXTURE)["designs"]]
        have = {d["id"] for d in j["designs"]}
        nxt = [d for d in pool if d["id"] not in have]
        if not nxt:
            return {"added": None}
        d = nxt[0]
        src, dst = data / "jobs" / FIXTURE / "designs" / d["id"], data / "jobs" / job_id / "designs" / d["id"]
        shutil.copytree(src, dst)
        j["designs"].append(d)
        write_job(job_id, j)
        return {"added": d["id"], "n": len(j["designs"])}

    @app.post("/_test/end-job")
    def end_job(job_id: str = Form(alias="job"), status: str = Form("done")):
        j = read_job(job_id)
        j.update(status=status, finished="2026-12-16T10:09:00+09:00", progress=None, message="Finished by the test." if status == "done" else "Ended by the test.")
        write_job(job_id, j)
        return {"status": status}

    @app.get("/_test/frame")
    def frame():   # the app inside another page, as on the Hugging Face page of a Space (same address here, so that the test can look into it)
        from fastapi.responses import HTMLResponse
        return HTMLResponse('<!doctype html><title>frame</title><iframe id="f" src="/web/index.html#/new" style="width:1000px;height:700px"></iframe>')

    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    import threading
    import time
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    print(f"PORT {port} UPLOAD {upload} DESIGN {design}" + (f" PROVIDER {provider_port}" if use_auth else ""), flush=True)
    try:
        sys.stdin.read()  # runs until the test closes our input or kills us
    finally:
        server.should_exit = True
        t.join(10)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
