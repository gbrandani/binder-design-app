---
id: lengths
title: Lengths in training and in design
order: 4
summary: Who decides how long the binder is, how a range of lengths becomes one length per design, and how the model met lengths in training.
status: draft
refs: R1; R2; R14
tutorial: length-and-seeds
---
A protein language model writes a sequence one letter at a time and stops when it writes an end symbol. So how does this model know where the binder ends? It does not. The length is decided before the model starts, and the model is then asked to fill exactly that many positions.

## From a range to one length

When you ask for a binder of 50 to 120 residues, this is what happens, as far as we have read it in the code (R14, R1):

1. In the input, the binder is a single placeholder that carries the range.
2. At the start of each design, before the network is used, the program draws one whole number from the range, with every number equally likely and both ends included.
3. The placeholder is replaced by that many empty residues. From here on the problem has a fixed number of positions. The network cannot add or remove any.
4. The network is never told the range. We found no feature in the list of its inputs (supplement, Table S7) that gives a length or a range.
5. The design that comes out has exactly the drawn number of binder residues.

A fixed length is a range with equal ends: `80-80`. The documentation points out that a range is drawn again for every design, so `50-120` is a distribution and not a number.

### The seed fixes the draw

The random numbers of a run come from a seed. In our pilot, the same seed gave the same length every time it could be compared: in all 14 pairs of runs of the same target (given in two different ways), and in the two cases where two targets (PD-L1 and TNF-alpha) had the same range of 50 to 120 (71 residues for seed 103, 89 for seed 102). This is what the code predicts, if the length is a function of the seed and the range only. The designs themselves still differ when the length is the same.

### Several designs at once

According to the code, each design in a batch draws its own length, shorter ones are padded with empty positions, and the padding is hidden from the model. We have read this but not run it: our runs made one design at a time. See [[batch-lengths]].

## How the model met lengths in training

In training there was no range at all. Every example is a structure with its true number of residues. The examples are cut to a fixed budget of positions (256 in pretraining, 384 in fine-tuning, in units of residues and other building blocks called tokens). For binder tasks, the supplement says that the cut keeps the complete binder when it fits within a given fraction of the budget, and fills the rest with the nearby part of the target. Examples of different sizes are padded to a common size, and the padding is hidden from the model.

As far as we can tell, nothing in training compares binders of different lengths for the same target: the training signal is computed for the one structure of each example (our reading).

Why can the model still work at any length of the range? Here we can only offer our reading, which is not a statement of the paper and which we have not tested: the training examples contain binders of many different sizes, so the model has seen the situation "a binder of N residues next to a target like this" for many values of N. It is never asked to choose between lengths. What we do not know is the distribution of binder lengths in the training data, so whether every length from 50 to 120 is covered equally well is unverified.

> **Principle.** The length is something you set, not something the model optimises. The model fills whatever number of positions it is given, including a number that suits the target badly. Whether it did shows only afterwards, in the numbers.

## What this means when you read the results

- Every design in the results keeps its binder length as a column next to the other numbers, so you can look at any metric against length.
- For one benchmark target, PD-L1, the preprint reports that binders resembling the target itself became more frequent with binder length, up to 80% in the longest length bin (110 to 120 residues; Supplementary Fig. 13). That is a result for that target and not a rule for others.
- Length also decides the memory needed: the model works on the target and the binder together. On the 8 GB graphics card used to build this app, a batch of one design fitted up to about 530 residues in total (target plus binder), as we measured. Two calls for the three-chain TNF-alpha target failed for this reason (see [[failed-calls]]).

> **For your target.** The range you give is used exactly as described above. A narrow range gives designs of similar length; a fixed length gives one length. With several seeds you get several draws from the range, one per seed.

The Tutorial step for this chapter is [[tutorial:length-and-seeds]]. The short answers are in [[binder-length]] and [[batch-lengths]]. The next chapter, [[learn:opening-the-box]], looks inside the model.
