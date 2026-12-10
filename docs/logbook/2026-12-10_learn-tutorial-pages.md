# Learn and Tutorial as two separate pages

2026-12-10 (JST). The operator changed the plan of 2026-12-09 for the training lesson: instead of one integrated walk, **two separate pages, "Learn" and "Tutorial"**, "at least initially"; "after this I will see if these can be integrated". The rest of the plan stays as recommended: a walk with two layers per step, with the main lesson on training in a pause between choosing the inputs and pressing Generate.

## How the plan was split

| Page | Holds | From the earlier plan |
| --- | --- | --- |
| **Tutorial** (`#/tutorial`) | the worked example, step by step: what you do in the app and what to look at | the first layer of each step ("what you do in the app") |
| **Learn** (`#/learn`) | how the method works and how the model was trained, one chapter per step | the second layer ("what the model learned that makes it possible") and the main lesson at the pause |

Each Tutorial step links to the Learn chapter of its model side; each chapter links back. The Tutorial step 5 "Before you press Generate" is the pause and sends the reader to the Learn chapter 5 "Opening the box" (training objective, the two networks, the shared latent space, comparison with ESM3).

Outline (announced on the pages with status "not written yet"; only entry 1 of each page is written):

| # | Tutorial step | Learn chapter |
| --- | --- | --- |
| 1 | Choose a target (**draft**) | What the model was trained on (**draft**) |
| 2 | Give the target to the model | How a structure is described to the model |
| 3 | Choose the hotspots | Hotspots as the model saw them |
| 4 | Set the binder length and the seeds | Lengths in training and in design |
| 5 | Before you press Generate (the pause) | Opening the box |
| 6 | Generate | From noise to a binder |
| 7 | Ask a second model | Why a second model checks the design |
| 8 | Read the numbers | Reading the numbers (the earlier Learn page: how to read the numbers, the demo note, the 19 metrics; kept unchanged, now a chapter) |
| 9 | What went wrong, and how the numbers show it | Failure modes |
| 10 | What comes after | (none) |

*Choices of mine, to be revisited:* the earlier Learn page (the metrics list) was kept whole as chapter 8, so no link broke (`#/learn/<metric>` from the help notes still opens the metric); the order of the menu is Targets, New job, Jobs, Tutorial, Learn, Help; chapters are markdown files built into JSON like the help notes (`web/learn/README.md`), so they can be edited as text and checked by a script.

## What was built

- Chapter files: `web/learn/chapters/*.md` (8 files) and `web/tutorial/steps/*.md` (10 files); builder `server/tools/build_pages.py` (`--check` validates the format, unique ids and orders, links between the pages, source numbers; json files up to date); output `web/learn/learn.json`, `web/tutorial/tutorial.json`.
- Page code `web/js/learn.js` (list pages and chapter pages, status badges, previous/next, links between the pages; the metrics content moved here unchanged), `web/js/markdown.js` extended (headings, numbered lists, call-out box, `[[learn:id]]` and `[[tutorial:id]]` links; no existing help note changes: checked), `web/js/backend.js` (`pages(section)`), `web/config.json`, router and menu in `web/js/main.js`, styles.
- First drafts: Tutorial "Choose a target" and Learn "What the model was trained on". Sources: R2 (the preprint with its supplement), shown as links. The register rows for every statement of both drafts are in the operator's project folder (`evidence/learn-tutorial-sources.md`, 12 rows for the Learn chapter and 8 for the Tutorial step, with five rows marked as reading or not checked, each said so in the text).

## Checks

- `python3 server/tools/build_pages.py --check`: ok.
- `node tests/browser_check.mjs <dir>` (all pages): **135 checks, 0 problems**. New checks: the Learn and Tutorial pages list every entry (nothing hidden) and state its status; only written entries are links; every entry opens with its title, a body unless it is an outline, and its source links; no verdict words; the old `#/learn/<metric>` address still opens the metric; the step links to its Learn chapter, the "Try it" box links into the app, the Next button works, the chapter links back to the step; no request leaves the local server; the console is free of warnings.
- Not done: nobody has read the two drafts yet (operator's review is the next step); the statements were checked against the supplement's text extraction by Claude only (rows say where).

## Open points

1. Review of the two drafts (text, level, length), then the next chapter pair (step 2 and the chapter on the autoencoder).
2. The Tutorial uses the demo's PD-L1 jobs, so every deployment of the page must have the demo data next to its own data (local app: M4 slice 3).
3. Where "What this demo is, and is not" belongs now that Learn is a set of chapters (it is inside "Reading the numbers" as before).
4. Chapter 5 will need a table (ESM3 comparison); the markdown reader has no tables yet.
