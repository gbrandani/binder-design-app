"""Run a design again from its design file, as the New job page does ("Start from a design file"), and compare with the original design.

    python3 tests/api_rerun_from_file.py --base http://127.0.0.1:8765 --job <job id> [--design seed101] [--upload original_target_file]

Steps: download designs/<design>/design.cif of the job, send it to POST /api/design-file, start a job with the request and the target file found in the record
(fields as the page sends them, plus based_on), wait for it to end, and compare the binder sequence and three metrics of the two designs. It uses the GPU and
the Biohub API of the service you point it at (one design). With --upload, it also checks that the target file in the record is byte for byte that file.
Standard library only. The exit code is 1 if the new job does not end as done or the binder sequences differ.
"""
import argparse
import base64
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api_flow as A  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--job", required=True)
    ap.add_argument("--design", default="seed101")
    ap.add_argument("--upload", help="the structure file that job was started with, to compare with the file inside the record")
    ap.add_argument("--timeout", type=int, default=1200)
    a = ap.parse_args()
    c = A.Client(a.base)
    s, body = c.call("GET", f"/data/jobs/{a.job}/designs/{a.design}/design.cif", raw=True)
    if s != 200:
        sys.exit(f"cannot read design.cif of {a.job}/{a.design} (HTTP {s})")
    s, rec = c.call("POST", "/api/design-file", files=[("file", ("design.cif", body.encode()))])
    print("record read: HTTP", s, "| job", rec["info"]["job_id"], "| design", rec["info"]["design_id"], "| made by", rec["user"], "| can run again:", rec["can_run_again"])
    if not rec["can_run_again"]:
        sys.exit("the file holds no request and target file")
    rq, up = rec["request"], base64.b64decode(rec["upload"]["base64"])
    if a.upload:
        print("target file in the record is the file that was uploaded:", up == Path(a.upload).read_bytes(), f"({len(up)} bytes)")
    fields = ([("target", t) for t in rq["targets"]] + [("binder_length", rq["binder_length"])] + [("seed", str(x)) for x in rq["seeds"]]
              + [("hotspot", h) for h in rq["hotspots"]] + [("based_on", f"{rec['info']['job_id']}/{rec['info']['design_id']}")])
    s, job = c.call("POST", "/api/jobs", fields=fields, files=[("file", (rec["upload"]["name"], up))])
    print("start: HTTP", s, job)
    if s != 201:
        sys.exit(1)
    t0 = time.time()
    while time.time() - t0 < a.timeout:
        s, r = c.call("GET", f"/api/jobs/{job['id']}")
        if r["status"] in ("done", "failed", "interrupted"):
            break
        time.sleep(3)
    print("status:", r["status"], f"after {time.time() - t0:.0f} s")
    if r["status"] != "done":
        sys.exit(1)
    path = lambda j: f"/data/jobs/{j}/designs/{a.design}"
    sa, sb = (c.call("GET", path(j) + "/sequence.json")[1]["binder"] for j in (a.job, job["id"]))
    ma, mb = (c.call("GET", path(j) + "/metrics.json")[1]["metrics"] for j in (a.job, job["id"]))
    print("binder sequence identical:", sa == sb, f"({len(sa)} and {len(sb)} residues)")
    for k in ("plddt_binder", "ipae_mean", "binder_fold_rmsd"):
        print(f"  {k}: original {ma[k]}, new {mb[k]}")
    sys.exit(0 if sa == sb else 1)


if __name__ == "__main__":
    main()
