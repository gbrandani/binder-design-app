---
id: describing-structures
title: How a structure is described to the model
order: 4
summary: What the model is shown of your target: which atoms, and whether their positions are fixed in space or only their shape.
status: draft
refs: R1; R2
tutorial: give-the-target
---
When you hand the model a target, what exactly does it see? A structure file is a long list of numbers: for every atom, three coordinates measured from an origin and three axes that were chosen by whoever made the file. Those numbers tell the model where each atom is, but not which of them matter. This chapter is about two choices you make when you give a target, and what the authors of the model found when they compared them.

## Choice 1: which atoms are given

The file of a target may hold every atom. You do not have to give all of them. In the documentation of the model, the default for a protein target is to give only the **backbone** atoms of each residue (N, CA, C and O, the four atoms that every amino acid shares) together with the **sequence** of the target, so that the model knows what type each residue is. The side chains are left for the model to place.

The alternative is to give all atoms. Giving even one side-chain atom of a residue also tells the model that residue's identity, so the sequence is then given too. Giving only the backbone does not.

## Choice 2: how the given atoms are given

This is the part that is easy to confuse, so we go slowly. The same atoms can be given in two ways.

- **Absolute coordinates.** The atoms are given at the positions the file lists, in the frame in which the design is built. The model is told: these atoms are here, in this orientation. The target stays pinned, and the binder is built around it.
- **Internal coordinates.** The file is used only to give the shape of a group of atoms: every distance and angle inside the group is kept, but where the group sits and how it is turned is not given. The model is told: these atoms have this shape, rigid among themselves, and you decide where they go.

An analogy, ours and only an aid: absolute coordinates are a molecular model glued onto a board at a fixed place and angle, with the binder to be built around it. Internal coordinates are the same model handed to you in your hand, to be placed wherever the design needs it.

### Where the internal coordinates come from

You never type them. You mark a group of atoms, and the program prepares the group before the run: it moves the group so that its centre is at the origin and turns it once by a random rotation. The preprint puts it this way: "we simply center and randomly rotate them before providing the resulting coordinate values to the model".

The whole group is turned once, as one rigid body. Nothing inside it is scrambled. We checked this on the PD-L1 input of this app: after the preparation, all distances between the 460 backbone atoms were unchanged (the largest change was 0.0000064 Å), and the rotation differed between the two runs we compared.

When a target has several chains, the app puts all of them in one group, so that their positions relative to each other are kept. The documentation advises one group for a rigid target complex. With separate groups the positions of the groups relative to each other would not be given, and the model would place them itself.

## What the authors compared

The preprint tried all four combinations on 24 benchmark targets, 200 attempts per target. It counted two things.

- **Target-like binders**: designs that look like the target itself. The paper defines them by a structural similarity score of at least 0.8 with a coverage of at least 90% (Supplementary Fig. 13).
- **Clustered pass rate**: the number of distinct groups of similar structures among the designs that met the authors' own test, divided by the number of designs attempted. The test uses a refolding of each design with AlphaFold 3 and three limits: binder backbone RMSD at most 2.5 Å, binder pTM at least 0.80 and minimum interface PAE at most 1.5 Å.

Their numbers, from Supplementary section S8.4.1:

| Target given as | Target-like binders | Clustered pass rate |
| --- | --- | --- |
| absolute, backbone only | 9.4% | 10.63% |
| internal, backbone only | 2.3% | 11.77% |
| absolute, all atoms | 11.1% | 9.58% |
| internal, all atoms | 1.6% | 12.15% |

The authors recommend backbone-only internal coordinates as the default for protein binders, because it reduces target-like outputs and leaves the side chains of the target free to change. They suggest that the many complexes of identical chains in structure databases may be one reason why binders of any design model sometimes copy their target. They do not say why internal coordinates reduce the effect.

Two limits of what you have just read:

- The text of the supplement gives no intervals for the pass rates. The figure of the target-like fractions has error bars that we have not read, so we do not know how much weight the small differences between the rows can carry.
- The authors' pass rate is the result of their own test with AlphaFold 3. The app uses a different predictor and other numbers (see [[learn:metrics]]), so the two are not comparable.

> **Principle.** The same target given in two ways is two different questions for the model. In the preprint's comparison, the way the target was given changed how often binders resembled the target.

## What the model practised

The model met internal coordinates during training, but, in the authors' words, "not specifically for protein-binder design". In the training tasks, whether coordinates are given as absolute or internal is one of the things that defines the task (supplement, section S2.2). The documentation adds that the model learned to place several internal groups independently of each other by converting sampled regions of training examples from absolute to internal.

## What this app does

> **For your target.** The app always uses the documented recipe for protein binders: the backbone atoms of every target chain as one internal group, plus the full sequence of the target. It does not offer the other three combinations. When the design is finished, the target in the output is close to your input but not an exact copy. After fitting the two together, the backbone differed by 0.16 to 0.23 Å in our test runs (0.36 to 0.42 Å for a three-chain target of 438 residues), and its position in the output file is arbitrary. We have not looked into why it is not an exact copy.

Not checked by us: whether each design made from the same input receives its own random rotation.

In the Tutorial this is the step [[tutorial:give-the-target]]. The short answers are in the help notes [[internal-coordinates]] and [[target-atoms-given]]. The next chapter, [[learn:hotspots-in-training]], is about the third kind of information the model is given about the target.
