# The app as a Hugging Face Docker Space (the hosted version): the page, the service with the sign-in (server/service/auth.py), the design model on a GPU and
# the client of the ESMFold2 (Biohub) API.
#
# STATUS: built by Hugging Face at the first attempt on 2026-12-11 and running on CPU hardware. The machine that wrote this has no Docker. The commands are those of
# env/README.md (the recipes that were run on 2026-12-02 and 2026-12-03 on the development machine), put in the order of a Dockerfile. Not known yet: whether a design
# runs on the GPU of a Space and how fast it is on a T4.
#
# This file is not used where it stands: deploy/hf-space/assemble_space_folder.py copies it, the Space header (space-README.md, as README.md) and the parts of the
# repository that the app needs into one folder, which is the git repository of the Space (the build context is that folder, so COPY paths start at its root).
FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1
# git: to fetch the design model's code at a pinned commit; build-essential: in case a package of the design model has to be compiled;
# time and procps: used by pipeline/run_guarded.sh (/usr/bin/time, free memory);
# libxrender1 and libxext6: system libraries of the Open Babel plug-ins that the design model loads when it starts (found on the first GPU run, 2026-12-16: without
# libXrender.so.1 every run stopped after about 10 s; libxrender1 brings libx11-6, which provides libX11.so.6)
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates build-essential time procps libxrender1 libxext6 \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face runs a Space as user 1000. Everything below is built as that user, so that nothing has to be copied or changed in a later layer.
RUN useradd -m -u 1000 user && mkdir -p /app /data /opt/service /opt/rfd4 /opt/esmfold2 && chown -R user:user /app /data /opt
USER user
ENV HOME=/home/user

# ---- 1. the service: FastAPI, the structure reader (biotite) and the writer of the design file. Versions of the environment that the tests ran in (esm-env).
RUN python -m venv /opt/service \
 && /opt/service/bin/pip install --no-cache-dir "fastapi==0.137.1" "uvicorn==0.49.0" "python-multipart==0.0.32" "biotite==1.6.0" "numpy==1.26.4" "httpx==0.28.1"

# ---- 2. the design model (env/README.md, "Recreate"): code at the pinned commit, environment with the CUDA 12.6 build of PyTorch, weights at the pinned revision
RUN python -m venv /opt/rfd4/env \
 && /opt/rfd4/env/bin/python -m pip install --no-cache-dir "pip @ https://files.pythonhosted.org/packages/3f/06/3e4420302363fbb71be3c7f35ce042f54bfca330e3e66b3a2e3c4cca579f/pip-26.2.2-py3-none-any.whl#sha256=fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70" \
 && /opt/rfd4/env/bin/python -m pip install --no-cache-dir "uv>=0.13.4"
RUN git clone --branch main --single-branch https://github.com/RosettaCommons/RFD4-Proteina.git /opt/rfd4/src \
 && git -C /opt/rfd4/src checkout db115afc6ebd9e00157e22151dda3dea94b8f183
COPY --chown=user:user env/rfd4-env-requirements.txt /tmp/rfd4-env-requirements.txt
RUN cd /opt/rfd4/src && UV_CACHE_DIR=/tmp/uv-cache TMPDIR=/tmp /opt/rfd4/env/bin/uv pip install --python /opt/rfd4/env/bin/python --no-sources --torch-backend cu126 \
    -c /tmp/rfd4-env-requirements.txt -e '.[all-cuda12]' \
 && rm -rf /tmp/uv-cache
# the weights repository is public (checked 2026-12-11: not gated); config.json and model.safetensors are the two files the recipe downloads
RUN HF_HOME=/opt/rfd4/hf /opt/rfd4/env/bin/hf download nvidia/RFD4-Proteina config.json model.safetensors --revision a06e2509c7033b010fc43614e9fd840303588502
RUN mkdir -p /opt/rfd4/tmp /opt/rfd4/runs /opt/rfd4/data_path

# ---- 3. the client of the ESMFold2 service of Biohub (env/README.md, "ESMFold2 API client"): CPU-only PyTorch, the model runs remotely
RUN python -m venv /opt/esmfold2/env \
 && /opt/esmfold2/env/bin/python -m pip install --no-cache-dir "pip @ https://files.pythonhosted.org/packages/3f/06/3e4420302363fbb71be3c7f35ce042f54bfca330e3e66b3a2e3c4cca579f/pip-26.2.2-py3-none-any.whl#sha256=fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70" \
 && /opt/esmfold2/env/bin/python -m pip install --no-cache-dir "torch==2.11.0" --index-url https://download.pytorch.org/whl/cpu \
 && /opt/esmfold2/env/bin/python -m pip install --no-cache-dir --no-deps "esm==3.4.1.post1" \
 && /opt/esmfold2/env/bin/python -m pip install --no-cache-dir "transformers>=4.57.6,<5" einops "biotite>=1.0.0" rdkit msgpack-numpy biopython scikit-learn brotli attrs pandas \
    cloudpathlib httpx tenacity zstd ipython ipywidgets py3dmol pydssp boto3 huggingface_hub safetensors pygtrie dna_features_viewer accelerate

# ---- 4. the app
COPY --chown=user:user . /app
RUN chmod +x /app/pipeline/run_guarded.sh

# Settings. Secrets are NOT here: BIOHUB_API_KEY_KU, APP_ALLOWED_EMAILS (and optionally APP_ALLOWED_USERS and APP_API_TOKEN) are set in the settings of the Space.
# OAUTH_CLIENT_ID, OAUTH_CLIENT_SECRET, OAUTH_SCOPES, OPENID_PROVIDER_URL, SPACE_HOST and SPACE_SIGNING_SECRET are set by Hugging Face (README header: hf_oauth: true).
ENV APP_AUTH=hf APP_DEPLOYMENT=hosted \
    APP_RFD4_TOOLS=/opt/rfd4 SRC=/opt/rfd4/src APP_FOLD_PYTHON=/opt/esmfold2/env/bin/python APP_DATA_DIR=/data \
    GPU_LIMIT_MIB=15000
# GPU_LIMIT_MIB: the guard of pipeline/run_guarded.sh stops a job when the GPU memory in use passes this (default 7900, for the 8 GB card of the development machine;
# the T4 has 16 GB, 15360 MiB as the driver reports it). The other limits of the guard keep their defaults (free RAM below 3000 MiB, 3000 s per run).
EXPOSE 7860
WORKDIR /app
CMD ["/opt/service/bin/python", "-I", "/app/server/service/serve.py", "--host", "0.0.0.0", "--port", "7860", "--data-dir", "/data"]
