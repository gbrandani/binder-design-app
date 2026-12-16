---
id: hotspots-in-training
title: Hotspots as the model saw them
order: 5
summary: How hotspots were defined and sampled in training, how the app turns chosen residues into hotspot atoms, and what the app reports about them.
status: draft
tutorial: choose-hotspots
---
A **hotspot** is a target atom that the binder is asked to touch. It tells the model where on the target to bind, but not how. The model learned this from real protein complexes. The preprint [[ref:corley2026]] defines a hotspot as a target atom within 4.5 Å of at least one binder atom. In each training example, the target atoms that fulfil this condition were the possible hotspots, and a subset of them, sampled by a program, was shown to the model; the binder task is listed as "generate a binder given target coordinates and sampled interface hotspots" (supplement, Table S4). The model therefore learned to read a hotspot as a hint that points at part of a real contact surface. A hotspot far from any plausible binding site, or a long list of surface atoms, is unlike the hints it practised with.

The paper does not state how many hotspots were shown per example. According to the documentation of the code [[ref:rfd4code]] the number was small, varied from example to example, and was zero for some examples. The documentation also states that a condition has to be given "the way the model was trained", and gives the example that marking every exposed atom as a hotspot, instead of a sparse patch on an interface, moves the input away from what the model was trained on.

## What a hotspot is in the input

A hotspot is a flag on an atom, not a coordinate. It is independent of which atoms are given as coordinates, so a hotspot can be placed on a side-chain atom whose position is not given to the model. The benchmark inputs of the authors do this: of the 204 atoms flagged in their 24 backbone-only inputs, 192 (94%) are side-chain atoms, although only backbone coordinates are given.

## From residues to atoms in the app

In the app, hotspots are chosen as residues of the target. The documentation does not say which atoms of a residue are to be flagged. By default the app flags the **exposed atoms** of a chosen residue, defined as atoms with a solvent-accessible surface area (SASA) of at least 1.0 Å², the threshold of the authors' own hotspot sampler. At most three atoms are flagged per residue, those with the largest SASA first; the limit of three was chosen for the app and is not taken from the authors. The atoms can be changed in the app, and the SASA of every atom is shown there. What the model does with hotspots that differ from the training ones, for example far from any interface or very many, has not been measured.

## What the app reports

After a design is made, the app reports how many of the hotspot atoms the designed binder comes within 4.5 Å of ([[learn:metrics]]). A hotspot is a request, not a guarantee, and this number states whether it was met.
