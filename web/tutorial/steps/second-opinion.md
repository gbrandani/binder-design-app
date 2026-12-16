---
id: second-opinion
title: The check by a second model
order: 7
summary: What the app does with every design, what the second model is given, and where its prediction is shown.
status: draft
learn: second-model
---
Nothing has to be done in this step. For every design the app asks a second model, **ESMFold2-Fast**, to predict the complex ([[learn:second-model]]; short answers: [[why-second-predictor]], [[design-vs-prediction]], [[score-is-not-proof]]).

## What the second model is given

Only the **sequences** of the target and of the designed binder, as one complex: no designed structure, no alignment and no template. The sequences go to a web service (step 5); the structures stay on the computer. Its prediction is an output of a model and not a measurement.

## What the page shows

- On the results page of a job, the 3D view has a switch **predicted complex**. It draws the prediction over the design, placed by superposing the two targets. The predicted binder can be coloured by its confidence (pLDDT).
- On the page of a design, a heat map gives the predicted aligned error (PAE) between every pair of residues, with the sequences coloured by pLDDT above it.

Every number of the next step either compares the design with this prediction or is a number of the prediction itself.

## In the example

For the PD-L1 design of seed 104 the prediction puts the binder 1.39 Å from the design (binder placement RMSD), and the mean error expected for the interface is 3.64 Å. For the design of seed 101 the prediction puts the binder 24.65 Å from the design.

If the call to the service fails, the design has no prediction and no numbers of the prediction. What the page shows in that case has not been tested.

**Do.** Open the [PD-L1 results](#/job/pdl1__recipe), select the design `seed104` in the table and tick "predicted complex" in the 3D view. Repeat with `seed101`.

Next: [read the numbers](#/tutorial/read-the-numbers).
