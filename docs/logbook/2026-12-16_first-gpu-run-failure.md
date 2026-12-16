# 2026-12-16: the first design run on the Space (T4 small) failed; cause and fix

## What happened
The Space `gbrandani/binder-design` was switched to T4 small (running 10:15, `gpu_visible: true`, Biohub key set). A job (target chain of 162 residues, six explicit hotspot atoms, binder length 50-60, 8 seeds) ended with "0 designs, 8 failed calls, 99.8 s"; each call stopped after about 11 s (the first after 24 s) with "no design written; the cause was not found in the run logs".

## Cause (read from `logs/seed101/time.log`, 34,902 bytes, copied from the job folder through `/data/jobs/<id>/logs/seed101/time.log`)
- `rfd4-generate` stopped while importing: traceback through `rfproteina/generate.py`, `datapipes/pipeline.py`, `atomworks/ml/transforms/symmetry.py`, `openbabel_utils.py`, `openbabel/pybel.py` line 69, ending `ValueError: not enough values to unpack (expected 2, got 1)`; exit status 1, 23.8 s, 1.1 GB.
- Before it, 122 lines "Open Babel Error in openLib ... did not load properly. Error: libXrender.so.1: cannot open shared object file". The Open Babel plug-ins (125 modules in the environment's `openbabel` package) need the X11 libraries `libXrender.so.1` and `libXext.so.6` (and `libX11.so.6`, which `libxrender1` brings); the image `python:3.12-slim-bookworm` has none of them, the development machine has them. So the failure does not depend on the input: every design would have failed on the Space.
- The two other messages in the log (`CCD_MIRROR_PATH` and `PDB_MIRROR_PATH` not set) are notices of AtomWorks about optional databases, not errors.
- `guard_stdout.txt` was empty (nothing wrong with the guard script itself).

## What was changed (local, not pushed)
- `deploy/hf-space/Dockerfile`: `libxrender1 libxext6` added to the apt line.
- `server/jobs/run_job.py` `design_failure_reason`: after the out-of-memory and guard cases, a missing system library is named ("the system library libXrender.so.1 is missing in this installation (see logs/seedN/time.log)"), otherwise the error line of the last Python traceback is shown, with the path of the log; the old sentence remains only when the logs hold neither. Test added in `tests/test_jobs.py` (21 tests OK); the real log gives the library message.

## Not verified
- That the rebuilt image starts the design model: no Docker here, only the Space build shows it. Another system library may be missing; the ldd survey of the local environments (all compiled modules) listed X11 libraries only for Open Babel; the MPI, NUMA, hwloc and TBB libraries it also found belong to `nvidia-*` packages and numba and were not shown to be needed at start-up.
- Speed and memory on the T4: not measured, since no design has run yet.

## Open (for the operator)
- The job kept running 8 identical failures; a stop after the first call with the same missing-library message would save time (not done).

## Further local changes the same day (after the operator's feedback; not pushed)
- **At most 20 designs per job** (`APP_MAX_DESIGNS`, default 20): `create_job` refuses more with "at most 20 designs per job; this request asks for N" (also through the API), `/api/status` reports `max_designs`. The New job field is a number field with arrows (`min 1`, `max 20`, `step 1`); a typed number is set back inside the limits when the field is left, and a number outside them keeps Start disabled with the message "from 1 to 20" before any list of seeds is built (the page broke on a very large number because it built one seed per design). A design file with more than 20 designs fills in 20 and says so. Tests: service (21 seeds refused), browser (limits, 10^9 designs, 21 becomes 20).
- **Hotspot atoms:** the number after each atom is now written "SASA 12.3 Å²" (with a tooltip) and the paragraph above calls it solvent-accessible surface area. Browser test added.
- Tutorial step "length and seeds": states the limit.
- Browser test 328 checks, 0 problems; Python tests all OK.
