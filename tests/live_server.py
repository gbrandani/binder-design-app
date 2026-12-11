"""A local service for the browser test of the live pages (tests/browser_check.mjs, part "live"): the real service (server/service/app.py) on a temporary data
folder, with the stand-in runner of test_worker.py instead of the GPU pipeline, and no Biohub call.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I tests/live_server.py

Prints one line "PORT <n> UPLOAD <path>" when it is ready (UPLOAD: a small structure file the test can choose in the page), then serves until it is stopped.
Test-only route: POST /_test/mode with form field mode = ok | hang | crash sets what the stand-in runner does for the jobs submitted from then on.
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
os.environ.setdefault("BIOHUB_API_KEY_KU", "test-value-not-a-key")
import uvicorn  # noqa: E402
from fastapi import Form  # noqa: E402

import app as service  # noqa: E402
from test_jobs import make_pdb  # noqa: E402
from test_worker import STUB  # noqa: E402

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


def main():
    tmp = Path(tempfile.mkdtemp(prefix="live-test-"))
    data = tmp / "data"
    (data / "jobs").mkdir(parents=True)
    make_fixture(data)
    upload = tmp / "upload.pdb"
    upload.write_text(make_pdb())
    mode = {"value": "ok"}
    app = service.create_app(data, command=lambda jid: [sys.executable, "-c", STUB, str(data), jid, mode["value"]], grace_s=2.0)

    @app.post("/_test/mode")
    def set_mode(mode_value: str = Form(alias="mode")):
        mode["value"] = mode_value
        return {"mode": mode_value}

    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    import threading
    import time
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    print(f"PORT {port} UPLOAD {upload}", flush=True)
    try:
        sys.stdin.read()  # runs until the test closes our input or kills us
    finally:
        server.should_exit = True
        t.join(10)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
