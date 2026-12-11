---
id: choose-hotspots
title: Choose the hotspots
order: 3
summary: What a hotspot is, how to type one, which atoms of each residue are flagged by the rule you choose, and what the page tells you about your choice.
status: draft
refs: R1; R2
learn: hotspots-in-training
---
A target has a whole surface. Where should the binder sit? You can leave the question to the model, or you can point at a few residues. Pointing is what a hotspot is.

## What you do

On the [New job page](#/new), in the box **2. Hotspot**:

1. Type the residues, with chain and number as in your file: `A:56, A:115, A:123`. A range such as `A:56-58` is allowed. Leave the box empty to give no hotspot; then the model is not told where the binder should bind.
2. Choose the rule that picks the atoms of each residue (below). The page then lists **every atom of every hotspot residue** with the surface area it exposes to the solvent, in square ångström. Atoms with at least 1.0 Å² are in bold.
3. Tick or untick any atom. What is ticked is exactly what the model is told. A residue that you edited by hand says so.
4. Read the facts under the list: how many residues, how many atoms, the largest distance between the C-alpha atoms of the hotspot residues.

The residues you typed are blue in the 3D view and underlined on the sequence lines.

## Why atoms, not residues

The model was trained with hotspots that mark atoms, not whole residues. How a training hotspot was made, and what is and is not known about how many of them a design should have, is in the Learn chapter [[learn:hotspots-in-training]]; the short answers are [[hotspots]] and [[hotspot-atoms]].

## The rules

| Rule | Flags |
| --- | --- |
| exposed atoms, at most 3 per residue, largest surface first (the default) | the atoms with at least 1.0 Å² exposed, the three with the largest area when there are more |
| all exposed atoms | every atom with at least 1.0 Å² exposed |
| exposed side-chain atoms, at most 3 | as the first rule, never N, CA, C or O |
| 3 exposed atoms chosen at random | three atoms drawn from a seed that you can see and set |

The surface area is calculated on your target residues alone, chain by chain, with a probe of 1.4 Å. The threshold of 1.0 Å² is the one the authors use in their own hotspot sampler (our reading of their code). The choice of the default, and the measurements that led to it, are in the logbook of the project; they measure how much a rule resembles the authors' flags or the contacts of one real complex, and not whether the designs are better.

## In the example

The example's hotspot is three residues of PD-L1: Tyr56, Met115 and Tyr123 in the file (Tyr40, Met99 and Tyr107 for the model). In the structure 5O45 these are the PD-L1 residues that touch the peptide (our measurement: 11 of their 15 exposed atoms lie within 4.5 Å of it).

The demo job flagged two atoms on each residue, chosen by hand in the pilot: 6 atoms. With the default rule the page flags CB, CD2 and CE2 on Tyr56, CB, CG and SD on Met115, and CD1, CE1 and OH on Tyr123: 9 atoms. A job made with these 9 atoms is the real job described in the next steps; it is not the same input as the demo job, and the two are not compared.

> **For your target.** The page gives facts and no advice: it does not say whether a hotspot is a good one. The documentation of the model says that a hint has to be given the way the model was trained, that is, as a sparse selection of a real contact patch; its example is that marking every exposed atom moves the input away from what the model knows (see the chapter). The page shows the exposed area of every atom so that you can look, and it offers the rule "all exposed atoms" as one option among others.

> **Try it.** With the service: upload a structure, tick a chain, type your residues in the hotspot box, change the rule and watch which atoms are ticked, then untick one by hand. In the demo the box shows the hotspot of the pre-computed job and is not used; what you can do there is read the example above on the [New job page](#/new?target=pdl1).

Next: [set the binder length and the seeds](#/tutorial/length-and-seeds).
