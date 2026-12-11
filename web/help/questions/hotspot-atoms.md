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
You type residues; the app turns each one into atoms by a rule you can see and change. The default flags the exposed atoms, at most 3 per residue, the ones with the largest exposed surface first. Other rules are in a menu (all exposed atoms, side-chain atoms only, 3 at random from a seed), and you can tick or untick any atom yourself. The page lists every atom with its exposed surface; the recipe card lists the atoms flagged. (This needs the local service; the demo computes nothing.)

- **Exposed** means an atom surface area of at least 1.0 Å² (probe 1.4 Å), the threshold the model authors use in their own hotspot sampler.
- **Why at most 3:** the documentation warns that flagging every exposed atom, instead of a sparse patch, moves the input away from the training. The limit of 3 is our choice, not the authors'.
- **Why the largest surface first:** it gives the same atoms every time. On the authors' own flagged atoms (70 residues of their 24 benchmark inputs) the largest-surface atoms matched 60% of the time and random ones 48%; on the PD-L1 complex 8 of 9 picked atoms touched the peptide, against 6.8 of 9 for random picks. These are measurements of resemblance, not of better designs.
- **Not tested yet:** how much the rule changes the designs; a test with PD-L1 is planned.
