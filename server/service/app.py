"""The local service (slice 2 of build step M4, docs/app-design.md section 4): a small web API over the job runner and a one-at-a-time worker.

Run it with serve.py from the esm-env Python (FastAPI, uvicorn and python-multipart are installed there; the design and fold steps run in their own environments,
as the job runner starts them). By default the service listens on this machine only (127.0.0.1) and has no login: it is the operator's own local app. For the hosted
version it can be started on another address with the sign-in of auth.py (APP_AUTH=hf); it refuses to listen beyond this machine without it. The Biohub key is
read from the environment variable named in config.KEY_VAR by the job runner; it is never sent to a browser, written to a job folder or printed.

Routes (JSON unless noted; errors are {"detail": "<plain text>"}):
    GET  /api/status                      worker state (job running, jobs waiting), whether the Biohub key is set, upload size limit
    POST /api/inspect                     multipart: file            -> chains, residue ranges, sequences and notes of an uploaded mmCIF file
    POST /api/jobs                        multipart: file, target (repeat: A:17-131), binder_length (50-120), seed (repeat), hotspot (repeat: A:56:CG,OH, optional),
                                          title, rationale (optional)  -> 201 {id, status, jobs_ahead}; 422 if the inputs cannot be used (the text says what to change)
    GET  /api/hotspot-rules               the rules that choose which atoms of a hotspot residue are flagged (id, label, text) and the default
    POST /api/hotspot-atoms               multipart: file, target (repeat: A:17-131), residue (repeat: A:56 or A:56-58), rule, seed -> for each residue every atom with its
                                          exposed surface area, whether it is exposed and whether the rule flags it (needs biotite, which esm-env has)
    GET  /api/jobs                        every job on this machine, newest first: status, progress, message, number of designs
    GET  /api/jobs/{id}                   the full job record (job.json) with jobs_ahead (when queued) and server_time
    GET  /api/jobs/{id}/log               plain text: the last lines (?lines=N, at most 2000) of the job's log; ?seed=N gives the design model's own log of that call
    GET  /api/jobs/{id}/full-log          the full log of the job as a text file to download (server/jobs/full_log.py): request, target numbering, model input, settings,
                                          environment, every step and command, the complete logs of every program, the metrics, the list of files with SHA-256
    GET  /api/jobs/{id}/download          the whole job as one zip file (server/jobs/job_zip.py): every design (design.cif, design.pdb, the predicted complex, PAE matrix,
                                          metrics), designs.csv, the metric glossary, all sequences, the input, the request and the full log; while the job runs, the designs finished so far
    POST /api/jobs/{id}/rerun             a new job with the same inputs (for an interrupted, stopped or failed job) -> 201 {id, status, jobs_ahead}
    POST /api/jobs/{id}/stop              stop a queued or running job on request (the finished designs stay; with the sign-in on only the person who started it) -> the job; 403, 409
    GET  /data/...                        the data folder as files (index.json, metrics.json, jobs/<id>/designs/...), the same layout as data/demo
    GET  /demo/...                        the demo data of the repository (data/demo), read-only
    GET  /api/me                          who is signed in (only with APP_AUTH=hf); with the sign-in on, every route under /api/ and /data/ except /api/status and /api/me answers 401
                                          to a person who is not signed in and on the list (auth.py). A script can use the same routes with the header
                                          `Authorization: Bearer <APP_API_TOKEN>` (the secret of the operator, set only if wanted; its jobs are made by "API client")
    GET  /web/...                         the page itself (web/); /web/config.json tells the page to use this service; GET / forwards to /web/index.html
Job status: queued, running, done, failed, interrupted (see worker.py for the restart rule), stopped (on request).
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
import auth as authmod  # noqa: E402
import design_cif  # noqa: E402
import full_log  # noqa: E402
import job_zip  # noqa: E402
import local_index  # noqa: E402
import run_job  # noqa: E402
import structure  # noqa: E402
from worker import Worker  # noqa: E402

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

JOB_ID = re.compile(r"[A-Za-z0-9_]{1,60}")


def default_command(data_dir):
    return lambda job_id: [sys.executable, "-I", str(HERE.parent / "jobs" / "run_job.py"), "--data-dir", str(data_dir), "--job-id", job_id, "--execute-only"]


def nvidia_smi_ok():
    """True when a GPU answers nvidia-smi (the design model needs one)."""
    import subprocess
    try:
        return subprocess.run(["nvidia-smi", "-L"], capture_output=True, timeout=15).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


REPO = HERE.parents[1]


def create_app(data_dir=None, command=None, require_key=True, max_upload_mb=None, grace_s=10.0, web_dir=None, demo_dir=None, auth=None, deployment=None, gpu_check=None):
    """data_dir, command (job id -> argument list) and require_key are parameters so that the tests can use a stand-in for the heavy runner.
    web_dir and demo_dir (default: web/ and data/demo of the repository) are served under /web and /demo so that one address gives the page, its data and the API.
    auth: an auth.HfAuth (the sign-in of the hosted version) or None. deployment: "local" or "hosted" (what the page says about where files go; default APP_DEPLOYMENT or local).
    gpu_check: a function that says whether a GPU is there (default: nvidia-smi); used only by the hosted version, which refuses jobs when there is none."""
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
            resp.headers["Cache-Control"] = "private, no-cache" if auth and request.url.path.startswith("/data/") else "no-cache"
        return resp
    app.state.worker = worker
    deployment = deployment or os.environ.get("APP_DEPLOYMENT") or "local"
    gpu_check = gpu_check or nvidia_smi_ok
    gpu_seen = {"at": 0.0, "ok": None}

    def gpu_visible():   # asked at most once a minute; the local app does not ask (its runner has its own guard)
        import time
        if deployment != "hosted":
            return None
        if gpu_seen["ok"] is None or time.time() - gpu_seen["at"] > 60:
            gpu_seen.update(at=time.time(), ok=bool(gpu_check()))
        return gpu_seen["ok"]

    @app.middleware("http")
    async def gate(request: Request, call_next):
        # With the sign-in on, the API and the data folder of the jobs answer only to a person who is signed in and on the list. A request that changes
        # something must also come from the app's own pages (a cookie is sent by the browser also when another site posts to this address).
        # The API token of the operator's scripts (APP_API_TOKEN, auth.py) is the other way in. It is sent as a header that a browser never adds by itself, so the Origin
        # check, which guards the cookie, does not apply to it. A Bearer token that is not right is refused with its own sentence even when a cookie is also sent.
        path = request.url.path
        if auth and path.startswith(authmod.GATED) and path not in authmod.OPEN_API:
            token = auth.bearer(request)
            if token is False:
                return JSONResponse(status_code=401, content={"detail": "The API token sent in the Authorization header is not right."}, headers={"Cache-Control": "no-store"})
            if token is None:
                if not auth.user_of(request):
                    return JSONResponse(status_code=401, content={"detail": "Sign in with Hugging Face to use this part of the app."}, headers={"Cache-Control": "no-store"})
                if request.method not in authmod.SAFE_METHODS and not auth.same_origin(request):
                    return JSONResponse(status_code=403, content={"detail": "This request did not come from a page of this app."}, headers={"Cache-Control": "no-store"})
        return await call_next(request)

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
        if gpu_visible() is False:
            raise HTTPException(503, "This server has no GPU at the moment, so it cannot design binders (it can only show the pages). "
                                     "If you run this app, switch the Space to a GPU machine and try again.")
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
        return dict(service="binder design, local service", worker=worker.snapshot(), biohub_key_set=key_is_set(), gpu_visible=gpu_visible(), max_upload_mb=limit // (1024 * 1024), max_designs=config.MAX_DESIGNS,
                    recipe=config.RECIPE, settings=config.SETTINGS, versions=config.VERSIONS_DESIGN, fold_model=config.FOLD_MODEL)  # what a new job will use, for the page's recipe card

    @app.post("/api/inspect")
    async def inspect(request: Request, file: UploadFile = File(...)):
        data = await read_upload(request, file)
        if b"\x00" in data:
            raise HTTPException(422, "this does not look like a text file (an mmCIF file is expected)")
        try:
            chains = structure.read_structure(data.decode("utf-8", errors="replace"))
        except structure.StructureError as e:
            raise HTTPException(422, str(e))
        import hashlib
        return dict(file=re.sub(r"[^A-Za-z0-9._ -]", "_", os.path.basename(file.filename or "upload"))[:100], size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                    chains=structure.describe(chains), dropped_chains=structure.dropped_chains(chains))

    def current_user(request: Request):
        """Who is making this request: {"name", "email"} or None. Without a sign-in (a local run) it is the person named in APP_USER_NAME and APP_USER_EMAIL, if any."""
        if auth:
            if auth.bearer(request):
                return dict(authmod.API_USER)
            u = auth.user_of(request)
            return dict(name=f"{u['name']} ({u['username']})" if u["name"] else u["username"], email=u["email"]) if u else None
        return config.LOCAL_USER if any(config.LOCAL_USER.values()) else None

    @app.post("/api/design-file")
    async def design_file(request: Request, file: UploadFile = File(...)):
        """Read the record of a design file of this app (mmCIF written by this app) and give back what it says, so that the page can fill the New job form."""
        data = await read_upload(request, file)
        try:
            r = design_cif.read_text(data.decode("utf-8", errors="replace"))
        except design_cif.DesignFileError as e:
            raise HTTPException(422, str(e))
        import base64
        up = r.pop("upload")
        r["upload"] = None if up is None else dict(name=up["name"], sha256=up["sha256"], size_bytes=len(up["bytes"]), base64=base64.b64encode(up["bytes"]).decode())
        r["can_run_again"] = bool(r["request"] and up)
        return r

    @app.post("/api/jobs")
    async def create(request: Request, file: UploadFile = File(...), target: list[str] = Form(default=[]), binder_length: str = Form(default=""),
                     seed: list[str] = Form(default=[]), hotspot: list[str] = Form(default=[]), title: str | None = Form(default=None),
                     rationale: str | None = Form(default=None), based_on: str | None = Form(default=None)):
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
                                                         title=(title or "").strip() or None, rationale=(rationale or "").strip() or None,
                                                         user=current_user(request), based_on=(based_on or "").strip()[:200] or None))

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
    def log(job_id: str, lines: int = 200, seed: int | None = None):
        """The last lines of the log of the job; with seed=N, of the design model's own log for that call (logs/seedN/time.log)."""
        job_or_404(job_id)
        folder = data_dir / "jobs" / job_id / "logs"
        p = folder / "job.log" if seed is None else folder / f"seed{int(seed)}" / "time.log"
        if not p.exists():
            return ""
        return "\n".join(p.read_text(errors="replace").splitlines()[-max(1, min(lines, 2000)):]) + "\n"

    @app.get("/api/jobs/{job_id}/full-log", response_class=PlainTextResponse)
    def job_full_log(job_id: str):
        """The full log of the job as a text file to download: settings, every step and command, the complete logs of every program, the metrics, the list of files."""
        job_or_404(job_id)
        text = full_log.build(data_dir / "jobs" / job_id)
        return PlainTextResponse(text, headers={"Content-Disposition": f'attachment; filename="{job_id}_full_log.txt"', "Cache-Control": "no-store"})

    @app.get("/api/jobs/{job_id}/download")
    def job_download(job_id: str):
        """The whole job as one zip file to download (see server/jobs/job_zip.py for what is in it). It is the way to keep a job: a hosted server loses its jobs when it sleeps."""
        job_or_404(job_id)
        data = job_zip.build(data_dir / "jobs" / job_id)
        return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{job_id}.zip"', "Cache-Control": "no-store"})

    @app.post("/api/jobs/{job_id}/stop")
    def stop(job_id: str, request: Request):
        """Stop a queued or running job on request (decided 2026-12-16). With the sign-in on, only the person who started the job may do it, and a job of the API token
        only the token (which can stop any job: it is the operator's). The designs that are finished stay."""
        j = job_or_404(job_id)
        me, owner, made_by = current_user(request), (j.get("user") or {}).get("email"), (j.get("user") or {})
        if auth and not auth.bearer(request):
            if made_by.get("name") == authmod.API_USER["name"] and not owner:
                raise HTTPException(403, "only the API client that started this job can stop it")
            if owner and (me or {}).get("email") != owner:
                raise HTTPException(403, "only the person who started this job can stop it")
        what = worker.stop_job(job_id)
        if what == "not_active":
            raise HTTPException(409, "this job is not waiting or running any more, so there is nothing to stop")
        return dict(public(job_or_404(job_id)), server_time=run_job.now())

    @app.post("/api/jobs/{job_id}/rerun")
    def rerun(job_id: str, request: Request):
        job_or_404(job_id)
        return submit(lambda new_id: run_job.rerun_job(data_dir, job_id, new_id, user=current_user(request)))

    @app.get("/api/me")
    def me(request: Request):
        u = auth.user_of(request) if auth else None
        if auth and auth.bearer(request):   # a script that checks its token before a long batch: {"signed_in": true, "via_api_token": true}
            return dict(sign_in_required=True, signed_in=True, via_api_token=True, user=dict(username="api-client", **authmod.API_USER), login=authmod.LOGIN, logout=authmod.LOGOUT)
        return dict(sign_in_required=bool(auth), signed_in=bool(u), user=u, login=authmod.LOGIN if auth else None, logout=authmod.LOGOUT if auth else None)

    if auth:
        def page(title, text, status=200):
            import html
            return HTMLResponse(f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title><body style='font:16px sans-serif;max-width:40em;margin:3em auto;padding:0 1em'>"
                                f"<h1>{html.escape(title)}</h1><p>{html.escape(text)}</p><p><a href='/web/index.html'>Back to the app</a></p>", status_code=status,
                                headers={"Cache-Control": "no-store"})

        def cookie_args(request):
            return dict(httponly=True, samesite="lax", secure=auth.origin(request).startswith("https://"), path="/")

        @app.get(authmod.LOGIN, include_in_schema=False)
        def login(request: Request, next: str = "/web/index.html"):
            try:
                url, pending = auth.start(request, next)
            except authmod.AuthError as e:
                return page("Sign-in is not possible now", str(e), 502)
            resp = RedirectResponse(url, status_code=302)
            resp.set_cookie(authmod.PENDING, pending, max_age=600, **cookie_args(request))
            resp.headers["Cache-Control"] = "no-store"
            return resp

        @app.get(authmod.CALLBACK, include_in_schema=False)
        def callback(request: Request, code: str = "", state: str = "", error: str = ""):
            if error:
                return page("Sign-in did not finish", "Hugging Face did not complete the sign-in (" + error[:80] + ").", 400)
            try:
                info, nxt = auth.finish(request, code, state)
            except authmod.AuthError as e:
                return page("Sign-in did not work", str(e), 403)
            resp = RedirectResponse(nxt, status_code=302)
            resp.set_cookie(authmod.SESSION, auth.session_cookie(info), max_age=int(auth.ttl), **cookie_args(request))
            resp.delete_cookie(authmod.PENDING, path="/")
            resp.headers["Cache-Control"] = "no-store"
            return resp

        @app.get(authmod.LOGOUT, include_in_schema=False)
        def logout():
            resp = RedirectResponse("/web/index.html", status_code=302)
            resp.delete_cookie(authmod.SESSION, path="/")
            return resp

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/web/index.html")

    @app.get("/web/config.json", include_in_schema=False)  # must come before the mount of /web: this page uses this service, not the static demo
    def page_config():
        return dict(backend="http", deployment=deployment, dataRoot="/data", demoRoot="/demo" if demo_dir.is_dir() else None, apiRoot="/api",
                    help="help/help.json", learn="learn/learn.json", tutorial="tutorial/tutorial.json")

    app.mount("/data", StaticFiles(directory=str(data_dir)), name="data")
    if demo_dir.is_dir():
        app.mount("/demo", StaticFiles(directory=str(demo_dir)), name="demo")
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir), html=True), name="web")
    return app
