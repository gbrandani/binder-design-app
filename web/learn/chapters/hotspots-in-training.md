---
id: hotspots-in-training
title: Hotspots as the model saw them
order: 3
summary: How a hotspot was defined and sampled during training, what that implies for the hotspots you give, and what is not known.
status: draft
refs: R1; R2
tutorial: choose-hotspots
---
Suppose you want the binder to sit on one particular patch of the target. How do you tell the model? You give it a few target atoms that the binder should touch. These are the **hotspots**. A hint is only useful if the model has practised with hints that look like yours, so this chapter is about how the hotspots of the training examples were made.

## What a hotspot is

A hotspot is a flag on an atom of the target: "the binder should engage this one". It is not a coordinate. The flag is independent of which atoms are given as coordinates, so a hotspot can sit on a side-chain atom whose position is not given to the model. The authors' own backbone-only benchmark inputs do exactly this: of the 204 atoms flagged in the 24 inputs we examined, 192 (94%) are side-chain atoms, although only backbone coordinates are given.

## How a hotspot was made in training

Every training example for binder design is a real complex: a target and a binder whose true positions are known. The preprint defines a hotspot as a target atom within 4.5 Å of at least one binder atom, and says that a subset of these atoms was shown to the model during training. In the list of training tasks, the binder task is written as "generate a binder given target coordinates and sampled interface hotspots".

Two things follow, and they are our reading, not a statement of the paper:

- Every hotspot the model saw during training was on a real contact. The model never practised with a hotspot placed where the binder did not touch the target.
- The hotspots were chosen by a program from the true interface, not by a person who wanted the binder somewhere.

## How many

The paper does not say how many hotspots were given per example. The documentation of the code does: the number was drawn from a geometric distribution with p = 0.2, capped at 10% of the eligible atoms, and in 5% of the examples none was given. For a geometric distribution with p = 0.2 the average is 5 atoms, and in one case out of five the count is exactly 1 (a calculation of ours).

Two cautions about these figures. They are the documentation's statement, and we have not been able to check them: the code we use can draw the count from a geometric or from a uniform distribution, with uniform as its default, and the training settings are not part of the code. And "eligible atoms" are those within 4.5 Å of the binder, so the cap depends on the size of the real interface.

The documentation adds that the hotspots were trained together with a target given by both its coordinates and its sequence. The recipe of this app does the same (see [[learn:describing-structures]]).

## What the documentation warns about

The documentation says that a condition has to be given "the way the model was trained". Its example is a hotspot input: marking every exposed atom as a hotspot, instead of a sparse patch on an interface, moves the input away from the distribution the model knows how to act on.

> **Principle.** The model learned to read hotspots that were a sparse selection of a real contact patch. A hint that looks different, such as a hotspot far from any possible interface or very many hotspots, lies outside what the documentation says it was trained on.

## What is not known

What the model does with such a hint is not known, and we have not measured it. A study of it (hotspots placed on and away from the interface, in different numbers) is planned and has not been run.

## From residues to atoms

You choose residues; the model wants atoms. The documentation does not say which atoms of a chosen residue to flag. The rule decided for this app on 2026-12-09 is to flag the exposed atoms of the residue (an atom surface area of at least 1.0 Å², a threshold taken from the authors' own hotspot sampler), at most three per residue, the ones with the largest exposed surface first. The limit of three is our choice, not the authors'. The effect of this rule on the designs has not been tested. The note [[hotspot-atoms]] gives the details and the measurements behind the choice.

> **For your target.** After a design is made, the results show how many of the hotspot atoms the designed binder comes within 4.5 Å of. A hotspot is a request, not a guarantee, and this number says whether it was met. How many hotspots to give, and where, cannot be told from the sources (see [[hotspots]]).

The Tutorial step for this chapter is [[tutorial:choose-hotspots]]. The next chapter, [[learn:lengths]], turns to the other thing you decide: how long the binder is.
