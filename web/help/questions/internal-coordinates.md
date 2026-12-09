---
id: internal-coordinates
question: What are internal coordinates, and do I have to provide them?
topic: Designing with RFD4-Proteina
also: do I type internal coordinates; what is a coordinate group; why is the target rotated; global versus internal coordinates; is the target moved or rotated in the output
keywords: internal coordinates; coordinate group; rotation; rigid body; shape; placement; absolute coordinates
source: RFD4 note, section 3
status: draft
see: target-atoms-given
---
No, you never type them. You mark a group of target atoms; the program centres the group and applies one random rotation when it prepares the input. The model is then told the shape of the group (all distances and angles inside it) but not where the group sits or how it is oriented.

An analogy (ours, only an aid): absolute coordinates are a molecular model glued to a board at a fixed place, with the binder built around it; internal coordinates are the same model handed over in your hand, to be placed wherever the design needs it.

- The whole group is turned once, as one rigid body, so nothing inside the group is scrambled.
- Measured 2026-12-08 on the PD-L1 input: all pairwise distances inside the group were unchanged (largest change 0.000006 Å), the group was centred on the origin, and the rotation was different in every run.
- In the output the target backbone is close to the input but not identical: 0.16 to 0.23 Å after superposition (0.36 to 0.42 Å for the 438-residue trimer). Its position in the output frame is arbitrary.
- Not checked: whether each design from one input gets its own random rotation.
