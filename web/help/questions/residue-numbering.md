---
id: residue-numbering
question: How does the app deal with the difference between my file's residue numbers and the model's?
topic: Designing with RFD4-Proteina
also: pdb numbering and rfd4 numbering; residue numbers do not match; insertion codes; chain ids of my file; hotspot residue number; which residue is residue 40
keywords: numbering; renumber; residue number; chain; insertion code; PDB; hotspot; file numbers
refs: R1
status: draft
see: hotspots, target-atoms-given, hotspot-atoms, design-file, missing-residues, modified-residues
---
You type chains and residues in your file's own numbers, and the app converts them. The design model gets each target chain renumbered from 1, with the binder as chain A and your target chains as B, C and so on. The job keeps a table from the model's numbers to yours. The downloaded design file (`design.cif`, mmCIF) carries your numbers on the target residues; the 3D view, the tables and the predicted complex (`esmfold2.cif.gz`) use the model's numbers.

- **What you type:** chain and range as in your file (`A:17-131`), insertion codes allowed (`52A`); hotspot residues the same way (`A:56`).
- **What the model gets:** only the residues of the ranges you chose, in the order of the file, numbered 1 to n per chain; a chain with missing residues is cut at them (see missing-residues). The rest of the file is dropped.
- **Where the table is:** in the job record (`target_numbering`: model chain and number, your chain, number, insertion code and residue name). The recipe card has a **Numbering** row, the hotspot is written with both numbers (`Tyr40, A56 in your file`), and the sequence lines show your numbers in their tooltips.
- **In the design file:** `design.cif` keeps the model's chain ids (so your chain A does not clash with the binder) and writes your residue numbers and insertion codes in `auth_seq_id` and `pdbx_PDB_ins_code` of the target residues. Your chain id and both numbers are in its table `_bdapp_numbering`. Viewers differ in which number column they show.
- **In the model's numbers:** the 3D view of the page, the tables and `esmfold2.cif.gz`.
- **Limit:** the 3D preview of the upload selects residues by number only, so insertion codes are not drawn correctly there; the job itself handles them.
