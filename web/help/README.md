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
source: RFD4 note, section 6.1         (where the content comes from)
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
4. **Say how sure we are**, in plain words, inside the text: measured (and when), stated in the paper or the documentation, read in the code, our reading, not checked. Do not give a verdict on a design; the app gives information, not advice.
5. **Name the source.** Pages are written from a master note ("everything in one place"; for RFD4-Proteina: `how_rfd4_proteina_works.md`), from the app itself, or from the metrics dictionary. Do not state anything that is in none of them.
6. Mark `status: draft` until the operator has read it.

## Checks

```
python3 server/tools/build_help.py            # rebuild help.json
python3 server/tools/build_help.py --check    # pages valid, ids unique, 'see' targets exist, help.json up to date
node tests/help_check.mjs [-v]                # does the search find the right note for the questions of tests/help_questions.tsv?
node tests/browser_check.mjs <folder> help    # the Help page in headless Chrome
```

`tests/help_questions.tsv` holds questions with the note that should answer them (`-` = no note should). The questions written by the same person as the notes give an optimistic result; add real questions of users with their own name in the last column, and the report lists them separately. A question that finds nothing useful is the signal to write a note.
