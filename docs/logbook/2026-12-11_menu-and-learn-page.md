# Menu order, Examples, Learn as one page

> **Update (same day, later):** the Tutorial also became one page with its steps in a contents list at the left; the statement below that the Tutorial stays one page per step is out of date. See `2026-12-11_learn-story-and-reference.md`.

Date: 2026-12-11, live. Operator's request (2026-12-10, after slice 3 was pushed as f6f9f92 and 13a239b).

## Changes (all in `web/`, tests, and two statements of fact)
1. **Menu:** New job, Jobs, Learn, Tutorial, Examples, Help (was Targets, New job, Jobs, Tutorial, Learn, Help). The page that opens first is New job (also the link of the site title). The page called Targets is now **Examples**: jobs run before, opened as the page of a finished job; "bring your own target" card removed (it is the New job page); old address `#/targets` still opens it.
2. **Learn is one page** (`js/learn.js`): every chapter in order, a contents list at the side (chapters and their `##` sections, sticky, marks the chapter on the screen), links `#/learn/<chapter>`, `#/learn/<chapter>--<section>` and `#/learn/<metric>` move to the place on the same page without drawing it again. The browser's search finds any word because everything is on one page. The Tutorial keeps one page per step.
3. **Status labels removed** from both pages ("draft, not yet reviewed" and the lead sentences about review); the status stays in the front matter and in the evidence register.
4. **Two statements corrected** (found while reading what the pages say about laboratory results): the Learn chapter "Reading the numbers", the help note `score-is-not-proof` and the Tutorial step "What comes after" said that none of the metrics had been compared with laboratory results. That became untrue on 2026-12-09 (`2026-12-09_benchmark-reference.md`: ESMFold2-Fast numbers compared with 3,611 mini-binders tested by other groups). They now say what was measured (binders usually have the better median, 12 of 13 experiments for the mean interface PAE; wide overlap; other design methods) and that the comparison is not shown on the pages yet.

## Tests
`tests/browser_check.mjs`: part `targets` is now `examples`; part `learn` rewritten for the one-page layout (all chapters on the page, unique element ids, a contents entry for every chapter and section pointing to an element that exists, a link inside the page moves without redrawing, the entry on the screen is marked, no review label, tables and call-outs per chapter, old metric address, unknown address opens the top); menu order and first page checked. Whole browser test: 243 ok, 0 problems (an earlier run failed once because the test of the repository root still expected the Targets page; fixed); Python tests passing (21, 8, 20, 6); `build_pages.py --check` and `build_help.py --check` ok.

## Start script (operator, 2026-12-11: "yes" to the offer)
`server/start.sh` starts the local app: finds the Python, reports whether the key variable is set (value never printed; a missing key is a warning, not a stop, because the page is useful without it and the service already refuses a job with a plain message), refuses a busy port, prints the address, runs `serve.py` (Ctrl-C stops it). Tested by hand (no key, same port twice, bad port, wrong Python, stop with Ctrl-C) and by four tests in `tests/test_service.py` (service tests now 20); each of three deliberate breakages (port check removed, key value printed, warning removed) made one test fail, and the script was restored byte for byte. Added to `server/SHA256SUMS`. Not tested: starting it with the real key and running a job from a terminal started this way (the real job of slice 3 was started with the long command).

## Not done (open, see the operator's list of 2026-12-10)
The content of Learn was not changed except for the statement above: the narrative, figures, citations, and the chapter on the reference data set are to be discussed first.
