---
id: hotspots
question: What is a hotspot, and how many should I choose?
topic: Designing with RFD4-Proteina
also: which target atoms should the binder touch; how many hotspots to give; can I give no hotspot; what happens with a hotspot far from the others; how were hotspots chosen in training
keywords: hotspot; epitope; interface; contact; 4.5 Angstrom; atoms
refs: R1; R2
status: draft
see: hotspot-atoms, metric-hotspot_atoms_within_4p5_designed
---
A hotspot is a target atom that the binder is asked to touch. How many to give is not prescribed: the paper does not say how many hotspots were shown per training example, and the documentation says only that the number was small, varied, and was zero for some examples.

- In training a hotspot is a target atom within 4.5 Å of any binder atom, and a sampled subset of such atoms is shown to the model (preprint SI S2.1.1).
- A hotspot is a flag on an atom, not a coordinate: it can sit on a side-chain atom whose coordinates are not given. Of the 204 atoms flagged in the authors' 24 backbone-only benchmark inputs, 192 (94%) are side-chain atoms.
- A hotspot far from any possible interface, or very many hotspots, differ from what the model practised. The effect has not been measured.
- After a design, the page shows how many hotspot atoms the binder comes within 4.5 Å of.

See [[learn:hotspots-in-training]]; for the atoms of a residue see [[hotspot-atoms]].
