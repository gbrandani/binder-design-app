# Hugging Face Space: facts read on 2026-12-11 for access control, the Biohub key and the GPU (no Space was created)

Date: 2026-12-11. Operator's question: how to set up a Space to test the app there, with only two allowed people; how access control, an email and a code would work; the Biohub key; the GPU to rent. **Nothing was created or changed on Hugging Face.** This entry only records what the documentation says, so a decision can be taken from it. Earlier research: `2026-12-03_hosting-research.md`.

## What the documentation says (read on 2026-12-11; pages named in `docs/references.md` R10)
| Topic | Statement | Page |
| --- | --- | --- |
| Sign in with HF | `hf_oauth: true` in the README metadata of the Space turns it on; `openid` and `profile` (username, avatar) are always included; the optional scope `email` is described as "Read the user's email address"; the page does not say whether the address is verified | hub/spaces-oauth |
| Session length | `hf_oauth_expiration_minutes`: default 480 (8 hours), maximum 43,200 (30 days) | same |
| Organisations | `hf_oauth_authorized_org`: only the comment "restrict access to members of specific organizations"; no further explanation on the page | same |
| Cookies | the app handles its own session cookie; the page suggests signing it with `SPACE_SIGNING_SECRET`; use `target=_blank` for the sign-in button unless the Space runs outside its iframe, "otherwise, you might encounter issues with cookies on some browsers" | same |
| Private Space | "only accessible to the owner and collaborators"; whether a person outside an organisation can be a collaborator of a Space of a personal account is not stated | hub/spaces-overview |
| Secrets | set in the Settings of the Space; the value cannot be read from the settings page after it is set; the app reads them as environment variables | same |
| Hardware (price per hour, billed per minute while the Space is Starting or Running, not while building or asleep) | T4 small 4 vCPU, 15 GB RAM, 16 GB GPU, 50 GB disk, $0.40; T4 medium 8 vCPU, 30 GB, 16 GB GPU, 100 GB disk, $0.60; 1x L4 24 GB GPU, 400 GB disk, $0.80; A10G small 24 GB GPU, 110 GB disk, $1.00; A10G large $1.50; 1x L40S 48 GB GPU, $1.80; A100 large 80 GB, $2.50 | hub/spaces-gpus |
| Sleep | upgraded hardware never sleeps by default; a "sleep time" setting stops it when unused; "You are not going to be charged ... while it is asleep" | same |
| Disk | the disk is ephemeral (lost when the Space restarts or stops); persistence through Storage Buckets (sizes and prices not on the pages read) | hub/spaces-storage |
| Network | requests only through ports 80, 443 and 8080; "Any requests going to other ports will be blocked" (so SMTP, whose ports are 25, 465 and 587, is blocked) | hub/spaces-overview |
| Docker Spaces | listen on port 7860 by default (`app_port` changes it); GPU hardware can be used with Docker; maximum duration of one HTTP request: not stated | hub/spaces-sdks-docker |
| Not found | what a public Space can learn about a visitor without sign-in; the size and price of persistent storage; whether the Docker SDK is free on CPU Basic (one page says Docker Spaces "require a paid plan to create", which may not apply to the free tier) | |

## Facts about our app that matter (measured here)
- The RFD4 environment is 8.0 GB and the weights 1.7 GB on this machine (`du -sh`), the code 160 MB: they fit the 50 GB disk of the smallest GPU hardware.
- On the local 8 GB card one design took 60 to 98 s (PD-L1) and the largest target that fits is about 530 residues in total (batch 1, 32-bit). Speed and memory on a T4, L4 or A10G: **not measured**.
- Cost of always-on hardware: $0.40 x 24 x 30 = $288 per month for T4 small, more than the $190 of credit. With a sleep time the cost is the hours of use.
- The key is read from the variable named by `APP_BIOHUB_KEY_VAR` (default `BIOHUB_API_KEY_KU`), see `server/jobs/config.py`; on a Space it would be a secret of that name.

## Not verified here
Google's rules for sending as a university address (admin approval of third-party apps, token lifetime for apps in testing mode) were only searched, not tested; a search result says refresh tokens can expire after six months of disuse and that administrators can restrict app access. No email provider was evaluated.

## Addition later on 2026-12-11: what a free account can create (documentation read again)
Read from the `hub-docs` repository of Hugging Face (raw files, `docs/hub/`) and the public pricing page, on 2026-12-11:

| Topic | What the page says | File |
|---|---|---|
| Creating a Space that runs on compute | "CPU Basic has no hourly cost, but creating a new Space that runs on compute (Gradio or Docker) requires a paid plan. Static Spaces are free for everyone." | `spaces-gpus.md` |
| What PRO includes | "Ability to create Gradio and Docker Spaces running on compute, host up to 10 ZeroGPU Spaces, and use Dev Mode"; PRO can be paid only by credit card | `billing.md` |
| Price of PRO | $9 per month, listed on the pricing page together with $2 of included inference credits per month; Team $20 per month per user | huggingface.co/pricing |
| Credits | pay-as-you-go balance for GPU Spaces, Jobs, Inference Providers; they expire; compute is paid by credit card or credits; credits are billed separately from PRO | `billing.md` |
| Visibility of a Space | public, protected (source private, app public; needs PRO or Team) and private (source and app only for the owner and collaborators; others get a 404) | `spaces-overview.md` |
| Sharing a private Space with other people | the page describes external collaborators through a Resource Group of an organisation; nothing was found for the Spaces of a personal account | `security-resource-groups.md` |

Not tried: whether a free account with purchased or granted credits is allowed to create a Docker Space (the documentation speaks of a "paid plan", which it defines through the subscriptions; credits are described as a payment balance). Whether the `sdk` of an existing Gradio Space can be changed to `docker` without a paid plan is not documented in the pages read.

## Seen by the operator on the "Create a new Space" form (free account), 2026-12-11 15:34
Screenshot of the form: the Docker SDK can be chosen; "Space hardware" is marked "Paid hardware"; **CPU Basic is greyed out** (as the documentation above predicts for a free account) while "Custom Hardware" can be chosen, offering for example "CPU upgrade, 8 vCPU, 32 GB, $0.03 per hour"; "Sleep after 1 hour of inactivity" with the note "Sleep time is not billed"; text "You can switch to a different hardware at any time in your Space settings. You will be billed for every minute of uptime on a paid hardware."; visibility Public, Protected (needs PRO) and Private ("Only you can see and commit to this Space"); Storage Bucket and Dev Mode (PRO) switches off. So a Docker Space can be created on this free account with paid hardware. Not yet seen: whether the credits are drawn when the Space starts, the list of sleep times, the build of our image.
Documentation read the same day (`spaces-gpus.md`): billing per minute while the Space is Starting or Running, nothing during the build; a Space on upgraded hardware never sleeps unless a sleep time is set; no charge while asleep; the Space wakes up when a visitor arrives; paused time is not billed. ZeroGPU works only with the Gradio SDK (`spaces-zerogpu.md`), so it does not apply to a Docker Space.
