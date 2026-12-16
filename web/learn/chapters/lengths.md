---
id: lengths
title: Lengths in training and in design
order: 6
summary: How a range of lengths becomes one length per design, and how lengths enter training.
status: draft
tutorial: length-and-seeds
---
A protein language model writes a sequence one letter at a time and stops when it writes an end symbol. The design model works differently: the length of the binder is decided before the model starts, and the model is then asked to fill exactly that number of positions.

## From a range to one length

A range of lengths, for example 50 to 120 residues, is handled as follows, according to the code of the model and of the library it uses to read structures [[ref:rfd4code]] [[ref:atomworks]].

1. In the input, the binder is a single placeholder that carries the range.
2. At the start of each design, before the network is used, one whole number is drawn from the range. Every number is equally likely and both ends are included.
3. The placeholder is replaced by that many empty residues. From here on the problem has a fixed number of positions, which the network cannot change.
4. The network is not told the range. None of the inputs listed in the supplement (Table S7) gives a length or a range.
5. The design that results has exactly the drawn number of binder residues.

A fixed length is a range with equal ends, for example `80-80`. The range is drawn again for every design, so `50-120` describes a distribution of lengths and not one length.

The draw is controlled by the **seed**, the number from which all random numbers of a run are generated. In test runs the same seed gave the same length whenever runs could be compared, and the designs still differed when the length was the same. A narrow range gives designs of similar length, and with several seeds each design makes its own draw.

## Lengths in training

In training there was no range. Every example is a structure with its true number of residues, cut to a fixed size if it is too large. For binder tasks the cut keeps the complete binder when it is small enough and fills the remaining positions with the nearby part of the target (supplementary section S2.3.2). The model practised on binders of many sizes next to targets, but was never asked to choose between lengths. The range is therefore a feature of the app's procedure and not something the model learned to handle.

## Length in the results

The length is set, not optimised: the model fills the number of positions it is given, including a number that suits the target badly, and whether it did shows only in the numbers afterwards. Every design keeps its binder length as a column next to the other numbers ([[learn:metrics]]). For one benchmark target, PD-L1, the preprint [[ref:corley2026]] reports that binders resembling the target itself became more frequent with increasing binder length, up to 80% in the longest length bin (110 to 120 residues; Supplementary Fig. 13). Length also sets the memory needed, because the model works on target and binder together ([[learn:settings]]).
