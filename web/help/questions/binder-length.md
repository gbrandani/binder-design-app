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
Not the model. The program draws one whole number at random from the range you give (both ends included) before the model starts, and the model then designs exactly that many residues. There is no end-of-sequence token, as there is in a protein language model.

- The model is never told the range; it receives a problem with a fixed number of residues. (From the code, read 2026-12-08.)
- The same seed and the same range give the same length, whatever the target. Measured on our pilot: the same seed gave the same length in all 14 pairs of runs that could be compared, and in the two cases that could be compared PD-L1 and TNF-alpha, both with 50 to 120, gave the same length for the same seed.
- A fixed length is a range with equal ends, for example `80-80` (code documentation).
- The model does not check whether the length suits the target. You see that only afterwards, in the metrics; every design in the table shows its binder length.
- For one benchmark target (PD-L1) the preprint reports that binders resembling the target itself became more frequent as the binder got longer (up to 80% in the 110 to 120 bin). That is a result for that target, not a rule for others.
- On our 8 GB GPU the length is limited together with the size of the target: target residues plus binder residues, about 530 in total (measured).
