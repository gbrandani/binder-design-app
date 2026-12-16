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
The documented default for a protein target is the backbone atoms (N, CA, C, O) of every residue together with the full sequence of the target; the model designs the side chains. The app always gives the target this way, as one group in internal coordinates. The other combinations (all atoms, absolute coordinates) are not offered.

Two choices are independent: which atoms are given (backbone only or all atoms) and how they are given (absolute positions, or the shape of a rigid group: internal coordinates). The preprint compared the four combinations on 24 benchmark targets (SI S8.4.1). The authors recommend backbone atoms as internal coordinates: binders that resemble the target itself were fewer (2.3% and 1.6% with internal coordinates, against 9.4% and 11.1% with absolute coordinates). The table and the criteria are in [[learn:describing-structures]].
