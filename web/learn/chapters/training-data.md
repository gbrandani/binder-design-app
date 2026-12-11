---
id: training-data
title: How a model can learn to design
order: 2
summary: The collection of structures the model learned from, how an example becomes a question, and what that means for the target you choose.
status: draft
refs: R2
tutorial: pick-a-target
---
Where does a design model get its knowledge? Nobody wrote it a list of rules about what makes a good binder. It learned from examples: a very large collection of structures in which part of the information was hidden, so that the model had to fill in what was missing. This chapter says what those examples were. The chapters after it take the choices you make in the [Tutorial](#/tutorial) one at a time, and say what the model learned that makes each choice possible.

## The collection of examples

The model, RFD4-Proteina, was trained on a mixture of experimental structures, predicted structures and synthetic molecular data (supplement of the preprint, section S1.1). Among the datasets named in its Table S1 are:

- protein–protein interfaces from the Protein Data Bank (PDB), and separate sets of antibody interfaces, T-cell receptor interfaces and protein–DNA interfaces;
- glycans (sugar molecules) from the PDB;
- single protein chains from the AlphaFold database ("AFDB monomers"), which are predicted structures;
- a set of protein pairs named "Teddymer dimers".

So the model has seen real complexes, and it has also seen structures that another model predicted. The experimental structures were restricted to those deposited in the PDB before 1 January 2024 (section S1.2).

## How an example becomes a question

An example is not shown to the model whole. Each one is turned into a task by choosing which parts to show and which to hide. The supplement gives an example: show the backbone coordinates and the sequence of a target chain, and ask the model to generate the sequence and structure of the masked binder (section S2.2). Its Table S4 lists "generate a binder given target coordinates and sampled interface hotspots" as one of the tasks.

> **Principle.** When you give the model a target and ask for a binder, you pose the kind of question it practised: the target is shown, and the binder is the part to fill in. This comparison is our reading of the supplement.

[[learn:opening-the-box]] explains the training task in more detail.

## What this means for the target you choose

> **For your target.** Experimental structures deposited before 2024 were eligible for training, so a target deposited earlier may have been among the examples. The paper does not list which structures were used; the supplement points to dataset configuration files in the released code for that, and we have not looked there. We do not know whether the example target of the Tutorial, PD-L1 (PDB entry 5O45), was among them. Nothing in this chapter says how well a design for your target will work. For that, look at each design with the numbers in [[learn:metrics]].

The Tutorial step for this chapter is [[tutorial:pick-a-target]]. The next chapter, [[learn:opening-the-box]], looks inside the model: just enough to see what you are controlling.
