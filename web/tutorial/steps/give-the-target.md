---
id: give-the-target
title: Give the target to the model
order: 2
summary: Box 1 of the New job page: choose the file, the chains and the residue ranges; which atoms the model receives; the two sets of residue numbers.
status: draft
learn: describing-structures
---
## What to do

In box **1. Target** of the [New job page](#/new):

1. Choose the structure file. It goes to the service on the computer that runs the app and nowhere else. Only the first model is read; water, ligands and ions are ignored.
2. A table lists the chains of the file with their number of residues and their first and last residue number. Tick the chain or chains of the target. Nothing is ticked beforehand.
3. For each ticked chain, check the residue range. It starts as the whole chain. To keep a part, write the range in the numbers of the file (`17-131`; an insertion code such as `52A` is allowed).
4. Check the 3D view and the sequence lines below it. The residues given to the model are dark grey, the rest of the file is light grey. Each sequence is written in groups of ten, with the number of the first residue of each group.

A range that contains something other than the 20 standard amino acids stops the job with a message that names it.

## What the model receives

For every residue kept: the four backbone atoms (N, CA, C, O) and the sequence of the target, as one rigid group in internal coordinates. Side chains are not given. The recipe card on the right of the page lists this, and everything else that the model is told. See [[learn:describing-structures]]; short answers: [[internal-coordinates]], [[target-atoms-given]].

## Two sets of residue numbers

The design model numbers each target chain from 1, and the binder is chain A. The structure view, the tables and the sequence lines of the results use the model's numbers. The recipe card has a row **Numbering** that gives the residues of the file that the model's numbers stand for, and a hotspot is written with both numbers ([[residue-numbering]]).

## Size

Target and binder are processed together, so the memory of the graphics card limits the size of the target. On the 8 GB card of the demo, one design at a time fitted up to about 530 residues in total (target and binder). The three-chain target TNF-alpha (3 × 146 residues) gave no design in 2 of 4 calls for lack of memory ([[failed-calls]]). The page does not refuse jobs above the measured size.

## In the example

The model numbers the 115 residues of PD-L1 from 1 to 115. Residue 56 of the file is residue 40 of the model (the range starts at 17), so the same residue is Tyr56 in the file and Tyr40 in the results.

**Do.** On the New job page choose a target in box 1 and change the residue range (in the service, with a file of your own); the sequence lines follow the range.

Next: [choose the hotspots](#/tutorial/choose-hotspots).
