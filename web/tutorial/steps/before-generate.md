---
id: before-generate
title: Before you press Generate
order: 5
summary: What the recipe card lists, what leaves your computer, what the Advanced box fixes, and the right moment to read how the model works.
status: draft
refs: R1; R2; R13
learn: opening-the-box
---
You have made four choices: the target, the hotspot, the length, the number of designs. Before the model starts there is one more thing to do, and it takes no clicks: read what you are about to send.

## What you do

On the [New job page](#/new):

1. Read the **recipe card** on the right. It is the exact input of the job: the file (with its checksum), the target chains and residues, every hotspot atom, the binder length, the seeds, how the target is given, the settings, the design model, the validator, and what leaves your computer. When you change a choice, the card changes.
2. Open **4. Advanced**. It holds the first seed and a name for the job. It does not hold the settings of the model: the service runs one configuration, the one we tested, and the card lists it (60 sampling steps, 32-bit precision, 180 trunk passes, batch size 1).
3. Write your reasons in **5. Rationale** if you want to. It is stored with the job and is not sent anywhere.
4. Read the row **Waiting time** of the card: how many jobs are running or waiting before yours. One design is made at a time.

## What leaves your computer

The structure file stays on your computer. The sequences of the target and of each designed binder go to the Biohub service, which runs the second model that checks the designs (step 7). Nothing else is sent. The card says so, and in the service version the page footer repeats it; the short answer is [[data-sent]].

## The right moment to look inside the model

Pressing the button starts a run that takes minutes. This is a good moment to read the Learn chapter [[learn:opening-the-box]]: how the model was trained (hide part of a real complex, ask for it back), why that makes your four choices the right questions to ask it, and what this model is and is not. If you read it now, the numbers at the end of this walk will mean more. If you do not, nothing is lost: the Learn page is open at any time.

> **Principle.** Every control on the page is something the model saw, or something that was hidden from it, during training. The recipe card is the list of what you are telling it.

> **For your target.** There is no step on this page that says whether your choices are good ones, and the card does not either. If you want a second look at a choice before you start, the Learn chapters for the steps before this one explain what the authors found.

> **Try it.** Change the binder length and the hotspot on the page and watch the recipe card. Which rows changed?

Next: [generate](#/tutorial/generate).
