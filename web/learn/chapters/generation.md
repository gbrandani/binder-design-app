---
id: generation
title: From noise to a binder
order: 7
summary: How a design is generated: starting from noise, about 60 steps with repeated passes, what the seed fixes, and which settings the app uses.
status: draft
refs: R1; R2
tutorial: generate
---
How can a program that starts from nothing but random numbers end up with a protein? The answer is that it does not make the protein in one go. It starts from noise and cleans it up a little at a time, with the problem sheet of [[learn:opening-the-box]] in front of it.

## Removing noise, step by step

The figure of [[learn:opening-the-box]] shows the idea: the points that describe the binder start as noise and are moved, step by step, to an arrangement that the frozen decoder turns into atoms and sequence. Here are the details.

The model is a **flow-matching** model, a relative of the diffusion models used to generate images. The idea, in outline:

1. In training, a real structure is mixed with a known amount of noise, and the network is shown the noisy version together with how far along the process it is (a time value; the supplement lists time embeddings among the network's inputs). It learns in which direction to move the noisy structure so that it becomes realistic.
2. In design, the process is run the other way. The part to be designed starts as pure noise: random positions for the anchor points and random 32-number latent vectors (see [[learn:opening-the-box]]). The network is asked for a direction, the structure is moved a little that way, the time value is advanced, and this repeats.
3. After the last step, the frozen decoder turns anchors and latent vectors into all the atoms and the sequence.

An analogy, ours and only an aid: a blurred photograph that is sharpened a little at each step. The first steps decide the overall arrangement; the last ones fix the details.

The preprint states that the model generates coordinates and latent vectors together, which is why the structure and the sequence come out of one run. For an enzyme test case it reports that the sequence is not fixed first: its "sequence recovery" (we read this as the agreement with the final sequence) rose from 50% to 97% between one quarter and two thirds of the way through generation, while the structure was still being refined.

## Repeated passes inside each step

At each step the network is not used once but several times, each time reading its own previous result. The paper calls this **recycling**, and the **intrinsic reasoning** of the model: more computation is spent on a step before the structure is moved. The number of passes can differ from step to step, so that more refinement can be given to the stages where it matters.

The code offers presets with 60 sampling steps and different numbers of passes in total. For protein binders the documentation lists 120 passes in total (low), 180 (medium) and 300 (high).

> **For your target.** The app uses the default of the code, the medium preset. We printed the settings that the app's runs use: 60 steps and 180 passes in all, the early steps getting the most. Read from the printed schedule, and consistent with the documentation's total for the medium preset: 6 passes for each of the first 5 steps, 5 for each of the next 10, 4 for 5, 3 for 10, 2 for 20, and 1 for each of the last 10. We have not compared the presets, so we cannot say what the other two would change in a design.

## The seed

Every run uses random numbers: the starting noise and the draw of the binder length (see [[learn:lengths]]). A **seed** is the number that fixes them. The app makes one design for each seed you give it, so several seeds give several designs.

What we measured: three runs of the same inputs and the same seed gave an identical design, sequence and prediction (three runs, one target, one seed). In our pilot, different seeds gave designs of different length and sequence. That is all we can say; we have not tested other targets or other seeds for repeatability.

> **Principle.** A design is one draw from what the model learned. The same problem has many valid answers, and each seed gives one of them. This is why you make several designs and look at the distribution of the numbers, not at one design.

The reasoning in the second sentence is a general property of generative models of this kind, our reading and not a test of this model.

## What the app leaves at the default, and what it does not use

- **Sampling settings.** The code has settings that behave like a temperature and a noise level for the sampler. The app leaves them at the defaults of the code. We have not tried other values.
- **Search guided by a score.** The paper describes a second kind of reasoning: many trajectories are generated and those that score well on a chosen criterion are kept ("extrinsic reasoning"). The app does not use it. Every design you see is the result of one trajectory, with no selection by score before it reaches you.
- **Precision and batch.** The runs use 32-bit numbers and one design at a time, which fits on an 8 GB card up to about 530 residues in total.

## Time

On our graphics card, one design took 60 to 98 seconds for PD-L1 (binders of 71 to 113 residues). The time grows with the total number of residues. The checks that follow (the second model, the metrics) add to this; see [[tutorial:generate]] for what you can watch while a job runs.

The next chapter, [[learn:second-model]], is about the check of each design by a different model.
