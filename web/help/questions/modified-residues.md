---
id: modified-residues
question: What happens to modified residues, such as selenomethionine, in my target file?
topic: Designing with RFD4-Proteina
also: MSE; selenomethionine; methyl-lysine; MLY; phosphoserine; non-standard residue; HETATM residue; unknown residue; missing oxygen atom
keywords: modified residue; MSE; MLY; HETATM; non-standard; selenomethionine; phosphorylated; backbone
status: draft
see: target-file-format, missing-residues, residue-numbering
---
Short answer: a modified residue is read as the standard residue it comes from (selenomethionine as methionine, N-dimethyl-lysine as lysine). The design model is given only the backbone atoms and the sequence of the target, so the change does not alter what it sees. The page and the job record list each such residue.

- **Which standard residue:** the table in the file itself (`_pdbx_struct_mod_residue`, written by the Protein Data Bank), else the PDB chemical component dictionary (1,050 modified residues in `modified_residues.json`).
- **Atoms of the modified part** that the standard residue does not have are dropped; the selenium of selenomethionine is read as the sulphur SD.
- **Left out:** a residue with a name that is in neither table, or that has no N, CA or C atom. It is treated like a residue missing from the file: the chain is cut there (see the missing-residues note).
- **A missing O atom** is placed from the other backbone atoms (a typical error of 0.04 Å in a test on 4BHU; at a chain end about 1 Å, or the OXT atom is used).
- **Hotspots:** side-chain atoms that are missing in the file cannot be offered; the page says how many are there.
