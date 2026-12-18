---
id: keep-jobs
question: Are my jobs kept, and how is a job saved?
topic: This page
also: my jobs are gone; the jobs disappeared after I closed the app; how do I download all designs; save the results; download everything at once; zip file; the server went to sleep; where are my results stored; how long are jobs kept
keywords: save; keep; kept; download; zip; all designs; jobs gone; lost; erased; disappeared; asleep; sleep; restart; export; results; storage; disk
status: draft
see: data-sent, design-file
---
On the hosted version, the jobs are kept only on the disk of the server. Hugging Face erases that disk when the server goes to sleep after a time without use, and when the server restarts, so every job is then gone. A finished job is saved by downloading it as one zip file: the button "Download the whole job (zip)" on the page of the job, or the link "zip" in the Jobs list. A job on a local computer stays on the disk of that computer.

- **What the zip file holds:** `designs.csv` (one row per design, every metric), `metrics_glossary.csv` (what each metric says and does not say), `sequences.fasta` (binder and target sequences of every design), one folder per design (`design.cif`, `design.pdb`, `esmfold2.cif.gz`, `esmfold2.json`, `pae.csv`, `metrics.json`), the input file, `request.json` and `full_log.txt`. `README.txt` in the file describes each of them. The designs are in the order in which they were made.
- **A job that is still running** can be downloaded too; the file then holds the designs that are finished at that moment.
- **Running a saved design again:** `design.cif` holds the record of the job. The New job page can load it and fill all its steps with the same inputs.
- **The shortlist and the reasons written for it** are kept in the browser only, not on the server and not in the zip file. The button "Download the summary (text)" in the shortlist saves them.
- **Single files** of a design can still be downloaded one at a time from the page of that design.
