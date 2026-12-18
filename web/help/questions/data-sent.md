---
id: data-sent
question: Are my data sent anywhere?
topic: This page
also: privacy; does the page upload my sequences; does anything leave my computer; is my shortlist stored on a server; tracking and cookies; where is my structure file kept; who sees my e-mail address
keywords: privacy; upload; send; server; data; local storage; sequences; Biohub; Hugging Face; e-mail
status: draft
see: shortlist, why-second-predictor, sign-in, design-file
---
It depends on which version you use: the demo pages, the local app or the hosted version. What is sent in each is listed below.

- **The demo pages** (Learn, Tutorial, Examples, Help, and the demo jobs): the page reads pre-computed files from its own server. What you type and tick stays in your browser; the shortlist is kept in your browser only.
- **The local app** (on the computer of the person who runs it): the structure file you give goes to the service on the same computer and stays there. The sequences of the target and of each designed binder go to the Biohub web service (ESMFold2) for the check. Nothing else leaves the computer.
- **The hosted version** (a Hugging Face Space): the structure file you give and the designs are kept on the disk of the server, which Hugging Face erases when the Space goes to sleep, restarts or is rebuilt (see "Are my jobs kept, and how is a job saved?"). The sequences go to Biohub as above. The sign-in gives the app your Hugging Face user name, name and e-mail address (see the sign-in note). What Hugging Face itself records for a Space has not been checked.

In both app versions the design file you download contains your name and e-mail address (the person signed in, or none for the local app unless set) and a copy of your target file, so look at it before you send it on.
