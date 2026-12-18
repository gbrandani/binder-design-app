# server/service/: the local service

Slice 2 of build step M4 (`docs/app-design.md` sections 4 and 13). A small web API over the job runner (`server/jobs/run_job.py`) and a one-at-a-time worker. It is the local app: it listens on this machine only (127.0.0.1), has no login, and uses the Biohub key of the person who starts it.

| File | What |
| --- | --- |
| `app.py` | the API (FastAPI); routes are listed in its docstring |
| `worker.py` | the queue and the worker (standard library only); the restart rule |
| `serve.py` | starts the service with uvicorn |
| `../jobs/hotspot_atoms.py` | the surface area of the atoms of hotspot residues and the rules that choose the flagged atoms (needs biotite, which `esm-env` has) |

## Start

**The short way:** from the repository folder

```
server/start.sh [--port 8765] [--data-dir DIR]
```

It finds the Python of the service (`APP_SERVICE_PYTHON` overrides the default, `esm-env`), says whether the environment variable that holds the Biohub key is set (the name is `KEY_VAR` in `server/jobs/config.py`; the value is never printed; without it the page opens but a job is refused with a plain message), refuses a port that is already in use, prints the address and starts the service in the terminal. Ctrl-C stops it. Tested in `tests/test_service.py` (`StartScriptTests`: no key, key set and not printed, busy port, bad port, missing Python).

**The long way** (what the script runs):

From the repository folder, with the Biohub key in the environment variable named in `server/jobs/config.py` (`KEY_VAR`) and the Python of `esm-env` (it has FastAPI, uvicorn and python-multipart; nothing else is needed):

```
/home/brandani/anaconda3/envs/esm-env/bin/python -I server/service/serve.py [--port 8765] [--data-dir DIR]
```

**Open the page at `http://127.0.0.1:8765/`** (slice 3): the service also serves the page (`/web/`), the demo data (`/demo/`) and its own data folder (`/data/`), so one address gives the whole app; `/web/config.json` is answered by the service and tells the page to use it. `python3 -m http.server` from the repository folder still shows the static demo.

The data folder (`config.DATA_DIR`, default `<RFD4 tools>/runs/app_local/data`) has the layout of `data/demo`: `index.json`, `metrics.json`, `jobs/<id>/...`. The service serves it as files under `/data/`, so the page can read finished jobs the way it reads the demo. Stop the service with Ctrl-C.

## What it does with a job

1. `POST /api/jobs` (upload + choices). The inputs are checked at once with the same code as the command line (`run_job.create_job`); a problem comes back as a plain sentence (422) and nothing is written. Otherwise the job folder is written with status `queued`.
2. The worker takes the oldest queued job and starts `run_job.py --execute-only` as a separate process in its own process group. One job at a time; each job makes one design per seed.
3. The runner keeps `job.json` up to date: `status`, `progress` (stage, plain-language label, seed k of n, when the stage started), the designs finished so far. The page reads it with `GET /api/jobs/{id}`; the runner's own messages are in `GET /api/jobs/{id}/log`.
4. When the runner ends, the data folder's `index.json` is refreshed (finished jobs only).

Statuses: `queued`, `running`, `done`, `failed` (with `message`), `interrupted` (with `message`).

## Restart rule

Decided with the operator on 2026-12-10: **when the service starts, or is stopped, a job that is running or waiting is stopped and marked `interrupted`, with a message that it did not finish and that the same inputs can be run again** (`POST /api/jobs/{id}/rerun` makes a new job with the saved inputs). Designs finished before the stop are kept in the job. Nothing starts again by itself, so a restart never spends GPU time or Biohub calls on a job nobody asked for after it.

A runner process that outlived the service (for example after the service was killed with `kill -9`) is found through the process number saved in `job.json`, checked to be this job's runner (the command line must name `run_job.py` and the job id, because the number may belong to something else after a reboot), and stopped together with the design model it started. A runner started by hand from a shell is stopped alone, not its shell's group.

## Added in slice 3

**The full log of a job** (`GET /api/jobs/{id}/full-log`, a text download; the page offers it as "Download the full log" on every job page of the service). `server/jobs/full_log.py` builds it from the files of the job folder, so it can be made for any job, also while the job runs: the request, the numbering of the target, the exact YAML given to the design model, recipe, settings and versions, the environment of the run (`logs/environment.json`: machine, GPU, versions of the app and of both Python environments, whether the Biohub key is set, never its value), the timeline of the runner (`logs/job.log`: every stage, every command with its exit status and duration, the metrics of each design), the complete logs of every program for every call, the validator results and metrics, the list of all files with size and SHA-256, and the whole job record. No secret and no e-mail address is in it. The runner also writes it to `logs/full_log.txt` when a job ends. `GET /api/jobs/{id}/log?seed=N` gives the last lines of the design model's own log of one call.

**The whole job as one zip file** (`GET /api/jobs/{id}/download`; the page offers it as "Download the whole job (zip)" on every job page and as the column "Download" of the Jobs list). `server/jobs/job_zip.py` builds it in memory from the files of the job folder (any job, also one that is still running: it then holds the designs finished so far): `README.txt`, `designs.csv` (one row per design, in the order of making), `metrics_glossary.csv`, `sequences.fasta`, `designs/<design>/` (`design.cif`, `design.pdb`, `esmfold2.cif.gz`, `esmfold2.json`, `pae.csv` from the stored bytes times the step, as the button of the design page does, `metrics.json`), `input/`, `request.json` and `full_log.txt` (no secret, no e-mail address of the starter). It is the way to keep a job on the hosted version, whose disk is erased when the Space sleeps or restarts; the hosted pages carry a notice saying so. Test: `tests/test_service.py`, `tests/test_auth.py` (behind the same gate), `tests/browser_check.mjs`.

`GET /api/hotspot-rules` and `POST /api/hotspot-atoms` (the rule that chooses which atoms of a hotspot residue are flagged; method and rules in the docstring of `hotspot_atoms.py`), `/api/inspect` also returns the residue numbers of every chain, `/api/status` returns the recipe and settings a new job will use, the static mounts above. Record: `docs/logbook/2026-12-10_page-service-step3.md`.

## Not in this slice (slice 4)

Stopping a job on request, limits (size of the queue, sequence lengths, number of designs), a reply to a job that sits in the queue for a long time. The upload size limit (`APP_MAX_UPLOAD_MB`, default 20) is the only limit now.

## Tests

```
python3 -I tests/test_worker.py                                              # queue, crash, restart rule, stopping a job with its children (stand-in runner)
/home/brandani/anaconda3/envs/esm-env/bin/python -I tests/test_service.py    # the API with the same stand-in runner
```

The real runner, GPU and Biohub were tested by hand; see `docs/logbook/2026-12-10_local-service.md`.
