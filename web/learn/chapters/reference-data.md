---
id: reference-data
title: Can the check be trusted? The reference data set
order: 9
summary: Designs that other groups made and tested in the laboratory, what the second model's numbers look like for those that bound and those that did not, and what this does and does not tell you about your design.
status: draft
refs: R13; R18
tutorial: read-the-numbers
---
The second model gives every design a set of numbers ([[learn:second-model]]). A reasonable question follows: do these numbers have anything to do with whether a design would bind its target in the laboratory? For the designs of this app nobody can say, because nobody has tested them. But there is a collection of designs that other groups made and did test. We ran the same check on them and looked at how the numbers differ between the designs that bound and those that did not. This chapter explains that collection, what was done with it, what it shows and what it does not show. The same numbers appear next to your own on the results pages.

> **Principle.** A number from the check says something about binding only to the extent that numbers like it have been compared with what happened in the laboratory. The reference set is that comparison, for the designs in it. It shows that the numbers differ on average between binders and non-binders, and that the two groups overlap widely. It does not turn a number into a verdict.

## In short

- **The designs.** 3,611 small designed proteins, each made by a research group against a target protein and then tested in the laboratory: 386 bound, 3,225 did not. 15 target proteins, 20 experiments.
- **What we did.** We ran the same check as the app (ESMFold2-Fast, same model version) on every one of them, and on 200 of them with the binder sequence shuffled.
- **What it shows.** The middle values differ between binders and non-binders, with the binders on the side of a better-looking prediction; the ranges overlap widely. A number cannot be turned into a limit.
- **What it does not show.** That designs from RFD4-Proteina behave in the same way, or that a new target will.

## The designs and what "binder" means here

The collection is a meta-analysis of published experiments, assembled by other authors and released with its data under an open licence (CC-BY-4.0). In each experiment a group designed many small proteins ("mini-binders") against one target, ordered them and tested in the laboratory whether they bound. The collection records the outcome of each design. We call a design a **binder** if the collection says it bound in that experiment, and a **non-binder** if it says it did not.

Three things to keep in mind about these words:

- A non-binder here is a design that did not bind in the laboratory. It is not a random pair of proteins, and it is not a protein that has been shown never to bind.
- The experiments were done by different groups with different laboratory methods. We took the label of the collection as it is and have not checked how each group decided that a design bound.
- The designs come from several design methods that preceded RFD4-Proteina. None of them was made with it.

## What we did with it

For each design we gave ESMFold2-Fast the sequence of the target and the sequence of the binder, nothing else, and asked for one prediction. This is what the app does for your designs, with the same model version. From each prediction we computed most of the numbers that the app shows ([[learn:metrics]]); the contact-based ones are missing, because the large run did not keep the predicted structures they need. As a control we also ran 200 of the designs with the sequence of the binder shuffled: the same amino acids in random order, so the composition is the same and the order carries no information.

### Why every experiment counts once

The experiments are very different in size and in how many binders they contain: 9 % of the designs of one experiment bound (193 of 2,123), 57 % of another (55 of 96). If all designs were thrown together, a difference between binders and non-binders would partly be a difference between experiments. We saw this in a test before looking at any real result: with the labels shuffled at random inside each experiment, the pooled binders and non-binders still differed by about 3 Å in the median mean interface PAE. For this reason the groups are compared **experiment by experiment**, and every experiment counts once in each group.

Only experiments with at least 6 binders were used: 13 of the 20. Of these, 6 look as if their designs had been chosen with AlphaFold2 before they were ordered: fewer than 85 % of their designs have an AlphaFold2 interface PAE below 10 Å in the collection's own columns. The 85 % is our rule, inferred from the scores; we did not check it against the papers of the experiments. The other **7 experiments** are shown as a second set, because the non-binders of a pre-selected experiment have already been through a computational check and so look more like the binders.

## What the numbers look like

Median, and in brackets the 10th and 90th percentile (the middle 80 % of the group lies between them). The first two columns use the 13 experiments; the next two the 7 that do not look pre-selected.

| Metric | Binders, 13 experiments | Non-binders, 13 experiments | Binders, 7 not pre-selected | Non-binders, 7 not pre-selected | Binder sequence shuffled |
| --- | --- | --- | --- | --- | --- |
| Mean interface PAE (Å) | 5.50 (3.76 to 19.21) | 10.43 (4.16 to 24.57) | 9.03 (4.56 to 21.18) | 18.84 (8.77 to 26.32) | 25.29 (19.42 to 28.94) |
| ipTM | 0.889 (0.307 to 0.934) | 0.705 (0.163 to 0.908) | 0.872 (0.217 to 0.935) | 0.306 (0.130 to 0.868) | 0.171 (0.077 to 0.667) |
| ipSAE (d0res) | 0.693 (0.011 to 0.809) | 0.262 (0 to 0.756) | 0.631 (0 to 0.773) | 0.011 (0 to 0.544) | 0 (0 to 0.019) |
| Binder pLDDT | 0.879 (0.707 to 0.917) | 0.806 (0.588 to 0.896) | 0.869 (0.622 to 0.903) | 0.701 (0.545 to 0.853) | 0.460 (0.342 to 0.614) |
| Binder fold RMSD (Å) | 0.63 (0.32 to 1.93) | 0.74 (0.29 to 2.55) | 1.00 (0.43 to 2.39) | 1.07 (0.50 to 3.49) | 15.17 (10.19 to 23.97) |
| Binder placement RMSD (Å) | 2.48 (0.99 to 28.98) | 4.41 (1.19 to 35.16) | 4.55 (1.47 to 39.20) | 16.39 (3.02 to 41.48) | 27.72 (18.99 to 49.11) |

How to read it:

- **The middle values differ.** The median mean interface PAE is 5.50 Å for binders and 10.43 Å for non-binders in the 13 experiments; 9.03 and 18.84 Å in the 7. For ipTM, ipSAE and binder pLDDT the binders are higher.
- **Inside each experiment** the median of the binders is on the side of a better-looking prediction (lower PAE, higher ipTM, ipSAE and pLDDT) in 7 of 7 experiments of the second set, and in 12 of 13 experiments for mean interface PAE, ipTM, binder pLDDT and ipSAE (d0res).
- **The groups overlap widely.** The 90th percentile of ipTM of the non-binders (0.908) is close to that of the binders (0.934), and one binder in ten has an ipTM below 0.307. In the 13 experiments, 49 % of the non-binders had a mean interface PAE under 10 Å, against 77 % of the binders (each experiment counted once). No range separates the two groups.
- **The difference depends on how the designs were chosen.** It is larger in the 7 experiments that do not look pre-selected (mean interface PAE 9.03 against 18.84 Å) than when the 6 pre-selected ones are included (5.50 against 10.43 Å).
- **The fold of the binder alone says little.** The binder fold RMSD, which compares the predicted binder with the designed one, differs little between binders and non-binders (0.63 and 0.74 Å in the 13 experiments), while the placement of the binder relative to the target differs more.

### How well does one number tell the groups apart?

A common way to put this in one number is the following. Take one binder and one non-binder at random from the same experiment. How often does the binder have the better value of the metric? If it were a coin toss this would be 0.5; if the metric always separated them, 1.0. We computed this for each experiment and averaged over experiments:

| Metric | 7 experiments not pre-selected | 13 experiments |
| --- | --- | --- |
| ipSAE (d0res) | 0.812 | 0.745 |
| ipTM | 0.800 | 0.731 |
| Binder pLDDT | 0.783 | 0.718 |
| Mean interface PAE | 0.780 | 0.714 |
| Binder length (for comparison) | 0.495 | 0.496 |

The intervals from resampling are about 0.05 to 0.06 on either side (for example 0.751 to 0.870 for ipSAE in the 7 experiments). The binder length is in the table as a comparison: it carries no information (0.5), so a value clearly above 0.5 is more than chance. Note what this number is and what it is not: it describes how often a binder looks better than a non-binder. It does not say how likely a particular design is to bind, and it gives no limit above which a design is "good".

## The shuffled control

With the binder sequence shuffled, the numbers fall far outside both groups: a median mean interface PAE of 25.3 Å against 9.0 Å for the same designs with their real sequence (200 designs), and a median ipTM of 0.17 against 0.77. For 99 % of the 200 pairs the shuffled sequence has the larger binder fold RMSD, and for 93 % the larger mean interface PAE. So the shuffled column shows what the numbers look like when the sequence carries no information. The shuffled column is the end of the scale and not a typical design that failed: the non-binders lie between the binders and this end.

## What this does not tell you

- **Whether RFD4-Proteina designs behave like these.** The designs of the collection were made by other methods. We have no laboratory data for designs from this model.
- **Whether a new target behaves like these 15.** The collection covers 15 targets.
- **Whether the groups chose designs with a predictor like this one.** We have not checked whether some groups used ESMFold2 or a similar predictor to choose which designs to order. If they did, the numbers of the tested designs reflect that choice.
- **How sure the labels are.** They come from different laboratory methods and were taken as given.
- **Anything about a particular design.** The table describes groups of designs. Where your design falls inside or outside the ranges is a fact about the numbers, not a prediction of what a laboratory test would find.

The collection is a preprint and the analysis is ours; neither has been peer reviewed. The full account, with the code, the counts and the order in which things were done, is in the repository's logbook entry of 2026-12-09.

## How the results pages use it

On the job page and the design page, next to the metrics of your designs, the app shows the medians and the 10th to 90th percentile of these groups: binders and non-binders of the 13 experiments, of the 7 experiments, and the shuffled sequences. Nothing is compared automatically: there is no limit, no mark and no ordering of your designs. The table lets you see whether the number of a design lies within the range of the binders, of the non-binders, of both or of neither. What follows from that is for you to decide, together with the other numbers ([[learn:metrics]]) and with the ways a design can fail ([[learn:failure-modes]]).

> **For your target.** The reference numbers were obtained for other targets and other design methods. The more your design differs from those, the less a comparison tells. Several designs from your own job, set against each other, tell you something these tables cannot: how much your numbers vary between seeds for your own target.
