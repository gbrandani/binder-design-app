---
id: failure-modes
title: How a design can go wrong
order: 11
summary: The ways in which a binder design fails, which numbers show each of them, and when a number can mislead, illustrated with the example designs of the app.
status: draft
tutorial: what-went-wrong
---
Most designs do not meet their aim. In the benchmark of the RFD4-Proteina preprint [[ref:corley2026]], with 200 attempts for each of 24 targets, the highest-effort setting of the model met the authors' computer test at a clustered pass rate of 10.6%, that is, the number of distinct structures that met the test divided by the number of attempts.

> **Principle.** Two separate questions apply to every design. Does the binder fold into the shape that was designed? Does it sit on the target where it was designed to sit? One can be true while the other is false, and different numbers answer them.

## The failures and where they show

| What went wrong | Where it shows | What the number does not tell |
| --- | --- | --- |
| No design was made: the run stopped, for example for lack of graphics-card memory | the job lists every call and the reason a call gave no design ([[failed-calls]]) | anything about what the design would have been |
| The designed sequence does not fold into the designed binder | binder fold RMSD large; binder pLDDT low | whether the binder is on the target |
| The binder folds, but the second model places it elsewhere | binder placement RMSD large; mean interface PAE large; ipTM low | whether the designed place is a different good one |
| The second model changes the target | target RMSD large | for a target of several chains, the value can reflect a different arrangement of the chains and not a different fold |
| The binder does not touch the hotspots that were asked for | hotspot atoms touched (design) smaller than hotspot atoms given | whether the prediction agrees |
| The binder resembles the target itself | not computed by the app | the preprint reports this for RFD4-Proteina and for other design models ([[learn:describing-structures]]) |

The meaning of each number, its range and its limits are in [[learn:metrics]].

## Example designs

The app contains 28 example designs: four targets, each given in two ways, four seeds each, and four calls that gave no design. They were checked with ESMFold2-Fast and AlphaFold 2 and show the pattern of the table.

- **BHRF1:** for 6 of 8 designs, both predictors gave a mean interface PAE of 4 to 11 Å and the binder within 5 Å of the design. Of the other two, one had a binder that did not fold as designed (binder fold RMSD 5.4 to 6.9 Å), and the other the lowest binder pLDDT of all designs (0.65).
- **PD-L1:** mixed. ESMFold2-Fast gave a mean interface PAE of 3.6 to 7.3 Å for four of the designs, and AlphaFold 2 for two of them.
- **CD45:** all 8 designs have a mean interface PAE of 13 Å or more in both predictors and a binder pLDDT of 0.80 to 0.87 in ESMFold2-Fast. The binder folded as designed but sat 17 to 51 Å from the designed place: the first question is answered yes and the second no.
- **TNF-alpha** (a target of three chains, 438 residues): mean interface PAE 27 to 30 Å in both predictors, binder 7 to 57 Å from the design. In the example job, two of the four calls gave no design because the graphics card ran out of memory.

With four designs per target and way of giving it, these numbers describe the pipeline on these four targets only. They do not show that one target is easier than another, or that the way the target is given matters.

## When a number can mislead

- **A good number next to a bad one.** The binder pLDDT can be high for a design whose complex is not recovered (CD45), so the numbers that answer the two questions have to be read together.
- **A scale that runs out.** The interface PAE is limited to about 32 Å. Failed designs cluster between 22 and 30 Å, where the number says little about how wrong the placement is.
- **A score averaged over several chain pairs.** For the three-chain target, ipTM was 0.68 to 0.72 together with a mean interface PAE of 27 to 30 Å. The cause was not tested; the ipTM is an average over chain pairs, which may include pairs of target chains.
- **Contact recovery with the wrong pose.** For one CD45 design the contact recovery was 1.00 while the placement RMSD was 17 Å: a large binder touching the same residues in a different orientation.
- **The two predictors disagree.** For one PD-L1 design, ESMFold2-Fast placed the binder within 1.4 Å of the design, and AlphaFold 2 moved it 41 Å away. Both gave the binder fold as designed.

Every call that gave no design is kept in the job with its reason, and every design that has a prediction is shown with all its numbers. The app does not mark a design as failed.
