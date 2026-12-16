#!/usr/bin/env python3
"""Write the rationale of the example jobs into an existing demo data folder, without rebuilding it.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I server/tools/set_demo_rationales.py data/demo

The texts are the field "rationale" of the targets in server/tools/demo_targets.json (make_demo_data.py reads the same field when the folder is built from
the pilot). For every jobs/<job>/job.json of the folder this script sets "rationale" to the text of the job's target, then rewrites the design.cif of every
design (which carries the rationale in its job record) and the list of checksums, with add_design_files.py --force.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    data = Path(sys.argv[1])
    targets = json.loads((HERE / "demo_targets.json").read_text(encoding="utf-8"))["targets"]
    n = 0
    for p in sorted(data.glob("jobs/*/job.json")):
        job = json.loads(p.read_text(encoding="utf-8"))
        text = targets.get(job["target"], {}).get("rationale")
        if text is None:
            continue
        job["rationale"] = text
        p.write_text(json.dumps(job, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")   # the format of make_demo_data.py (jdump)
        n += 1
    print(f"rationale set in {n} job files")
    subprocess.run([sys.executable, "-I", str(HERE / "add_design_files.py"), str(data), "--force"], check=True)


if __name__ == "__main__":
    main()
