---
id: pick-a-target
title: Choose a target
order: 1
summary: What a target and a binder are, what you decide when you choose a target, and the example this walk follows.
status: draft
refs: R2
learn: training-data
---
This walk follows one example from the first choice to the last number: a binder designed for PD-L1. The demo holds this example with all its numbers, made by earlier runs. In each step you will see what to do in the app. Where the way the model was trained explains a choice, the step points to a chapter of the [Learn page](#/learn).

## What a target and a binder are

A **target** is the protein you want something to bind to. A **binder** is a new protein, usually small, that the model invents to sit on a chosen patch of the target's surface.

The model creates the shape of the binder and its amino-acid sequence together, in one run. You do not need a second program to write a sequence for the shape.

## What you decide in this step

You choose the target. In the app that means three things:

- a structure file of the target (PDB or mmCIF) that you upload;
- the chain, or chains, to design against;
- the range of residues to keep, with the numbers as they are written in your file.

You may keep only part of a chain. The target and the binder are processed together, so a very large target may not fit into the memory of the graphics card. On the 8 GB card used to build this app, the largest case that was run, 529 residues in total (target and binder together), just fitted.

## In the example

In the demo the target is already prepared. The PD-L1 card on the Targets page shows its chain and its size: one chain of 115 residues. The designs you will look at later were made earlier with exactly these inputs.

> Try it: open the [Targets page](#/targets), find PD-L1, and note its chain and number of residues.

Next: [give the target to the model](#/tutorial/give-the-target). To see why the model can be asked this kind of question at all, read [what the model was trained on](#/learn/training-data).
