# web/help/: the help notes

One small page per question (a FAQ), found by the words of a question. Decided with the operator on 2026-12-09; see `docs/app-design.md` section 5 (item 1) and the logbook entry `docs/logbook/2026-12-09_help-search-pilot.md`.

- `questions/<id>.md`: the pages, written by hand. **These are the source.**
- `help.json`: built from the pages and from `server/metrics.json` by `python3 server/tools/build_help.py` (one note per metric is generated, so a metric is explained in one place only). Do not edit it; commit it together with the pages.
- The page that shows them: `web/js/help.js`; the word matching: `web/js/search.js` (its rules are also written on the Help page).

## Format of a page

```
---
id: binder-length                      (= file name without .md; a-z, 0-9, - and _)
question: Who decides how long the binder is?
topic: Designing with RFD4-Proteina    (the heading under which it is listed)
also: other way of asking; and another; ...      (separated by ';')
keywords: length; residues; size; ...            (separated by ';')
refs: R1; R2                           (optional; the sources the page draws on, as R-numbers of docs/references.md; shown as links, see rule 5)
status: draft                          (draft until the operator has reviewed it, then: reviewed)
see: batch-lengths, failed-calls       (optional; ids of related notes, separated by ',')
---
Short answer: one plain paragraph, at most 90 words.

More detail: short paragraphs or "- " lists. In all at most 300 words; if it needs more, make two notes.
```

## Rules for writing a note

1. **One question per note**, and the title is the question as a user would write it.
2. **The short answer comes first**, in the first paragraph, in plain words. The user may stop reading there.
3. **`also` and `keywords` are what makes the note findable**, because the search only finds the words a note contains. Put in the words users use, not only the words of the authors: synonyms ("big", "large", "size"), beginner wording, symbols and names (tool names, metric names). Add the words of every question that did not find its note.
4. **Style** (operator and collaborator feedback, 2026-12-16, the same as the Learn page): impersonal, like a textbook for a first-year university student; no "we" or "our", no history of the project's own tests, no advice on what to choose; established measures (SASA, pLDDT, ipTM) are named and not explained. State what the app does exactly. State how sure a statement is inside the text, in plain words (measured with the data named, stated in the paper or the documentation, read in the code, not checked); the app gives information, not verdicts. The method itself is explained once, on the Learn page: a note gives the short answer and links to the chapter with `[[learn:chapter-id]]` (or a step with `[[tutorial:step-id]]`; `build_help.py --check` refuses a page that does not exist).
5. **Sources are a light touch on the page.** `refs` lists the R-numbers (entries of `docs/references.md`) of the paper, documentation or code the page draws on; the page shows them as a "Sources" list of links, and a page without `refs` shows none. `build_help.py --check` refuses an R-number that is not in `docs/references.md`. The detailed record (which sentence rests on which place in which source, how far it was checked) is **not kept here**: it is in the operator's project folder, outside this repository. Do not state on a page anything that is in neither a source nor a measurement; if it is true but unsourced, say in the text that it is not checked.
6. Mark `status: draft` until the operator has read it.

## Checks

```
python3 server/tools/build_help.py            # rebuild help.json
python3 server/tools/build_help.py --check    # pages valid, ids unique, 'see' targets exist, every R-number in refs exists, help.json up to date
python3 -I tests/test_help_refs.py            # the builder resolves R-numbers to links and refuses unknown ones
node tests/help_check.mjs [-v]                # does the search find the right note for the questions of tests/help_questions.tsv?
node tests/browser_check.mjs <folder> help    # the Help page in headless Chrome
```

`tests/help_questions.tsv` holds questions with the note that should answer them (`-` = no note should). The questions written by the same person as the notes give an optimistic result; add real questions of users with their own name in the last column, and the report lists them separately. A question that finds nothing useful is the signal to write a note.
