---
id: score-is-not-proof
question: Does a good score mean that the binder will bind?
topic: Checking designs
also: is a high confidence proof that the design works; can I trust the predicted structure; do the metrics predict binding in the laboratory; will this design work experimentally
keywords: binding; experiment; laboratory; validation; evidence; trust; prediction
status: draft
see: why-second-predictor, no-ranking
---
No. The numbers say whether a second predictor reproduces the design. That is not evidence of binding: no experimental result exists for new designs, and predictors can be wrong in both directions.

- We compared the ESMFold2-Fast numbers with laboratory results for 3,611 mini-binders designed and tested by other groups (386 bound, 3,225 did not): the binders usually have the better median, but the ranges overlap widely, and these designs came from other methods than RFD4-Proteina. That comparison is not shown on the pages yet; the numbers of your own designs have no laboratory result.
- Binding needs laboratory tests.
- Several metrics can look good while the complex is not recovered. Example from our S0 designs: for the CD45 target all 8 designs had a binder pLDDT of 0.80 to 0.87 in the ESMFold2-Fast prediction, while the binder was placed 17 to 51 Å away from where it was designed.
