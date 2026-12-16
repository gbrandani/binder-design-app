---
id: describing-structures
title: How a structure is described to the model
order: 4
summary: Which atoms of the target are given to the model, whether their positions are fixed in space or only their shape, and what the authors of the model found when they compared the options.
status: draft
tutorial: give-the-target
---
A structure file lists, for every atom, three coordinates measured from an origin and three axes chosen by whoever made the file. These numbers say where each atom is, but not which of them matter. Two choices determine what the design model sees of a target: which atoms are given, and whether they are given with their positions in space or only with their shape.

## Which atoms are given

The documentation of the model [[ref:rfd4code]] gives, as the default for a protein target, the **backbone** atoms of each residue (N, CA, C and O, the four atoms that every amino acid shares) together with the **sequence** of the target, so that the type of every residue is known. The side chains are left for the model to place. The alternative is to give all atoms. Giving even one side-chain atom of a residue also reveals the identity of that residue, so the sequence is then given as well; giving only the backbone does not.

## How the given atoms are given

The same atoms can be given in two ways.

- **Absolute coordinates.** The atoms are given at the positions listed in the file, in the frame in which the design is built. The model is told where the atoms are and how they are oriented. The target stays fixed, and the binder is built around it.
- **Internal coordinates.** The file is used only for the shape of a group of atoms: all distances and angles inside the group are kept, while the position and orientation of the group are not given. The model is told that the atoms have this shape, rigid among themselves, and places them as the design requires.

Internal coordinates are prepared by the program before the run and are not entered by hand. A group of atoms is moved so that its centre is at the origin and is rotated once by a random rotation. The preprint describes this as "we simply center and randomly rotate them before providing the resulting coordinate values to the model" (supplement, lines on conditioning). The whole group is rotated as one rigid body, so all distances inside it are unchanged. When a target has several chains, the app places all of them in one group, so that their positions relative to each other are kept; the documentation advises one group for a rigid target complex. With separate groups the positions of the groups relative to each other would not be given, and the model would place them itself.

## Comparison by the authors

The preprint [[ref:corley2026]] tried all four combinations on 24 benchmark targets, with 200 attempts per target, and counted two quantities.

- **Target-like binders**: designs that resemble the target itself, defined as a TM-score of at least 0.8 between binder and target with a coverage of at least 90% (Supplementary Fig. 13).
- **Clustered pass rate**: the number of distinct groups of similar structures among the designs that met the authors' test, divided by the number of designs attempted. The test refolds each design with AlphaFold 3 [[ref:abramson2024]] and requires a binder backbone RMSD of at most 2.5 Å, a binder pTM of at least 0.80 and a minimum interface PAE of at most 1.5 Å.

The results, from supplementary section S8.4.1, are:

| Target given as | Target-like binders | Clustered pass rate |
| --- | --- | --- |
| absolute coordinates, backbone only | 9.4% | 10.63% |
| internal coordinates, backbone only | 2.3% | 11.77% |
| absolute coordinates, all atoms | 11.1% | 9.58% |
| internal coordinates, all atoms | 1.6% | 12.15% |

The authors recommend backbone-only internal coordinates as the default for protein binders, because this reduces target-like outputs and leaves the side chains of the target free to change. They suggest that the many complexes of identical chains in structure databases may be one reason why binders of design models sometimes copy their target. The supplement gives no intervals for the pass rates, and it does not explain why internal coordinates reduce the effect. The pass rate is the result of the authors' own test with AlphaFold 3, whereas the app checks designs with another predictor and other numbers ([[learn:metrics]]), so the two are not comparable.

## What the model practised

The model met internal coordinates during training, but, in the authors' words, "not specifically for protein-binder design". In the training tasks, whether coordinates are absolute or internal is one of the properties that define a task (supplementary section S2.2). The documentation adds that the model learned to place several internal groups independently of each other, by converting sampled regions of training examples from absolute to internal coordinates [[ref:rfd4code]].

## What the app does

The app always gives a protein target as the backbone atoms of every chain in one internal group, together with the full sequence of the target. The other three combinations are not offered. The target in the output file is close to the input but not an exact copy: in test runs its backbone differed from the input by 0.16 to 0.23 Å after superposition (0.36 to 0.42 Å for a target of three chains and 438 residues), and its position in the output file is arbitrary.
