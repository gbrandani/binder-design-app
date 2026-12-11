# The design file: mmCIF with the record of the job inside

Date: 2026-12-11, live. Operator's decisions (2026-12-11): a PDB file can be used to load a target, but outputs are mmCIF only; the user name and e-mail are in the output (it is the user's own output, which they send on); the full recipe is in the metadata of the file so that a design can be loaded and run again, with or without changes.

## What was built
- `server/jobs/design_cif.py`: `build_text` (atoms from `design.pdb` written by biotite; `auth_seq_id` and `pdbx_PDB_ins_code` of the target residues are the numbers of the user's file; chain ids stay the model's), `write_for_design`, `read_text` (refuses a file without the app's record, a newer format version, an unreadable request, or an embedded target file whose sha256 does not match).
- Categories `_bdapp_file`, `_bdapp_job`, `_bdapp_user`, `_bdapp_recipe`, `_bdapp_versions`, `_bdapp_settings`, `_bdapp_metric`, `_bdapp_generation`, `_bdapp_numbering`, `_bdapp_request.json`, `_bdapp_upload` (gzip, then base64). Text fields are written as JSON with escaped newlines, because a CIF text field cannot hold a line that starts with ";" and biotite drops empty strings; missing values are "?".
- `run_job.py`: the runner writes `design.cif` after each design (a failure to write it fails the job with a sentence); `create_job(user=, based_on=)`; `server/jobs/config.py` `LOCAL_USER` (environment variables `APP_USER_NAME`, `APP_USER_EMAIL`; empty by default); `service/app.py` `current_user`, `POST /api/design-file`, form field `based_on`.
- Page: the Downloads list offers `design.cif` instead of `design.pdb` (the 3D view still reads `design.pdb`, which stays in the job folder); New job has "Start from a design file" (fills target file, chains and ranges, hotspot atoms, length, seeds, title, rationale; shows who made it; warns when the design model or checkpoint differs; says "Started from" on the recipe card).
- `server/tools/add_design_files.py` wrote design.cif for the 28 demo designs (no request and target file in them: they cannot be loaded) and rewrote `data/demo/SHA256SUMS`; `check_demo_data.py` now requires the file.

## Measured
- Tests: `tests/test_design_cif.py` 5 tests; `tests/test_service.py` 23 (two new); browser test `live` with a design file made by "A. User" (form filled, who made it shown, a file without the record refused with a sentence, download link gives mmCIF); `tests/api_flow.py --self-test` 36 ok.
- Real run (5O45, 115 target residues, one design, 8 GB GPU, ESMFold2-Fast): `results/2026-12-api-flow/real_replay_pdl1_5o45_design_file_output.txt` (26 ok, 0 failed). design.cif is 270,620 bytes; first target residue label 1 / auth 17, last label 115 / auth 131. Run again from the file with `tests/api_rerun_from_file.py` (steps as in `real_rerun_from_design_file_output.txt`): the embedded target file is byte for byte the uploaded one (416,826 bytes) and the new job gives the same binder sequence (113 residues) and the same plddt_binder (0.8094), ipae_mean (20.294) and binder_fold_rmsd (0.409). One design, one installation.

## Not tested
- Another viewer than biotite reading the file (ChimeraX, PyMOL, Mercury): which number column each shows is not stated on the pages.
- A design file made on one installation and loaded on another (different design-model commit or checkpoint): the page warns but the effect on the design is not measured.
- A file edited by hand: the checksum covers only the embedded target file; the file is a record, not proof.
- Insertion codes in the 3D preview of the loaded target (as before).
- A job with a user name and e-mail through the real service (tested with the stand-in runner only).
