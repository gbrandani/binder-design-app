#!/usr/bin/env bash
# Start the local app: one service that serves the page and runs the jobs on this computer.
#
#   server/start.sh [--port N] [--data-dir DIR]        (the options are passed on to server/service/serve.py)
#
# What it does, in order, and says what it found:
#   1. finds the Python that has the service's libraries (FastAPI, uvicorn); APP_SERVICE_PYTHON overrides the default (esm-env of this machine);
#   2. checks that the environment variable that holds the Biohub key is set (the NAME comes from server/jobs/config.py, KEY_VAR; the value is never printed).
#      Without it the page still opens (Learn, Tutorial, Examples, results), but starting a job is refused with a plain message;
#   3. checks that the port is free (default 8765);
#   4. starts the service in this terminal. Stop it with Ctrl-C: a job that is running or waiting is then marked "interrupted" and can be run again.
# The service listens on this computer only (127.0.0.1).
set -u

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(dirname "$HERE")"
PY="${APP_SERVICE_PYTHON:-/home/brandani/anaconda3/envs/esm-env/bin/python}"

# the port named on the command line, if any
PORT=8765
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  case "${args[$i]}" in
    --port) PORT="${args[$((i + 1))]:-}" ;;
    --port=*) PORT="${args[$i]#--port=}" ;;
  esac
done
case "$PORT" in ''|*[!0-9]*) echo "The port must be a number (got: '$PORT')." >&2; exit 2 ;; esac

if [ ! -x "$PY" ]; then
  echo "Cannot find the Python of the service: $PY" >&2
  echo "Set APP_SERVICE_PYTHON to a Python that has FastAPI, uvicorn and python-multipart (see server/service/README.md)." >&2
  exit 1
fi
if ! "$PY" -I -c "import fastapi, uvicorn, multipart" 2>/dev/null; then
  echo "The Python $PY does not have fastapi, uvicorn and python-multipart." >&2
  exit 1
fi

# the name of the key variable is read from the configuration, not copied here
KEYVAR="$(cd "$REPO" && "$PY" -I -c "import sys; sys.path.insert(0, 'server/jobs'); import config; print(config.KEY_VAR)" 2>/dev/null)"
if [ -z "$KEYVAR" ]; then
  echo "Cannot read the name of the key variable from server/jobs/config.py." >&2
  exit 1
fi
if [ -n "${!KEYVAR:-}" ]; then
  echo "Biohub key: found in the environment variable $KEYVAR (value not shown)."
else
  echo "WARNING: the environment variable $KEYVAR is not set in this terminal." >&2
  echo "         The page will open, but starting a job will be refused until the service is restarted from a terminal where it is set." >&2
fi

# is something already listening on that port?
if (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then
  echo "Port $PORT is already in use on this computer (maybe the service is already running)." >&2
  echo "Open http://127.0.0.1:$PORT/ to see, or start on another port: server/start.sh --port <number>" >&2
  exit 1
fi

echo "Starting the service. Open  http://127.0.0.1:$PORT/  in the browser. Stop it with Ctrl-C."
cd "$REPO" || exit 1
exec "$PY" -I server/service/serve.py "$@"
