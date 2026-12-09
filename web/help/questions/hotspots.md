---
id: hotspots
question: What is a hotspot, and how many should I choose?
topic: Designing with RFD4-Proteina
also: which target atoms should the binder touch; how many hotspots to give; can I give no hotspot; what happens with a hotspot far from the others; how were hotspots chosen in training
keywords: hotspot; epitope; interface; contact; 4.5 Angstrom; atoms
source: RFD4 note, section 6 (step 5)
status: draft
see: metric-hotspot_atoms_within_4p5_designed
---
A hotspot is a target atom that you ask the binder to touch. We cannot tell you how many to choose: the model was trained with hotspots drawn in a particular way, and we do not yet know what it does with hotspots outside that.

- In training, a hotspot is a target atom within 4.5 Å of any binder atom. The number given per example was drawn from a geometric distribution (p = 0.2), capped at 10% of the eligible atoms, and in 5% of the examples no hotspot was given (code documentation and preprint SI S2.1.1).
- A hotspot is a flag on an atom, not a coordinate: it can sit on a side-chain atom whose coordinates are not given.
- A hotspot far from any possible interface, or very many hotspots, is outside the training. What the model does then is not known; it is the subject of a study that is planned and not yet run.
- After the design, the page shows how many hotspot atoms the designed binder actually comes within 4.5 Å of.
