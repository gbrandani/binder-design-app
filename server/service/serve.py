"""Start the local service. Use the esm-env Python, with the Biohub key in the environment (the name of the variable is config.KEY_VAR, default BIOHUB_API_KEY_KU):

    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/service/serve.py [--port 8765] [--data-dir DIR]

It listens on 127.0.0.1 only. Stop it with Ctrl-C: a job that is running is stopped and marked "interrupted" (see worker.py).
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
    a = ap.parse_args()
    import uvicorn
    from app import create_app
    uvicorn.run(create_app(a.data_dir), host="127.0.0.1", port=a.port, log_level="info")


if __name__ == "__main__":
    main()
