---
id: target-atoms-given
question: Do I give the model the whole target with all its atoms?
topic: Designing with RFD4-Proteina
also: all-atom or backbone only target; should side chains of the target be given; what is the recommended way to give the target; backbone atoms N CA C O; absolute or internal coordinates for the target
keywords: target; backbone; all atoms; side chains; absolute; internal; sequence; N CA C O
source: RFD4 note, sections 3.0, 3.3 and 6
status: draft
see: internal-coordinates, hotspots
---
You can, but the documented default gives only the backbone atoms (N, CA, C, O) of the target, together with the full sequence of the target. The model designs the side chains.

Two choices are independent: which atoms are given (backbone only, or all atoms) and how they are given (absolute positions, or as a rigid shape: internal coordinates). The preprint compared the four combinations over 24 benchmark targets (SI S8.4.1):

- Binders that resemble the target itself: 2.3% (internal, backbone only) and 1.6% (internal, all atoms), against 9.4% and 11.1% with absolute coordinates.
- The preprint's own success rate changed little (about 10 to 12% in all four). No intervals are given, so whether those small differences mean anything is not checked.

The authors recommend backbone atoms as internal coordinates. They do not explain why internal coordinates reduce target-like binders.
