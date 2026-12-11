---
id: second-opinion
title: Ask a second model
order: 7
summary: What the check by ESMFold2-Fast is, what it is given and what it is not, how to see its prediction next to the design, and why its agreement is information and not proof.
status: draft
refs: R2; R13
learn: second-model
---
The design model says: this binder will sit here. Why should you believe it? It made the claim, so it cannot also be the judge.

## What the page does for you

You do not have to do anything in this step: for every design the app asks a second model, **ESMFold2-Fast**, to predict the complex. The second model is given only the **sequences** of the target and of the designed binder, as one complex. It is not given the designed structure, no alignment and no template. If its prediction looks like the design, the design is at least consistent with what a second model knows. This is called refolding, or self-consistency; the Learn chapter [[learn:second-model]] tells where the idea comes from and what the model is.

Because the sequences go to a service on the Internet, they leave your computer (step 5). The structures do not. The second model is not a model of binding in a laboratory: it is a model that predicts structures, and its predictions are not measurements. The short answers are [[why-second-predictor]], [[design-vs-prediction]] and [[score-is-not-proof]].

## What you see

On the results page of a job, the 3D view of a design has a switch, **predicted complex**, that draws the prediction on top of the design, placed by superposing the targets. You can colour the predicted binder by its confidence (pLDDT). On the page of a design, a heat map shows the predicted aligned error (PAE) between every pair of residues, with the sequences coloured by pLDDT above it.

Every number of the next step is a comparison of the design with this prediction, or a number of the prediction itself.

> **Principle.** A prediction is judged by something that was not involved in making it. The design model and ESMFold2 are different models trained differently; when they agree, the agreement carries information. It does not carry certainty: both can be wrong in the same way, and neither has seen your experiment.

## In the example

Take the four PD-L1 designs of the demo. For the design from seed 104, the prediction puts the binder within 1.39 Å of the design (binder placement RMSD), and the mean error the predictor expects for the interface is 3.64 Å. For the design from seed 101 the prediction puts the binder 24.65 Å from the design. The next step reads these numbers.

> **For your target.** The check can fail without telling you about the design: the service can refuse, run out of calls or be unavailable. We have not tested what the page does then, and say so. A design that was not checked would have no prediction and no numbers of the prediction.

> **Try it.** Open the [PD-L1 results](#/job/pdl1__recipe), select the design `seed104` in the table, and tick "predicted complex" in the 3D view. Do the same for `seed101` and compare.

Next: [read the numbers](#/tutorial/read-the-numbers).
