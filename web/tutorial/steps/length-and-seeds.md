---
id: length-and-seeds
title: Set the binder length and the seeds
order: 4
summary: How a range of lengths becomes one length per design, what a seed is, how many designs to ask for, and what we measured about time and memory.
status: draft
refs: R1; R2; R14
learn: lengths
---
A language model writes until it writes an end symbol. This model does not: you decide the length of the binder before it starts. How long should it be?

## What you do

On the [New job page](#/new), in the box **3. Binder length and number of designs**:

1. Write the binder length as a range, `50-120`, or as one number, `80`. One number means a fixed length (the same as `80-80`).
2. Write the number of designs. Each design is one call of the model with its own seed.
3. Under **4. Advanced** you can change the first seed. The designs use consecutive seeds starting there: with 4 designs and the first seed 101, the seeds are 101, 102, 103 and 104.

## What happens to the range

For every design one whole number is drawn at random from your range, before the model runs, with every number equally likely and both ends included. The model is never told the range; it receives that many empty positions and fills them. The seed fixes the draw: the same seed and the same range give the same length. The full story, with what the training data did and did not show about lengths, is in [[learn:lengths]]; short answers are [[binder-length]] and [[batch-lengths]].

In the example, the range is 50 to 120 and the four seeds 101 to 104 gave binders of 113, 89, 71 and 104 residues. When we ran seed 101 again through the app, in a separate job, the binder again had 113 residues.

> **Principle.** The length is something you set, not something the model chooses. It fills whatever number of positions it is given, including a number that suits the target badly. Whether it did shows only afterwards, in the numbers.

## How many designs

Not every design will be what you hoped for (step 9 shows what that looks like). The model is the same for every seed; what differs is the random start, and with it the length and the shape. The page gives no number to aim for. What it can tell you is what a design costs:

| Target | Residues in the target | Time to generate one design | Peak memory of the graphics card (MiB) |
| --- | --- | --- | --- |
| PD-L1 (4 designs) | 115 | 60 to 98 s | 3147 to 3588 |
| TNF-alpha (3 chains, 2 designs; 2 more calls gave none) | 438 | 415 to 451 s | 7282 to 7685 |

These are measured values from the demo jobs, on the 8 GB graphics card of this app, one design at a time, in 32-bit precision. The two targets differ in size and the larger one took longer and needed more memory; we did not measure how either depends on size alone. The check of each design by the second model (step 7) takes a few more seconds and uses no graphics card.

> **For your target.** Memory is a limit, not a cost. A job that does not fit gives no design, and the job says so with the reason, call by call. The page does not yet stop you from asking for more than the card can hold.

> **Try it.** On the [New job page](#/new) open "Measured times and memory of the pre-computed demo jobs" in box 3 (with the service), or read the table in box 3 of the demo, and compare the four targets.

Next: [before you press Start](#/tutorial/before-generate).
