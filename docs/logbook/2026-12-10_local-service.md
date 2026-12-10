# M4 slice 2: the local service, the one-at-a-time worker, progress and the restart rule

2026-12-10 (times JST). Slice 2 of build step M4 (`docs/app-design.md` sections 4 and 13): a local web service over the job runner of slice 1. The operator approved slice 1 for commit and push (done: commit e187082, origin/main) and decided three points for this slice.

## Decisions of the operator (2026-12-10)

| Point | Decision | What was built |
| --- | --- | --- |
| Where jobs and design runs live | "yes to location": the data folder `/media/brandani/data/tools/rfd4/runs/app_local/data/` and the design runs in `.../runs/app_local/<job>/seed<N>/` | `config.DATA_DIR` (default is exactly this; overridable by `APP_DATA_DIR`) |
| How progress is shown | delegated to Claude ("implement your best recommendation, I will then check") | the runner rewrites `job.json` at every stage: `status`, `progress` = {stage, plain-language label, seed k of n, when the stage started}, designs finished so far; the runner's own messages are available as a log; no time estimate is shown (it would need measured times for the size of the job) |
| A job that is running when the machine restarts | "just kill the job and indicate this can be rerun when the machine restarts", best recommendation for the rest | the **restart rule** below |

**Restart rule** (`server/service/worker.py`): when the service starts, or is stopped, every job that is `running` or `queued` is stopped and marked `interrupted`, with a message that it did not finish and that the same inputs can be run again; designs finished before the stop are kept; nothing starts again by itself. A runner process that outlived the service is found by the process number saved in `job.json`, checked to be this job's runner (command line names `run_job.py` and the job id), and stopped with the design model it started. *Choices of mine inside the rule, to be revisited if wanted:* (1) a job that was only waiting in the queue is also marked `interrupted` and not started again by itself (the operator's wording was about running jobs; re-queuing would be harmless but would spend GPU time and Biohub calls on something nobody asked for after a restart); (2) "can be rerun" is a button-ready action: `POST /api/jobs/{id}/rerun` makes a new job with the saved inputs (`request.json` and the stored upload), the old job is not touched.

## What was built

- `server/jobs/run_job.py` split into `create_job` (checks the inputs, writes the job folder, status `queued`; a few ms), `execute_job` (runs the seeds; progress; `failed` with `message` for problems and for bugs), `rerun_job`, and the command line (does both; new flag `--execute-only` for the service). The user's file name is shown but never used as a path (stored as `inputs/upload.pdb` or `upload.cif`). The `error` field of a failed job (never exercised in slice 1) is now `message`.
- `server/service/app.py` (FastAPI from `esm-env`, listens on 127.0.0.1 only, no login): `GET /api/status`, `POST /api/inspect`, `POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{id}`, `GET /api/jobs/{id}/log`, `POST /api/jobs/{id}/rerun`, and the data folder as files under `/data/`. Problems with the inputs come back as one plain sentence (422); no key set: 503; file over the limit (`APP_MAX_UPLOAD_MB`, default 20): 413. The service never returns the key, only whether it is set.
- `server/service/worker.py` (standard library): the queue is the set of job folders with status `queued`, oldest first; each job is a separate process (`run_job.py --execute-only`) in its own process group; a runner that ends without recording an end gives a `failed` job with its exit code (never a stuck job); `index.json` is refreshed after every job.
- `server/service/serve.py`, `server/service/README.md` (how to start, the rule, what is not yet in).
- `tests/test_worker.py` (8 tests, standard library, stand-in runner), `tests/test_service.py` (9 tests through the web interface, run in `esm-env`; skipped where FastAPI is missing).

## Tests

| Test | Result |
| --- | --- |
| `python3 -I tests/test_jobs.py` (slice 1, after the refactor) | 21 OK |
| `python3 -I tests/test_worker.py` | 8 OK, three runs in a row |
| `esm-env/bin/python -I tests/test_service.py` | 9 OK, two runs in a row |
| `python3 -I tests/test_help_refs.py`; `server/tools/check_demo_data.py data/demo server/metrics.json` | OK; 8 jobs, 28 designs, 0 failures |

**Mutation checks of the worker tests** (the worker file was changed in one place at a time and the tests run; the file was restored and compared afterwards):

| Change | Caught? |
| --- | --- |
| a runner that outlived the service is not killed | yes |
| no check that the process with the saved number is really this job's runner | yes |
| queued jobs are not marked interrupted at a restart | yes |
| a runner that dies without recording an end does not give a `failed` job | yes |
| the final SIGKILL of the whole process group removed (a runner that ignores SIGTERM then survives) | yes (after a test with such a runner was added; the first version of the tests did not catch it) |
| only the group leader gets SIGTERM, the group SIGKILL kept | no: **equivalent change**, the final SIGKILL of the group removes the rest, so the outcome is the same; both removed together is caught |

Two failures during test writing were test timing, not code: the stand-in runner writes `done` a few ms before its process ends, so tests wait for the worker to go idle and for `index.json` to be refreshed.

## Real runs (GPU, Biohub), through the service

Service started with `esm-env/bin/python -I server/service/serve.py` (key from the environment, never printed). PD-L1 (5O45 chain A 17-131, binder 50-120, seed 101; hotspots A:56:CG,OH A:115:CG,SD A:123:CD2,OH, as in slice 1).

| Run | What | Result |
| --- | --- | --- |
| job 1 `j20261210_162229_7bce` | upload, create, run, finish, read through the API; progress polled every second | queued to running within 1 s; stages designing (100 s), converting (6 s), then folding and assembling together (5 s; one Biohub call; the one-second polling did not catch the assembling stage separately); done in 111.3 s; `index.json` lists it; the page opens it (3D view, no console error, no failed request) |
| equality with the command-line job of slice 1 (`pdl1_5o45`, seed 101) | all files compared | `design.pdb`, `sequence.json`, `esmfold2.json` and the PAE file **byte-identical**; all 19 metrics equal; differences only in the job id, the generation time (100 s against 99 s), the GPU peak (3753 against 3677 MiB: the desktop's own use varies) and the gzip timestamp (the unpacked prediction is identical) |
| restart test A | "run again" of job 1 (new job, 14 s into the design); service stopped with Ctrl-C (SIGINT) | the service exited after 1.0 s; the job is `interrupted` with the message; GPU memory back to 499 MiB (baseline 508); runner not alive |
| restart test B | "run again" of the interrupted job; service killed with `kill -9` while the design ran | the runner stayed alive and kept the GPU (2791 MiB; the job file still said `running`), as expected for a runner started in its own session; service started again: the runner was found and stopped, the job `interrupted` with the extra sentence "A runner process from before was still alive and was stopped", GPU back to baseline, worker idle |
| restart test C | "run again" of the job interrupted by the hard kill, left to finish | done in 108.2 s; `rerun_of` points to the interrupted job; design, sequence, ESMFold2 result and all 19 metrics identical to job 1 |
| job without hotspots `j20261210_162753_5cc1` | same upload, no `hotspot` fields | done in 110 s; YAML without hotspot conditions; `hotspots` empty; `hotspot_atoms_total` and `hotspot_atoms_within_4p5_designed` are `null` and the page shows "n/a" for them; the design-side contact numbers are computed as usual; the page opens the job without error |

After the tests no design-model, runner or guard process was left (checked with `ps`) and the GPU was at its baseline. GPU runs of this slice: five jobs started, two of them stopped on purpose during the design stage; Biohub calls: three (jobs 1, C and the no-hotspot job).

**Observation (n = 3, one sequence):** three independent runs of the same inputs (command line, service, rerun after the hard kill) gave the identical design, the identical binder sequence and the identical ESMFold2 output file for it. This answers, for this one sequence, the question left open in slice 1 whether the same sequence sent twice gives the same prediction; it says nothing about other sequences, and it does not explain the difference seen for TNF-alpha seed 102 in slice 1 (a different sequence).

## Findings and limits

1. **The cleaned target file names its data block after the job**, so two jobs with identical inputs have different `input_file_sha256`. The files differ in that one word and nothing else (tested). Not changed, because it is not known whether the design model reads that name; a constant name would need a GPU check first.
2. **Page, jobs without hotspots (for slice 3):** the "Hotspot" row of the provenance box is empty, and the "hotspot residues" tick box and the legend entry are shown although nothing is marked. The metrics table is fine ("n/a").
3. **Page wording:** for a local run the provenance box says "on the pilot GPU (8 GB)".
4. **The two slice-1 jobs** (`pdl1_5o45`, `tnfa_1tnf`) have no `request.json`, so "run again" is not available for them.
5. **No login, localhost only**, and the whole data folder (including uploaded files and `work/`) is served as files. Acceptable for the operator's own machine; not for the hosted app (section 10 of the design document).
6. **Counting processes right after a kill** showed one design-model process for a fraction of a second (being cleaned up); a count a few seconds later was zero.

**Not tested:** stopping a job on request, limits (queue size, lengths, number of designs: slice 4); a two-seed job through the service (the command line did it in slice 1); the three-chain TNF-alpha target through the service; a real failed ESMFold2 call and a real out-of-memory design through the service (the runner paths were exercised in slice 1 only by tests and by reading); several people submitting at the same moment (ordering was tested with the stand-in runner only); running the service as a permanent background service (it is started by hand).

## Reproduce

```
python3 -I tests/test_worker.py
/home/brandani/anaconda3/envs/esm-env/bin/python -I tests/test_service.py
/home/brandani/anaconda3/envs/esm-env/bin/python -I server/service/serve.py        # key in the environment; Ctrl-C stops it
curl -s -X POST http://127.0.0.1:8765/api/jobs -F file=@5O45.pdb -F target=A:17-131 -F binder_length=50-120 -F seed=101 -F hotspot=A:56:CG,OH
curl -s http://127.0.0.1:8765/api/jobs/<id>          # status and progress
```

## Next

Slice 3: the page connected to the service (`HttpBackend`, a real New job page: typed hotspot atoms first, the rule menu later; check that biotite is available to the service for the solvent-accessible surface). Open for that slice: the demo data must be served next to the local data (the Tutorial uses the demo's PD-L1 jobs); how the page learns that a job is running (polling `GET /api/jobs/{id}`); the empty hotspot row (finding 2).
