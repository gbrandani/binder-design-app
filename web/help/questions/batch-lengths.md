---
id: batch-lengths
question: If I ask for 50 to 120 residues and make several designs, do they all get the same length?
topic: Designing with RFD4-Proteina
also: same length in one batch; batch of designs different lengths; is the length drawn once or for every design
keywords: batch; length; padding; seed; several designs
source: RFD4 note, section 6.1 (batches)
status: draft
see: binder-length
---
According to the code, no: each design draws its own length. This has been read in the code but not run by us; our pilot used batches of one design.

- Shorter designs in a batch are padded with empty positions, and the padding is hidden from the model, so the code does not require equal lengths.
- A test with two designs in one batch would settle it. It is on our list of open points.
