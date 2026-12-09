# Help notes and word-matching search: pilot, and a fix for the page that stayed empty

Date: 2026-12-09. Follows `2026-12-08_web-page-m2.md`. Decisions of the operator on 2026-12-09 (their words, in short): keep the plan of word matching first, "very simple" for now, to be thought about later; the large language model remains a possible fun addition after that; the question-and-answer collection is important anyway; the help is a set of **small question-sized pages, like a FAQ**; and there is also **one unified RFD4 note** as the place where everything is written, from which the question pages are made. Both are needed: the note to read everything at once, the pages for the users.

## 1. The page that stayed empty (found when the operator tried it)

The operator opened `index.html` and saw nothing. Reproduced the same day with headless Chrome:

| How the page was opened | What happened |
|---|---|
| the file opened directly (`file://...`) | blank page (header only): the browser blocks the scripts of a page opened as a file ("Cross origin requests are only supported for protocol schemes ..."); no message at all |
| a server started **inside** `web/` | "The page could not start: metrics.json: HTTP 404": the data folder is outside `web/` |
| a server started in the repository folder, address `/` | a list of files (no `index.html` at the root) |
| a server in the repository folder, address `/web/index.html` | works (this was the only documented way, in `web/README.md` only) |

Fixes (commit 2a1953e, pushed): a root `index.html` that forwards to the page; a text inside the page that appears after 3 s if the page has not started (what happened, the two commands); a clearer error when the data are not found; run instructions in the main README; three tests (`browser_check.mjs start`: opened as a file, repository root, server inside `web/`). The full browser test then had 44 checks, 0 problems (56 checks with the Help part added, below).

## 2. What was built

- `web/help/questions/*.md`: 16 pages written from the RFD4 note (sections named in each page), from the app and from our measurements (length, batches, which target atoms, internal coordinates, hotspots, ProteinMPNN, what it can design, how it works, score is not proof, why ESMFold2, failed calls, colours, designed versus predicted, shortlist, data sent, why no ranking). **All are drafts** (not reviewed by the operator); I wrote them and checked individual claims against the note, the data and the code of the page (for example the 438-residue trimer, the checkbox label, the 0.0005 A agreement of the page's own RMSD computation), but nothing was checked against the preprint again.
- `server/tools/build_help.py` builds `web/help/help.json` (35 notes: the 16 pages and one generated note for each of the 19 metrics of the dictionary) and checks the format; `--check` also detects a stale `help.json`. Mutation test, 10 deliberate corruptions (duplicate id, unknown `see` target, missing field, unknown field, bad status, body over 300 words, list as short answer, file name differing from id, link to a missing note, stale `help.json`): all 10 detected.
- `web/js/search.js`: the word matching (rules below), `web/js/markdown.js`, `web/js/help.js` (Help page: search box, results with the short answer and the words found, words found in no note, the full list of all notes by topic, how the search works; note pages with related questions and the draft status), route `#/help[/<id>][?q=<question>]`, "Help" in the navigation.
- Nothing typed in the search box leaves the browser.

**Rules of the search** (also written on the Help page): the question and each note are cut into words (lower case, letters and digits, about 70 filler words dropped, endings -s -es -ed -ing -ies cut). A note has five places for a word: its question (3 points), other ways of asking (2), keywords (2), short answer (1.5), the rest of the text (1). A word of the question earns, for each place where the note has it, the points times ln(1 + N / df), df = number of notes containing the word. Notes are listed by total points; the found words are shown. No synonyms, no spelling correction, no word order, no meaning, no threshold.

## 3. Measurements (2026-12-09; `node tests/help_check.mjs`)

List of 46 questions (`tests/help_questions.tsv`): 41 with a note that should answer, 5 without. **Written by me after the pages, so optimistic.**

| | Result |
|---|---|
| right note first | 34 of 41 (83 %) |
| right note among the first three | 40 of 41 (98 %) |
| the one miss | "How big will my designed protein be?": the notes say "size" and "length", not "big" (a synonym) |
| 5 questions that no note answers | the search offers a note for 4 of them, because of common words (for example "How many designs should I generate per target?" matches many words of the hotspot note: found "many, designs, should, per, target") |

What this does and does not show: word matching works when the question shares words with the note, which was likely here because I wrote both. It cannot say "no note answers this" (the page therefore always shows the found words and the full list of notes). The numbers say nothing about the questions of real users; those are needed (the operator and, later, users). Embeddings were not tried; whether they are needed is to be decided on real questions.

## 4. Browser test of the Help page (`browser_check.mjs help`, 15 checks, 0 problems)

All 35 notes listed; draft status stated; first result for a known question; found words shown; a word in no note reported; a question with no common word handled; the ipTM note shows "Does not say" and links to the Learn page; a question in the address is searched; related questions listed; every one of the 35 notes opens with its question as title and a body; an unknown id gives a plain message; no external request, no failed request, console clean. The verdict-word scan is not run on the Help pages: they quote words like "best" and "pass" on purpose (in questions).

## 5. Open

- The operator's review of the 16 pages and of the look of the Help page (screenshots `results/2026-12-web-demo/10-help-search.png`, `11-help-note.png`).
- Where the master RFD4 note lives (now the operator's notes folder; proposal: in this repository next to the pages, so a script can check that every page names a section that exists) and the order of notes within a topic (now alphabetical by id).
- Questions from real users; the fair test of the search. Idea for later, only with the operator's agreement: in a local or hosted version, keep the questions that found no good note, to see what is missing.
- Synonym keywords for notes such as `binder-length` (big, small, large): to be added in review, after which the miss above no longer tests anything.
