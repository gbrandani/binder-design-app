# M4 slice 3: the page connected to the service, the real New job page, the hotspot atom rule

2026-12-10 (times JST). Slice 3 of build step M4 (`docs/app-design.md` sections 4, 5 and 13). The operator approved the plan of this slice ("yes to 1-3") after the slice-2 report: connect the page to the local service, build the real New job page (typed hotspots first, then the rule menu with the surface calculation), show the demo data next to the local data, fix the blank Hotspot row and the legend of a job without hotspot, and say "this computer" instead of "pilot GPU" for local runs. Everything here is **uncommitted** at the time of writing; the operator is asked before the commit.

## What was built

| Part | Where | What it does |
| --- | --- | --- |
| One address for page, data and API | `server/service/app.py` | `GET /` forwards to `/web/index.html`; `/web/` is the page (the repository's `web/`), `/data/` the jobs of this computer, `/demo/` the repository's `data/demo` (read-only), `/api/` the service. `GET /web/config.json` is answered by the service (`backend: http`) and overrides the static file, so the same page runs with `python3 -m http.server` (demo, `backend: static`) or with the service. `index.json` of the local data folder is written at service start so that the page never meets a missing file. |
| `HttpBackend` | `web/js/backend.js` | Same methods as `StaticBackend`; reads the jobs of this computer (fresh at every call, never cached: a job changes while it runs) and the demo jobs (cached) side by side; demo paths get the page-only prefix `demo/`. Adds `status`, `jobs`, `jobLog`, `rerun`, `inspect`, `hotspotRules`, `hotspotAtoms`, `createJob`. An error from the service reaches the page as its plain-text reason. |
| Hotspot atom rule | `server/jobs/hotspot_atoms.py`; routes `GET /api/hotspot-rules`, `POST /api/hotspot-atoms` | Surface area (SASA) of every heavy atom of the chosen target residues, chain by chain, with biotite (probe 1.4 A, biotite's default points and radii; `esm-env` has biotite 1.6.0). Exposed = SASA at least 1.0 A^2. Rules: exposed, at most 3 per residue, largest surface first (default, decided 2026-12-09); all exposed; exposed side-chain atoms, at most 3; 3 random from a seed. The page lists **every atom** with its SASA and lets the user tick any atom ("edited by hand" is stated), which is the most general rule of the decision. |
| New job page | `web/js/newjob.js` (+ `createPreviewViewer` in `viewer.js`) | One page of steps: 1 file (upload, `/api/inspect`, chains table, residue range per chain in the numbers of the file, 3D preview, sequence strips); 2 hotspot (residues typed, rule, atoms to tick, facts); 3 binder length and number of designs (measured demo times on request); 4 advanced (first seed, job name; the service runs one tested configuration); 5 rationale; 6 review and start. The recipe card on the right is the exact input. Start is disabled, with the reasons written out, until the input is complete. No chain is pre-selected. |
| Jobs page, job page of a job that is not finished | `web/js/live.js` | All jobs of this computer with a state chip and the stage of a working job; demo jobs below. A waiting or running job has its own page (stage, seconds in the stage, jobs ahead, log on request, polling every 3 s) that turns into the results page when the job ends; a stopped job shows what happened and a "Run again with the same inputs" button (a stopped job with designs shows them below the message). |
| Numbering | `web/js/common.js`, `results.js` | The model numbers each target chain from 1 and the structure view and tables use those numbers. For a job made from an upload, the recipe card has a "Numbering" row ("chain B = chain A of your file, residues 17 to 131"), the hotspot is written with both numbers ("Tyr40 (A56 in your file)"), and the design page's strips and tooltips say the file number. |
| Small fixes | `common.js`, `viewer.js`, `results.js`, `run_job.py`, `learn.js` | The Hotspot row of a job without hotspot says "none given" (it was blank), the legend lists the hotspot colour only when there is a hotspot, "pilot GPU" becomes "the GPU of this computer" for local jobs, "1 designs/1 calls" singular, the Learn chapter "What this demo is" has a version for the app, the footer states what leaves the computer when a service is used (the static footer "no data are sent anywhere" would be false). |

## Decisions I took inside the approved plan (the operator may revisit them)

1. **The service serves the page** (one address) instead of two servers. [reason: no cross-origin settings; one thing to start]
2. **Targets page in the service version** lists only the four demo targets and has no "New job with this target" button: a demo target has no structure file to upload, so the New job page cannot be pre-filled from it. A target uploaded for a job belongs to that job and is not listed.
3. **No chain is selected for the user** after an upload; the table asks to tick one. The range defaults to the whole chain once ticked.
4. **While a job runs, its designs appear only when the job is done** (the page says so), not one by one as the tentative design in section 4 said. The data are there (`job.json` lists finished designs); the page does not show them yet.
5. **Rule menu:** four rules plus hand editing; the random rule's seed is a field and is stored with the request (the flagged atoms are what is stored in the job).
6. **Job ids** now contain the millisecond (`jYYYYMMDD_HHMMSS_mmm_xxxx`), see "A bug found".

## Measurements and checks

- **The surface code reproduces the earlier measurement.** `server/tools/check_hotspot_atoms.py` on the 5O45 file of the PD-L1 job (chain A 17-145): exposed atoms TYR56 CB,CD2,CE2,CZ,OH; MET115 O,CB,CG,SD; TYR123 O,CD1,CE1,CE2,CZ,OH, identical to `2026-12-09_hotspot-atoms.md` Measurement 3 (which used the exploration script, not this code). Output with the file's sha256: `results/2026-12-slice3-checks/hotspot_atoms_pdl1.txt`. The same flagged atoms came out for the cropped target A:17-131. What the check does **not** show: that the numbers are right in an absolute sense (both use biotite), or anything about design quality.
- **Python tests** (`esm-env`): `test_jobs` 21, `test_worker` 8, `test_service` 16 (7 new: the rules and their defaults, every atom reported and each rule flags what it says, the random rule reproducible from its seed, requests that cannot be used get a plain message, a residue outside the chosen range is refused, inspect gives the file's residue numbers, one address for page, data and demo), `test_help_refs` 6: all OK; `build_pages.py --check` and `build_help.py --check` OK.
- **Browser test** (`tests/browser_check.mjs`, headless Chrome; new part `live` starts `tests/live_server.py`, the real service with the stand-in runner and one finished job copied from a demo job): the whole test (all parts except `real`) gives 239 checks, 0 problems; the Tutorial part now also checks that no raw Markdown is left on any step and that every link from a step into the app opens a page. The `live` part covers Targets, Jobs, the results and design page of a local job with numbering, the whole New job flow with a file chosen through the browser's file input (chains, range, strip, hotspot atoms, hand edit, rule change resets the edit, a residue not in the file keeps Start disabled, the recipe card, Start), the page following a job to its failed state, "Run again", a running job, the Jobs list with three states, and that no request leaves the local server.
- **One real job through the page** (part `real`, run only when named): service started with `serve.py`, PD-L1 5O45 upload, chain A residues 17-131, hotspot A56, A115, A123 with the default rule (flagged: Tyr56 CB,CD2,CE2; Met115 CB,CG,SD; Tyr123 CD1,CE1,OH; 9 atoms), binder length 50-120, 1 design, seed 101. Job `j20261210_182745_323_836e`: done in 111.5 s (design 99 s, peak GPU memory 3630 MiB, 228 tokens, binder length 113), 1 design, 0 failed calls; the page showed the three stages in turn (design model, reading the design, ESMFold2-Fast) and then the results page; recipe card says "chain A of your file, residues 17 to 131" and "A56/A115/A123 in your file". Metrics of this one design (only reported, not judged): mean interface PAE 20.29 A, binder pLDDT 0.809, 7 of 9 hotspot atoms within 4.5 A of the designed binder. Screenshots are in the scratch folder of the session only.

## A bug found by the new tests

The queue and the job list sort by (`created`, `id`). `created` has a resolution of one second and the id ended in 4 random hex digits, so **two jobs submitted in the same second ran in random order** (slice 2's test of the order passed by luck once and failed the next time). The id now contains the milliseconds before the random digits, which makes the order the order of submission. Old job ids keep working (they sort among themselves as before). Not a problem for a person clicking, a problem for a script or a double click.

## Tutorial steps 2 to 10 and Learn status

Written after the page worked, so that they describe the real page: the example is the PD-L1 demo job (four designs) and the real job above; every number in them was read from `data/demo` or from the real job and has a row (TU.1 to TU.46) in the evidence register (outside the repository). All nine Learn chapters and all ten Tutorial steps are now `draft` and wait for the operator's review. The numbers of the tables in steps 4, 8 and 9 are typed text, not checked against the data by a test.

## What was not tested, or is not built

- Stop on request, limits on the size of a job, and what the page does with a very large number of designs (slice 4). The New job page does not enforce any limit; a job that does not fit stops with an error that its page shows.
- A real failure of the Biohub call or a GPU out-of-memory inside a job started from the page; concurrent submissions from two browser windows; the service running permanently as a daemon; a structure in mmCIF format through the service or the page (the reader is tested on mmCIF in `test_jobs`, not through the page); an upload with insertion codes in the 3D preview (the 3D view selects by number only).
- The effect of the four atom rules on the designs (the planned test of `2026-12-09_hotspot-atoms.md`), the hotspot facts that need more than the C-alpha positions (burial, distance to chain ends).
- Several targets with a total of more than the measured limit (about 530 residues, fp32, batch 1) are accepted by the page.
- The Learn chapters' references to "the New job page" describe the page of this slice only partly; the Tutorial steps are written against this page afterwards.

## Commands

```
python3 server/tools/build_pages.py --check ; python3 server/tools/build_help.py --check
/home/brandani/anaconda3/envs/esm-env/bin/python -I tests/test_jobs.py        # also test_worker.py, test_service.py, test_help_refs.py
TMPDIR=<scratch> node tests/browser_check.mjs <screenshot folder>             # all parts; "... live" for the service part only
/home/brandani/anaconda3/envs/esm-env/bin/python -I server/service/serve.py --port 8765     # the service (key in BIOHUB_API_KEY_KU); open http://127.0.0.1:8765/
LIVE_URL=http://127.0.0.1:8765 REAL_UPLOAD=<5O45 PDB> TMPDIR=<scratch> node tests/browser_check.mjs <folder> real   # one real job through the page
/home/brandani/anaconda3/envs/esm-env/bin/python -I server/tools/check_hotspot_atoms.py <5O45 PDB>
```
