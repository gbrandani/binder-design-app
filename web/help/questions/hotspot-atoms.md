---
id: hotspot-atoms
question: Which atoms of a hotspot residue does the app flag?
topic: Designing with RFD4-Proteina
also: all atoms of the residue or only the side chain; why only three atoms per residue; can I choose the hotspot atoms myself; random or largest surface; exposed atoms; surface area of an atom
keywords: hotspot; atoms; residue; exposed; surface; SASA; side chain; backbone; rule
refs: R1
status: draft
see: hotspots, target-atoms-given
---
Each typed residue becomes atoms by a rule that can be seen and changed. The default flags the exposed atoms, at most 3 per residue, the ones with the largest exposed surface first. Other rules are in a menu (all exposed atoms, side-chain atoms only, 3 at random from a seed), and any atom can be ticked or unticked. The page lists every atom with its exposed surface, and the recipe card lists the atoms flagged.

- The demo computes nothing; the rule is applied when the app runs as a service.
- **Exposed:** a solvent-accessible surface area of at least 1.0 Å² (probe 1.4 Å), the threshold of the authors' own hotspot sampler.
- **At most 3:** the documentation of the model warns that flagging every exposed atom, instead of a sparse patch, moves the input away from the training. The limit of 3 was chosen for the app and is not taken from the authors.
- **Largest surface first:** it gives the same atoms every time. The default was chosen by resemblance to the flags of the authors' benchmark inputs and to the contacts of one complex (PD-L1 with its peptide), not by the quality of the designs. The effect of the rule on the designs has not been tested.

See [[learn:hotspots-in-training]].
