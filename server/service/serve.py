"""Start the local service. Use the esm-env Python, with the Biohub key in the environment (the name of the variable is config.KEY_VAR, default BIOHUB_API_KEY_KU):

    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/service/serve.py [--port 8765] [--data-dir DIR]

It listens on 127.0.0.1 unless --host says otherwise (which needs the sign-in of auth.py). Stop it with Ctrl-C: a job that is running is stopped and marked "interrupted" (see worker.py).
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--data-dir", default=None, help="default: config.DATA_DIR")
    ap.add_argument("--host", default="127.0.0.1", help="the address to listen on; anything but 127.0.0.1 needs the sign-in (APP_AUTH=hf)")
    a = ap.parse_args()
    import uvicorn
    from app import create_app
    from auth import HfAuth
    try:
        auth = HfAuth.from_env()   # None unless APP_AUTH=hf
    except ValueError as e:        # a missing setting: say it in one line (the log of a Space is where this is read) instead of a traceback
        sys.exit(f"Cannot start: {e}")
    if a.host not in ("127.0.0.1", "localhost", "::1") and auth is None:
        sys.exit(f"Refusing to listen on {a.host} without a sign-in: the service has no other protection. Set APP_AUTH=hf (see server/service/auth.py) or use 127.0.0.1.")
    uvicorn.run(create_app(a.data_dir, auth=auth), host=a.host, port=a.port, log_level="info")


if __name__ == "__main__":
    main()
