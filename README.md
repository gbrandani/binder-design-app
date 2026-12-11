# binder-design-app

Web app and reproducible pipeline for designing protein binders with RFD4-Proteina, validated with ESMFold2 (AlphaFold2 as backup).

**Status: early development.** The pipeline has been run and measured on a single 8 GB GPU; the page of the app exists as a demo that reads pre-computed results, and as a local app (a Python service on this computer that takes an uploaded structure and runs real jobs one at a time; limits, stopping a running job and error cases are not built yet). Nothing here is deployed.

**See the demo page on your computer.** In a terminal, in this folder: `python3 -m http.server 8000`, then open `http://localhost:8000/` in a browser (it forwards to `web/index.html`). Do not double-click `index.html`: opened as a file the browser blocks the scripts and the page stays empty (the page then says so after a few seconds). Stop the server with Ctrl+C.

**Run the local app (real jobs on this computer's GPU).** In a terminal, in this folder: `server/start.sh`, then open `http://127.0.0.1:8765/`. It checks the Python, the Biohub key variable and the port, and says what it found; Ctrl-C stops it. Details and the long form: `server/service/README.md`.

## What this repository is for

1. **A pipeline** that takes a target structure and a hotspot, designs binders with [RFD4-Proteina](https://github.com/RosettaCommons/RFD4-Proteina), and checks each design with an independent structure predictor: ESMFold2-Fast through the Biohub API (the validator of the app) or, as a backup, AlphaFold2 (target as template, initial guess from the design, single sequence, no MSA, after Bennett et al. 2023). Every design is kept and reported with continuous metrics; there is no pass/fail verdict.
2. **A web app** (planned, to be hosted on Hugging Face) in which users upload a target, choose a hotspot and settings, join a queue, and receive designs one by one with their metrics.

The repository is generic: it contains the tools and the record of how they were built and tested, and no teaching material.

**Design context.** The app is general: anyone who wants to design a binder against a target they supply can use it. It is built so that it can also serve many beginners at the same time on one small shared GPU, with a fixed budget and a limited time window (for example in a teaching setting); several design choices follow from this (per-user limits, a queue, designs delivered one by one with explained metrics, a hard cap on cost). The numbers (size limit, jobs per user, designs per job, submission window) are configuration, not code, so the same app can be run with other limits.

## Principles

- **Reproducible.** Every run is started from a saved script. The logbook records what was done, why, the exact commands, tool versions, inputs, outputs and results. Where a number comes from is always stated.
- **Transparent about what is verified.** Documents tag claims as decided, recommended, open, to be tested, or verified (with a source). Unverified statements are written as such.
- **Sources are recorded.** `docs/references.md` lists where every tool, model, weight file and method comes from, with versions and licences.
- **Large things stay out of git:** the Python environment, model weights and bulk run outputs. They are recreated from the recipes in `env/`.

## Layout

| Path | Content |
| --- | --- |
| `docs/specification.md` | What the app and pipeline should do (draft; tagged decided / recommended / open / to test / verified) |
| `docs/app-design.md` | How the app is built: architecture, screens, results view, reference values, assistant, demo (draft v0.1) |
| `docs/logbook/` | Dated record of every step, with exact commands and results (the first entries are retroactive) |
| `docs/references.md` | Sources, versions, licences |
| `env/` | Recipe and package list for the RFD4-Proteina environment |
| `pipeline/` | Scripts: guarded RFD4 runs, AlphaFold2 check, summaries; `exploration/` holds the scripts of the first tests exactly as they were run |
| `web/` | The page of the app (plain HTML, CSS, JavaScript; see `web/README.md`) with its help notes (`web/help/`); `server/` the metrics dictionary and the tools that build the demo data; `data/demo/` the demo data (28 real designs); `tests/` the browser and structure tests |
| `results/` | Small reference results with the raw records behind them (`results/2026-12-initial-tests/`) |

## Measured so far (details: `docs/logbook/`, `results/2026-12-initial-tests/`)

On an RTX 2080 SUPER (8 GB, Turing), batch size 1, fp32 with fallback kernels: RFD4 binder design fits up to about 530 residues in total (target plus binder), using 3.4 GB at 215 residues and 7.7 GB at 529, with roughly 1 minute per design at 190 residues and 7 minutes at 529. The AlphaFold2 check takes 5 to 55 seconds per design; ESMFold2-Fast through the API about 4 seconds per design (first target-set pilot). Sample sizes are tiny: these numbers show that the pipeline runs, not how often designs succeed.

## Licence

Apache License 2.0, see `LICENSE`. RFD4-Proteina, its weights and the AlphaFold2 parameters have their own licences, listed in `docs/references.md`.
