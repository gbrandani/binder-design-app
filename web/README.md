# web/: the page of the app

A plain web page: HTML, CSS and JavaScript modules, no build step. The only library is 3Dmol.js (`vendor/3dmol/`, BSD-3-Clause, copied unchanged; see its README).

- `index.html`, `css/style.css`, `config.json` (`backend: static`, `dataRoot`: the folder with the data to show).
- `js/backend.js`: the only place that reads data (`StaticBackend`: files of a data folder). A later backend for the Python service must offer the same methods.
- `js/main.js` router; `js/pages.js` Targets, Jobs, New job, Learn; `js/results.js` job page and design page; `js/viewer.js` 3D view; `js/plots.js` plots drawn as SVG; `js/common.js` shared pieces; `js/util.js` helpers, structure-file parsing and superposition.
- `help/`: the help notes (question-sized pages in `help/questions/`, built into `help/help.json`; format and rules in `help/README.md`); `js/help.js` the Help page, `js/search.js` the word matching (no DOM; also used by `tests/help_check.mjs`), `js/markdown.js` the small Markdown subset of the notes.
- Look at it locally: from the repository root (not from inside `web/`) run `python3 -m http.server 8000`, open `http://localhost:8000/` (forwards to `web/index.html`). Modules and data files need a web server; opened as a file (`file://`) the page stays empty and, after 3 s, says so. A server started inside `web/` cannot see `data/`: the page then says "could not start" and what to do. All three cases are tested (`tests/browser_check.mjs start`).
- Tests: `node tests/browser_check.mjs <screenshot folder>` (headless Chrome, no packages; one part only: `... <folder> help`), `python3 server/tools/build_help.py --check` (notes valid, `help.json` up to date), `node tests/help_check.mjs` (search quality on held-out questions), `node tests/superposition_check.mjs data/demo` (structure code against the stored metrics). See `docs/logbook/2026-12-08_web-page-m2.md`.
- The page makes no request outside its own server (checked by the browser test) and has no dark theme yet.
