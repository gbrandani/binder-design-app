---
id: generation
title: From noise to a binder
order: 7
summary: How a design is generated: removal of noise in 60 steps with repeated passes of the network, what the seed fixes, and what the app leaves at the defaults.
status: draft
tutorial: generate
---
The model does not produce a protein in one step. It starts from noise and removes the noise a little at a time, with the target, the hotspots and the length as fixed conditions.

## Removing noise, step by step

RFD4-Proteina is a **flow-matching** model [[ref:lipman2023]], a relative of the diffusion models [[ref:ho2020]] used to generate images. The procedure in outline is as follows.

1. In training, a real structure is mixed with a known amount of noise, and the network receives the noisy version together with a time value that says how far the process has advanced. It learns in which direction the noisy structure has to move to become realistic.
2. In design the process runs in the other direction. The part to be designed starts as pure noise: random positions of the anchor points and random 32-number latent vectors ([[learn:opening-the-box]]). The network gives a direction, the structure is moved a little along it, the time value is advanced, and the cycle repeats. The app uses 60 such steps.
3. After the last step the frozen decoder turns the anchors and latent vectors into all atoms and the sequence.

The preprint [[ref:corley2026]] states that coordinates and latent vectors are generated together, so that structure and sequence come out of one run. The sequence is not fixed first. In an enzyme example of the paper, the agreement of the generated sequence with the final one rose from 50% to 97% between a quarter and two thirds of the way through generation, while the structure was still being refined.

## Repeated passes in each step

At each step the network is applied several times, each time reading its own previous result. The paper calls this **recycling** and describes it as **intrinsic reasoning**: more computation is spent on a step before the structure is moved. The number of passes can differ from step to step. The code offers presets with 60 sampling steps and different totals of passes; for protein binders the documentation lists 120 (low), 180 (medium) and 300 (high) passes in all [[ref:rfd4code]]. The app uses the medium preset: 180 passes in 60 steps, with 6 passes for each of the first 5 steps, 5 for each of the next 10, 4 for each of the next 5, 3 for each of the next 10, 2 for each of the next 20 and 1 for each of the last 10.

## The seed

Every run uses random numbers: the starting noise and the draw of the binder length ([[learn:lengths]]). The **seed** is the whole number from which they are generated, and the app makes one design for each seed. In tests, three runs with identical inputs and seed gave an identical design, sequence and prediction, and different seeds gave designs of different length and sequence.

A design is one draw from what the model learned. The same problem has many valid solutions, and each seed gives one of them, so a single design shows one possible outcome and not the range of outcomes.

## What the app leaves at the default or does not use

- **Sampler settings.** The code has settings that act like a temperature and a noise level of the sampler. The app leaves them at the defaults of the code.
- **Search guided by a score.** The paper describes a second kind of reasoning, called extrinsic reasoning: many trajectories are generated and those that score well on a chosen criterion are kept. The app does not use it. Every design is the result of one trajectory, with no selection by score.
- **Precision and batch.** The runs use 32-bit numbers and one design at a time ([[learn:settings]]).
