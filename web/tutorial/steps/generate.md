---
id: generate
title: Generate
order: 6
summary: What happens when you press Start: the queue, the stages you can watch, the states a job can have, how long it took in the example, and what happens if the computer is stopped.
status: draft
refs: R1; R2; R14
learn: generation
---
The button is pressed. What is the model doing now? For about two minutes, it removes noise.

## What you do

With the service, press **Start the job** in the box **6. Review and start**. In the demo, the button opens the pre-computed result and nothing is computed.

The page opens the page of your job. You can stay or leave; the job goes on in either case.

## What you see

The page of a running job shows the **state**, the **stage** the job is in and how many seconds it has been there, how many designs are finished, and a log you can open. It looks again every few seconds. The stages are, in order, for each seed:

1. *the design model is generating the binder*: the long one;
2. *reading the generated design*;
3. *ESMFold2-Fast is predicting the complex of the designed binder and the target* (step 7);
4. *computing the metrics* (step 8).

If other jobs are ahead of yours, the page says how many. The [Jobs page](#/jobs) lists every job of the computer with its state. The states are:

| State | Means |
| --- | --- |
| queued | waiting; the jobs ahead of it run first |
| running | the stages above |
| done | the results page opens |
| failed | it stopped with an error; the message says why |
| interrupted | the service or the computer was stopped while it ran; nothing restarts by itself, and a button runs the same inputs again as a new job |

The designs of a job appear on its page when the whole job is done.

## What the model is doing

The part to be designed starts as noise: random positions and random numbers that stand for the amino acids. The model is asked, again and again, in which direction to move them so that together with your target they look like a real complex, and moves them a little each time. Our settings are 60 such steps, and inside each step the network reads its own result several times (180 passes in all). The seed fixes the random numbers: three runs of the same inputs and the same seed gave an identical design in our test. How this works, and what the setting "thinking" changes, is in the Learn chapter [[learn:generation]].

## In the example

We ran the example's inputs once through the app, with the default hotspot rule, one design, seed 101. The whole job took 111.5 seconds, of which the design model took 99; the other 12.5 seconds went to reading the design, the check by the second model and the metrics. The graphics card peaked at 3630 MiB. The page showed the first three stages in turn and then opened the results.

> **For your target.** Time depends on the target and the length. The example is 115 residues and the binder 113; the three-chain target of the demo took four to seven times as long per design (step 4).

> **Try it.** The demo shows a finished job, not a running one. Open the [results of the PD-L1 job](#/job/pdl1__recipe) and find the recipe card ("Recipe card: how these designs were made"), which holds the input as it was sent, and the line "Generation" on the page of a design.

Next: [ask a second model](#/tutorial/second-opinion).
