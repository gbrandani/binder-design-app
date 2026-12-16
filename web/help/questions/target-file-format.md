---
id: target-file-format
question: Which file format do I give for the target, and where do I get it?
topic: Designing with RFD4-Proteina
also: pdb file; upload format; cif or pdb; mmcif; how to download the structure; alphafold model as target; my file is in pdb format
keywords: format; mmCIF; cif; PDB; upload; AlphaFold; RCSB; convert
status: draft
see: design-file, residue-numbering, modified-residues
---
Short answer: an mmCIF file (`.cif`). The app reads and writes this one format only, so that nothing depends on the small differences between formats. A PDB-format file is refused with a message.

- **From the Protein Data Bank:** the page of an entry has the mmCIF file under Download Files (PDBx/mmCIF).
- **From the AlphaFold Database:** each model has an mmCIF link next to the PDB one.
- **If you only have a PDB-format file:** convert it first. The script `server/tools/pdb_to_cif.py` of the repository does it; the result is read like any other mmCIF file.
- **What is read:** the first model; the polymer chains with their modified residues; water, ligands, ions and sugars are ignored; residue numbers are those of the file (see the numbering note).
