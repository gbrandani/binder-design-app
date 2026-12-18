# The whole job as one download (2026-12-18)

Date: 2026-12-18. Operator's decision (2026-12-18): no persistent storage (cost); the whole job as one download is the way to keep results, like the zip of a structure-prediction server; the single-file downloads stay.

## Why
A collaborator ran two designs on the Space, closed the app, and found the jobs gone on the next visit. The hosted app has one job list on the Space's own disk (`/data`, `APP_DATA_DIR`), which is lost when the Space stops: a restart or a rebuild (documented), and, very probably, the sleep that follows the sleep time of the Space settings (1 hour when it was created); the Space logs were not readable, so the cause is inferred, not confirmed. The records of a job carry who made it, but only to decide who may stop or re-run it; there is no storage per account. Hugging Face does not bill a sleeping Space (checked in its documentation the same day), so a long sleep time costs running hours, and it does not protect against a restart.

## What was built
- `server/jobs/job_zip.py` (standard library only): `build(job_dir)` makes the zip in memory; as a script it writes one for a job folder. Contents and layout: the docstring of the module and `server/service/README.md`. The PAE matrix is written as the page's button writes it (stored byte times the step, three decimals). Nothing is ranked: `designs.csv` has the column `number` (order of making) and keeps every design.
- Route `GET /api/jobs/{id}/download` (`server/service/app.py`), behind the same gate as the rest of `/api/`.
- The page: button "Download the whole job (zip)" first on the job page (also on the running card, where it gives the designs finished so far, and on the message of a stopped job), then the full log; a column "Download" with a link "zip" in the Jobs list; on the hosted version a notice on the Jobs page and on every job page that jobs are erased when the server sleeps or restarts. The first seed default is 1 (committed earlier the same day).
- Help note `keep-jobs` (draft); the sentences that said the disk is erased "when the Space restarts or is rebuilt" now also say "goes to sleep" (footer, New job card, `data-sent`, `deploy/hf-space/README.md`).

## Checks
`tests/test_service.py` (a job with two finished designs: contents, order, PAE numbers, FASTA, no secret in any file, 404 for an unknown or malformed id), `tests/test_auth.py` (401 without sign-in, 200 with the token), `tests/browser_check.mjs` parts live and auth (the button and its address, no notice on the local service, notice on the hosted Jobs page; 105 checks, 0 problems), help checks. A zip built from a real finished job of 20 designs (target PD-L1): 5.0 MB for 14 MB of files, `unzip -t` clean.

## Not done / not verified
- Not on the Space yet (the operator paused it; the Space gets the change when its folder is updated and pushed).
- The memory of the service holds one zip while it is sent (about 5 MB for 20 designs); not measured with several students downloading at once.
- Whether a job running while nobody has the page open keeps the Space awake is not known (the page itself asks the service every few seconds while it is open).
- The tutorial text has no step about downloading the job yet.
