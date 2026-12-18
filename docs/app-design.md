# App design (DRAFT v0.1)

Written on 2026-12-08 from a conversation with the operator. **Status: the operator agreed the main decisions marked [D] in that conversation, then reported having read this text and found it fine (2026-12-08, verbal; no change requested) and decided the validator question (section 4). Nothing described here is built.** It refines `specification.md` (what the app must do) and does not replace it; the two were aligned on 2026-12-08 (section 12).

Legend as in `specification.md`: **[D]** decided by the operator; **[R]** recommended, not yet agreed; **[O]** open; **[T]** to be tested before relying on it; **[V]** verified fact (source given). Terms: *operator* runs the app and decides its configuration; *user* submits design jobs. The app is general; the design context (it can also serve many beginners at once on one small shared GPU) is stated once, in `specification.md` section 1; nothing else here depends on it.

## 1. Principles

1. **Nothing is hidden.** Every setting that reaches the design model is shown, as a plain-language "recipe card" and as the actual specification file; every number says which predictor and which settings produced it. [D]
2. **Information, not guidance.** The app never says which design is best, never colours a number as good or bad, and has no pass/fail verdict. It gives each number, what it measures, what it does not measure, and (optionally) reference values. The user decides. [D]
3. **Continuous metrics, all designs kept.** Nothing is filtered out between the design step and the user; the table shows every design with every metric from the active validator (and from the backup validator when it is switched on, section 4). [D]
4. **Simple first screen, depth on demand.** The common path has few choices with sensible, explained defaults; everything else is one click away in an "Advanced" panel, never in a hidden menu. [R]
5. **Every job is a folder of plain files** (inputs, settings, seed, versions, timings, designs, metrics), readable without the app and rerunnable from the command line. The demo, the local app and the hosted app all use the same layout. [R]
6. **Honest about uncertainty.** Metric explanations state known limits (section 6); the help text separates what was measured, what is assumed and what is unverified. [D, from the working principles]

## 2. Architecture

**Decision [D, operator, 2026-12-08]: a plain web page (HTML, CSS, JavaScript) for the front end and Python behind it**, instead of a Gradio app. The operator will not edit the code, so the amount of code is not a cost to them; the reasons, and the costs, are:

| | Gradio (the old app) | Plain page + Python service (chosen) |
| --- | --- | --- |
| Layout, linked table / 3D viewer / plots, metric tooltips, login page, queue page, chat panel | possible, but each is a workaround inside Gradio's components | natural |
| A demo that needs no server | no: needs a running Python Space | yes: the same page reading pre-computed JSON files, as a **Static Space**, which the docs say is free for everyone and which does not need Python [V, below] |
| One front end for demo, local app and hosted app | no | yes (section 3) |
| Dependence on a framework version | high (the old app pinned one version) | low (browser standards; a few libraries copied into the repository) |
| Effort and bug surface | lowest | higher: more code, a login page and an API to write and test |
| Testing | by hand | scripted browser tests (Chrome and Node are installed on the development machine [V]; browser automation packages are not and would need the operator's approval to install) |

Costs accepted: more code to write and test; no ready-made upload, queue or streaming components, so the service writes them (small, section 4).

**Parts**

- `web/`: the front end. Plain ES modules, **no build step** at first [R]; libraries copied into the repository with their licences recorded in `docs/references.md` (3D viewer: 3Dmol.js is the candidate; plots: a small library or hand-written SVG; both [T]: licences and fit not yet checked).
- `web/js/backend.js`: the **only** place that fetches data. Two implementations behind one interface: `StaticBackend` (reads JSON files below `data/`) and `HttpBackend` (calls the Python service). A `config.json` selects one. The pages never know which one they use. [R]
- `server/`: Python service (candidate: FastAPI with uvicorn [R]) and a **worker** process that takes jobs from a queue and runs `pipeline/` scripts. Used for the local app and the hosted app.
- `pipeline/`: unchanged scripts. The worker only calls them and collects their outputs into a job folder.
- `data/demo/`: example job folders for the demo (section 9).

**Three deployments from the same code**

| | Demo | Local app | Hosted app |
| --- | --- | --- | --- |
| Where | Static Space on free hardware | the development machine (GPU) | one GPU Space |
| Backend | `StaticBackend` | `HttpBackend` + worker | `HttpBackend` + worker |
| Computes anything | no | yes | yes |
| Users | anyone with the link; no login, no user data | the operator | allow-listed users |
| Purpose | show and test the interface | full testing with the GPU | the real use |

## 3. Job record (the common data format)

A job is a folder `jobs/<job_id>/`:

- `job.json`: id, owner (hosted app only), status, timestamps, target identifier, **inputs** (target file name and sha256, chains, hotspot residues, binder length range, number of designs, seed), the user's rationale, the **recipe** (how the target is given to the model: which atoms, absolute or internal coordinates, which sequence and hotspot conditions; the resolved specification file is stored too), versions (clone commit, environment, checkpoint sha256), timings.
- `spec.yaml`: the exact specification file given to the design model.
- `designs/<design_id>/`: `design.cif` (as written by the model), `sequence.json` (binder and target sequences), `metrics.json` (section 6), `esmfold2.cif.gz`, `af2.pdb.gz`, `esmfold2.npz` and `af2.npz` (PAE matrix and per-residue confidence), `log.txt`.
- `designs.tsv`: one row per design, all metrics (the table the user sees, downloadable).
- `logs/`: guard log, run log (as today in `run_guarded.sh`).

[R] The S0 pilot already produces most of this (`results/2026-12-target-set/`); the missing parts are small.

[R, built in M4 slice 1] The jobs of this machine use the layout of `data/demo` (`DIR/jobs/<id>/job.json`, `spec.yaml`, `designs.tsv`, `inputs/`, `designs/<seed>/` with `design.pdb`, `design.cif`, `sequence.json`, `metrics.json`, `esmfold2.cif.gz`, `esmfold2.json`, `esmfold2_pae.u8`, `logs/`), not the file names of the list above (the demo's names were chosen first and the page reads them); `server/jobs/run_job.py` writes them.

[R, decided 2026-12-11, built] **The design file.** The downloaded structure is mmCIF only (`design.cif`; the app reads and writes mmCIF only: a PDB-format upload is refused with a message that says how to get the mmCIF file, decided 2026-12-16). It holds the atoms of the design (target residues with the residue numbers and insertion codes of the user's file in `auth_seq_id`, `pdbx_PDB_ins_code`; chain ids stay the model's) and, in `_bdapp_*` categories, the whole record: file format version, job and design ids, who made it (name and e-mail of the person signed in, empty when nobody is: the user's own output, which they send on), recipe, versions, settings, metrics, generation numbers, the numbering table, the exact `request.json` and the uploaded target file (gzip, base64, with its sha256). The New job page can read such a file (`POST /api/design-file`) and fill the whole form from it, so that a design can be repeated or changed. The file can be edited by anyone, so it is a record, not proof. Code: `server/jobs/design_cif.py`; the demo jobs have one without request and target file (`server/tools/add_design_files.py`).

## 4. Python service and worker [R unless marked]

- API (JSON): list targets; upload and parse a structure (chains, residues, numbering, size check); preview the recipe for given inputs; submit a job; job status and queue position; list designs of a job with metrics; fetch files; assistant (section 8); admin (section 10).
- Queue: first come, first served, one design at a time on the GPU (batch size 1) [D]; state in files or SQLite **on persistent storage**, not on the container disk [D, `specification.md` section 7]; designs appear one by one as each finishes [T].
- **Built in M4 slice 2 (local service, 2026-12-10)** [R, built; tests and a real run in `docs/logbook/2026-12-10_local-service.md`]: `server/service/` (FastAPI from `esm-env`, listening on 127.0.0.1 only). The queue is the set of job folders whose `job.json` says `queued`, oldest first, so it lives in files and a restart loses nothing but the run in progress. One job at a time; each job runs as its own process (`run_job.py --execute-only`) in its own process group, so stopping it stops the runner, the guard script and the design model together. **Progress** [D, operator delegated the choice 2026-12-10, to be checked by the operator in use]: the runner rewrites `job.json` at every stage with `status`, `progress` (stage, a plain-language label, seed k of n, when the stage started) and the designs finished so far; the page reads it and shows the stage with the time since it started and the finished designs as they appear; the runner's own messages are available as a log (nothing hidden). No remaining-time estimate is shown yet (it would need measured times for the size of the job; the measured times so far are in the logbook entries). **Restart rule** [D, operator, 2026-12-10]: a job that is running or waiting when the service starts or stops is stopped and marked `interrupted` with a message that it did not finish and that the same inputs can be run again; nothing starts again by itself; the saved inputs allow `POST /api/jobs/{id}/rerun`. Routes are listed in `server/service/app.py` and `server/service/README.md`.
- Validation per design: **ESMFold2-Fast through the Biohub API is the validator** [D, operator, 2026-12-08] (the operator's key; sent: target and binder sequences; it needs no GPU, about 4 s per design in our S0 run), then the failure profile F1 to F6 (`pipeline/target_set/failure_profile.py`). **AF2 initial guess (local, GPU) is the backup** [D]: it stays in `pipeline/`, is switched on by configuration and is not run by default. **Trigger for the backup:** the Biohub service is unavailable or the key is no longer usable; then AF2 is switched on and a proper benchmark of AF2 (the full AF2 run of the benchmark plan, about 13 h) is done before its numbers or reference values are relied on [D]. Risks of the primary choice, to be stated to users where relevant: dependence on one service and one key (rate limit 40 calls per minute for the fast model [V, measured earlier]), the service may change the model behind the name (model name and date are recorded with every design), and users' sequences leave the server [O: whose key and how users are told].
- **Why ESMFold2 first** (what is and is not shown): in our scores-only comparisons ESMFold2 gave the lower interface PAE more often (19 of 24 designs in the earlier pilot, 16 of 28 in S0) and folded nanobodies that AF2 single-sequence did not; AF2 gave the higher binder pLDDT. **None of this compares a predictor with experimental results**, so it does not show that ESMFold2 is more accurate; that comparison is the registered benchmark analysis, not yet run (section 7).
- Uploads: parsed with our own reader (`server/jobs/structure.py`), size and chain limits from configuration, no execution of anything from the file, file names never used as paths. [R] **Measured 2026-12-09** (`logbook/2026-12-09_job-runner-step1.md`): the model's YAML uses mmCIF `label_seq_id`, which differs from PDB numbers (5O45 chain A: label 1-129, PDB 17-145), and the model's own reader refused the plain PDB file of 5O45. So the app reads the upload itself, takes residue numbers as in the PDB file, converts them, hands the model a clean mmCIF with only the chosen chains and residues, stores the number table and shows results in PDB numbers. [D]
- Secrets (Biohub key, assistant provider key, mail credentials) are read from environment variables by the service, never sent to the browser, never written to a job folder or a log. [D]

## 5. Screens

1. **Help**, **Tutorial** and **Learn**. *Tutorial and Learn (decided with the operator on 2026-12-10, after a first plan of one integrated page on 2026-12-09):* two separate pages, which may be merged later when both have been used. The Tutorial is one worked example from the first choice to the last number (what to do in the app, one step per page of the walk); the Learn page explains how the method works and how the model was trained, one chapter per step plus the reading of the numbers (the earlier Learn page, the list of all metrics, is now its chapter "Reading the numbers"); the main lesson on training, "Opening the box", is where the Tutorial's pause before Generate sends the reader. *Update 2026-12-11:* each of the two is one page with a contents list at the left (the Tutorial too, one page of all steps), and the Learn chapters were put in the order of the story of one design, with a new first chapter ("The problem") and a chapter on the reference data set. Both are written one chapter at a time, each reviewed by the operator, every statement with a row in the evidence register; format and rules: `web/learn/README.md`; built by `server/tools/build_pages.py`. *Help, decided on 2026-12-09:* the help is a collection of small question-sized notes (a FAQ), each answering one question in a short answer first and a few lines of detail, and a search box that finds notes by the words of the user's question (word matching; no language model needed). Every note says where it comes from and whether it has been reviewed; a note that lists the metrics is generated from the metrics dictionary, so a metric is explained in one place only. The notes are markdown files in `web/help/questions/` (format and rules: `web/help/README.md`), built into one file by `server/tools/build_help.py`. Behind them stands one long master note per subject, "everything in one place" (the first is `how_rfd4_proteina_works.md`, still in the operator's notes); the question pages are written from the master note and name the section they come from. Embeddings are tried only if a test on real questions shows that word matching misses too often. The assistant (section 8) is a second, optional layer that reads the same notes. [D]
2. **Examples** (was "Targets"; operator, 2026-12-10). Jobs that were run before, on four targets: open one to see the page of a finished job, with the problems it shows. A resource like the Tutorial, not the way in; "bring your own target" is the New job page. **Order of the menu (operator, 2026-12-10): New job (the first page), Jobs, Learn, Tutorial, Examples, Help** (one learns before doing the tutorial). **Learn is one page** with every chapter and a contents list at the side (find a word with the browser's search); the Tutorial keeps one page per step. The status "draft" is no longer shown on the pages.
3. **New job**, as one page of steps (not a hidden wizard), each step explained and each choice shown in the recipe card on the right:
   1. Target: choose from the list or upload; viewer with chains and residue numbers; sequence strip.
   2. Hotspot: type a residue range; shown in blue on grey in the viewer and on the sequence strip [D]. **Which atoms of each residue are flagged is set by a rule chosen in a drop-down** [D, operator, 2026-12-09]: the default flags the exposed atoms of the residue (atom SASA at least 1.0 Å², the authors' own threshold) with at most 3 per residue, largest exposed surface first [D for exposed and at most 3; R for largest surface first, from `logbook/2026-12-09_hotspot-atoms.md` Measurement 5]; the other options are all exposed atoms, exposed side-chain atoms only (at most 3), 3 at random with the seed shown, and the most general one, in which the user names the atoms of every residue [D: flexible, nothing hidden]. The recipe card lists the exact atoms flagged. **Built in M4 slice 3** [R]: the rules are computed by the service (`server/jobs/hotspot_atoms.py`), the page lists every atom with its exposed surface and lets the user tick any atom (the most general rule), and the recipe card shows the exact atoms. The effect of the rules on the designs is to be tested (planned test in the logbook entry). Information shown (never warnings): number of residues and atoms, whether contiguous, spread in Å, relative burial of the selected residues (computed by us), distance to the chain termini. [R]
   3. Binder length and number of designs: a range or a fixed length (`80-80`); the page states how the length is used (drawn at random from the range for each design; the model is never told the range; section 6.1 of the help notes) and shows the total size against the limit with the measured time and memory for that size. [D for the controls; the numbers come from measurements]
   4. Advanced (closed by default, every item documented): how the target is given (recommended default: backbone atoms only as internal coordinates, plus the full target sequence and the hotspots; the alternative: absolute coordinates), the number of recycling passes ("thinking" level), sampling steps, seed. [R] Only options we have tested are offered. [R]
   5. Rationale: free text, stored with the job and exported with the results. [D; whether it is required is [O]]
   6. Review: the recipe card in plain language, the exact specification file, the validators that will run, **what leaves the server** (sequences to the validation service, text to the assistant provider if used), expected waiting time. Submit.
4. **Jobs and queue.** Own jobs, status, position, estimated waiting time (from measured times), timeline and logs, the portable settings file for download. [D]
5. **Results** (section 6).
6. **Assistant panel** (section 8), available on every screen.
7. **Admin** (operator only): all jobs, stop a job, reset a user's limit, move a job in the queue, outbox and queue health, switch the assistant on or off. [D]

## 6. Results screen

**Table** (the centre of the screen): one row per design with every metric of the active validator, sortable by any column, filterable, with a column of the design's binder length; no verdict column, no colour scale that implies good or bad (a neutral sequential scale for magnitude is allowed [R]). Selecting rows highlights them in the plots and the viewer.

**Plots**: for each metric a strip plot of all the job's designs (every point visible), a scatter plot with any two metrics on the axes (default: interface PAE against binder length), and the reference overlay (section 7). Points link to the table and the viewer.

**3D viewer** for the selected design: the design (cartoon), toggle for the predicted complex superposed on the target (ESMFold2; AF2 too when the backup is on), binder and hotspot residues highlighted, residues in contact (4.5 Å heavy-atom rule, as in F6) shown, per-residue confidence colouring, ChimeraX session or structure download.

**Design page**: sequence with per-residue confidence, PAE matrix as a heat map for each predictor, contact list, the full metric list with explanations, provenance (seed, settings, versions, times), downloads (structure, FASTA, `metrics.json`).

**Disagreement is shown, not resolved (only when the backup validator is switched on).** When the two predictors differ strongly for a design (for example one places the binder where it was designed and the other moves it away), the page shows both side by side with a neutral sentence saying that they differ, and explains that the predictors have different inputs: AF2 is given the designed pose as a starting guess, ESMFold2 sees only the sequences. [D in spirit; wording [R]]

**Shortlist**: the user marks designs and writes a short justification; exported with the summary. [D, from `specification.md` section 2]

**Metrics dictionary** (`server/metrics.json`, also used by the front end and the assistant): for each metric the name, unit, range, what it measures, what it does not, known limits and a pointer to the help text. Content, from our measurements (`docs/logbook/2026-12-08_s0-validation.md`):

| Metric | Says | Known limit (measured unless marked) |
| --- | --- | --- |
| Binder pLDDT (0 to 1) | the predictor's confidence in the binder's own fold | high for most designs even when the complex is not recovered |
| Binder fold RMSD (Å) | whether the sequence folds into the designed binder | says nothing about where the binder sits |
| Binder placement RMSD (Å) | whether the binder sits where designed, after superposing the target | for AF2 depends on the design pose given as the initial guess |
| Target RMSD (Å) | whether the predictor changed the target | for a multi-chain target the predictor may arrange the chains differently |
| Mean interface PAE (Å) | the predictor's expected position error between the two proteins | saturates at about 31 Å in AF2: failed designs sit between 22 and 29 Å and the value then carries little information |
| Minimum interface PAE (Å) | the smallest single entry of the cross blocks | our definition; one entry, noisy |
| ipSAE, ipTM | interface confidence scores | ipTM averages over chain pairs, so a multi-chain target can give a high ipTM with a poor interface PAE [hypothesis, not tested] |
| Epitope recovery (0 to 1) | share of the designed contact residues that also touch in the prediction | can be high with a wrong binder orientation |
| Hotspot contacts | hotspot atoms within 4.5 Å of the binder in the design | the design, not a prediction |

## 7. Reference values [D by the operator: reference values for experimentally tested binders; R for the form]

The operator asked for the metrics to come with reference values for experimentally tested binders, as mean and standard deviation. Recommended form [R, to be confirmed]:

1. **Show the distribution, not only mean and SD**: the metrics are bounded, skewed and often two-humped (PAE saturates, pLDDT is bounded), so mean ± SD can mislead; show the median, the 10th to 90th percentile range and the individual reference points beside the user's designs; the mean and SD can be listed in the tooltip.
2. **Show binders and non-binders** from the same experiment, so that the reader sees how much the two overlap and that no range is a guarantee.
3. **Match the predictor**: ESMFold2 references only against ESMFold2 numbers, AF2 against AF2, with the same settings.
4. **State the source and its limits** on the overlay: the experimental set, its size, how its designs were made (not necessarily by this design model), and the stratum (binder size, target) used.
5. **Switchable, off by default** [D, recommendation accepted]; the overlay never changes the table, the sorting or the colours.

Data source: the benchmark of `logbook/2026-12-04_binder-benchmark-plan.md` (3,611 experimentally tested designs). ESMFold2-Fast has been run on all of them, which is the reference set the app needs [D, 2026-12-08]; the full AF2 run (about 13 h) is **not** done and is deferred until the backup is needed (section 4). The reference values will be produced by the registered analysis of that plan restricted to ESMFold2 (a recorded deviation: the plan's primary contrast between the two predictors cannot be made without the AF2 run), not computed ad hoc beforehand, and stored as `data/reference/*.json` with the analysis version and the ESMFold2 model name and run date. Caveat from the plan: ESMFold2 may have been used in filters when the designs were chosen for ordering [not checked], which would bias its reference distributions.

## 8. Assistant [D: option (b), optional and removable; mainly an experiment at present]

- **Priority (operator, 2026-12-09):** the question-sized notes and the word-matching search (section 5, item 1) come first and must be enough on their own; the assistant is an experiment on top of the same notes, to be tried if there is time.
- **What it does:** answers questions about the interface, the inputs and the metrics, in simple language, using (a) the help notes and the metrics dictionary, handed over as context (they are short enough to include whole, so no search index at first [R]), and (b) a summary of the user's own job (inputs, settings, metrics of the designs). It explains; it does not say which design to choose or whether a design is good; it says when the documents do not cover a question and names the section it used; it declines unrelated requests. [D for the behaviour]
- **What it does not do:** no access to files other than those two sources; no code execution; no memory across users. [R]
- **Provider-neutral:** the service talks to any chat endpoint in the common chat-completions format; base URL, model name and the *name* of the environment variable that holds the key are configuration. The operator has keys for two providers for local tests: Together AI and the Sakura AI Engine (free plan, up to 10,000 calls a month, as stated by the operator). The model the operator mentioned for Together AI, and the compatibility of both services with the common format, are **not verified yet** [T]. A fixed list of test questions with expected facts is run against each candidate and the answers are recorded in the logbook before one is chosen. [R]
- **Privacy:** what leaves the server is the user's question, the help text and the job summary (no name, no email). The review step of a new job and the assistant panel say so. Which provider is acceptable for this is the operator's decision [O]; a provider whose servers are in the operator's own country is an option to weigh.
- **Limits:** a per-user cap on calls and tokens per day, a maximum question length, a global cap, a kill switch in the admin screen. [R]
- **Demo:** the panel is shown, disabled, with a sentence saying why (no server). [R]

## 9. Demo [D: simplified version on the existing Space, for showing and testing the interface; real inference stays local]

- **Content:** the four S0 targets (CD45, PD-L1, BHRF1, TNFalpha) with the 28 real designs, their predictions and metrics, built into job folders (`data/demo/`). Submitting a "new job" in the demo opens the pre-computed job of the chosen target and variant; the typed hotspot and length are displayed but do not change the result. A banner on every page says: *Demo. Nothing is computed here. The results shown are real outputs of earlier runs for four targets.* [R]
- **Hosting:** the operator's existing Space is replaced [D]. The Space is a git repository whose README header names the Space type; the documented types are `gradio`, `docker` and `static`, and a static Space serves an `index.html` [V]. The operator states that the existing app was created in March, before Hugging Face made creating Gradio and Docker Spaces a paid-plan feature, on a free account, and that it is still running (it answers on its public address [V]); the docs say the paid plan is needed "to create", so whether it can still be updated freely is not documented [T]. Whether the type of an existing Space can be changed to `static` by editing the header is [T] (the documentation describes the field but not the change); the fallback is a new Static Space under another name (Static Spaces are free for everyone [V]).
- **Local mirror of the Space [D, operator, 2026-12-08]:** the operator already keeps a git clone of the Space (its remote is the HTTPS address of the Space; the working tree equalled the last commit and an identical copy of the old app exists elsewhere in the operator's files, both checked on 2026-12-08) and wants that clone to stay aligned with Hugging Face. The demo replaces the old app **in that clone**; the old app stays in its git history.
- **Procedure** [R]: (1) set up access (section 11) [done]; (2) in the clone, **tag the old app's final state** (the tag is pushed with the first push), so the old app can be restored; (3) a deploy script builds the demo from this repository into the clone, replacing its files (README header with `sdk: static`, `index.html`, `js/`, `data/`), and the change is committed there; (4) look at it locally in a browser; (5) the operator is asked before every push; (6) after the push, open the public URL and check it.
- **Gate before the first public push:** the designs and the target structures are published. Check the licence text shipped with the model weights and the terms of the structures used [T], and that the files carry no personal information (the design files written by the model contain the operator's login name in a header; it must be removed in the demo copy) [V, seen in the S0 outputs].

## 10. Access, hosting and administration of the hosted app

Unchanged from `specification.md` sections 5 and 7 (allow-list with a one-time code, queue, per-user view, admin, outbox for mail, persistent storage). One consequence of the facts checked on 2026-12-08: the hosted app runs Python, so it cannot be a Static Space; the Hugging Face docs say Gradio and Docker Spaces require a paid plan to be **created**. The hosted app would be a Docker Space (the type that runs our own server) [R]. Whether the operator's credits count as a paid plan for creation, and the price of the paid plan if not, are **not checked** [O]. Running our own server inside the existing Gradio Space is not documented (the port setting `app_port` applies to Docker Spaces only [V]); untested [T].

## 10.1 Where the Python code runs, phase by phase [R unless marked]

A Static Space runs no Python: it serves files to the browser. Python runs only where we put a server, and only the **generation** step (RFD4) needs a GPU; the validation is an API call made by the service, so the service itself is light.

| Phase | Python runs on | Real designs | Cost |
| --- | --- | --- | --- |
| Demo (collaborator looks at the interface) | nowhere: the page runs in the browser on pre-computed files | no, pre-computed | free [V: Static Spaces are free for everyone] |
| Local testing | the development machine (its GPU) | yes | free |
| Tests with real jobs from a distance, and the course | a GPU Space (Docker), started for the test and paused afterwards | yes | T4 small $0.40/h while it runs [V]; paused time is not billed [V] |

- **Billing is by the time a Space is running, not by computation.** An upgraded Space is billed while it runs, also when idle, and does not sleep by default; pausing it stops the billing, and a sleep time can be set so that it stops itself [V, `specification.md` section 8 and the docs]. The credits therefore buy hours of running time (at $0.40/h about 475 hours of a T4 small, a hand calculation).
- **Free options that do not fit.** (a) A free CPU Space cannot run generation. (b) ZeroGPU is a free GPU for Gradio Spaces only: shared GPUs allocated per function call, a daily quota per visitor, a free account may host two such Spaces [V, docs]. It would force a Gradio front end, and RFD4 on it is untested; not recommended. (c) Running the Python service on the development machine and exposing it to the internet through a tunnel: free, but the machine must be on and is exposed; not recommended.
- **Optional, only if the collaborator must submit real jobs before a paid test:** a *pull worker*: a light Python service on the Space (page, queue, files) and the development machine as the GPU worker that fetches jobs over outbound connections, runs them and posts the results back. It needs a Python server on the Space (a Docker Space, which needs a paid plan to be created, or a custom server inside the Gradio Space, undocumented and untested [T]); the free disk is not persistent, so job state would have to live on the worker or in a store. Not built unless the operator wants it. [O]

## 11. Access to Hugging Face from the development machine

State on 2026-12-08: no Hugging Face token existed on the development machine [V: no environment variable, no cached token]. **Done the same day (option 1 below):** the operator added the public half of the machine's existing SSH key to the Hugging Face account; `ssh -T git@hf.co` then greeted the account, and `git ls-remote` of the existing Space worked (read access); a push has not been tested. The Space's repository name is not the one in its web address (an underscore became a hyphen there): the public listing of the account's Spaces gives the exact name. Host keys were checked against those published in the Hugging Face documentation, in a temporary file, without changing the operator's `known_hosts`. Options considered:

1. **SSH key (recommended [R])**: Hugging Face accepts git over SSH (`git@hf.co:...`) with a public key added in the account settings [V, docs]. The machine already has an SSH key used for GitHub; adding its *public* half to the Hugging Face account is one paste in the browser; no secret is stored anywhere new. Limit: git only (clone, push, tags); not the API calls that pause or restart a Space or change its hardware.
2. **Access token**: created in the account settings, ideally fine-grained and limited to one Space; used by `huggingface_hub` (installed in two of our environments) for API calls. A token is a secret file or variable; it would be passed in the environment of a process and never written into the repository or a log.
3. Both: the SSH key for pushes now, a limited token later for pausing and restarting the hosted Space.

[R, decided 2026-12-16, built] **Results while a job runs; arrival order; stop.** The page of a running job becomes the results page as soon as the first design is finished and takes each new design when its call ends (the selection, the sort and the shortlist stay). The table is in the order in which the designs were made, numbered 1 to n; the app never ranks (the operator, 2026-12-16: "this is something that the students should do themselves based on all the metrics"). A stop button ends a waiting job (it never starts) or a running one (the process group is stopped; the call in progress is lost; the finished designs stay; status `stopped`); with the sign-in only the person who started a job can stop it. Record: `docs/logbook/2026-12-16_live-results-and-stop.md`.

[R, decided 2026-12-18, built] **The API for the operator's scripts.** The page is a client of the HTTP API, so a script that sends the same requests runs the same code with the same fixed settings (for testing many targets and settings before a course, and for measuring time and failure rates on the real hardware). On the hosted version the API needs the browser sign-in, which a script cannot do, so there is one more way in: an operator token (`APP_API_TOKEN`, a Space secret), sent as `Authorization: Bearer <token>`. It opens the same routes as a sign-in, jobs started with it are marked as made by "API client" (and only the token can stop them), and the token may stop any job. Not decided and not built: tokens of other people (checking a person's own Hugging Face token) and a script for batches. Record: `docs/logbook/2026-12-18_api-access-for-scripts.md`.

## 12. Alignment with `specification.md`

`specification.md` was aligned with this document on 2026-12-08 (change log there). The points that changed: no pass/fail verdicts, no ranking and no filtering (principles 2 and 3; sections 1, 2.6 to 2.8, 6.4, 9 and 11 of the specification); the app is general and not only for one setting (section 1); the validator is ESMFold2-Fast with AF2 as the backup (6.4); Hugging Face is a demo for now and the GPU Space comes later (section 7); the front end is a plain web page with a Python service (this document, section 2; the specification does not name a front end). New in this document: reference values (section 7), the assistant (section 8), the recipe card, the disagreement display. The threshold analysis of `2026-12-04_binder-benchmark-plan.md` stays as a registered research analysis; it is not shown to users.

## 13. Build order and how each step is verified [R]

| Step | What | Verified by |
| --- | --- | --- |
| M0 | This document reviewed by the operator | the operator's comments recorded here |
| M1 | Job folder format; metrics dictionary; convert the S0 results into `data/demo/` | a script that rebuilds the demo data from the raw runs and compares checksums |
| M2 | Front end with `StaticBackend`: Learn, Targets, New job, Results | scripted browser run in Chrome (click-through, console free of errors, screenshots kept in `results/`); a human look |
| M2b | Help: question-sized notes and word-matching search, pilot with 16 notes and the 19 metrics | `build_help.py --check`; `tests/help_check.mjs` (right note first or among the first three, on held-out questions); browser test of the Help page |
| M3 | Deploy the demo to the Space | the operator is asked before each push; open the public URL afterwards |
| M4 | Python service and worker locally: a real job from the browser to designs and metrics. Slices (operator, 2026-12-09): 1 job runner on the command line (uploaded target to job folder); 2 local service (FastAPI, run from `esm-env`) and one-at-a-time worker; 3 page connected to the service, real New job page; 4 limits, stop, errors | a real run on the GPU; compare the job folder with a direct pipeline run; tests per slice. **Slice 1 done 2026-12-09, pushed** (`docs/logbook/2026-12-09_job-runner-step1.md`): the runner's code equals the demo data for the 28 pilot designs; PD-L1 and three-chain TNF-alpha jobs run from uploaded PDB files and open in the page **Slice 2 done 2026-12-10** (`docs/logbook/2026-12-10_local-service.md`): the service, the worker, progress and the restart rule; tests with a stand-in runner and a real run through the API. **Slice 3 built 2026-12-10** (`docs/logbook/2026-12-10_page-service-step3.md`; uncommitted until the operator agrees): the service serves the page; `HttpBackend`; the real New job page with the hotspot atom rule (surface area in the service, four rules and hand editing); Jobs list with states and the page of a waiting, running or stopped job; the numbers of the user's file shown next to the model's; one real job through the page (111.5 s); slice 4 (limits, stop on request, errors) is next |
| M5 | Assistant locally with each candidate provider | test questions, answers recorded in the logbook |
| M6 | Reference overlay | after the registered benchmark analysis has been run on the ESMFold2 data (code tested first with the permuted-label control of the plan) |
| M7 | Hosted app on a GPU Space | the test list in `specification.md` section 9 step 6 |

Every step is recorded in the logbook with exact commands, versions and results, like the pipeline steps.

## 14. Open items

[O] whether the rationale is required; [O] whether all users' jobs are visible to the operator; [O] whose Biohub key validates users' designs and how users are told; [O] the assistant provider and its privacy implications; [O] whether the operator's credits allow creating the hosted Docker Space, or a paid plan is needed; [T] whether an existing Gradio Space can be switched to `static`; [T] licences of the front-end libraries and of the model weights for a public demo; [T] incremental display of designs; [T] numbering with gaps in targets; [R] reference values in the form of section 7 (the ESMFold2-only analysis awaits the operator's go-ahead); [O] where the master note lives (now the operator's notes folder; proposed: in the repository next to the question pages, so that a script can check that every page names an existing section) and when it is moved; [O] review of the pilot notes (all are drafts); [R] a list of real questions from users, which is the only fair test of the search.

## 15. Facts checked on 2026-12-08

- Hugging Face docs (`huggingface.co/docs/hub/main/spaces-overview.md`, `spaces-config-reference.md`, `spaces-sdks-static.md`, `security-git-ssh.md`): Gradio and Docker Spaces need a paid plan to create, Static Spaces are free for everyone, free hardware has 2 vCPU and 16 GB, the free disk is not persistent, free Spaces sleep after a period without use (the page gives no number); the `sdk` field takes `gradio`, `docker` or `static`; `app_port` is for Docker; git over SSH uses `git@hf.co`.
- The operator's existing Space answers on its public address (HTTP 200) and is a Gradio app.
- Development machine: Google Chrome, Firefox and Node are installed; `huggingface_hub` is installed in the RFD4 and ESMFold2 environments; no Hugging Face credential exists; environment variables with keys for the Biohub service and for two assistant providers exist (names only checked; values never read).
