# Target survey tools (2026-12-18)

Scripts in `pipeline/target_survey/` that run one's own list of targets through the app's API and collect the numbers. They use the API token (`APP_API_TOKEN`) described in `2026-12-18_api-access-for-scripts.md`; nothing here is needed by the app itself.

- `survey_driver.py` (standard library only): reads one JSON spec per target (conditions = hotspot choices, number of designs, first seed, stage), submits one job at a time to a service, waits, and appends one line per job to `state.jsonl`. It re-reads specs and state before every job, so conditions can be added while it runs (replace spec files atomically). `--after-job COMMAND` runs a command after each job; `--other-service URL` makes it wait while another service (a person's own) has a job running; `--dry-run` validates every queued job with the service without starting it.
- `make_af2_inputs.py`, `af2_pass.sh`: after each job, build inputs for the second predictor (AlphaFold2 through ColabDesign, single sequence with target template and initial guess), run it, then call the two scripts below. Positive controls (known binder complexes) can be added with `--controls-dir`.
- `summarise_survey.py`: one row per design (`designs.tsv`) and one per job (`groups.tsv`) from the job folders, with the second predictor's columns when available. Condition names are normalised (a trailing `_b` is dropped; a main condition is called `lit`).
- `analyse_survey.py`: tables (`report_tables.md`) and figures (`validators.png`, `conditions.png`) from `designs.tsv`; continuous metrics only, no pass/fail.

How it was run (own service on its own port and data folder, never the one in use): `serve.py --port 8792 --data-dir DIR` with `APP_RUNS_SUBDIR` set to its own sub-folder, then `survey_driver.py --service http://127.0.0.1:8792 --specs SPECS --state-dir STATE --after-job af2_pass.sh`.

Lesson: a shell script must not be edited while the driver is running it (bash reads it as it goes); write `NAME.new` and `mv` it over between jobs.

Not here (kept outside the repository): the target list, the spec files, the literature.
