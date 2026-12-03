# Hosting research (Hugging Face Spaces)

**Retroactive entry**, written on 2026-12-03 from the searches made that day (list below) and the operator's decisions in the discussion. **No hosting test has been run yet**: everything here is from documentation, search results and forum posts, and says so.

## Aim

Understand what hosting the planned web app on Hugging Face would cost and what the platform can and cannot do, before deciding on an architecture. Hugging Face (HF) is the operator's firm choice of platform; the questions are hardware, billing, persistence, email and licence.

## How the information was gathered

Web searches on 2026-12-03 (standard mode), each returning excerpts of the pages listed under Sources:

1. `Hugging Face Spaces GPU hardware pricing per hour Nvidia T4 small medium L4 A10G`
2. `Hugging Face Spaces billing sleep time inactivity GPU billed per minute while running persistent storage price`
3. `Hugging Face Jobs pricing GPU per second batch jobs T4 L4 hardware flavors`
4. `huggingface_hub pause_space restart_space request_space_hardware set_space_sleep_time Space billing paused`
5. `Hugging Face Spaces send email SMTP outbound port blocked Resend SendGrid`
6. `nvidia RFD4-Proteina model license weights Hugging Face`

The numbers below are those given in the official documentation pages **as excerpted by the search results**; the full pages were not read, and prices change: **re-check on the page before relying on a price**. Forum posts are user reports, not statements of the platform.

## Findings

| Topic | Finding | Source type |
| --- | --- | --- |
| Hardware | T4 small $0.40/h (4 vCPU, 15 GB RAM, 16 GB GPU); T4 medium $0.60/h; L4 $0.80/h (24 GB GPU) | official docs (`spaces-gpus`) |
| Billing | Billed per minute while the Space is running; a **paused Space is not billed**; upgraded (GPU) Spaces do not go to sleep by default | official docs (`billing`, `spaces-overview`, `spaces-gpus`) |
| Storage | Persistent storage costs $5 per month per 20 GB tier, billed until it is deleted; a restarted Space otherwise **loses its disk** | official docs (`spaces-storage`) |
| API | `huggingface_hub` offers `pause_space`, `restart_space`, `request_space_hardware`, `set_space_sleep_time` | official docs (`manage-spaces`, `space_runtime`) |
| Schedule | No built-in schedule for switching hardware on and off was found; it would have to be driven from outside with the API calls above | absence in the searches `[unverified]` |
| Jobs | HF Jobs are billed by the minute and are an alternative to an always-on Space | official docs (`jobs-pricing`) |
| Email | Outbound connections from Spaces are reported to be limited to ports 80, 443 and 8080, so **SMTP is probably blocked**; HTTP email APIs (Resend, SendGrid) would work over 443 | forum posts only `[unverified]` |
| Licence | The HF model card and the NVIDIA model page say the RFD4-Proteina code and weights are BSD-3-Clause, with optional third-party assets separate; the NVIDIA container (NGC) page says "NVIDIA Community Model License". **The licence of the weights was not read as a text.** Later the same day the `LICENSE` file of the code snapshot was read: BSD 3-Clause, copyright 2026 Institute for Protein Design, University of Washington (`pyproject.toml`: `license = "BSD-3-Clause"`) | model cards `[unverified]` for the weights; code licence `[verified: file]` |

**Calculated from the listed prices** (always on, 24 h a day, hardware price only, no storage): T4 small $9.60 per day, $67.20 per week, $201.60 for three weeks; T4 medium $302.40 for three weeks; L4 $403.20 for three weeks. These are products of the listed hourly price, not measured bills.

**Fit with what was measured locally** (`results/2026-12-initial-tests/`): the T4 has 16 GB GPU memory and 15 GB RAM; the local runs held up to 7.7 GB of GPU memory and 5.7 GB of host RAM at 529 tokens. The T4 has the same Turing architecture as the local RTX 2080 SUPER, so the same fp32/torch settings are expected to be needed `[not tested on a T4]`. Time per design on a T4 and on an L4 is **not measured**.

## Decisions taken by the operator in the discussion (not results)

- Hosting platform: Hugging Face.
- Keep the GPU hardware always on for the short period in which the app is in use, instead of starting a job per request (the operator's preference after the cost and complexity trade-off was explained); to be confirmed by a test.
- First hardware candidate: the cheapest GPU that fits the memory (T4 small), to be confirmed by measuring a design on it.
- Email to users through an **outbox**: the Space only writes the messages it wants to send; a small script on the operator's own computer polls the Space and sends them from the operator's own mail account. Chosen because SMTP from a Space is probably blocked and because it avoids storing mail credentials in the Space. To be tested (needs the computer to be on; the mail provider's rules for scripted sending are not yet checked).
- State (queue, users, results) on persistent storage, because a restarted Space loses its disk.
- Fallback if the hosting fails or runs out of credit: a portable job-settings file that can be run on the operator's own machine with the local pipeline.

## Open questions to test (none done)

1. Run one design on a T4 small and on an L4: time, memory, any Turing-specific failure.
2. Check the billing in practice (pause, restart, idle time, storage) with a small spend.
3. Whether results can be shown one by one while a job is still running.
4. Whether outbound HTTPS to a mail API and the outbox polling work from a Space.
5. Read the licence text of the RFD4-Proteina **weights** (the model card was not downloaded; only `config.json` and `model.safetensors` are in the local cache) before the app is deployed.
6. Whether a schedule (hardware only up during set hours) is worth building.

## Gaps

The full documentation pages were not opened; the search tool returns excerpts. Prices, limits and the billing behaviour of upgraded Spaces must be checked on the pages themselves before a decision with financial consequences.

## Sources (consulted 2026-12-03)

- https://huggingface.co/docs/hub/spaces-gpus
- https://huggingface.co/docs/hub/spaces-storage
- https://huggingface.co/docs/hub/billing and https://huggingface.co/docs/hub/spaces-overview
- https://huggingface.co/docs/hub/jobs-pricing
- https://huggingface.co/docs/huggingface_hub/guides/manage-spaces and https://huggingface.co/docs/huggingface_hub/package_reference/space_runtime
- Forum (user reports): https://discuss.huggingface.co/t/want-to-send-out-verification-mails-via-app-deployed-on-spaces/60561, https://discuss.huggingface.co/t/smtp-ssl-tls-frontend-web/169038, https://discuss.huggingface.co/t/error-sending-mail-via-smtp-inside-space/162245
- Licence statements: https://huggingface.co/nvidia/RFD4-Proteina, https://build.nvidia.com/ipd/rfd4-proteina/modelcard, https://catalog.ngc.nvidia.com/orgs/nim/ipd/containers/rfd4-proteina/-
