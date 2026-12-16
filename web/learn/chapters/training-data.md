---
id: training-data
title: How a model can learn to design
order: 2
summary: The collection of structures the design model learned from, and how each example was turned into a question to be answered.
status: draft
tutorial: pick-a-target
---
A design model contains no written rules about what makes a good binder. It learned from examples: a very large collection of structures in which part of the information was hidden, so that the missing part had to be filled in. The design problem posed by the app has the same form, which is why a model trained this way can be used for it.

## The collection of examples

RFD4-Proteina [[ref:corley2026]] was trained on a mixture of experimental structures, predicted structures and synthetic molecular data (supplementary section S1.1). The datasets named in its Table S1 include:

- protein–protein interfaces from the Protein Data Bank (PDB), and separate sets of antibody, T-cell receptor and protein–DNA interfaces;
- glycans (sugar molecules) from the PDB;
- single protein chains from the AlphaFold database ("AFDB monomers"), which are predicted structures;
- a set of protein pairs named "Teddymer dimers".

The model has therefore seen real complexes and also structures predicted by another model. The experimental structures were restricted to entries deposited in the PDB before 1 January 2024 (section S1.2). The paper does not list the individual structures.

## How an example becomes a question

An example is not shown whole. Each one is turned into a **task** by choosing which parts are shown and which are hidden. The supplement gives as an example a task in which the backbone coordinates and the sequence of a target chain are shown, and the sequence and structure of the masked binder are to be generated (section S2.2). Its Table S4 lists this task as "generate a binder given target coordinates and sampled interface hotspots".

When the app is given a target and asked for a binder, the question has the form of this training task: the target is shown, and the binder is the part to be filled in. [[learn:opening-the-box]] describes how the model is built and what the tasks consist of.
