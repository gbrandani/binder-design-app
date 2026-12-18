# Logbook

One file per piece of work, named `YYYY-MM-DD_short-title.md`. The logbook exists so that the work can be understood and repeated later, by a person or by a language model, without anyone remembering how it went. Write the reasoning, not only the result.

## Conventions

- **Times** are local time on the machine (JST, UTC+9) unless marked UTC.
- **Commands** are given exactly as they were run, in a code block. If a script was run, the script is in `pipeline/` (or `pipeline/exploration/` for scripts kept exactly as they were run) and the entry names it.
- **Numbers** come from a named artifact (a log, a table, a JSON file in `results/`). If a number comes from somewhere else, the entry says so.
- **Status tags** for claims: `[verified]` (checked, with the source named), `[measured]` (measured here, with the artifact named), `[not tested]`, `[unverified]` (stated by a source or remembered, not checked here).
- **Retroactive entries** (written after the fact from logs, saved scripts and the working session) say so at the top. Anything that could not be reconstructed is listed under "Gaps".
- **Mistakes and dead ends are recorded**, with how they were found and fixed.
- **Paths.** Entries dated before 2026-12-03 name the first folder layout of the machine (`/media/brandani/data/rfd4`, `.../rfd3`, `.../af2`, and the RFD4 code at `.../rfd4/src`). On 2026-12-03 these became `/media/brandani/data/tools/<tool>` (environment, weights, runs) and `/media/brandani/data/third_party/<name>` (code of other projects, pinned to a commit); see the entry of that day. Old entries are not rewritten.
- **Sources.** A measurement is recorded here with the command or script and the files it used. Which statement of the app or of a page rests on which source or measurement, and how far it was checked, is kept outside this repository, in the operator's project folder (rule of the operator, 2026-12-09); a statement of fact in an entry should still name where it comes from (`R<n>` of `docs/references.md`, a file, or another entry) or say `our reading` or `not checked`.
- **Never record** secrets (keys, tokens, passwords) or personal data.

## Entry template

```markdown
# <title>

Date, machine, retroactive or live.

## Aim
## What was done (exact commands, scripts, inputs)
## Results (with the artifact each number comes from)
## Problems and how they were solved
## Interpretation and caveats
## Gaps (what could not be reconstructed or was not tested)
## Artifacts and sources
```

## Entries

| Date | Entry |
| --- | --- |
| 2026-12-02 | [Install the RFD4-Proteina environment](2026-12-02_environment-install.md) |
| 2026-12-02 | [First generation tests](2026-12-02_first-generation-tests.md) |
| 2026-12-02 | [Size scaling on official benchmark targets](2026-12-02_size-scaling-benchmarks.md) |
| 2026-12-02 | [AlphaFold2 initial-guess check of RFD4 designs](2026-12-02_af2-initial-guess-check.md) |
| 2026-12-03 | [A guarded run with the 438-residue target](2026-12-03_guarded-run-438-residues.md) |
| 2026-12-03 | [Hosting research (Hugging Face)](2026-12-03_hosting-research.md) |
| 2026-12-03 | [Move to the tools/ and third_party/ layout, and the RFD4 commit](2026-12-03_move-to-tools-layout.md) |
| 2026-12-03 | [First nanobody (VHH) tests: generation and the AF2 check](2026-12-03_nanobody-first-tests.md) |
| 2026-12-03 | [Positive controls for the AF2 check: native nanobody-antigen structures](2026-12-03_nanobody-positive-controls.md) |
| 2026-12-04 | [Nanobody controls, part 2: AF2 diagnostics and ESMFold2](2026-12-04_nanobody-controls-esmfold2.md) |
| 2026-12-04 | [Literature check: nanobody structure prediction and design](2026-12-04_nanobody-literature-check.md) |
| 2026-12-04 | [Benchmark of AF2 and ESMFold2-Fast on tested mini-binders: analysis plan (draft)](2026-12-04_binder-benchmark-plan.md) |
| 2026-12-04 | [Hotspot choice and failure modes: plan (parts A and C drafted, B outline)](2026-12-04_hotspot-and-failure-modes-plan.md) |
| 2026-12-08 | [Running the pipeline on sets of targets: plan for layer 1](2026-12-08_target-set-plan.md) |
| 2026-12-08 | [Building and checking the recommended-recipe input for PD-L1 (no generation)](2026-12-08_recipe-input-check-pdl1.md) |
| 2026-12-08 | [S0 pilot of the target-set plan: generation of 32 designs (recipe and shipped absolute inputs)](2026-12-08_s0-pilot-generation.md) |
| 2026-12-08 | [S0 pilot of the target-set plan: validation of the 28 designs (ESMFold2-Fast, AF2, failure profile)](2026-12-08_s0-validation.md) |
| 2026-12-08 | [App design (draft v0.1): architecture, screens, reference values, assistant, demo](../app-design.md) |
| 2026-12-08 | [Build step M1: demo data from the S0 pilot (ESMFold2-Fast only), metrics dictionary, builder and checker](2026-12-08_demo-data-m1.md) |
| 2026-12-08 | [Build step M2: the page of the app with the static backend; tests and the problems they found](2026-12-08_web-page-m2.md) |
| 2026-12-09 | [Help notes (question-sized pages) and word-matching search: pilot; the page that stayed empty when opened as a file](2026-12-09_help-search-pilot.md) |
| 2026-12-09 | [M4 slice 1: a design from any uploaded target, validated, as a job folder in the format of the demo data; the numbering trap; equality with the demo for 28 designs; PD-L1 and the three-chain TNF-alpha run](2026-12-09_job-runner-step1.md) |
| 2026-12-09 | [Which atoms of a chosen residue should be flagged as hotspots: what the sources say, four measurements, a discrepancy found](2026-12-09_hotspot-atoms.md) |
| 2026-12-09 | [Reference distributions of the ESMFold2 metrics for experimentally tested binders, non-binders and shuffled sequences: code test, results](2026-12-09_benchmark-reference.md) |
| 2026-12-10 | [M4 slice 2: the local service, the one-at-a-time worker, progress and the restart rule; real runs, hard-kill test, mutation checks](2026-12-10_local-service.md) |
| 2026-12-10 | [Learn and Tutorial as two separate pages: chapter files, builder, page code, first chapter of each drafted; what is and is not checked](2026-12-10_learn-tutorial-pages.md) |
| 2026-12-10 | [M4 slice 3: the page connected to the service, the real New job page, the hotspot atom rule (surface area in the service); one real job through the page; a queue-order bug found](2026-12-10_page-service-step3.md) |
| 2026-12-11 | [Menu order, Examples, Learn as one page, start script; two statements about laboratory results corrected](2026-12-11_menu-and-learn-page.md) |
| 2026-12-11 | [Pruning: the Dropbox copy of the model code and the unused RFD3 environment and weights deleted after checks; what was kept and why](2026-12-11_pruning.md) |
| 2026-12-11 | [Learn in the order of the story: two figures, the reference-data chapter, reference values on the results pages, the Tutorial as one page, replay script; counts of all checks](2026-12-11_learn-story-and-reference.md) |
| 2026-12-11 | [The design file: mmCIF with the record of the job inside; run a design again from it](2026-12-11_design-file.md) |
| 2026-12-11 | [Sign in with Hugging Face, the hosted wording, and the files for a Hugging Face Space (prepared, not built)](2026-12-11_sign-in-and-space.md) |
| 2026-12-11 | [Hugging Face Space: what the documentation says about sign-in, private Spaces, secrets, GPU prices, sleep, storage and outbound ports (read, nothing created)](2026-12-11_hf-access-research.md) |
| 2026-12-16 | [The first design run on the Space failed in about 11 s per call: libXrender.so.1 missing in the image; Dockerfile and failure message changed (not pushed)](2026-12-16_first-gpu-run-failure.md) |
| 2026-12-16 | [The Learn page rewritten as a whole: numbered references, settings chapter, per-target reference tables, rationales of the examples; then the Tutorial and the help pages (not committed)](2026-12-16_learn-rewrite.md) |
| 2026-12-16 | [Fixes after the first live use: chain breaks cut into segments (4BHU), failed jobs shown as failed with every call listed, sign-in inside the Hugging Face page, the full downloadable log of a job, a ribbon figure of a real design ](2026-12-16_first-live-use-fixes.md) |
| 2026-12-16 | [Results while a job runs, the order of making (no ranking), the stop button, the hotspot label; a real stop measured](2026-12-16_live-results-and-stop.md) |
| 2026-12-18 | [An API token for the operator's scripts (option A): the same routes as a sign-in with a header, jobs marked "API client"; what is not verified](2026-12-18_api-access-for-scripts.md) |
