---
id: what-comes-after
title: What comes after
order: 10
summary: What a job gives, what it does not, and how to continue from a result.
status: draft
---
## What a job gives

For each design: the structure, the sequence, the prediction of the second model and the numbers that compare them. For the job: the exact input in the recipe card, the versions of the models and the reason for every call that gave no design.

Downloads:

- `design.cif`: the design as an mmCIF file that also holds the record of the job. It can be loaded on the New job page to run the design again, with or without changes ([[design-file]]);
- the predicted complex (`esmfold2.cif.gz`), the metrics (`metrics.json`) and the sequences (`sequences.fasta`) of each design;
- a text summary of the shortlist with the reasons.

## What a job does not give

A measurement. Every number comes from a model. For designs of other groups that were tested in the laboratory, the numbers of binders are on average better than those of non-binders, and the two groups overlap widely ([[learn:reference-data]]). For the designs of this app there is no laboratory result ([[score-is-not-proof]]).

## Continuing

- Another seed gives another draw from the same inputs. A different hotspot, length or target is a different job. The button "Run again with the same inputs" on a stopped job makes a new job from the same input.
- The rationale and the notes of the shortlist are stored with the job.
- Further steps, such as other predictors, optimisation of the sequence or testing in a laboratory, are outside the app.

## Where to read more

The Learn page explains the method behind every step: [[learn:training-data]], [[learn:describing-structures]], [[learn:hotspots-in-training]], [[learn:lengths]], [[learn:opening-the-box]], [[learn:generation]], [[learn:second-model]], [[learn:reference-data]], [[learn:metrics]], [[learn:failure-modes]] and [[learn:settings]]. The Help page has short answers.

**Do.** Return to the [New job page](#/new), change one choice, and see which row of the recipe card changes.
