---
id: before-generate
title: Before the start
order: 5
summary: What the recipe card lists, what the Advanced box holds, what leaves the computer, and what the waiting time shows.
status: draft
learn: opening-the-box
---
Before the job starts, the page shows exactly what will be run.

## What to do

On the [New job page](#/new):

1. Read the **recipe card** on the right. It is the exact input of the job: the file with its checksum, the target chains and residues, every hotspot atom, the binder length, the seeds, how the target is given, the settings, the design model, the validator and what leaves the computer. It changes with every choice.
2. Open **4. Advanced**. It holds the first seed and a name for the job. The settings of the model are not offered: the service runs one configuration, listed on the card and in the Learn chapter [[learn:settings]] (60 sampling steps, 180 passes of the network, 32-bit precision, batch size 1).
3. **5. Rationale** is optional. The text is stored with the job and sent nowhere.
4. The row **Waiting time** of the card gives the number of jobs that are running or waiting before this one. One design is made at a time.

## What leaves the computer

The structure file stays on the computer that runs the app. The sequences of the target and of each designed binder go to the Biohub service, which runs the second model (step 7). Nothing else is sent ([[data-sent]]).

## While the job runs

The Learn chapter [[learn:opening-the-box]] describes how the model was trained and what the inputs of this page mean to it.

**Do.** Change the binder length and the hotspot on the page and watch which rows of the recipe card change.

Next: [start the job](#/tutorial/generate).
