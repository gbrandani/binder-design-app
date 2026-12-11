---
id: read-the-numbers
title: Read the numbers
order: 8
summary: How to use the results table, the plots and the 3D view, what the columns say, and what the four PD-L1 designs look like, without ranking them.
status: draft
refs: R2; R13
learn: metrics, reference-data
---
Four designs, ten columns. Which design is the one? The app will not tell you, and this step is about why that is a feature and what you can do instead.

## What you do

On the results page of a job, for example the [PD-L1 results](#/job/pdl1__recipe):

1. Read the **table**. It has one row per design, with every design of the job and no row removed. Click a column name to sort; hover or focus it to read what the number says, what it does not say, and where it can mislead. **Choose the columns of the table** adds or removes columns.
2. Look at the **plots**. One shows any two metrics against each other (the default is mean interface PAE against binder length). Below it, one strip per metric with one dot per design. Click a dot to select the design.
3. Look at the **3D view** of the selected design: the target in grey, the designed binder in orange, the hotspot residues in blue; switches for contact residues and for the predicted complex (step 7).
4. Open the **page of a design** for its sequences, the PAE matrix, all its metrics and the downloads.
5. Tick designs for your **shortlist** and write why. The shortlist stays in this browser; nothing is sent anywhere ([[shortlist]]).

## Two questions

Ask two separate questions of every design. First: does the binder fold into the shape that was designed? Second: does it sit on the target where it was designed to sit? One can be true while the other is false, and different numbers answer them: for the first, the binder pLDDT and the binder fold RMSD; for the second, the binder placement RMSD, the interface PAE and the ipSAE. The meaning of each metric is in [[learn:metrics]].

## In the example

The four PD-L1 designs of the demo, with the target given as the app gives it:

| Design | Binder length | Binder pLDDT | Binder fold RMSD (Å) | Binder placement RMSD (Å) | Mean interface PAE (Å) | ipSAE |
| --- | --- | --- | --- | --- | --- | --- |
| seed101 | 113 | 0.816 | 0.49 | 24.65 | 19.57 | 0.000 |
| seed102 | 89 | 0.821 | 1.02 | 13.47 | 7.22 | 0.407 |
| seed103 | 71 | 0.747 | 1.91 | 3.17 | 7.35 | 0.430 |
| seed104 | 104 | 0.928 | 0.44 | 1.39 | 3.64 | 0.865 |

The four seeds of the same input give different results: the binder placement RMSD runs from 1.39 to 24.65 Å and the mean interface PAE from 3.64 to 19.57 Å. The binder fold RMSD is between 0.44 and 1.91 Å in all four, while the placement differs by more than 20 Å, so the two questions are not answered by one number. The table does not say which design to take to a laboratory, and neither does the page: it has no ranking, no threshold and no verdict, by design ([[no-ranking]]).

> **Principle.** A number is a measurement or the output of a predictor. It says something and does not say something else. The metric pages list both, and the ways each can mislead.

> **For your target.** There are no reference values for experimentally tested binders in the app yet. Without them, a number such as 3.6 Å has no comparison on the page except the other designs of your job. We state this limit and do not hide it behind a colour.

> **Try it.** Sort the table of the [PD-L1 results](#/job/pdl1__recipe) by mean interface PAE, then by binder placement RMSD. Does the order change? Plot binder length against mean interface PAE.

Next: [what went wrong](#/tutorial/what-went-wrong).
