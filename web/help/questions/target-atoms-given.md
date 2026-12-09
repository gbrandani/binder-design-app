---
id: target-atoms-given
question: Do I give the model the whole target with all its atoms?
topic: Designing with RFD4-Proteina
also: all-atom or backbone only target; should side chains of the target be given; what is the recommended way to give the target; backbone atoms N CA C O; absolute or internal coordinates for the target
keywords: target; backbone; all atoms; side chains; absolute; internal; sequence; N CA C O
refs: R1; R2
status: draft
see: internal-coordinates, hotspots
---
You can, but the documented default gives only the backbone atoms (N, CA, C, O) of the target, together with the full sequence of the target. The model designs the side chains.

Two choices are independent: which atoms are given (backbone only, or all atoms) and how they are given (absolute positions, or as a rigid shape: internal coordinates). The preprint compared the four combinations over 24 benchmark targets (SI S8.4.1):

- Binders that resemble the target itself: 2.3% (internal, backbone only) and 1.6% (internal, all atoms), against 9.4% and 11.1% with absolute coordinates.
- The preprint's clustered pass rate was 11.77% (internal, backbone only) and 12.15% (internal, all atoms), against 10.63% and 9.58% with absolute coordinates (we read "respectively" as the same order as above). No intervals are given, so whether those differences mean anything is not checked.

The authors recommend backbone atoms as internal coordinates. They do not explain why internal coordinates reduce target-like binders.
