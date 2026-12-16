---
id: the-problem
title: The problem: a protein that binds a target
order: 1
summary: What a binder is, what the app takes as input and returns, and why a design is a proposal that only a laboratory test can settle.
status: draft
---
Many proteins act by binding another molecule: an enzyme binds its substrate, an antibody binds a virus, a receptor binds a signal. A second protein that binds a chosen protein can block it, mark it or follow it. The protein to be bound is the **target**; the protein that binds it is the **binder**. Natural binders such as antibodies have to be found or raised in a living system. Protein design builds a new protein for a given target instead, one that does not exist in nature.

A protein is a chain of amino acids, its **sequence**. The sequence determines how the chain folds into a three-dimensional **structure**, and the structure determines what the protein can bind. A design therefore has two parts that belong together: a structure with the right shape to bind, and a sequence that folds into it. Two directions connect them (figure). **Folding**, or structure prediction, goes from a sequence to the structure it adopts. **Design** goes from a structure, or from a function that is wanted, to a sequence that produces it.

![The first 24 letters of the amino acid sequence of a designed protein on the left and the folded three-dimensional structure of the same protein on the right, drawn as an orange ribbon of four helices joined by short loops. A blue arrow labelled folding (structure prediction) points from the sequence to the structure; an orange arrow labelled design points back from the structure to the sequence.](learn/figures/folding-and-design.svg "Folding and design are opposite directions between sequence and structure. Left to right: folding (structure prediction) goes from an amino acid sequence to the structure it adopts. Right to left: design goes from a structure, or a function that is wanted, to a sequence that gives it. Drawn for this page from one design of the app's examples (PD-L1, seed 103; 71 amino acids): the letters are the start of its sequence and the ribbon is its whole structure, drawn from the coordinates of the design.")

The app uses one model for each direction. A design model, RFD4-Proteina [[ref:corley2026]], generates the structure and the sequence of a binder against the given target. A structure predictor, ESMFold2-Fast [[ref:candido2026]], is then asked what the designed sequence folds into when it is placed next to the target. Agreement between the predicted and the designed structure shows that the sequence is consistent with the design. It does not show that the protein binds in a laboratory.

> **Principle.** A design is a proposal. Models can generate proposals and measure them in several ways, but whether a protein binds is settled only by testing it in a laboratory.

## Input and output

A job consists of:

- the structure of the **target**, as a file;
- the **hotspots**: target atoms, grouped by residue, that the binder is asked to touch ([[learn:hotspots-in-training]]);
- the **length** of the binder, or a range of lengths ([[learn:lengths]]);
- one or more **seeds**, whole numbers that make the designs differ ([[learn:generation]]).

For each seed the app returns one **design**: the structure and the sequence of a new protein placed against the target. It then returns numbers that describe how the second model predicts that sequence together with the target ([[learn:metrics]]). The app does not classify a design as good or bad, does not rank designs and does not remove any.

## Plan of this page

The chapters follow one design from the training of the model to the check of the result.

1. What the design model learned from and how the examples were posed ([[learn:training-data]], [[learn:opening-the-box]]).
2. What the app gives to the model: the target, the hotspots and the length ([[learn:describing-structures]], [[learn:hotspots-in-training]], [[learn:lengths]]).
3. How a design is generated ([[learn:generation]]).
4. How a design is checked, and how that check performs on designs that were tested in the laboratory ([[learn:second-model]], [[learn:reference-data]]).
5. The numbers and the ways a design can fail ([[learn:metrics]], [[learn:failure-modes]]).
6. A table of all settings of the pipeline ([[learn:settings]]).

## Limits of the numbers

The numbers are outputs of computer models, and models are sometimes wrong. A design with favourable numbers can fail in the laboratory, and a design with unfavourable numbers can succeed. For the designs of this app no laboratory result exists. For designs made and tested by other groups, the numbers of the check differ on average between designs that bound and designs that did not, and the two groups overlap widely ([[learn:reference-data]]).
