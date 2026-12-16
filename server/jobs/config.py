"""Where things are, for the job runner. Every path can be overridden by an environment variable (the defaults are those of the development machine,
see docs/references.md and the storage convention in env/README.md). No secret is here: the Biohub key is read from the environment variable whose NAME is
given (default below) by the script that calls the service, and is never printed, written to a job folder or put in a command line.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _env(name, default):
    return os.environ.get(name) or str(default)


RFD4_TOOLS = _env("APP_RFD4_TOOLS", "/media/brandani/data/tools/rfd4")                    # B of pipeline/run_guarded.sh: environment, weights, runs
RFD4_PY = _env("APP_RFD4_PYTHON", Path(RFD4_TOOLS) / "env" / "bin" / "python")           # reads and writes the design model's files (atomworks, biotite)
FOLD_PY = _env("APP_FOLD_PYTHON", "/media/brandani/data/tools/esmfold2/env/bin/python")  # ESMFold2 client, numpy, Biopython
RUN_GUARDED = _env("APP_RUN_GUARDED", REPO / "pipeline" / "run_guarded.sh")
RUNS_UNDER = _env("APP_RUNS_SUBDIR", "app_local")                                         # design runs go to <RFD4_TOOLS>/runs/<this>/<job>/seed<N>
DATA_DIR = _env("APP_DATA_DIR", Path(RFD4_TOOLS) / "runs" / RUNS_UNDER / "data")           # the data folder of the local service: index.json, metrics.json, jobs/<id>/ (layout of data/demo)
LOCAL_USER = dict(name=os.environ.get("APP_USER_NAME", ""), email=os.environ.get("APP_USER_EMAIL", ""))  # who a job is made by when there is no sign-in (a local run); empty is allowed
MAX_DESIGNS = int(_env("APP_MAX_DESIGNS", "20"))                                              # most designs (calls of the design model) that one job may ask for; the page and the service both refuse more
MAX_UPLOAD_MB = int(_env("APP_MAX_UPLOAD_MB", "20"))                                       # size of an uploaded structure file that the service reads at most
KEY_VAR = _env("APP_BIOHUB_KEY_VAR", "BIOHUB_API_KEY_KU")                                 # NAME of the environment variable that holds the Biohub key
FOLD_MODEL = _env("APP_FOLD_MODEL", "esmfold2-fast-2026-05")
FOLD_MAX_PER_MINUTE = _env("APP_FOLD_MAX_PER_MINUTE", "30")                               # the service allows 40 per minute for the fast model (R13)

# Recorded with every job. They describe what the guarded run of pipeline/run_guarded.sh does and the pinned versions (docs/references.md R1, R3),
# the same values as server/tools/make_demo_data.py wrote for the demo; they are facts of the installation, not read from the run.
SETTINGS = dict(preset="quickstart (no inline metrics, no torch.compile warm-up)", precision="fp32", attention="torch implementation", batch_size=1,
                sampling_steps=60, recycling="180 trunk passes (schedule 5x6, 10x5, 5x4, 10x3, 20x2, 10x1)",
                source="resolved configuration of the runs and docs/logbook/2026-12-08_target-set-plan.md, amendment 1")
VERSIONS_DESIGN = dict(design_model="RFD4-Proteina, clone commit db115afc6ebd", checkpoint_revision="a06e2509c7033b010fc43614e9fd840303588502",
                       checkpoint_sha256="5b549dd61adb2f6c6b5cb95bda13f40f5e31556b4e6c755edc0ca6f011c68fb0")
RECIPE = dict(label="Target given as backbone, internal coordinates (the documented default)",
              atoms_given="backbone atoms N, CA, C, O of every target residue",
              coordinates="internal: the target is given as one rigid group; its placement in the output is arbitrary",
              target_sequence_given=True)
