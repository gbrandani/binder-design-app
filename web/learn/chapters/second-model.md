---
id: second-model
title: Why a second model checks the design
order: 8
summary: Why a design is checked by a model that did not make it, what ESMFold2 is, and why its agreement with the design is information and not proof.
status: draft
refs: R2; R13
tutorial: second-opinion
---
The design model has produced a binder. How do you know whether it is any good? The model cannot tell you: it generated the structure, so it has no independent view of it. And no experiment exists yet for a design that is new.

Science has met this problem before. In 1994 John Moult and colleagues started CASP, a community experiment in which groups predict protein structures that are not yet public. Because nobody can have seen the answer, the predictions can be scored honestly. The principle is the one that matters here: a prediction is judged by something that was not involved in making it.

For a new design there is no solved structure to hold back. What can be done is the closest available thing: ask a different model.

## The check, in one sentence

Give a second structure predictor only the **sequences** of the target and the binder, with nothing from the design, and ask it to predict the complex. If it predicts something that looks like the design, the design is at least consistent with what a second model knows. This is called **refolding**, or self-consistency.

## What ESMFold2 is

The predictor of this app is **ESMFold2-Fast**, from the group that made the ESM models (Biohub). From the paper:

- It builds on a protein language model, ESMC. The representations of all layers of that language model (kept frozen) are gathered into a pair representation, which is refined by 24 folding layers (48 in the full ESMFold2) and then handed to a diffusion network that produces the atomic coordinates.
- The Fast model is trained to fold from a single sequence, with no alignment of related sequences. That is how the app uses it. No template and no starting pose of the design are given.
- For training and evaluation the authors used structures from the PDB with date cutoffs of 2021-09-30 and 2023-01-13. We read this as: the predictor learned from structures deposited up to the first date. A target that was in the PDB before then may have been among its training structures, and we have not checked this for the targets of the app.

The service returns a structure and the predictor's own estimates of how sure it is. The app compares the prediction with the design (see [[learn:metrics]]).

## What the authors report about it

- On a benchmark of known complexes, ESMFold2-Fast got the right complex (a DockQ score of at least 0.23, a standard measure of how close a predicted complex is to the real one) for 50% of antibody–antigen complexes and 68% of protein–protein complexes. So on real complexes it missed the right answer in a third to a half of the cases. A predictor can fail to recover a complex that exists.
- For pairs of natural proteins, its ipTM score (a confidence for the interface) separated pairs known to interact from random pairs with an AUROC of 0.828, where 0.5 is no better than chance and 1 is perfect. These were natural proteins, not designed binders.
- In the paper's design experiments, candidates were generated in large numbers (about 15,000 and 67,000 minibinder candidates per target for the two compute levels), scored by ESMFold2 replicas and ranked by their average ipTM. Eighty-four designs per target were tested in the laboratory, with hit rates of 36% to 88% for minibinders at the higher compute level. These are the authors' own results, from a preprint that has not been peer reviewed, with an ensemble of up to 19 models used for the ranking. This app makes a single call per design and ranks nothing. The figures say nothing about the hit rate of designs made with this app.

> **Principle.** Agreement between the design and a second model is information about consistency. It is not evidence that the binder binds. Predictors can be wrong in both directions: they can miss a real complex and they can accept a design that would not bind.

## What we saw with the two predictors on designs

Without any laboratory result, we can still look at how the numbers behave. These are our measurements on a small set of designs, and they describe our pipeline, not predictors in general:

- On 24 pilot designs, ESMFold2-Fast and AlphaFold 2 agreed only partly. The rank correlation between them was 0.60 for the interface error, 0.55 for ipTM and 0.32 for the binder confidence.
- For the CD45 target, all 8 designs got a binder confidence (pLDDT) of 0.80 to 0.87 in the ESMFold2-Fast prediction, so the binder folded as designed, while the predicted binder was 17 to 51 Å away from where it was designed. One number looked good while another showed the complex was not recovered.
- For one PD-L1 design, ESMFold2-Fast placed the binder on the target within 1.4 Å of the design, and AlphaFold 2 moved it 41 Å away. Both predicted the binder fold as designed. We did not examine the difference further.

## What leaves your computer

ESMFold2 runs as a web service of Biohub. When it is called, the sequences of the target and of the binder, the model name and the settings are sent to the service. Nothing else is. See [[data-sent]].

## The backup: AlphaFold 2 with the target as a template

The app keeps a second check as a backup: AlphaFold 2, run as in the Baker lab's published method (Bennett and colleagues, 2023). It is given the target as a template and the design as a starting pose. That makes it an easier test for the binder than ESMFold2, which is given nothing; this is our reading, and we have not tested it separately.

> **For your target.** Every design in the results has two sides: the structure that was designed and the structure that the second model predicted from the sequences alone. The numbers compare them. A design that the second model does not recover is not shown as failed, and one that it recovers is not shown as good: you see the numbers and nothing is hidden or ranked for you (see [[no-ranking]]).

The Tutorial step for this chapter is [[tutorial:second-opinion]]. The next chapter, [[learn:reference-data]], asks whether the numbers of this second model can be trusted, using designs that other groups tested. The short answers are in [[why-second-predictor]], [[design-vs-prediction]] and [[score-is-not-proof]]. The next chapter, [[learn:failure-modes]], looks at the ways a design goes wrong and how the numbers show them.
