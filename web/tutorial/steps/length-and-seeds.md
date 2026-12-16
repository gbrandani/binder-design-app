---
id: length-and-seeds
title: Set the binder length and the seeds
order: 4
summary: Box 3 of the New job page: the length range, the number of designs, the seeds; the time and memory of the demo jobs.
status: draft
learn: lengths
---
The length of the binder is set before the model runs ([[learn:lengths]]; short answers: [[binder-length]], [[batch-lengths]]).

## What to do

In box **3. Binder length and number of designs**:

1. Write the binder length as a range, `50-120`, or as one number, `80` (the same as `80-80`).
2. Write the number of designs, 1 to 20, typed or set with the arrows. Each design is one call of the model with its own seed.
3. In **4. Advanced** the first seed can be changed. The designs use consecutive seeds from there: 4 designs with the first seed 101 use the seeds 101, 102, 103 and 104.

## What happens to the range

For every design one whole number is drawn at random from the range before the model runs; every number is equally likely and both ends are included. The model is not told the range. The seed fixes the draw: the same seed and the same range give the same length.

## In the example

The range is 50 to 120 and the seeds are 101 to 104. The four binders have 113, 89, 71 and 104 residues. Seed 101 run again in a separate job gave 113 residues again.

## Time and memory

Measured in the demo jobs, on the 8 GB graphics card, one design at a time, 32-bit precision:

| Target | Residues in the target | Time for one design | Peak memory of the graphics card (MiB) |
| --- | --- | --- | --- |
| PD-L1 (4 designs) | 115 | 60 to 98 s | 3147 to 3588 |
| TNF-alpha (3 chains; 2 designs, 2 more calls gave none) | 438 | 415 to 451 s | 7282 to 7685 |

The check of each design by the second model (step 7) takes a few more seconds and does not use the graphics card. A job that does not fit into the memory gives no design for that call, and the job lists the reason call by call.

**Do.** On the [New job page](#/new) open "Measured times and memory of the pre-computed demo jobs" in box 3 and compare the four targets.

Next: [read the recipe card before the start](#/tutorial/before-generate).
