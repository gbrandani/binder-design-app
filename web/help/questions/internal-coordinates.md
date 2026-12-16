---
id: internal-coordinates
question: What are internal coordinates, and do I have to provide them?
topic: Designing with RFD4-Proteina
also: do I type internal coordinates; what is a coordinate group; why is the target rotated; global versus internal coordinates; is the target moved or rotated in the output
keywords: internal coordinates; coordinate group; rotation; rigid body; shape; placement; absolute coordinates
refs: R1; R2
status: draft
see: target-atoms-given
---
No, internal coordinates are never typed. The target atoms of the chosen residues form a group; the program centres the group and applies one random rotation when it prepares the input. The model is then told the shape of the group (all distances and angles inside it) but not where the group sits or how it is oriented.

- The whole group is rotated once, as one rigid body, so nothing inside it changes. The app puts all chains of the target into one group.
- In the output the target backbone is close to the input but not identical: 0.16 to 0.23 Å after superposition (0.36 to 0.42 Å for a trimer of 438 residues). Its position and orientation in the output frame are arbitrary.

See [[learn:describing-structures]].
