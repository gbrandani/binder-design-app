"""The whole job as one zip file, to download and keep.

    python3 server/jobs/job_zip.py <job folder> [out.zip]      write the zip of a job folder
    job_zip.build(job_dir) -> bytes                            the same, in memory (the service sends it as a download)

Why: a hosted server keeps jobs only on its own disk, which is erased when the server sleeps or restarts. The zip is how a person keeps a job. It holds everything the
page shows and offers for the designs of the job, so that nothing has to be downloaded one file at a time:

    <job id>/README.txt              what the job is and what each file is
    <job id>/designs.csv             one row per design: its number (order of making), seed and every metric
    <job id>/metrics_glossary.csv    what each metric says, what it does not say, and its limits (the text of the page)
    <job id>/sequences.fasta         binder and target sequences of every design
    <job id>/designs/<design>/       design.cif (with the record of the job inside), design.pdb, esmfold2.cif.gz (the predicted complex), esmfold2.json
                                     (residues and pLDDT of the prediction), pae.csv (the PAE matrix in Å), metrics.json
    <job id>/input/                  the file that was given and the cleaned target that the design model received
    <job id>/request.json            the request as it was given
    <job id>/full_log.txt            the full log of the job (full_log.py; no secret, no e-mail address)

It is built from the files of the job folder, so it can be made for any job, also while the job is running (it then holds the designs that are finished) and for a job
made by an earlier version (a file that is not there is left out). Nothing is ranked or marked: the designs are in the order in which they were made.
Only the standard library is used.
"""
import csv
import io
import json
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import full_log  # noqa: E402

DESIGN_FILES = ("design.cif", "design.pdb", "esmfold2.cif.gz", "esmfold2.json", "metrics.json")
METRICS_JSON = HERE.parent / "metrics.json"

README = """\
BINDER DESIGN APP: ONE JOB, ALL FILES

Job: {job_id}
Title: {title}
Status when this file was made: {status}   (made {now})
Designs in this file: {n}   (calls of the design model: {calls}; calls without a design: {failed})
Binder length range: {length}; seeds: {seeds}

The designs are numbered 1, 2, 3, ... in the order in which they were made (the column "number" of designs.csv). The app does not rank them and does not call any
of them good or bad: the numbers are given with what each one says and does not say (metrics_glossary.csv, and the page of the app).

Files
  designs.csv              one row per design: number, design (the folder name), seed and every metric.
  metrics_glossary.csv     for every metric: the name, the source, the unit, what it says, what it does not say, its limits.
  sequences.fasta          the binder and the target chains of every design (one-letter code).
  designs/<design>/
    design.cif             the designed complex (mmCIF); the binder is chain A, the target keeps the chain names and the residue numbers of the file that was given.
                           The record of the job is inside it (the request, the target file, the numbering, versions and settings): the New job page can load it to run the job again.
    design.pdb             the same structure in PDB format, without the record.
    esmfold2.cif.gz        the complex predicted from the two sequences by the second model (ESMFold2), compressed mmCIF, in its own frame (it is not superposed on the design).
    esmfold2.json          the residues of the prediction in order, the pLDDT of each (0 to 1), and how the PAE matrix is stored.
    pae.csv                the predicted aligned error of the prediction, in Å: one row per residue, one column per residue, in the order of the residues in esmfold2.json
                           (the target chains first, then the binder chain A). Row i, column j: the expected position error of residue i when the structure is aligned on residue j.
    metrics.json           the metrics of this design (also in designs.csv).
  input/                   the file that was given, and the cleaned target that the design model received.
  request.json             the request as it was given (target chains and residues, hotspot, binder length, seeds, title).
  full_log.txt             everything about the job in one text file: settings, every step and command, the complete logs of the programs, the list of files with SHA-256.

If the job was still running when this file was made, it holds the designs that were finished then; download it again later for the rest.
"""


def _read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def pae_csv(design_dir):
    """The PAE matrix of one design as CSV text (Å, three decimals), the same numbers as the button on the page of the design; None if the files are not there."""
    info = _read_json(design_dir / "esmfold2.json")
    pae = (info or {}).get("pae") or {}
    raw = design_dir / pae.get("file", "esmfold2_pae.u8")
    if not info or not raw.exists() or pae.get("dtype") != "uint8" or not pae.get("row_major", True):
        return None
    n, step = int(pae["shape"][0]), float(pae["step_angstrom"])
    data = raw.read_bytes()
    if len(data) != n * n:
        return None
    return "".join(",".join(f"{data[i * n + j] * step:.3f}" for j in range(n)) + "\n" for i in range(n))


def _fasta(job_id, d, seq):
    out = [f">{job_id}|{d['id']}|binder|{len(seq['binder'])} residues\n{seq['binder']}\n"]
    out += [f">{job_id}|{d['id']}|target_chain_{c}|{len(q)} residues\n{q}\n" for c, q in seq.get("target_chains", {}).items()]
    return "".join(out)


def _designs_csv(rows):
    keys = []
    for _, _, m in rows:
        keys += [k for k in m if k not in keys]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["number", "design", "seed"] + keys)
    for number, (d, _, m) in enumerate(rows, 1):
        w.writerow([number, d["id"], d.get("seed", "")] + ["" if m.get(k) is None else m[k] for k in keys])
    return buf.getvalue()


def _glossary_csv():
    meta = _read_json(METRICS_JSON) or {}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["metric", "name", "source", "unit", "says", "does_not_say", "limits"])
    for m in meta.get("metrics", []):
        w.writerow([m.get("id"), m.get("label"), m.get("source"), m.get("unit", ""), m.get("says", ""), m.get("does_not_say", ""), m.get("limits", "")])
    return buf.getvalue()


def build(job_dir):
    job_dir = Path(job_dir)
    job = _read_json(job_dir / "job.json")
    if not job:
        raise FileNotFoundError(f"no job record in {job_dir}")
    jid = job["id"]
    root = jid + "/"
    designs = []
    for d in job.get("designs", []):
        dd = job_dir / "designs" / d["id"]
        if (dd / "design.cif").exists():
            designs.append((d, dd, (_read_json(dd / "metrics.json") or {}).get("metrics", {})))
    seq = {d["id"]: (_read_json(dd / "sequence.json") or {}) for d, dd, _ in designs}
    inputs = job.get("inputs", {})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name, text):
            z.writestr(zipfile.ZipInfo(root + name, time.localtime()[:6]), text, zipfile.ZIP_DEFLATED)
        put("README.txt", README.format(
            job_id=jid, title=job.get("title") or "", status=job.get("status"), now=time.strftime("%Y-%m-%d %H:%M:%S %z"), n=len(designs),
            calls=len(inputs.get("seeds", [])), failed=len(job.get("failed_calls", [])), length=inputs.get("binder_length_range", "?"),
            seeds=", ".join(str(s) for s in inputs.get("seeds", []))))
        put("designs.csv", _designs_csv(designs))
        put("metrics_glossary.csv", _glossary_csv())
        put("sequences.fasta", "".join(_fasta(jid, d, seq[d["id"]]) for d, _, _ in designs if seq[d["id"]].get("binder")))
        for d, dd, _ in designs:
            for name in DESIGN_FILES:
                if (dd / name).exists():
                    z.write(dd / name, f"{root}designs/{d['id']}/{name}")
            text = pae_csv(dd)
            if text is not None:
                put(f"designs/{d['id']}/pae.csv", text)
        for f in sorted((job_dir / "inputs").glob("*")) if (job_dir / "inputs").is_dir() else []:
            if f.is_file():
                z.write(f, f"{root}input/{f.name}")
        if (job_dir / "request.json").exists():
            z.write(job_dir / "request.json", root + "request.json")
        put("full_log.txt", full_log.build(job_dir))
    return buf.getvalue()


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(f"{folder.name}.zip")
    out.write_bytes(build(folder))
    print(f"{out}: {out.stat().st_size} bytes")
