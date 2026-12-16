---
id: batch-lengths
question: If I ask for 50 to 120 residues and make several designs, do they all get the same length?
topic: Designing with RFD4-Proteina
also: same length in one batch; batch of designs different lengths; is the length drawn once or for every design
keywords: batch; length; padding; seed; several designs
refs: R1; R2; R14
status: draft
see: binder-length
---
Each design draws its own length. The app makes one design per call (batch size 1), so every design has its own draw.

In a batch of several designs the code pads the shorter ones with empty positions and hides the padding from the model, so equal lengths are not required. The app does not run batches.

See [[binder-length]].
