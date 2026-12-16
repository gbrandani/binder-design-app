# 2026-12-16: the Learn page rewritten as a whole; numbered references; settings chapter; rationales of the examples

Date 2026-12-16, machine: the desktop (JST), live session. Nothing of this is committed or pushed yet.

## Aim
The operator and a tester found the Learn page too long, too casual in places, and not reproducible from the page alone. The operator asked for the whole Learn section to be rewritten as a textbook for a first-year university student with some biology: impersonal, to the point, with nuance only where it helps to understand how the method is built, the settings of the app in one table, the sources listed on the page. The examples should carry a short rationale (why these hotspots), found in the literature.

## What was done
- All chapters of `web/learn/chapters/` rewritten (13 chapters now). Rules written down in `web/learn/README.md`: what the app does is stated exactly; training gets a plain picture without distribution parameters; established measures are named only; no "we", no licence remarks, no advice on how to think.
- New chapter `settings` (one table: input, design model with code commit and weights revision, check, computing) and new built-in chapter `references` (numbered list).
- Citations: `web/learn/references.txt` (22 entries, `key | citation | link`); chapters cite with `[[ref:key]]`; `server/tools/build_pages.py` numbers them by first citation and checks them; `web/js/markdown.js` and `web/js/learn.js` draw `[n]` links and the list; `tests/test_learn_reference.py` has a class `References`.
- Reference data chapter: sources of the collection from Table 1 of the preprint (read from the table images), the per-target and the pooled tables (script `pipeline/benchmark/summary_by_target.py`, outputs `results/2026-12-benchmark-reference/descriptive_real/summary_all_designs.tsv` and `summary_per_target.tsv`), the earlier tables over experiments (13, 7, shuffled) and the AUROC table. Tests compare each table with its script.
- The word counts of the chapters (including tables): 691, 317, 971, 877, 485, 493, 612, 701, 2,469, 220, 832, 503 words (the last chapter, the list, has no body); 9,171 in all (before: about 11,200).
- Metrics chapter: has a body now; `server/metrics.json` and `data/demo/metrics.json` (identical): two first-person wordings made impersonal (`ipae_min_pair`, `ipsae_d0res`). `web/help/help.json` rebuilt.
- Rationales of the eight example jobs: field `rationale` of each target in `server/tools/demo_targets.json`; `server/tools/make_demo_data.py` reads it; the existing demo folder was updated without rebuilding by `server/tools/set_demo_rationales.py data/demo` (job.json and design.cif of the 8 jobs, and `data/demo/SHA256SUMS`); the recipe card (`web/js/common.js`) shows a "Rationale" row. Sources (`docs/references.md` R19 to R21): AlphaProteo (hotspots at the binding site of a natural partner), Proteina-Complexa (Table 4: the hotspot lists; chosen "from the relevant papers"), BindCraft (CD45).
- Jobs page (`web/js/live.js`): it asks the service again every 4 s only while a job is waiting or running (before: always, which would keep a sleeping Space awake while the tab is open).
- Wording: the browser test refused the word "passed" in four sentences of the chapters; they now say "met" or "went through".

## Results
- `build_pages.py --check`, `build_help.py --check`, `make_learn_figures.py --check`: ok. `check_demo_data.py data/demo data/demo/metrics.json`: 8 jobs, 28 designs, 0 failures. `sha256sum -c server/SHA256SUMS`: all ok (25 files; `tools/set_demo_rationales.py` added).
- Python tests: test_auth 12, test_design_cif 5, test_help_refs 6, test_jobs 21, test_learn_reference 14, test_service 23, test_worker 8, all OK.
- Browser test (`tests/browser_check.mjs`, all parts except `real`): 0 problems. Checks added or changed: the built-in chapters, the five tables of the reference-data chapter (rows x columns 6x3 15x5 6x3 6x6 5x3), citations link to the list, a citation link opens its entry, the rationale in the recipe card, the verdict-word check leaves the list of references out (it quotes a paper title with "success").

## Problems and how they were solved
- A statement in the first draft of the chapter (register row RD.12) said "fewer than 85%" of designs with an interface PAE below 10 Å; the rule used is "at least 85%". The new text has it right.
- A sentence "binders are better in every summary" was not true per target (Mdm2; pMHC SILSY for pLDDT); the chapter now gives the counts (14 of 15, 15 of 15, 13 of 15) and names the exceptions.
- A first version of the rationales named the length range of each example as that of the benchmark; the papers read do not say so; those sentences were removed.

## Interpretation and caveats
- The hotspot lists of the examples were matched to Table 4 of Proteina-Complexa by residue number (one constant offset per target: 16, 1, 11); residue names were not compared with the PDB entries. TNF-alpha: Table S1 of AlphaProteo lists no natural partner, the text says the site is where the native receptor binds; the rationale follows the text.
- For CD45 the hotspot is a placeholder for a domain (residue 1 of the fragment), not an epitope, and the rationale says so.
- Chapters are drafts, not reviewed by the operator; every statement has a row in the evidence register (outside the repository, rows RW.1 to RW.26 and RA.1 to RA.6).

## Gaps
- The Tutorial was not rewritten (the operator asked for the Learn page first).
- The results pages show only the pooled reference values; per-target values are on the Learn page only.
- The rebuilt Space image (libXrender fix of `2026-12-16_first-gpu-run-failure.md`) is not verified.

## Artifacts and sources
`web/learn/`, `web/js/`, `server/tools/build_pages.py`, `server/tools/set_demo_rationales.py`, `server/tools/demo_targets.json`, `pipeline/benchmark/summary_by_target.py`, `tests/test_learn_reference.py`, `tests/browser_check.mjs`, `docs/references.md` (R19 to R21).

## Addendum: the Tutorial and the help pages rewritten (same day, at the operator's request)
- The ten Tutorial steps (`web/tutorial/steps/`) were rewritten as a tutorial: what to do in the app, what the page shows, the numbers of the example, a link to the Learn chapter; no "Principle" boxes, no advice, no "we"; a "Do." line at the end of a step. About 3,900 words (before: 6,053). The `refs:` lines were removed. The statement "no reference values in the app yet" (steps 8 and 10) was wrong since the reference card of 2026-12-11 and was replaced by a description of the card with the medians of the example.
- The new test class `TutorialNumbers` in `tests/test_learn_reference.py` checks the numbers typed into steps 4, 7, 8 and 9 against the demo data. It found two errors of the first Tutorial: the mean interface PAE of PD-L1 seed 103 is 7.34 Å on the page (stored 7.345; the table said 7.35) and the pLDDT values are shown with three decimals (CD45 0.847 to 0.875; the text said 0.85 to 0.88).
- The 20 notes of `web/help/questions/` were rewritten with the same principles (ids, questions, `also`, `keywords` unchanged); `server/tools/build_help.py` accepts `[[learn:id]]` and `[[tutorial:id]]` links in notes and checks that the page exists. `score-is-not-proof` said the comparison with laboratory results was not shown on the pages; it is (reference card). The search test `tests/help_check.mjs` gives the same score as before (right note first for 41 of 47 questions, among the first three for 47).
- `tests/browser_check.mjs`: the check of the Tutorial's first step looks for the note on the demo and a link to the Examples page (the "Try it" boxes no longer exist).
- `web/learn/README.md` and `web/help/README.md` state the rules (style, the Tutorial is a tutorial, numbers checked by test).
