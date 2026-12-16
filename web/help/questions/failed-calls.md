---
id: failed-calls
question: Why did some calls give no design?
topic: This page
also: the job says 2 of 4 calls produced no design; what does out of GPU memory mean; why is TNF-alpha missing designs; CUDA out-of-memory error
keywords: failed; no design; out of memory; CUDA; GPU; seed; TNF-alpha; trimer
status: draft
see: binder-length
---
A call gives no design when the design model stops before it has written one. The job lists every such call with its reason; nothing is hidden. In the demo, 2 of the 4 calls for TNF-alpha (seeds 101 and 104) stopped with a CUDA out-of-memory error: the graphics card (7.57 GiB of memory) was too small for a target of 438 residues together with the binder.

- Other reasons the app reports: the run was stopped by the safety guard, a system library is missing, or the design model stopped with an error (the last line of its error message is given).
- One design at a time fits up to about 530 residues in total (target plus binder) on that card.
- The binder length of a failed call is not recorded, because no file was written.
