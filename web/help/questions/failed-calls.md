---
id: failed-calls
question: Why did some calls give no design?
topic: This page
also: the job says 2 of 4 calls produced no design; what does out of GPU memory mean; why is TNF-alpha missing designs; CUDA out-of-memory error
keywords: failed; no design; out of memory; CUDA; GPU; seed; TNF-alpha; trimer
status: draft
see: binder-length
---
In the demo, 2 of the 4 calls for the TNF-alpha target (seeds 101 and 104) stopped with a CUDA out-of-memory error: the graphics card used (7.57 GiB of memory) was too small for that target, a trimer of 438 residues, with the binder length drawn. No design was written. The job page lists both calls with their reason; nothing is hidden.

- Measured: a batch of one design fits up to about 530 residues in total (target plus binder) on this card.
- The binder length of the two failed calls was not recorded (no file was written). From the pattern that the same seed gives the same length we infer 113 (seed 101) and 104 (seed 104); this is our reading, not a measurement.
