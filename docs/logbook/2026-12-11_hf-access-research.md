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
