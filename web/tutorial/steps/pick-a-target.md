---
id: pick-a-target
title: Choose a target
order: 1
summary: What a target and a binder are, what you decide when you choose a target, and the example this walk follows.
status: draft
refs: R2
learn: training-data
---
Where do you start when you want a new protein that sticks to another one? With the protein it should stick to. This walk follows one example from the first choice to the last number: a binder for PD-L1, one of the four targets of the demo. The demo holds this example with all its numbers, made by earlier runs.

In each step you will see what to do in the app, what the page shows you, and what the numbers of the example were. Where the way the model was trained explains a choice, the step points to a chapter of the [Learn page](#/learn).

> In the demo nothing is computed: you can fill in the New job page, and its last button opens the pre-computed result. When the page is served by the local service on a computer with a graphics card, the same page uploads your own file and starts a real job. The steps are the same.

## What a target and a binder are

A **target** is the protein you want something to bind to. A **binder** is a new protein, usually small, that the model invents to sit on a chosen patch of the target's surface.

The model creates the shape of the binder and its amino-acid sequence together, in one run. You do not need a second program to write a sequence for the shape.

## What you decide in this step

You choose the target. In the app that means three things:

1. a structure file of the target (PDB or mmCIF) that you upload;
2. the chain, or chains, to design against;
3. the range of residues to keep, in the numbers written in your file.

You may keep only part of a chain. The target and the binder are processed together, so a very large target may not fit into the memory of the graphics card (step 4 gives the numbers we measured).

## In the example

The target of the example is PD-L1 from the Protein Data Bank structure 5O45, which holds PD-L1 together with a peptide. We keep one chain of PD-L1, 115 residues: residues 17 to 131 of chain A of the file. The designs you will look at later were made earlier with exactly this input.

> **Try it.** Open the [Examples page](#/examples), find PD-L1, and note its chain and its number of residues. Then open the [New job page](#/new) and look at the six steps on it: they are the six choices of this walk.

Next: [give the target to the model](#/tutorial/give-the-target). To see why the model can be asked this kind of question at all, read [what the model was trained on](#/learn/training-data).
