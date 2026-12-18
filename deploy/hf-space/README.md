# The app as a Hugging Face Space (hosted version)

**Status 2026-12-11 (evening): the Space `gbrandani/binder-design` exists (Docker, blank, CPU upgrade at $0.03 per hour, sleep after 1 hour, public) and the first version of the app was pushed to it, built at the first attempt and runs on the CPU hardware; nobody has signed in on it yet and nothing has run on a GPU.** The local machine has no Docker, so the Dockerfile is only ever built by Hugging Face; the sign-in itself has been tested only against a stand-in for Hugging Face (`tests/test_auth.py`, browser test part `auth`). `docs/logbook/2026-12-11_sign-in-and-space.md` lists what is measured and what is not.

| File | What |
|---|---|
| `Dockerfile` | the image: the service, the design model (env/README.md recipe), the ESMFold2 client, the app |
| `space-README.md` | the header of the Space (`sdk: docker`, `app_port: 7860`, `hf_oauth: true`, scope `email`), copied as `README.md` |
| `assemble_space_folder.py` | puts the Dockerfile, the header and the parts of the repository that the app needs into one folder: the git repository of the Space. It refuses while a figure of the Learn page is marked "not cleared for redistribution" in `web/learn/figures/SOURCES.md` (none is, since all figures are own SVG drawings) unless told that the Space is private |

## Steps (each needs the operator's go-ahead)

1. Done by the operator: the Space was created on the account `gbrandani` (Docker, blank template, hardware CPU upgrade, sleep after 1 hour, public). Hardware can be changed later in the settings of the Space.
2. Settings of the Space, "Variables and secrets", **before the first push** (the service refuses to start without a list of people, and says so in one line in the log):
   - secret `BIOHUB_API_KEY_KU`: the Biohub key (the name is `KEY_VAR` in `server/jobs/config.py`);
   - secret `APP_ALLOWED_EMAILS`: the e-mail addresses of the people allowed in, separated by commas (for now the operator's own); an address counts only when Hugging Face says it is verified;
   - optional variable `APP_ALLOWED_USERS`: Hugging Face user names allowed in (needs no e-mail);
   - optional secret `APP_API_TOKEN`: lets the operator's own scripts use the API without the browser sign-in (header `Authorization: Bearer <token>`; see `server/service/auth.py`). At least 32 random characters, made by the operator in a terminal (`python3 -c "import secrets; print(secrets.token_urlsafe(32))"`) and kept like a password; it is never written to a file of the repository, a log or a job. Without it the API stays closed to scripts.
   These are not in the repository and not in the Space's files.
3. Clone the Space (SSH works; the host keys are those printed in the Hugging Face documentation "Git over SSH", kept in a scratch file passed with `GIT_SSH_COMMAND="ssh -o UserKnownHostsFile=FILE -o StrictHostKeyChecking=yes"`, so that the user's own `known_hosts` is not changed). The Space refuses binary files over plain git (the demo data has 56 of them), so git-lfs is needed: here the release binary lives in `/media/brandani/data/tools/git-lfs/` (see its `INSTALL.txt`). In the clone: `export PATH=/media/brandani/data/tools/git-lfs/bin:$PATH`, `git lfs install --local` (this clone only), and once `git lfs track '*.u8'` (`*.gz` is already in the `.gitattributes` that Hugging Face puts there). Set `git config user.email` of the clone to the account's Hugging Face no-reply address (a public Space shows the address of every commit). Then `python3 deploy/hf-space/assemble_space_folder.py CLONE --update-clone`, look at `git status`, commit, push. The build starts on Hugging Face (no charge during the build).
4. CPU test: the pages, the sign-in, the allowed list, the design file download and loading. Nothing designs on CPU; the service refuses jobs in a sentence when no GPU is there.
5. Switch the hardware to **T4 small** ($0.40/h while running), run one real design, compare with the local run of the same input (same seed). Pause the Space when the test is over (paused time is not billed).

## Public or private
Visibility only decides who can open the Space at all; the sign-in decides who can start jobs. The assembled folder holds the app code, the demo data and figures that are all our own, and no secret (secrets are set in the Space's settings), so a public Space gives nothing away that matters. A private Space would be visible only to the owner and collaborators; the documentation read on 2026-12-11 describes sharing a private repository with others only through an organisation. Not needed for now.

## What the account needs
The documentation read on 2026-12-11 says that creating a new Space that runs on compute (Docker or Gradio, also on the free CPU hardware) needs a paid plan; PRO ($9 a month, card only) includes it, and the GPU hours are paid separately from credits. Whether the $190 of credits on a free account is enough to create one was not tried. See the logbook entry of this date.

## Not known until it is tried
- Whether a Docker Space can be created on a free account at all (the documentation says a paid plan is needed; only trying shows what the account allows).
- Whether the image build fits the limits (the environment is 8 GB, the weights 1.7 GB; time and disk of the build; image size).
- Whether the design model installs from the Docker recipe without more system libraries, and how fast a design is on a T4 (the pilot numbers are from an RTX 2080 SUPER with 8 GB).
- Whether Hugging Face returns `email_verified` (the e-mail route into the list depends on it; the user-name route does not).
- The disk is erased when the Space restarts or is rebuilt (documentation, not tested here): jobs and uploads are lost then. A Space that goes to sleep (after the sleep time set in its settings, a time without visitors) stops its container, and the jobs of the first collaborator test on 2026-12-18 were gone after the Space had been left: sleep is the likely cause, not confirmed in the logs (not readable without the Space's credentials). Persistent storage was considered and not chosen (cost); the app offers the whole job as one zip file to download instead (`GET /api/jobs/{id}/download`, `server/jobs/job_zip.py`), with a notice on every job page of the hosted version.
- Every person on the list sees all jobs of the app (one shared job list, one data folder). Per-person job lists are not built.
- The Biohub credits are shared by everyone on the list; limits per person are not built.
