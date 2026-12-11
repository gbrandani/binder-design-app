---
id: failure-modes
title: How a design can go wrong
order: 11
summary: The ways a binder design fails, which numbers show each of them, and when a number can mislead. Measured on the example designs of the demo.
status: draft
refs: R2
tutorial: what-went-wrong
---
Most designs will not be what you hoped for. That is not a flaw of this app: in the preprint's own benchmark, with 200 attempts for each of 24 targets, the highest-effort setting of the model met the authors' computer test at a clustered pass rate of 10.6% (the number of distinct structures that met the test, divided by the number of attempts). This chapter is about the ways a design can fail, and which numbers show it. It is also about the ways a number can look fine when the design is not.

> **Principle.** Ask two separate questions of every design. First: does the binder fold into the shape that was designed? Second: does it sit on the target where it was designed to sit? One can be true while the other is false, and different numbers answer them.

## The failures, and where they show

| What went wrong | Where it shows | What the number does not tell |
| --- | --- | --- |
| No design was made: the run stopped, for example for lack of graphics-card memory | the job lists every call and the reason a call gave no design | nothing about what a design would have been like |
| The designed sequence does not fold into the designed binder | binder fold RMSD large; binder pLDDT low | whether the binder is on the target |
| The binder folds, but the second model puts it somewhere else | binder placement RMSD large; mean interface PAE large; ipTM low | whether the design itself is a different good place |
| The second model changes the target | target RMSD large | for a target of several chains, the value can reflect a different arrangement of the chains and not a different fold |
| The binder does not touch the hotspots that were asked | hotspot atoms touched (design) smaller than hotspot atoms given | whether the prediction agrees |
| The binder resembles the target itself | not computed by the app | the preprint reports that it happens with this and with other design models (see [[learn:describing-structures]]) |

The meaning of each number, its range and its limits are in [[learn:metrics]].

## What we saw in the example designs

The demo holds 28 designs made in our pilot: four targets, the target given in two ways, four seeds each, minus four calls that gave no design. They were checked with ESMFold2-Fast and AlphaFold 2, and they show the pattern of the table:

- **BHRF1:** for 6 of 8 designs, both predictors gave a mean interface PAE of 4 to 11 Å and the binder within 5 Å of the design. The other two designs had a binder that did not fold as designed in one case (binder fold RMSD 5.4 to 6.9 Å) and the lowest binder pLDDT of all designs in the other (0.65).
- **PD-L1:** mixed. ESMFold2-Fast gave a mean interface PAE of 3.6 to 7.3 Å for four of the designs, AlphaFold 2 for two of them.
- **CD45:** all 8 designs have a mean interface PAE of 13 Å or more in both predictors, and a binder pLDDT of 0.80 to 0.87 in ESMFold2-Fast. The binder folded as designed but sat 17 to 51 Å from the designed place. This is the first of the two questions answered yes and the second no.
- **TNF-alpha** (a target of three chains, 438 residues): mean interface PAE 27 to 30 Å in both predictors, binder 7 to 57 Å from the design. In the demo job, two of the four calls gave no design: the graphics card ran out of memory (see [[failed-calls]]).

With four designs for each target and way of giving it, these numbers describe our pipeline on these four targets. They do not say that one target is easier than another in general, nor that the way the target is given matters, and we claim neither.

## When a number can mislead

- **A good number next to a bad one.** The binder pLDDT can be high for a design whose complex is not recovered (the CD45 case). Read the numbers of both questions together.
- **A scale that runs out.** The interface PAE is limited to about 32 Å. Failed designs cluster between 22 and 30 Å, so among them the number says little about how wrong the placement is.
- **A score averaged over several chain pairs.** For the three-chain target, ipTM was 0.68 to 0.72 together with a mean interface PAE of 27 to 30 Å. We did not test why; the ipTM is an average over chain pairs, which may include the pairs of target chains.
- **Contact recovery with the wrong pose.** For one CD45 design the contact recovery was 1.00 while the placement RMSD was 17 Å: a large binder touching the same residues in a different orientation.
- **The two predictors disagree.** On one PD-L1 design, ESMFold2-Fast placed the binder within 1.4 Å of the design and AlphaFold 2 moved it 41 Å away. Both gave the binder fold as designed. We did not look further.

> **For your target.** Every call that gave no design is kept in the job with its reason, and every design that gave a prediction is shown with all its numbers. The app does not mark a design as failed. Which of these failures you see in your own designs, and what you make of them, is for you to judge from the numbers.

Not examined: failures of the call to the second model itself (a call that returns an error, or a service that is unavailable). The app has not been tested with such a failure.

The Tutorial step for this chapter is [[tutorial:what-went-wrong]]. The short answers are in [[score-is-not-proof]] and [[failed-calls]].
