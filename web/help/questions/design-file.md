---
id: design-file
question: What is in the design file I download, and can I run the design again from it?
topic: Using the app
also: download structure; mmCIF; cif file; PDB output; rerun a design from a file; repeat a design; settings of a design; who made this design; load a design; recipe in the file
keywords: design file; mmCIF; download; record; recipe; rerun; request; metadata; numbering
status: draft
see: residue-numbering, data-sent
---
Each design is downloaded as one mmCIF file (`design.cif`). The app reads and writes mmCIF only: the target is given as an mmCIF file too. The file holds the atoms of the design and, in the same file, the record of the job.

- **The atoms:** binder as chain A, target chains as B, C, with your residue numbers on the target (see the numbering note).
- **The record** (categories starting `_bdapp_`): file format version, job and design id, the name and e-mail of the person signed in when the job was started (empty if nobody was), the recipe, the versions and settings, all metrics, the generation numbers, the numbering table, the exact request, and your target file (compressed, with its sha256).
- **Run it again:** on the New job page, "Start from a design file" reads the record and fills the form; change what you like, or start it unchanged. The same inputs and seed give the same design on the same installation (a design model or checkpoint of another version can differ; the page says so).
- **Other programs** read it as plain mmCIF and ignore the record.
- **Limits:** the file can be edited by anyone, so it is a record, not proof. The demo designs have no request and no target file, so they cannot be loaded.
