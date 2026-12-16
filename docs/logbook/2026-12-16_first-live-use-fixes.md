# 2026-12-16: fixes after the first live use (4BHU failure and the segments, sign-in inside Hugging Face, full job log, small page changes, new Learn figure, banner removed)

The state before these changes is GitHub commit `18591d8` and the Space commit `d8c8024`. The operator approved the decisions in sections 1 and 6 and the push to GitHub and to the Space at the end of the day.

## 1. A simple test with PDB 4BHU made every design fail
**Measured** (job `j20261216_142202_828_b838`, target chain C residues 43 to 172, hotspots C 76, 77, 79, binder length 50-120, seeds 101 to 104; `logs/seed101/time.log`):
- The design model stopped in `ValidateBatchInvariants`: `[bond_length] 5 bond(s) exceed the polymerization limit of 2.0 Å ... maximum length is 4.43 Å. First 5: B_1:SER16:C -- B_1:THR17:N = 3.54 Å`.
- Cause: the selected range has five places where residues are missing from the file (the C atom of one residue and the N atom of the next one are 3.2 to 4.4 Å apart: after residues 58, 81, 97, 129 and 157 of the file). The app numbers the kept residues 1 to 125 without a gap, so the model is told that these residues are bonded. Its check refuses such a chain.
- The page said "done" twice, "0 designs from 4 calls", listed no call and gave the reason as "ValueError: Caught ValueError in DataLoader worker process 0." only (the real error is inside the "Original Traceback" block).

**First change (the same morning, replaced by the decision below):** a selection with a break was refused before the run with a sentence naming the places. The operator decided against refusing: most PDB files have such breaks and must be accepted.

**Decided with the operator (2026-12-16): cut the selection at its breaks and give each continuous segment to the model as a chain of its own.**
- `server/jobs/structure.py`: `breaks_at`, `breaks`, `stretches`, `split_at_breaks` (a break is a C(i) to N(i+1) distance above `BOND_MAX` = 2.0 Å); `describe` (what `/api/inspect` returns) lists the breaks of each chain. The old C-alpha based `gaps` was removed.
- `server/jobs/run_job.py` `prepare`: every continuous segment of a chosen range becomes a chain of the model (B, C, D, ... in the order of the file; at most 25), all in the same coordinate group; the table keeps the number of the file, the chain of the file and the segment number (`segment`); hotspots are still typed in the numbers of the file and are mapped to the right segment; a warning in `inputs.warnings` says which residues are missing and how the selection was cut (the recipe card shows it as "Notes on the input").
- `web/js/newjob.js`: the chain table says "n breaks"; a note under the chain lists the breaks and the segments, with a button "only a-b" for each segment (it sets the range); the recipe card says that the target goes to the model as N separate chains.
- Measured with the real model and the real validator (one design each, scratch folder, the key was used for two ESMFold2 calls): 4BHU chain C 43-172 (six segments of 16, 22, 15, 31, 27 and 14 residues) gave a 59-residue binder in 96.8 s; chain C 58-81 (segments of 1 and 22 residues) gave a design in 42.5 s. The distances between the end of one segment and the start of the next in the output (5.84, 6.70, 6.63, 6.67, 5.55 Å) were close to those in the input (5.59, 6.55, 6.40, 6.51, 5.59 Å). The test folders were deleted.
- **Not measured:** how cutting the target affects the quality of the designs (the model is not told that the segments are connected or how long the missing part is); more than six segments; segments of other proteins.
- Help: new note `missing-residues`; `residue-numbering` and `design-vs-prediction` (one alternative wording) adjusted so that the help search check stays at 47 of 47 in the first three (first place: 43 of 47, before 41).
- Also changed in the same step: `design_failure_reason` takes the last error line of the last traceback (the real error of a data loader worker), with a hint for `[bond_length]`; a job in which no call gave a design ends as **failed** with the reasons; the job page says the state once, lists every call without a design with its reason and, on request, the last lines of the model's own log of that call (`GET /api/jobs/{id}/log?seed=N`); jobs written before that change that say "done" with no design are shown as failed.
- Tests: `test_jobs` (breaks, segments, hotspot mapping, limit of 25, failure reason, all calls failed), `test_service` (a range with a break is accepted, per-call log, breaks in the preview), browser test (break note, segment button, recipe card).

## 2. Sign-in did not work inside the Hugging Face page
Reported: the button gave "The sign-in attempt is not known any more (it expires after ten minutes, and it needs cookies)". The link "Open the app in its own tab to sign in" worked.
- **Cause** (found by reading the code; the browser behaviour was not tested on the Space): the app is shown inside the Hugging Face page, the browser keeps no cookie for the app there, and the sign-in remembers its attempt in a cookie.
- **Changed:** inside a frame the sign-in card and the top bar show the link to the app's own tab (the address carries `signin=1`; the own tab goes to Hugging Face by itself and removes the parameter). The error text names this case. Browser tests through a same-address frame (`/_test/frame` of the test server) and for the own-tab start.

## 3. Small page changes
- Hotspot atoms: the number after each atom is bare (no "SASA", no unit); the sentence above says "The solvent-accessible surface area (SASA), measured in Å², is shown next to the atom names for each hotspot residue".
- The default number of designs is 8 (the specification already said 8).
- The preview viewer draws chains and residues that were not chosen slightly transparent (opacity 0.45); chosen residues are not.

## 4. The full log of a job (requested by the operator for transparency, reproducibility and diagnosis)
- `server/jobs/full_log.py` builds one text file from the job folder: the request, the numbering of the target, the exact YAML, recipe, settings and versions, the environment of the run, the timeline, the complete logs of every program for every call, the validator results and metrics, the list of all files with SHA-256, the whole job record. No secret, no e-mail address. Logs longer than 400,000 bytes show their start and end and say so.
- `GET /api/jobs/{id}/full-log` sends it as a download; the button "Download the full log" is on every job page of the service (running, stopped, finished). The runner also writes `logs/full_log.txt` when a job ends.
- The runner now records: `logs/environment.json` (machine, GPU, versions of the app code (git commit, checksum list), of the design environment and of the validator environment; whether the Biohub key is set, never its value), a `stage:` line at every stage, every command with its variables, exit status and duration, and the metrics of every design.
- **Known limit:** the settings in the record are those the app writes for the design model; the model's own resolved configuration is not captured. The old jobs have no `environment.json` (the log says so).

## 5. The first Learn figure
The schematic cartoon was replaced by a ribbon cartoon of a real design: the first 24 letters of the sequence and the whole backbone of the PD-L1 example design seed 103 (`data/demo/jobs/pdl1__absolute/designs/seed103`, 71 amino acids), drawn by a small renderer in `server/tools/make_learn_figures.py` (standard library only; Catmull-Rom spline through the C-alpha atoms, ribbon width along the C=O direction, arrow heads on strands, depth-sorted shaded polygons). Helices are found from the virtual bond and torsion angles of the C-alpha trace (a rule for drawing, not DSSP, not compared with DSSP): four helices of 15, 13, 14 and 14 amino acids. The first version of the rule merged helices across tight turns (it called the structure two helices of 34 residues; the end-to-end distance of 9.5 Å showed that this was wrong) and was replaced before use. Statements FG.1 to FG.4 in the evidence register. Tests: `test_learn_reference` (figure equals the script's output; the text says what the data say).

## 6. The banner is removed everywhere (operator, 2026-12-16)
The black bar at the top ("Test version on a Hugging Face Space...", "Local app...", "Demo. Nothing is computed here...") is gone: element, style, texts, the `banner` field of the demo `index.json` and of its generator and of the local index writer, and the sentence about it in the help note `data-sent`. Browser tests check that no banner exists in the three versions.

## Checks
Python tests: test_jobs 29, test_service 26, test_worker 8, test_auth 12, test_design_cif 5, test_help_refs 6, test_learn_reference 20, all OK. `check_demo_data`: 8 jobs, 28 designs, 0 failures. Browser test (all parts except `real`): 368 checks ok, 0 problems. Help search check: 43 of 47 first, 47 of 47 in the first three.
