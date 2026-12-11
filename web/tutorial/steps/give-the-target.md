---
id: give-the-target
title: Give the target to the model
order: 2
summary: What you do on the first step of the New job page, which atoms of the target the model is given, and the two sets of residue numbers you will meet.
status: draft
refs: R1; R2
learn: describing-structures
---
When you hand the model a target, what exactly does it get? A structure file is a long list of atoms with positions. You do not give the model the file; you give it a choice made from the file.

## What you do

On the [New job page](#/new), in the box **1. Target**:

1. Choose the structure file. It goes to the service on your computer and nowhere else. Only the first model is read; water, ligands and ions are ignored.
2. A table lists the chains of your file with their number of residues and the first and last residue number. Tick the chain or chains that are the target. The page ticks nothing for you.
3. For each ticked chain, check the range of residues. It starts as the whole chain. Write a part of the chain if you want only that part, using the numbers of your file (`17-131`; a number with an insertion code such as `52A` is allowed).
4. Look at the 3D view and at the sequence lines below it. The residues you gave the model are dark grey, the rest of the file is light grey. The sequence of each chain is written in groups of ten, with the number of the first residue of each group.

If a range contains something that is not one of the 20 standard amino acids, the job is refused with a message that names it; nothing is guessed.

## What the model receives

You choose residues. The page then gives the model, for every residue you kept, the four backbone atoms (N, CA, C, O) and the sequence of the target, as one rigid group in internal coordinates. The side chains are not given. The recipe card on the right of the page lists this, and everything else the model is told, before you start.

What "internal coordinates" means, why the default is to give the backbone only, and what the authors of the model found when they compared the options, is in the Learn chapter [[learn:describing-structures]]; short answers are in [[internal-coordinates]] and [[target-atoms-given]].

> **Principle.** The model is told only what the recipe card lists: the atoms you kept, their sequence and, in the next step, the hotspot. Nothing else about your protein reaches it.

## Two sets of numbers

The design model numbers each target chain from 1. The structure view, the tables and the sequence lines of the results use those numbers, and the binder is chain A. Your file has its own numbers. For a job made from your own file, the recipe card has a row **Numbering** that says which residues of your file the model's numbers are, and the hotspot is written with both numbers.

In the example, the target is numbered 1 to 115 by the model. Residue 56 of the file is residue 40 of the model (56 minus 16, because the range starts at 17). The same residue is called Tyr40 in the results and Tyr56 in the file.

> **For your target.** The model works on the target and the binder together, so the size of the target is a limit. On the 8 GB graphics card of this app, a design with a batch of one fitted up to about 530 residues in total, as we measured. In the demo, the three-chain target TNF-alpha (3 × 146 residues) gave no design in 2 of 4 calls because the card ran out of memory ([[failed-calls]]). The page does not stop you from going beyond what was measured.

> **Try it.** On the New job page, pick a target in the first box of the demo (or upload a file) and watch the sequence lines change as you change the range.

Next: [choose the hotspots](#/tutorial/choose-hotspots).
