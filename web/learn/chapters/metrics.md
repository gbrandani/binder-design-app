---
id: metrics
title: Reading the numbers
order: 10
summary: What the numbers of the app are, how they are obtained, and a list of every metric with what it says, what it does not say, its range and its known limits.
status: draft
tutorial: read-the-numbers
builtin: metrics
---
## How to read the numbers

Every value is a measurement or an output of a predictor. The app does not classify a design as good or bad, does not rank designs and does not remove any, and it gives no threshold.

The predictor, ESMFold2-Fast, receives the sequences of the target and of the binder as one complex and predicts its structure together with its own estimates of error. It is not given the designed structure, a template or alignments. The model version is recorded with every job. The numbers fall into three groups:

- **Confidence outputs of the predictor.** The per-residue confidence (pLDDT), the predicted aligned error (PAE), pTM and ipTM have the form introduced with AlphaFold 2 [[ref:jumper2021]] and AlphaFold-Multimer [[ref:evans2021]]. The ipSAE scores are computed from the PAE matrix [[ref:dunbrack2025]].
- **Comparisons of the prediction with the design.** The RMSD values and the contact recovery measure how far the predicted structure is from the designed one.
- **Properties of the design itself.** The binder length and the counts of hotspot atoms and contacts do not depend on the predictor.

A prediction is not an experiment. The numbers were compared with laboratory results for designs of other groups ([[learn:reference-data]]). In that collection binders have on average the better values, and the ranges of binders and non-binders overlap widely.
