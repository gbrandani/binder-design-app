---
id: read-the-numbers
title: Read the numbers
order: 8
summary: The results table, the reference card, the plots, the 3D view and the shortlist, with the numbers of the four PD-L1 designs.
status: draft
learn: metrics, reference-data
---
## What to do

On the results page of a job, for example the [PD-L1 results](#/job/pdl1__recipe):

1. **Table.** One row per design; every design of the job is in it. Click a column name to sort. Hover or focus a column name to read what the number says, what it does not say and where it can mislead. **Choose the columns of the table** adds or removes columns.
2. **Reference card.** Under the table, the same numbers for designs that other groups made and tested in the laboratory: medians, and the 10th and 90th percentiles in brackets, for binders and non-binders, and for shuffled binder sequences ([[learn:reference-data]]). The page of a design repeats the medians next to each of its values.
3. **Plots.** One plot shows any two metrics against each other (the default is mean interface PAE against binder length). Below it, one strip per metric with one dot per design. A click on a dot selects the design.
4. **3D view.** The target in grey, the designed binder in orange, the hotspot residues in blue, with switches for the contact residues and for the predicted complex ([[colours-3d]]).
5. **Page of a design.** The sequences, the PAE matrix, all metrics and the downloads.
6. **Shortlist.** Tick designs and write the reasons. They stay in this browser ([[shortlist]]).

The meaning of each metric is in [[learn:metrics]]; the ways a design can fail and the numbers that show them are in [[learn:failure-modes]].

## In the example

The four PD-L1 designs of the demo, with the target given as the app gives it:

| Design | Binder length | Binder pLDDT | Binder fold RMSD (Å) | Binder placement RMSD (Å) | Mean interface PAE (Å) | ipSAE |
| --- | --- | --- | --- | --- | --- | --- |
| seed101 | 113 | 0.816 | 0.49 | 24.65 | 19.57 | 0.000 |
| seed102 | 89 | 0.821 | 1.02 | 13.47 | 7.22 | 0.407 |
| seed103 | 71 | 0.747 | 1.91 | 3.17 | 7.34 | 0.430 |
| seed104 | 104 | 0.928 | 0.44 | 1.39 | 3.64 | 0.865 |

The binder fold RMSD (the binder alone) is between 0.44 and 1.91 Å in all four designs, while the binder placement RMSD ranges from 1.39 to 24.65 Å and the mean interface PAE from 3.64 to 19.57 Å. In the reference card the median mean interface PAE is 5.5 Å for binders and 10.4 Å for non-binders (13 experiments), and the median binder pLDDT is 0.879 and 0.806. The page has no ranking, no threshold and no verdict ([[no-ranking]]).

**Do.** Sort the table by mean interface PAE and then by binder placement RMSD. Plot binder length against mean interface PAE. Select a design and open its page.

Next: [designs that went wrong](#/tutorial/what-went-wrong).
