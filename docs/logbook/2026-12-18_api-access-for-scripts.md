# 2026-12-18: an API token for the operator's scripts

**Question (operator, 2026-12-17):** can the Hugging Face server be called by a script, as if the students were submitting jobs, so that sets of designs for sets of targets can be tested on the GPU before a course?

**Answer.** Yes: the page is only a client of the HTTP API (`POST /api/jobs`, `GET /api/jobs/{id}`, `/data/...`), so a script sending the same requests uses the same code and the same fixed settings. What was missing on the hosted version is a way in: every route under `/api/` and `/data/` needs the signed cookie that the browser sign-in with Hugging Face sets, and a script cannot do that sign-in.

**Options put to the operator (2026-12-17):** (A) a token of the operator, a Space secret, sent as a header; (B) a person's own Hugging Face token, checked with Hugging Face and then against the same list; (C) the browser cookie copied into the script. The operator chose A on 2026-12-18 (reasons: one user for now; the server holds one secret and receives nobody's Hugging Face token; B can be added later without changing a script except the header).

## What was built (not committed, not pushed)
- `server/service/auth.py`: `APP_API_TOKEN` (optional). At least 32 characters or the service refuses to start (with the command that makes a token). Only the SHA-256 of the token is kept in memory. `HfAuth.bearer(request)` returns True (right token), False (a Bearer token that is not right), None (no token set up, or no Bearer header; the cookie decides). Digests are compared with `hmac.compare_digest`. Only the `Authorization` header is read, never the address (addresses end up in logs).
- `server/service/app.py`:
  - the gate lets a right token through on the same routes as a sign-in (`/api/` and `/data/`, except the open ones); the Origin check is not applied to it (it guards the cookie, which a browser sends by itself; a browser never adds this header by itself); a wrong Bearer token answers 401 with its own sentence ("The API token sent in the Authorization header is not right."), also when a good cookie is sent as well;
  - jobs made with the token have `user = {"name": "API client", "email": ""}` (in `job.json` and in the design files); a signed-in person's name always carries the user name in brackets or is the user name (which has no spaces), so the two cannot be mixed up;
  - stop: a job of the API client can be stopped only with the token; the token may stop any job (it is the operator's); the rule for people is unchanged;
  - `GET /api/me` with the token answers `signed_in: true, via_api_token: true` (a script can check its token before a long batch; `/api/me` is an open route, so with a wrong token it simply says `signed_in: false`).
- `tests/test_auth.py`: 7 new tests (20 in all): the token opens the routes and nothing is set as a cookie; wrong forms of the header are refused (altered, longer, empty, not ASCII, another scheme, the token in the address); no Origin needed; the job is the API client's; stop in both directions; a rerun by a person is the person's job; without a token set up the header does nothing; the token is not kept or shown.
- `deploy/hf-space/README.md`, `deploy/hf-space/Dockerfile` (comment), `docs/app-design.md`.

## Facts found while reading the code (not changed)
- `GET /api/jobs` lists every job of the app to every person on the list: **students on the Space would see the jobs of an API batch** in the Jobs list and could open them (and re-run them, which makes a job of their own). This was already so ("every person on the list sees all jobs", `deploy/hf-space/README.md`). Per-person lists are not built.
- A job whose starter has no e-mail address in the record can be stopped by any person on the list (the owner check compares e-mail addresses). It only matters for an account allowed by user name whose e-mail Hugging Face does not give. Not changed.

## Measured on the real Space (2026-12-18, GitHub 5c4172d, Space 0fda573, stage RUNNING on t4-small from 10:49 local time; read-only calls, no job was submitted)
- The Hugging Face proxy passes the `Authorization` header to the app: a wrong token to `/api/jobs` answered 401 with "The API token sent in the Authorization header is not right."; no header answered 401 with the sign-in sentence.
- The operator's real token (set as the Space secret `APP_API_TOKEN` and in `~/.bashrc`, 43 characters) is accepted: `/api/me` answered `signed_in: true, via_api_token: true`, `/api/jobs` and `/data/index.json` answered 200. `/api/status` (open) showed `gpu_visible: true`, `biohub_key_set: true`, the worker idle. The token was sent from a header file, never in a command line, and never printed.
- The Space had been paused when it was pushed to (a push does not start a paused Space) and was started by the operator in the settings page (the first try gave "403 Invalid or expired CSRF token" from the Hugging Face page, which a refresh of the page cured). Pause to RUNNING took about 9 minutes (10:40 paused, 10:43 building, 10:45 app starting, 10:49 running).

## Not measured / not verified
- Whether setting or changing a Space secret restarts the Space (and so erases its disk): not determined (the secret was set while the Space was paused, and the restart that followed rebuilt it anyway).
- The batch script itself (nothing written yet), the time per design on a T4, and the cost of a large batch.
- One run of `tests/test_worker.py` (unchanged, passed 11 of 11 before) showed 1 error; the error text was not kept, and 10 further runs (6 alone, 4 each after `test_service.py`) passed. Cause unknown; the test files and `worker.py` were not changed in this task.
