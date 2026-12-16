# web/learn/ and web/tutorial/: the Learn and Tutorial pages

Two separate pages (decided with the operator on 2026-12-10; they may be merged later, after both have been used). Each is **one page** with a contents list at the left (operator, 2026-12-11):

- **Tutorial** (`web/tutorial/steps/*.md`): one worked example from the first choice to the last number. Each step says what you do in the app and what to look at, and points to the Learn chapter that gives the model's side of the step.
- **Learn** (`web/learn/chapters/*.md`): how the method is built and how its numbers are to be read, written as a textbook chapter for a first-year university student with some biology (rewritten as a whole on 2026-12-16 at the operator's request). The chapters follow one design: the problem; what the model was trained on; how the design model works; how a structure is described to it; hotspots; lengths; generation; the second model that checks the design; the reference data (designs tested in the laboratory); the metrics; the failure modes; the settings of the app in one table; the numbered list of references.

The files are the source. `python3 server/tools/build_pages.py` builds `web/learn/learn.json` and `web/tutorial/tutorial.json` from them (do not edit those; commit them with the files). The page code is `web/js/learn.js`; the small Markdown it understands is in `web/js/markdown.js`.

## Format of a file

```
---
id: training-data              (= file name without .md; a-z, 0-9, - and _)
title: What the model was trained on
order: 1                       (whole number, unique within the page; the order of the list)
summary: one line, at most 40 words
status: outline | draft | reviewed
refs: R2; R14                  (Tutorial only, optional; R-numbers of docs/references.md, shown as links. A Learn chapter cites in its text, see below)
tutorial: pick-a-target        (Learn only, optional; the Tutorial steps this chapter explains, separated by ',')
learn: training-data           (Tutorial only, optional; the Learn chapters that give the model's side of the step)
builtin: metrics | references  (Learn only, optional; the page's own code adds content: the metric cards, or the numbered list of references)
---
body
```

Body: paragraphs; `## ` and `### ` headings; `- ` lists; `1. ` numbered lists; `> ` a call-out box: if the first words are `**Principle.**`, `**Try it.**` or `**For your target.**` the box is labelled (the last one has its own colour), otherwise it is a plain call-out; a table (a header line, a `|---|---|` line, then rows, each line starting and ending with `|`); `**bold**`, `` `code` ``; `[text](#/examples)` links inside the app, `[text](https://...)` links outside, `[[learn:chapter-id]]`, `[[tutorial:step-id]]` and `[[help-note-id]]` links by id; a **figure** on a line of its own: `![alt text](learn/figures/name.svg "caption")` (the alt text and the caption are required, the file must exist under `web/`; the builder checks it). **Citations (Learn only).** A chapter cites a paper with `[[ref:key]]` or `[[ref:key1,key2]]`; the keys are defined in `web/learn/references.txt`, one line each: `key | citation | https link` (a DOI link where there is one). `build_pages.py` numbers the references by their first citation in the order of the page, writes the numbers into `learn.json` together with the list, and reports a key that is not defined, an entry that is never cited, a citation in the Tutorial, and a missing `builtin: references` chapter. The page shows `[1, 2]` with each number linking to its entry in the list (the chapter `references`). Every method statement still needs its row in the evidence register.

The two figures are drawn by `server/tools/make_learn_figures.py` (`--check` compares the files with the drawing); they are schematics, with illustrative numbers that the figure and its caption say are illustrative. The tables of the chapter `reference-data`: the pooled medians over experiments are printed by `server/tools/make_reference_table.py` from `data/demo/reference.json`; the per-target and the all-designs tables are printed by `pipeline/benchmark/summary_by_target.py --markdown` from the per-design values of the benchmark; the source table follows Table 1 of the collection's preprint. `tests/test_learn_reference.py` compares each table with its script.

## Status

- `outline`: the chapter is announced (title and one-line summary) and has no body. The page lists it as "not written yet" and does not link to it.
- `draft`: written, not yet reviewed by the operator. Not shown on the pages (operator, 2026-12-10: the pages are edited as they are read); the status stays here and in the evidence register.
- `reviewed`: the operator has read it.

## Rules for writing a chapter

1. **Written one chapter at a time, each reviewed before the next** (operator, 2026-12-09).
2. **Every statement of method needs a row in the evidence register** (operator's project folder, outside this repository: `evidence/learn-tutorial-sources.md`) before the status may go beyond `outline`. A statement that is our reading, or not checked, is said so in the text.
3. **Information, not advice.** No verdict on a design, no ranking, no threshold (the same rule as the rest of the app). The app is general: the text is written for users of the method, not as course material.
4. **Style of the Learn page** (operator and collaborator feedback, 2026-12-16): a textbook for a first-year university student with some biology; impersonal (no "we", no "you should think"); no licence remarks and no history of our own tests. Three kinds of statement are kept apart.
   - What **the app does** is stated exactly and completely, preferably in one compact settings table (the chapter `settings`), so that the pipeline can be reproduced from the page.
   - How a model was **trained** gets a plain-language picture of what happens, without distribution parameters or statistics and machine-learning jargon.
   - **Established measures** (SASA, pLDDT, ipTM and the like) are named and not explained.
5. **Sources**: numbered references on the page (the mechanism above); the detailed record is in the register. Where a number or a statement comes from the data, the chapter says which data and what was done, and the table is produced by a script and compared with it by a test.
6. **The Tutorial is a tutorial, not a second Learn page** (operator, 2026-12-16): each step says what to do in the app (numbered actions), what the page shows, and the numbers of the example, and links to the Learn chapter for the method. The same style as the Learn page (impersonal where it describes, imperative for actions, no "we", no advice on how to think, no history of the project's tests, no "Principle" boxes). A short **Do.** line at the end of a step names a concrete action in the example. Every number typed into a step is checked against the demo data by `tests/test_learn_reference.py` (class `TutorialNumbers`), with the rounding the pages use (two decimals; three for pLDDT, ipTM and ipSAE). A step has no `refs:` (the references are on the Learn page).


## Checks

```
python3 server/tools/build_pages.py            # rebuild the two json files
python3 server/tools/build_pages.py --check    # sources valid, ids and orders unique, links between the pages resolve, json files up to date
TMPDIR=<scratch> node tests/browser_check.mjs <screenshot dir> learn tutorial help   # the pages in headless Chrome
```

## Open points

- The Tutorial's example (the demo's PD-L1 jobs) must be present in every deployment of the page. The local app will read its own data folder, so the demo data must be served next to it (to be decided in M4 slice 3).
- The menu (operator, 2026-12-10): New job, Jobs, Learn, Tutorial, Examples, Help. The Learn page is one page with every chapter and a contents list at the side; the Tutorial is one page per step.
- The Tutorial has not been rewritten in the new style yet (the operator asked for the Learn page first); it is long and gives much guidance, and the feedback on the Learn page applies to it as well.
- The results pages show the reference values pooled over experiments (13 and 7 experiments, shuffled control). The Learn chapter also gives per-target values; whether the results pages should show them is open.
