---
id: choose-hotspots
title: Choose the hotspots
order: 3
summary: Box 2 of the New job page: type the hotspot residues, choose the rule that turns residues into atoms, and read what the page reports about the choice.
status: draft
learn: hotspots-in-training
---
A hotspot is a target atom that the binder is asked to touch ([[learn:hotspots-in-training]]; short answers: [[hotspots]], [[hotspot-atoms]]).

## What to do

In box **2. Hotspot**:

1. Type the residues with chain and number as in the file: `A:56, A:115, A:123`. A range such as `A:56-58` is allowed. An empty box gives no hotspot, and the model is then not told where the binder should bind.
2. Choose the rule that picks the atoms of each residue (table below). The page lists every atom of every hotspot residue with the surface area it exposes to the solvent, in Å². Atoms with at least 1.0 Å² are in bold.
3. Tick or untick atoms. What is ticked is what the model is told. A residue edited by hand says so.
4. Read the facts under the list: the number of residues, the number of atoms, and the largest distance between the C-alpha atoms of the hotspot residues.

The residues typed are blue in the 3D view and underlined on the sequence lines.

## The rules

| Rule | Flags |
| --- | --- |
| exposed atoms, at most 3 per residue, largest surface first (default) | atoms with at least 1.0 Å² exposed; the three with the largest area when there are more |
| all exposed atoms | every atom with at least 1.0 Å² exposed |
| exposed side-chain atoms, at most 3 | as the first rule, never N, CA, C or O |
| 3 exposed atoms at random | three atoms drawn from a seed that is shown and can be set |

The surface area is computed on the residues of the target alone, chain by chain, with a probe of 1.4 Å.

## In the example

The hotspot of the example is three residues of PD-L1: Tyr56, Met115 and Tyr123 of the file (Tyr40, Met99 and Tyr107 of the model). In the structure 5O45 these are PD-L1 residues that touch the peptide: 11 of their 15 exposed atoms lie within 4.5 Å of it.

The pre-computed job flagged two atoms on each residue, chosen by hand: 6 atoms. The default rule flags CB, CD2 and CE2 on Tyr56, CB, CG and SD on Met115, and CD1, CE1 and OH on Tyr123: 9 atoms. A job with these 9 atoms is the real job described in steps 4 to 7; its input differs from that of the pre-computed job.

**Do.** In the service: upload a structure, tick a chain, type residues in the hotspot box, change the rule, then untick one atom. In the demo the box shows the hotspot of the pre-computed job and is not used; the example is on the [New job page](#/new?target=pdl1).

Next: [set the binder length and the seeds](#/tutorial/length-and-seeds).
