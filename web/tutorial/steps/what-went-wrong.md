---
id: what-went-wrong
title: Designs that went wrong
order: 9
summary: Four cases of the demo that can be opened, where to look and what the numbers are.
status: draft
learn: failure-modes
---
The demo contains four cases in which something went wrong. The page does not mark any design as failed. The numbers show it ([[learn:failure-modes]]).

## What to do

Open the job, read the numbers in the table, then switch on the predicted complex in the 3D view.

| Job | What happened | Numbers |
| --- | --- | --- |
| [TNF-alpha](#/job/38_TNFalpha__recipe) (3 chains) | 2 of 4 calls gave no design: the graphics card ran out of memory | the job lists every call with its reason ([[failed-calls]]) |
| [CD45](#/job/05_CD45__recipe), all four designs | the binder folds as designed, and the second model puts it far from the designed place | binder pLDDT 0.847 to 0.875, binder fold RMSD 0.38 to 0.81 Å, binder placement RMSD 17.0 to 50.3 Å, mean interface PAE 23 to 28 Å |
| [BHRF1](#/job/29_BHRF1__recipe), seed 104 | the sequence does not fold into the designed binder | binder fold RMSD 6.90 Å, binder pLDDT 0.801 (other three designs: 0.38 to 0.78 Å and 0.908 to 0.935) |
| [PD-L1](#/job/pdl1__recipe), seed 101 | the binder folds, and the second model puts it elsewhere | binder placement RMSD 24.65 Å, mean interface PAE 19.57 Å, ipTM 0.193 |

These are results of four designs per target, made with the pipeline of the app. For CD45 seed 104 the share of the hotspot recovered (epitope recovery) is 1.00 while the binder placement RMSD is 17 Å.

**Do.** In the CD45 job and in the BHRF1 job, find the design whose numbers differ from the others and switch on the predicted complex.

Next: [what comes after](#/tutorial/what-comes-after).
