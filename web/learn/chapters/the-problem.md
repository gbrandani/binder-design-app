---
id: the-problem
title: The problem: a protein that binds a target
order: 1
summary: What a binder is, what you give the app and what you get back, and why every design is a proposal that only a laboratory test can settle.
status: draft
refs: R2; R13; R18
---
Many proteins do their work by sticking to another molecule: an enzyme to its substrate, an antibody to a virus, a receptor to a signal. If you want to block, mark or follow one particular protein, a useful tool is a second protein that sticks to it. That second protein is a **binder**, and the protein it should stick to is the **target**.

Nature supplies binders such as antibodies. Protein design asks for something else: make a new protein that has never existed and that binds a target of your choice. The text of the amino acids (the **sequence**) decides how a protein folds into a three-dimensional **structure**, and the structure decides what it can bind. So a design has two parts that belong together, a structure and a sequence that folds into it.

> **Principle.** A design is a proposal. The app can make proposals and measure them in several ways, but whether a protein binds is settled only by testing it in a laboratory.

## What you give and what you get

You give the app a **problem sheet**:

- the structure of the **target**, as a file;
- the **hotspots**: the residues of the target where you want the binder to attach;
- the **length** of the binder, or a range of lengths;
- one or more **seeds**: numbers that make each design different (see [[learn:generation]]).

You get back, for each seed, a **design**: the structure and the sequence of a new protein, placed against your target. The app then asks a second, independent model whether the sequence would fold into that structure and sit against the target as designed. The answer is a set of **numbers**. The app does not mark a design as good or bad, and it does not rank designs. You read the numbers.

## The route in this chapter

The chapters of this page follow the route of one design, in the order in which you meet it:

1. How a model can learn to design at all: what it was shown and what it was asked ([[learn:training-data]]).
2. How it works inside, just enough to know what you are controlling ([[learn:opening-the-box]]).
3. What you give it: the target, the hotspots and the length ([[learn:describing-structures]], [[learn:hotspots-in-training]], [[learn:lengths]]).
4. Running it ([[learn:generation]]).
5. The second model, and why it is there ([[learn:second-model]]).
6. Whether its numbers can be trusted, which has been measured on designs that other groups tested ([[learn:reference-data]]).
7. Reading the numbers ([[learn:metrics]]) and what goes wrong ([[learn:failure-modes]]).

The [[tutorial:pick-a-target]] step of the Tutorial starts the same route in the app, with an example.

## What the app does not claim

The numbers are produced by computer models, and models are sometimes wrong. A design with numbers that look favourable can fail in the laboratory, and a design with unfavourable numbers can work. How often, we do not know for the designs of this app, because none has been tested. What is known comes from designs of other groups ([[learn:reference-data]]): the numbers differ on average between designs that bound and designs that did not, and the two groups overlap widely.
