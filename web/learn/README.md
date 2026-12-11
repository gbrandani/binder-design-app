# web/learn/ and web/tutorial/: the Learn and Tutorial pages

Two separate pages (decided with the operator on 2026-12-10; they may be merged later, after both have been used). Each is **one page** with a contents list at the left (operator, 2026-12-11):

- **Tutorial** (`web/tutorial/steps/*.md`): one worked example from the first choice to the last number. Each step says what you do in the app and what to look at, and points to the Learn chapter that gives the model's side of the step.
- **Learn** (`web/learn/chapters/*.md`): how the method works and how the model was trained, one chapter per step of the Tutorial plus the reading of the numbers. The chapters follow the story of one design (operator, 2026-12-11): the problem; how a model can learn to design; opening the box (the training task, the autoencoder and the shared latent space, attention, the comparison with ESM3; the main lesson on training, where the Tutorial step "Before you press Generate" sends the reader); what you give it (the target, the hotspots, the length); running it; the second model; whether its numbers can be trusted (the reference data set); reading the numbers; what goes wrong.

The files are the source. `python3 server/tools/build_pages.py` builds `web/learn/learn.json` and `web/tutorial/tutorial.json` from them (do not edit those; commit them with the files). The page code is `web/js/learn.js`; the small Markdown it understands is in `web/js/markdown.js`.

## Format of a file

```
---
id: training-data              (= file name without .md; a-z, 0-9, - and _)
title: What the model was trained on
order: 1                       (whole number, unique within the page; the order of the list)
summary: one line, at most 40 words
status: outline | draft | reviewed
refs: R2; R14                  (optional; sources as R-numbers of docs/references.md, shown as links)
tutorial: pick-a-target        (Learn only, optional; the Tutorial steps this chapter explains, separated by ',')
learn: training-data           (Tutorial only, optional; the Learn chapters that give the model's side of the step)
builtin: metrics               (Learn only, optional; the page's own code adds content, so the body may be empty)
---
body
```

Body: paragraphs; `## ` and `### ` headings; `- ` lists; `1. ` numbered lists; `> ` a call-out box: if the first words are `**Principle.**`, `**Try it.**` or `**For your target.**` the box is labelled (the last one has its own colour), otherwise it is a plain call-out; a table (a header line, a `|---|---|` line, then rows, each line starting and ending with `|`); `**bold**`, `` `code` ``; `[text](#/examples)` links inside the app, `[text](https://...)` links outside, `[[learn:chapter-id]]`, `[[tutorial:step-id]]` and `[[help-note-id]]` links by id; a **figure** on a line of its own: `![alt text](learn/figures/name.svg "caption")` (the alt text and the caption are required, the file must exist under `web/`; the builder checks it). The two figures are drawn by `server/tools/make_learn_figures.py` (`--check` compares the files with the drawing); they are our own schematics, with illustrative numbers that the figure and its caption say are illustrative. The table of the chapter `reference-data` is printed by `server/tools/make_reference_table.py` from `data/demo/reference.json`; `tests/test_learn_reference.py` compares the two.

## Status

- `outline`: the chapter is announced (title and one-line summary) and has no body. The page lists it as "not written yet" and does not link to it.
- `draft`: written, not yet reviewed by the operator. Not shown on the pages (operator, 2026-12-10: the pages are edited as they are read); the status stays here and in the evidence register.
- `reviewed`: the operator has read it.

## Rules for writing a chapter

1. **Written one chapter at a time, each reviewed before the next** (operator, 2026-12-09).
2. **Every statement of method needs a row in the evidence register** (operator's project folder, outside this repository: `evidence/learn-tutorial-sources.md`) before the status may go beyond `outline`. A statement that is our reading, or not checked, is said so in the text.
3. **Information, not advice.** No verdict on a design, no ranking, no threshold (the same rule as the rest of the app). The app is general: the text is written for users of the method, not as course material.
4. **Plain language**: say what a term is before using it; say what was measured, what is stated in a source and what is our reading.
5. Sources are a light touch: `refs` lists R-numbers; the detailed record is in the register.

## Checks

```
python3 server/tools/build_pages.py            # rebuild the two json files
python3 server/tools/build_pages.py --check    # sources valid, ids and orders unique, links between the pages resolve, json files up to date
TMPDIR=<scratch> node tests/browser_check.mjs <screenshot dir> learn tutorial help   # the pages in headless Chrome
```

## Open points

- The Tutorial's example (the demo's PD-L1 jobs) must be present in every deployment of the page. The local app will read its own data folder, so the demo data must be served next to it (to be decided in M4 slice 3).
- The menu (operator, 2026-12-10): New job, Jobs, Learn, Tutorial, Examples, Help. The Learn page is one page with every chapter and a contents list at the side; the Tutorial is one page per step.
- The page "What this demo is, and is not" is still inside the Learn chapter "Reading the numbers", as it was on the old Learn page.
