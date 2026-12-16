---
id: binder-length
question: Who decides how long the binder is?
topic: Designing with RFD4-Proteina
also: how long will my binder be; how big will my designed protein be; how large is the binder; can I choose the number of residues; what does the range 50-120 mean; is there an end-of-sequence token; does the model predict the length; how do I get a binder of exactly 80 residues
keywords: length; residues; size; range; contig; end token; stop; fixed length
refs: R1; R2; R14
status: draft
see: batch-lengths, failed-calls
---
The program, not the model. One whole number is drawn at random from the range before the model starts (both ends included), and the model designs exactly that many residues. There is no end-of-sequence token, as there is in a protein language model.

- The model is not told the range; it receives a problem with a fixed number of residues.
- The same seed and the same range give the same length.
- A fixed length is a range with equal ends, for example `80-80`.
- The model does not check whether the length suits the target. This shows afterwards in the numbers, and every design shows its binder length.
- On a graphics card of 8 GB, target and binder together can have about 530 residues (32-bit numbers, one design at a time).

See [[learn:lengths]].
