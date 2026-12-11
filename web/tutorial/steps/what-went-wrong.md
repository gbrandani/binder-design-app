---
id: what-went-wrong
title: What went wrong, and how the numbers show it
order: 9
summary: Four things that went wrong in the demo, each with the numbers that show it, and the ways a number can look fine when the design is not.
status: draft
refs: R2
learn: failure-modes
---
Most designs will not be what you hoped for. That is not a flaw of the app; the Learn chapter [[learn:failure-modes]] gives the numbers the authors report. Here we look at what it looks like on a screen.

## What you do

For each design you care about, ask the two questions of step 8, then look at the 3D view with the predicted complex switched on. Compare what you see with the numbers. The page does not mark any design as failed; you read the numbers.

## What went wrong in the demo

| Where | What happened | What shows it |
| --- | --- | --- |
| TNF-alpha, 3 chains | 2 of 4 calls gave no design: the graphics card ran out of memory | the job lists every call and the reason; the [Jobs page](#/jobs) and [[failed-calls]] |
| CD45, all four designs | the binder folds as designed but the second model puts it far from the designed place | binder pLDDT 0.85 to 0.88 and binder fold RMSD 0.38 to 0.81 Å, binder placement RMSD 17.0 to 50.3 Å, mean interface PAE 23 to 28 Å |
| BHRF1, seed 104 | the sequence does not fold into the designed binder | binder fold RMSD 6.90 Å, binder pLDDT 0.80 (the other three designs: 0.38 to 0.78 Å, 0.91 to 0.94) |
| PD-L1, seed 101 | the binder folds, but the second model puts it somewhere else | binder placement RMSD 24.65 Å, mean interface PAE 19.57 Å, ipTM 0.19 |

All of these are in the demo, so you can open them and look. They are what our pipeline gave on four targets, four designs each; they do not say that one target is easier than another in general.

## When a number can mislead

- **A good number next to a poor one.** The binder pLDDT is high for all four CD45 designs, whose complexes are not recovered. Read the numbers of both questions together.
- **A scale that runs out.** The interface PAE is limited to about 32 Å. Failed designs cluster between 22 and 30 Å, so among them the number says little about how wrong the placement is.
- **Contact recovery with the wrong pose.** For one CD45 design (seed 104) the share of the hotspot recovered (epitope recovery) is 1.00 while the placement RMSD is 17 Å: a large binder touching the same residues in a different orientation.

> **Principle.** A design fails in one of a small number of ways, and each way has its own numbers. A single score hides which one happened.

> **For your target.** Every call that gave no design is kept in the job with its reason, and every design that gave a prediction is shown with all its numbers. Which of these you see in your own designs, and what you make of them, is for you to judge from the numbers. We have not tested what the page shows when the check itself fails.

> **Try it.** Open the [CD45 results](#/job/05_CD45__recipe) and the [BHRF1 results](#/job/29_BHRF1__recipe). In each, find the design whose numbers differ from the others and switch on the predicted complex in the 3D view.

Next: [what comes after](#/tutorial/what-comes-after).
