---
id: pick-a-target
title: Choose a target
order: 1
summary: The example of this walk, the boxes of the New job page, and the first choice: a target file, its chains and its residue range.
status: draft
learn: training-data
---
This walk follows one example from the choice of the target to the numbers of the result: a binder for PD-L1, one of the four targets of the demo. The demo holds the example as pre-computed results of earlier runs.

> In the demo nothing is computed: the New job page can be filled in, and its last button opens the pre-computed result. When the page is served by the service on a computer with a graphics card, the same page uploads a file and starts a real job. The steps are the same.

## Terms

- **Target**: the protein that is to be bound.
- **Binder**: the new protein that the model designs to sit on the target. The model produces its structure and its sequence in one run; no second program is needed for the sequence ([[learn:the-problem]]).

## The page

The [New job page](#/new) has six boxes. Each step of this walk covers some of them.

| Step | Box of the New job page |
| --- | --- |
| 2 | 1. Target |
| 3 | 2. Hotspot |
| 4 | 3. Binder length and number of designs |
| 5 | 4. Advanced, 5. Rationale, 6. Review and start (reading) |
| 6 | 6. Review and start (the button) |

Steps 7 to 10 are on the results pages.

## What is chosen first

1. A structure file of the target in mmCIF format (`.cif`), uploaded. The mmCIF file of an entry is offered by the Protein Data Bank and by the AlphaFold Database.
2. The chain or chains of the file to design against.
3. The range of residues to keep, in the residue numbers of the file. Only a part of a chain may be kept.

## In the example

The target is PD-L1 from the Protein Data Bank entry 5O45, which holds PD-L1 together with a peptide. One chain is kept: residues 17 to 131 of chain A, 115 residues. The designs of the following steps were made with this input.

**Do.** Open the [Examples page](#/examples) and read the chain and the number of residues of PD-L1.

Next: [give the target to the model](#/tutorial/give-the-target). Background: [[learn:training-data]].
