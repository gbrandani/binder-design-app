---
id: missing-residues
question: What happens when residues are missing from my structure file?
topic: Designing with RFD4-Proteina
also: gap in the chain; chain break; unresolved residues; disordered loop; my file has gaps; missing loop; segments; why is my chain split into several chains
keywords: missing residues; gap; break; segment; chain; unresolved; peptide bond; split
status: draft
see: residue-numbering, hotspots, design-vs-prediction
---
Most PDB entries lack some residues, usually loops that were not resolved in the experiment. The app finds each place where the next residue is not bonded to the previous one and cuts the chosen range there. Every continuous segment goes to the design model as a chain of its own, and all segments stay fixed in the arrangement they have in your file.

- **How a break is found:** the C atom of a residue is more than 2.0 Å from the N atom of the next one (a peptide bond is 1.3 Å). The New job page lists the breaks and the segments, and the recipe card of the job repeats them.
- **Not a break:** a modified residue stored as `HETATM` (selenomethionine, N-dimethyl-lysine, ...) is part of the chain and is read as its standard residue (see the modified-residues note). Before 2026-12-16 such residues were dropped and made false breaks, for example five in chain C of 4BHU.
- **Why not one chain:** the design model refuses a chain whose neighbouring residues are not bonded (measured: a bond-length error, "exceed the polymerization limit of 2.0 Å"). With the segments given as separate chains, calls ran to the end, also with a segment of one residue.
- **What the model is not told:** that two segments belong to the same chain, or how long the missing part is. The ESMFold2 check also predicts the segments as separate chains. How this affects the designs has not been measured.
- **Choosing one segment:** type its range, or press its button under the chain. Hotspots are typed in your file's numbers as before.
- **Limit:** at most 25 segments in all.
