---
id: needs-proteinmpnn
question: Do I need ProteinMPNN to get the sequence of the binder?
topic: Designing with RFD4-Proteina
also: does RFD4 design the sequence; separate sequence design step; where is the sequence of the designed binder
keywords: ProteinMPNN; sequence; inverse folding; output file
source: RFD4 note, sections 1, 5 and 12
status: draft
---
No. RFD4-Proteina designs the structure and the sequence together, so no separate sequence-design program is needed. The designed sequence is inside the output file of each design (`<id>_generated.cif`, in the designed chain).
