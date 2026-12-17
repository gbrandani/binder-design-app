---
id: generate
title: Start the job
order: 6
summary: The button, the queue, the stages and states of a job, and the time of the example.
status: draft
learn: generation
---
## What to do

With the service, press **Start the job** in box **6. Review and start**. In the demo the button opens the pre-computed result and nothing is computed.

The page of the job opens. It can be left; the job goes on.

## What the page shows

The page of a running job shows the **state**, the **stage** of the job with the seconds spent in it, the number of designs finished, and a log that can be opened. It reads the job again every few seconds. After a short preparation of the job, the stages for each seed are:

1. the design model is generating the binder;
2. reading the generated design;
3. ESMFold2-Fast is predicting the complex of the designed binder and the target (step 7);
4. computing the metrics (step 8).

When other jobs are ahead, the page says how many. The [Jobs page](#/jobs) lists every job of the computer with its state.

| State | Meaning |
| --- | --- |
| queued | waiting; the jobs ahead run first |
| running | the stages above; each design that is finished is added to the page |
| done | every call has ended |
| failed | stopped with an error; the message gives the reason |
| interrupted | the service or the computer was stopped while the job ran; nothing restarts by itself, and a button runs the same inputs again as a new job |
| stopped | stopped on request with the stop button; the designs that were finished stay, and a button runs the same inputs again as a new job |

Each design appears on the page of the job as soon as its call is finished: in the table, in the plots and in the 3D view. The table lists the designs in the order in which they were made, numbered from 1. A new design is added at the end; the selected design, the chosen sort and the shortlist stay as they are. The app does not rank the designs: any other order is made by the reader by clicking a metric.

The stop button ends a job that is waiting or running. A waiting job never starts. In a running job the call in progress is lost, and the designs that are finished stay on the page and can be used. A stopped job cannot be continued; a new job with the same inputs can be started.

## What the model does

The part to be designed starts as noise. In 60 steps the model moves it, with the target, the hotspots and the length as fixed conditions, until it describes a binder; in each step the network reads its own result several times (180 passes in all). The seed fixes the random numbers: the same inputs and the same seed give the same design ([[learn:generation]]).

## In the example

The inputs of the example were run once through the app with the default hotspot rule: one design, seed 101. The job took 111.5 seconds, 99 of them in the design model and 12.5 in reading the design, the check by the second model and the metrics. The graphics card peaked at 3630 MiB. The page showed the first three stages in turn and then opened the results. The three-chain target of the demo took four to seven times as long per design (step 4).

**Do.** The demo shows finished jobs. Open the [results of the PD-L1 job](#/job/pdl1__recipe), open the recipe card ("Recipe card: how these designs were made") and, on the page of a design, the line "Generation".

Next: [the check by a second model](#/tutorial/second-opinion).
