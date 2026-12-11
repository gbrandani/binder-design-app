"""The local service (slice 2 of build step M4, docs/app-design.md section 4): a small web API over the job runner and a one-at-a-time worker.

Run it with serve.py from the esm-env Python (FastAPI, uvicorn and python-multipart are installed there; the design and fold steps run in their own environments,
as the job runner starts them). The service listens on this machine only (127.0.0.1) and has no login: it is the operator's own local app. The Biohub key is
read from the environment variable named in config.KEY_VAR by the job runner; it is never sent to a browser, written to a job folder or printed.

Routes (JSON unless noted; errors are {"detail": "<plain text>"}):
    GET  /api/status                      worker state (job running, jobs waiting), whether the Biohub key is set, upload size limit
    POST /api/inspect                     multipart: file            -> chains, residue ranges and sequences of an uploaded PDB/mmCIF file
    POST /api/jobs                        multipart: file, target (repeat: A:17-131), binder_length (50-120), seed (repeat), hotspot (repeat: A:56:CG,OH, optional),
                                          title, rationale (optional)  -> 201 {id, status, jobs_ahead}; 422 if the inputs cannot be used (the text says what to change)
    GET  /api/hotspot-rules               the rules that choose which atoms of a hotspot residue are flagged (id, label, text) and the default
    POST /api/hotspot-atoms               multipart: file, target (repeat: A:17-131), residue (repeat: A:56 or A:56-58), rule, seed -> for each residue every atom with its
                                          exposed surface area, whether it is exposed and whether the rule flags it (needs biotite, which esm-env has)
    GET  /api/jobs                        every job on this machine, newest first: status, progress, message, number of designs
    GET  /api/jobs/{id}                   the full job record (job.json) with jobs_ahead (when queued) and server_time
    GET  /api/jobs/{id}/log               plain text: the last lines (?lines=N, at most 2000) of the job's log
    POST /api/jobs/{id}/rerun             a new job with the same inputs (for an interrupted or failed job) -> 201 {id, status, jobs_ahead}
    GET  /data/...                        the data folder as files (index.json, metrics.json, jobs/<id>/designs/...), the same layout as data/demo
    GET  /demo/...                        the demo data of the repository (data/demo), read-only
    GET  /web/...                         the page itself (web/); /web/config.json tells the page to use this service; GET / forwards to /web/index.html
Job status: queued, running, done, failed, interrupted (see worker.py for the restart rule).
"""
import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "jobs"))
import config  # noqa: E402
import local_index  # noqa: E402
import run_job  # noqa: E402
import structure  # noqa: E402
from worker import Worker  # noqa: E402

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

JOB_ID = re.compile(r"[A-Za-z0-9_]{1,60}")


def default_command(data_dir):
    return lambda job_id: [sys.executable, "-I", str(HERE.parent / "jobs" / "run_job.py"), "--data-dir", str(data_dir), "--job-id", job_id, "--execute-only"]


REPO = HERE.parents[1]


def create_app(data_dir=None, command=None, require_key=True, max_upload_mb=None, grace_s=10.0, web_dir=None, demo_dir=None):
    """data_dir, command (job id -> argument list) and require_key are parameters so that the tests can use a stand-in for the heavy runner.
    web_dir and demo_dir (default: web/ and data/demo of the repository) are served under /web and /demo so that one address gives the page, its data and the API."""
    data_dir = Path(data_dir or config.DATA_DIR).resolve()
    (data_dir / "jobs").mkdir(parents=True, exist_ok=True)
    web_dir, demo_dir = Path(web_dir or REPO / "web"), Path(demo_dir or REPO / "data" / "demo")
    limit = (max_upload_mb or config.MAX_UPLOAD_MB) * 1024 * 1024
    worker = Worker(data_dir, command or default_command(data_dir), grace_s=grace_s)

    @asynccontextmanager
    async def lifespan(app):
        worker.start()
        local_index.write_index(data_dir)  # the list of finished jobs for the page; the worker rewrites it whenever a job ends
        yield
        worker.shutdown()

    app = FastAPI(title="binder design, local service", lifespan=lifespan)

    @app.middleware("http")
    async def pages_and_data_are_always_revalidated(request: Request, call_next):
        # The page (js, css, json) changes whenever the app is updated. Without this header a browser may keep using an old file
        # without asking (it did: a new main.js with an old backend.js, "backend.reference is not a function"). "no-cache" means:
        # keep a copy, but ask the service every time whether it is still the current one (an unchanged file answers 304, a few bytes).
        resp = await call_next(request)
        if request.url.path.startswith(("/web/", "/data/", "/demo/")):
            resp.headers["Cache-Control"] = "no-cache"
        return resp
    app.state.worker = worker

    @app.exception_handler(RequestValidationError)
    async def _validation(request, exc):  # plain text instead of the framework's list
        return JSONResponse(status_code=422, content={"detail": "; ".join(f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in exc.errors())})

    def key_is_set():
        return bool(os.environ.get(config.KEY_VAR))

    async def read_upload(request, file):
        if int(request.headers.get("content-length") or 0) > limit + 65536:
            raise HTTPException(413, f"the file is larger than {limit // (1024 * 1024)} MB")
        data = await file.read(limit + 1)
        if len(data) > limit:
            raise HTTPException(413, f"the file is larger than {limit // (1024 * 1024)} MB")
        if not data:
            raise HTTPException(422, "the file is empty")
        return data

    def job_or_404(job_id):
        j = worker.read(job_id) if JOB_ID.fullmatch(job_id) else None
        if j is None:
            raise HTTPException(404, f"no job {job_id}")
        return j

    def public(j):  # the record as the page needs it: no process numbers
        j = dict(j)
        j.pop("runner", None)
        j["jobs_ahead"] = worker.jobs_ahead(j["id"])
        return j

    def submit(make):
        if require_key and not key_is_set():
            raise HTTPException(503, f"the Biohub key is not available to the service (environment variable {config.KEY_VAR} is not set), so designs cannot be checked; "
                                     "set it and start the service again")
        for _ in range(5):
            job_id = run_job.new_job_id()
            if not (data_dir / "jobs" / job_id).exists():
                break
        try:
            job = make(job_id)
        except run_job.InputProblem as e:
            raise HTTPException(422, str(e))
        worker.notify()
        return JSONResponse(status_code=201, content=dict(id=job["id"], status=job["status"], jobs_ahead=worker.jobs_ahead(job["id"])))

    # ------------------------------------------------------------------ routes
    @app.get("/api/status")
    def status():
        return dict(service="binder design, local service", worker=worker.snapshot(), biohub_key_set=key_is_set(), max_upload_mb=limit // (1024 * 1024),
                    recipe=config.RECIPE, settings=config.SETTINGS, versions=config.VERSIONS_DESIGN, fold_model=config.FOLD_MODEL)  # what a new job will use, for the page's recipe card

    @app.post("/api/inspect")
    async def inspect(request: Request, file: UploadFile = File(...)):
        data = await read_upload(request, file)
        if b"\x00" in data:
            raise HTTPException(422, "this does not look like a text file (PDB or mmCIF)")
        try:
            chains = structure.read_structure(data.decode("utf-8", errors="replace"))
        except structure.StructureError as e:
            raise HTTPException(422, str(e))
        import hashlib
        return dict(file=re.sub(r"[^A-Za-z0-9._ -]", "_", os.path.basename(file.filename or "upload"))[:100], size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                    chains=structure.describe(chains))

    @app.post("/api/jobs")
    async def create(request: Request, file: UploadFile = File(...), target: list[str] = Form(default=[]), binder_length: str = Form(default=""),
                     seed: list[str] = Form(default=[]), hotspot: list[str] = Form(default=[]), title: str | None = Form(default=None),
                     rationale: str | None = Form(default=None)):
        data = await read_upload(request, file)
        if not target:
            raise HTTPException(422, "give at least one target chain and residue range, for example A:17-131")
        if not binder_length.strip():
            raise HTTPException(422, "give the binder length range, for example 50-120")
        try:
            seeds = [int(s) for s in seed]
        except ValueError:
            raise HTTPException(422, "seeds must be whole numbers")
        return submit(lambda job_id: run_job.create_job(data_dir, job_id, file.filename or "upload", data, target, hotspot, binder_length.strip(), seeds,
                                                         title=(title or "").strip() or None, rationale=(rationale or "").strip() or None))

    @app.get("/api/hotspot-rules")
    def hotspot_rules():
        import hotspot_atoms
        return dict(rules=hotspot_atoms.RULES, default=hotspot_atoms.DEFAULT_RULE, threshold=hotspot_atoms.THRESHOLD, probe=hotspot_atoms.PROBE, max_per_residue=hotspot_atoms.K)

    @app.post("/api/hotspot-atoms")
    async def hotspot_atoms_route(request: Request, file: UploadFile = File(...), target: list[str] = Form(default=[]), residue: list[str] = Form(default=[]),
                                  rule: str = Form(default=""), seed: str = Form(default="1")):
        data = await read_upload(request, file)
        try:
            import hotspot_atoms
        except ImportError:
            raise HTTPException(503, "the service's Python has no biotite, which the surface calculation needs")
        if not target or not residue:
            raise HTTPException(422, "give the target chains (for example A:17-131) and the hotspot residues (for example A:56)")
        try:
            seed_n = int(seed or "1")
        except ValueError:
            raise HTTPException(422, "the seed must be a whole number")

        def chain_and_range(text):
            if ":" not in text:
                raise structure.StructureError(f"cannot read {text!r}; write chain:residues, for example A:56")
            c, rng = text.split(":", 1)
            return c.strip(), rng.strip()
        try:
            chains = structure.read_structure(data.decode("utf-8", errors="replace"))
            return hotspot_atoms.hotspot_atoms(chains, [chain_and_range(t) for t in target], [chain_and_range(r) for r in residue], rule or hotspot_atoms.DEFAULT_RULE, seed_n)
        except structure.StructureError as e:
            raise HTTPException(422, str(e))

    @app.get("/api/jobs")
    def jobs():
        out = []
        for j in reversed(worker.all_jobs()):
            out.append(dict(id=j["id"], title=j["title"], status=j["status"], created=j["created"], started=j.get("started"), finished=j.get("finished"), progress=j.get("progress"),
                            message=j.get("message"), n_designs=len(j["designs"]), n_failed_calls=len(j["failed_calls"]), seeds=j["inputs"]["seeds"], rerun_of=j.get("rerun_of"),
                            jobs_ahead=worker.jobs_ahead(j["id"])))
        return dict(jobs=out, server_time=run_job.now())

    @app.get("/api/jobs/{job_id}")
    def job(job_id: str):
        return dict(public(job_or_404(job_id)), server_time=run_job.now())

    @app.get("/api/jobs/{job_id}/log", response_class=PlainTextResponse)
    def log(job_id: str, lines: int = 200):
        job_or_404(job_id)
        p = data_dir / "jobs" / job_id / "logs" / "job.log"
        if not p.exists():
            return ""
        return "\n".join(p.read_text(errors="replace").splitlines()[-max(1, min(lines, 2000)):]) + "\n"

    @app.post("/api/jobs/{job_id}/rerun")
    def rerun(job_id: str):
        job_or_404(job_id)
        return submit(lambda new_id: run_job.rerun_job(data_dir, job_id, new_id))

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/web/index.html")

    @app.get("/web/config.json", include_in_schema=False)  # must come before the mount of /web: this page uses this service, not the static demo
    def page_config():
        return dict(backend="http", dataRoot="/data", demoRoot="/demo" if demo_dir.is_dir() else None, apiRoot="/api",
                    help="help/help.json", learn="learn/learn.json", tutorial="tutorial/tutorial.json")

    app.mount("/data", StaticFiles(directory=str(data_dir)), name="data")
    if demo_dir.is_dir():
        app.mount("/demo", StaticFiles(directory=str(demo_dir)), name="demo")
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir), html=True), name="web")
    return app
