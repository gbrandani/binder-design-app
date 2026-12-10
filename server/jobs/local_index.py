"""Write index.json (and a copy of metrics.json) for a local data folder, so that the page can open the jobs of this machine like the demo.
Standard library only.

    python3 local_index.py DATA_DIR

DATA_DIR/jobs/<id>/job.json are read; jobs with status "done" are listed. The format is that of data/demo/index.json (targets, jobs); for a local job the "target" entry
is made from the job itself (its title, chains and hotspots as recorded), because the target came from an upload and not from the list of the demo.
"""
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def write_index(data_dir):
    data_dir = Path(data_dir)
    jobs, targets = [], []
    for jf in sorted((data_dir / "jobs").glob("*/job.json")):
        j = json.loads(jf.read_text())
        if j.get("status") != "done":
            continue
        i = j["inputs"]
        targets.append(dict(id=j["target"], title=j["title"], text="A structure uploaded to this machine; see the job for the file and the chains chosen.", pdb_ids=None,
                            references=[], text_status="not applicable (uploaded structure)", binder_length_range=i["binder_length_range"], chains=i["target_chains"],
                            hotspots=i["hotspots"], hotspot_atoms=i["hotspot_atoms"]))
        jobs.append(dict(id=j["id"], target=j["target"], variant=j["variant"], n_designs=len(j["designs"]), n_failed_calls=len(j["failed_calls"]), path=f"jobs/{j['id']}/job.json"))
    shutil.copyfile(REPO / "server" / "metrics.json", data_dir / "metrics.json")
    index = dict(format_version=1, kind="local", banner="Local runs on this machine. The results are real outputs of the design model and of ESMFold2-Fast.",
                 source="jobs of server/jobs/run_job.py", validator=dict(name="ESMFold2-Fast"), targets=targets, jobs=jobs)
    tmp = data_dir / "index.json.tmp"
    tmp.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    tmp.replace(data_dir / "index.json")
    return index


if __name__ == "__main__":
    ix = write_index(sys.argv[1])
    print(len(ix["jobs"]), "jobs listed")
