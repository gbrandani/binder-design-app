# Specification: binder-design app and pipeline (DRAFT, generic version)

Split on 2026-12-03 from the operator's private working specification (v0.2); context specific to the operator's own use, budget figures and the schedule stay in the operator's private notes. This is the reference for what is **decided**, what is only **recommended**, what is **open**, what has to be **tested** and what is **verified**, so that later work can continue without re-deriving anything. Nothing described here is built yet, except what is listed in section 12.

Legend: **[D]** decided by the operator; **[R]** recommended, not yet agreed; **[O]** open, needs discussion; **[T]** must be tested before relying on it; **[V]** verified fact (source given).
Terms: *operator* = the person who runs the app and decides its configuration; *user* = a person who submits design jobs.
See also `app-design.md` (how the app is built); where the two differ, `app-design.md` is the newer. Working principles: decisions are taken together and nothing is assumed [D]; every run, script, version and source is recorded so that the work is reproducible [D] (section 10).

## 1. Purpose

- [D] A pipeline and a web app for designing **protein binders**: the user supplies a target structure and a hotspot and receives designed binders, each checked by an independent structure predictor, with its metrics. The metrics are continuous values; the app gives no pass/fail verdict, does not rank designs and does not hide any design. Reference values for experimentally tested binders are available as context (`app-design.md` section 7).
- [D] The app must be **simple and clear but serious**: users make real choices (target, hotspot, binder length, number of designs, which designs to take forward) and can see what every number measures and where it comes from, so that they decide for themselves. Nothing is hidden; failures of the run itself are explained.
- [D] **Design context** (stated so that later readers can see why some choices look the way they do): the app is **general**: anyone who wants to design a binder against a target they supply can use it, from beginners to experienced users. It is built so that it can also serve many beginners at once on one small shared GPU with a fixed budget and a limited time window (for example in a teaching setting); this explains the per-user limits, the queue and the cost cap. The limits themselves are configuration (section 3), so the app can be run with other settings.
- [D] Beyond one deployment: keep what is learned, and make the work a starting point for the next RFdiffusion-type model.
- [D] Binding to block a function (a binder on an interface or ligand pocket, chosen through the hotspot) is the main use. Stabilising a conformation is in scope as a way of thinking, since the design is made against the target structure that is supplied, so the conformation chosen is a second lever. Caveats: the model does not predict function or movement, and the check below uses the same target structure as its template, so it cannot show whether a binder is conformation-specific; that needs a cross-check against the other conformation (the design tool's repository has a specificity tutorial that swaps target structures into the refolding step [V: `docs/examples/ppi_specificity_tutorial.ipynb`]). [R] Offer it as an advanced option on a few targets with two known conformations, not as the default path. [T] Not tested.

## 2. User workflow

1. [D] Choose a target from an optional operator-curated list (each entry with simple background information and references), or bring one's own.
2. [D] Supply the structure file (any valid structure, experimental or predicted). The app does not preload structures.
3. [D] Select the hotspot by typing a residue range; the selection is shown in a 3D viewer (selection in blue, the rest grey). No picking by clicking; no suggested patches.
4. [D] Set the binder length and the number of designs; the app gives recommended defaults based on resources and time.
5. [D] Submit; the job joins the queue; realistic waiting times are shown.
6. [D] Designs arrive one by one (batch size 1 on a small GPU), each with its metrics (section 6.4); nothing is filtered out.
7. [D] The user chooses which designs to take forward and may write a short justification. The app does not rank designs or label them good or bad.
8. [D] If the user is not satisfied with the designs, they may resubmit with different settings within the limits (section 3). Failures of the run itself (a crash, out of memory, an unavailable service) are explained clearly; the system is set up so that they are rare.
9. [D] Downloads: structure files, FASTA files and a summary of settings and results.
10. [D] At submission the user writes a short free-text rationale (why this region, why this length). It is stored with the job and exported with the results. [O] Whether this field is always required or configurable.

## 3. Rules and limits (configuration, not code)

The values below are the operator's initial settings; they must be configuration.

- [D] Size: target plus binder at most **550 residues** in total. [R] Count the target length plus the maximum binder length requested, so that the limit holds before the run. The comfortable range measured locally is up to about 450 (section 12).
- [D] At most **20 designs per job**; default **8**.
- [D] At most **3 jobs per user**.
- [D] A user cannot submit a new job until the result of the previous one has arrived.
- [D] No warnings about "bad choices". Instead: recommended defaults, "not allowed" where something is known not to work, and information where relevant (for example buried residues in the hotspot). What is sensible is learned from local tests (section 9).
- [D] No target categories are excluded.
- [R] An optional daily submission window (for example 08:00-22:00) as a configuration item.

## 4. Targets

- [D] The operator may provide a curated list of targets, each tested locally beforehand so that a binder is known to be designable, with very simple information and references.
- [O] Selection criteria, test protocol (designs per target, distributions of the metrics) and where the list lives in the repository (`targets/`). [R] Record each target's test as a reproducible run (section 10).

## 5. Access, queue and administration

- [D] Access: an email allow-list plus a one-time code. Each user sees their own jobs, queue status and results. [O] Whether the operator sees everything (assumed so far, not confirmed).
- [D] Queue: first come, first served; estimated waiting time shown; an email when a job finishes.
- [D] Administration by the operator: stop a job, reset a user's limit, move someone in the queue.
- [D] Retention: users download their results; the server keeps them a while longer if that is cheap.
- [D] Fallback if no GPU is available: a job is described by a **portable settings file** (target structure, hotspot, lengths, number of designs) that the operator can run locally; the app is built so that this works.

## 6. Pipeline

6.1 Model [V]: RFD4-Proteina. A binder run is conditioned on the target's structure and sequence. In the spec file (`docs/how-to/binder-in-10-lines.md` of the code): `input` is the target structure (CIF); `contig: "50-120, /0, A17-131"` asks for a new chain of 50-120 residues followed by target residues 17-131; `C_CRDGRP` fixes the target's backbone geometry; `C_SEQ` gives the target sequence; `C_HOT` marks hotspot residues (chosen atoms of those residues). The model co-designs the binder's sequence and structure, so a separate sequence-design step (ProteinMPNN) is not used. The target's sequence and structure come from the same structure file. [T] Whether a run without the sequence flag behaves differently was not tested.

6.2 Hotspots: [D] the user's residue range goes to `C_HOT`. [T] The exact atom selection per residue and the translation from a residue range must be worked out and tested; so far only the official benchmark inputs (which carry hotspots) and the documentation's PD-L1 spec (without hotspots) were run. [D] Local experiments will establish what a sensible hotspot is (a few residues or a large surface, relative to the interface size).

6.3 Generation: [D] one design at a time. [T] Whether outputs appear incrementally when several designs are requested, and how a design is shown as soon as it is finished.

6.4 Validation: [D, operator, 2026-12-08] **ESMFold2-Fast through the Biohub API is the validator** (the operator's key; it needs no GPU; the target and binder sequences are sent to the service, which users must be told). **AlphaFold2 (AF2) initial guess is the backup**, kept in the pipeline and switched on by configuration if the service becomes unavailable or the key unusable; a proper benchmark of AF2 is done before its numbers are relied on. [D] The user receives the continuous metrics of every design, with an explanation of each and optional reference values for experimentally tested binders; no pass/fail verdict, no filtering (`app-design.md` sections 6 and 7). [V, scores only] The evidence for ESMFold2 first: it gave the lower interface PAE more often than AF2 (19 of 24 pilot designs, 16 of 28 in the first target-set pilot) and folded nanobodies that single-sequence AF2 did not; **no predictor has yet been compared with experimental results** (the registered benchmark analysis has not been run; `logbook/2026-12-04_binder-benchmark-plan.md`, deviation 19). The AF2 initial-guess check (Baker-lab style: target template plus initial guess, single binder sequence, no MSA) is implemented and tested (section 12). A case to keep in view: in one control a design had a low interface PAE while AF2 placed the binder 18 A from the design (`logbook/2026-12-02_af2-initial-guess-check.md`), which is why placement and fold metrics are shown next to the interface metrics.

6.5 Numbering: [D] one consistent residue numbering through input, hotspot, outputs and validator results. [T] RFD4 and the validation scripts renumber internally; a mapping must be kept and tested, including targets with chain gaps.

6.6 Outputs: [D] structures that open in ChimeraX, FASTA, a summary of settings and results. [R] Every job also records inputs, settings, seed, software versions and timings as a downloadable record.

## 7. Server

- [D] Hosting: **Hugging Face Spaces** (firm). One GPU Space, always on for the period in which the app is in use; the same app and worker run locally.
- [D] **Phases (operator, 2026-12-08):** for now Hugging Face only *shows* the interface (a demo Space with pre-computed results, no server code, no GPU); all real testing runs locally on the development machine; the GPU Space comes later, for tests with real jobs and for use. Details: `app-design.md` section 10.1.
- [D] First hardware choice: T4 small (cheapest GPU that fits the memory) for the always-on server. [R] Compare with an L4 in the first test, mainly for queue length. [T] Speed per design on a T4 and an L4 is not measured.
- [R] State (users, queue, jobs, results) must not live on the container disk: a restarted Space loses it. Use persistent storage or an external store.
- [R] **Email through an outbox** (login codes and job-finished notices): direct SMTP from a Space is probably blocked [V: forum reports only]. The Space never sends mail; it writes each message into an outbox on its persistent storage and exposes it through an authenticated admin endpoint. A small script on the operator's own computer (outbound connections only) fetches the outbox every 30-60 s, sends the messages through the operator's mail account and marks them sent. The sender is replaceable (an HTTPS email service can take over without changing the app). Pros: no sending domain, mail comes from the operator's own address. Cons: the computer must be on and online; codes arrive with the polling delay; the mail provider must allow scripted sending (app password or relay) [T]; mail credentials stay on that computer and never in the repository.
- [R] Always-on plus the optional submission window; the overnight pause (section 8) only if cost or a test shows a need.
- Capacity: users x jobs x designs x minutes per design, computed for the configured limits. [T] Needs the measured speed on the chosen GPU.

## 8. Hosting facts and costs

Details, sources and the date they were consulted are in `logbook/2026-12-03_hosting-research.md`; prices change and must be re-checked on the Hugging Face pages.

- [V, excerpts of official docs] T4 small $0.40/h (4 vCPU, 15 GB RAM, 16 GB GPU), T4 medium $0.60/h, L4 $0.80/h (24 GB). Paused Spaces are not billed; an upgraded Space does not sleep by default; persistent storage is billed until deleted ($5/month for 20 GB).
- Arithmetic (T4 small, always on): $9.60/day, $134 for 14 days, $202 for 21 days. Idle time, not computing, is expected to be the main cost.
- [V] No built-in schedule. `huggingface_hub` offers `pause_space`, `restart_space`, `request_space_hardware` and `set_space_sleep_time`; a timer outside Hugging Face (or the app itself) would call them. [T] Restart time, whether state survives, how inactivity is measured.
- [V, forum] Outbound connections from Spaces go through ports 80, 443 and 8080. [T] Test an HTTPS email API.
- [V] Licences: RFD4-Proteina code BSD-3-Clause (file read); weights: the Hugging Face model card and the NVIDIA model page state BSD-3-Clause, the NVIDIA container page states the NVIDIA Community Model License. [T] Read the licence text shipped with the weights before the app is published. AF2 parameters: CC BY 4.0 [V: file].

## 9. Local-first testing programme [R]

Each step documented and reproducible:

1. Repository and documentation scaffold (section 10).
2. Scripted local pipeline: spec file in, designs and validator metrics out, one job record per run, including the hotspot path, incremental outputs and consistent residue numbering ([T] items above).
3. Hotspot experiments on a few targets: hotspot size and position versus the distributions of the metrics and the interface size, so that guidance is based on measurements.
4. Target curation with the protocol of step 2; the distributions of the metrics are recorded per target.
5. App prototype running locally (queue, email-code login, per-user view, admin controls, incremental results).
6. Test on Hugging Face (T4 versus L4 speed, wake-up, billing, email, persistence).
7. Dry run with a few volunteers.

[O] Internal milestones are still to be set.

## 10. Documentation and repository [D]

- A dated logbook (`docs/logbook/`): each entry gives what and why, the exact command or script, tool versions, input and output locations, results and sources. The reader is mainly a language model working on the project, and occasionally a person, so entries must be self-contained.
- Every run is started from a saved script; nothing exists only in a conversation.
- `docs/references.md`: for every tool, model, weight file and method, where it comes from (paper, version, licence).
- One repository holds the pipeline and the app. It is generic: no deployment-specific material. Limits and schedules are configuration. [R] Layout: `pipeline/`, `server/`, `docs/`, `targets/`, `env/`, `results/`. [R] Start private; make public only after a check (no secrets, no user data, no third-party material, licence chosen: Apache-2.0). Never commit secrets (API keys, tokens) or user data.
- [O] Where per-job records and the curated target list live; an outputs policy (which outputs are copied to a backed-up location, since bulk run outputs are not in git).

## 11. Open issues (summary)

[O] form and source of the reference values (`app-design.md` section 7); [O] target selection protocol; [O] whether the operator sees all users' jobs; [O] whether the rationale is required; [O] internal milestones; [O] outputs policy; [T] email from the operator's computer; [T] hotspot translation and sensible hotspot size; [T] incremental results; [T] residue numbering with gaps; [T] T4 and L4 speed and billing; [T] email delivery from a Space; [T] persistence and restart behaviour; [T] weights licence text; [T] fp32 versus bf16 design quality; [T] a real single-chain target of about 350 residues (only 282 residues in two chains and a 438-residue trimer were run).

## 12. What exists today (facts, 2026-12-03)

- RFD4-Proteina environment recipe (`env/`) and the record of the installation (`logbook/2026-12-02_environment-install.md`).
- Measured on an 8 GB Turing GPU (RTX 2080 SUPER), batch 1, fp32: peak whole-GPU memory 3.4 GB at 215 residues, 5.3 GB at 354, 7.7 GB at 529 (a plateau that may exceed the real need); about 1 minute per design at 190 residues, 3 minutes at 350, 7 minutes at 529 (`results/2026-12-initial-tests/measurements.tsv`).
- AF2 check script (`pipeline/af2_check.py`): on tiny samples, 4 of 4 designs on a PD-L1 test had an interface PAE below 10 A, 3 of 10 on benchmark targets of 150-282 residues, 0 of 1 on a 438-residue target. Not a calibrated success rate (`results/2026-12-initial-tests/af2_summary.tsv`).
- Scripts: `pipeline/`. Nothing of the app exists yet.

## 13. Change log

- 2026-12-03: first generic version, split from the operator's private working specification v0.2.
- 2026-12-08: aligned with the operator's decisions of this day: the app is general (teaching is one setting); no pass/fail verdicts and no ranking, continuous metrics with reference values; ESMFold2-Fast is the validator and AF2 the backup (6.4); Hugging Face is a demo for now (section 7); pointers to `app-design.md`.
