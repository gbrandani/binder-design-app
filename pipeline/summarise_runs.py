#!/usr/bin/env python3
"""Summarise RFD4 run folders into one table (measurements.tsv), straight from the raw logs.

Usage:  python3 -I summarise_runs.py <runs_dir> > measurements.tsv

A run folder is what run_guarded.sh (guard.log) or the early exploration scripts (gpu.log) produced:
    time.log   output of `/usr/bin/time -v` (wall time, peak host RAM, exit status, the command line)
    run.log    rfd4-generate output; the last progress bar gives the sampling time
    gpu.log    one sample per second: "HH:MM:SS <whole-GPU MiB used>"            (exploration runs)
    guard.log  "HH:MM:SS t=<s>s gpu_mib=<MiB> ram_avail_mib=<MiB>", twice a second (guarded runs)
    out/inference_samples/*/*_generated.cif   the designs

GPU numbers are WHOLE-GPU memory from nvidia-smi: they include the desktop (about 0.45 GB), not only the job.
Nothing is estimated: a column is empty when the log does not contain the value.
Python standard library only.
"""
import glob
import os
import re
import sys

COLUMNS = ["run", "input", "num_replicates", "batch_size", "designs_found", "chain_residues", "total_tokens",
           "exit_status", "wall_s", "sampling_progress_s", "max_host_ram_GiB", "gpu_first_MiB", "gpu_peak_MiB"]


def read(path):
    try:
        with open(path, errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def hms_to_s(text):
    parts = [float(x) for x in text.split(":")]
    s = 0.0
    for p in parts:
        s = s * 60 + p
    return s


def chain_residues(cif_path):
    """Count residues per chain from the CA atoms of an mmCIF file (RFD4 outputs are plain mmCIF)."""
    cols, rows_started, seen = [], False, {}
    with open(cif_path, errors="replace") as fh:
        for line in fh:
            if line.startswith("_atom_site."):
                cols.append(line.split(".")[1].split()[0])
                continue
            if cols and (line.startswith("ATOM") or line.startswith("HETATM")):
                rows_started = True
                f = line.split()
                if len(f) < len(cols):
                    continue
                row = dict(zip(cols, f))
                if row.get("label_atom_id") == "CA":
                    seen.setdefault(row["auth_asym_id"], set()).add(row["label_seq_id"])
            elif rows_started and not line.startswith(("ATOM", "HETATM")):
                break
    return {c: len(v) for c, v in sorted(seen.items())}


def summarise(run_dir):
    name = os.path.basename(run_dir.rstrip("/"))
    tl, rl = read(os.path.join(run_dir, "time.log")), read(os.path.join(run_dir, "run.log"))
    row = dict.fromkeys(COLUMNS, "")
    row["run"] = name
    m = re.search(r"inputs=(\S+)", tl)
    if m:
        row["input"] = os.path.basename(m.group(1))
    for key in ("num_replicates", "batch_size"):
        m = re.search(key + r"=(\d+)", tl)
        if m:
            row[key] = m.group(1)
    m = re.search(r"Exit status: (\d+)", tl)
    if m:
        row["exit_status"] = m.group(1)
    else:
        m = re.findall(r"^exit (\d+)", rl, re.M)
        row["exit_status"] = m[-1] if m else "none (no exit line: aborted or still running)"
    m = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)", tl)
    if m:
        row["wall_s"] = "%.0f" % hms_to_s(m.group(1))
    m = re.search(r"Maximum resident set size \(kbytes\): (\d+)", tl)
    if m:
        row["max_host_ram_GiB"] = "%.1f" % (int(m.group(1)) / 1024 / 1024)
    prog = re.findall(r"(\d+)/(\d+) (\d+:\d+:\d+)", rl.replace("\r", "\n"))
    if prog:
        row["sampling_progress_s"] = "%.0f" % hms_to_s(prog[-1][2])
    gpu = []
    gl = read(os.path.join(run_dir, "gpu.log"))
    if gl:
        gpu = [int(x) for x in re.findall(r"^\d\d:\d\d:\d\d (\d+)\s*$", gl, re.M)]
    else:
        gpu = [int(x) for x in re.findall(r"gpu_mib=(\d+)", read(os.path.join(run_dir, "guard.log")))]
    if gpu:
        row["gpu_first_MiB"], row["gpu_peak_MiB"] = str(gpu[0]), str(max(gpu))
    cifs = sorted(glob.glob(os.path.join(run_dir, "out", "inference_samples", "*", "*_generated.cif")))
    row["designs_found"] = str(len(cifs))
    if cifs:
        ch = chain_residues(cifs[0])
        row["chain_residues"] = ";".join("%s:%d" % kv for kv in ch.items()) + " (first design)"
        row["total_tokens"] = str(sum(ch.values()))
    return row


def main():
    root = sys.argv[1]
    print("\t".join(COLUMNS))
    for d in sorted(glob.glob(os.path.join(root, "*", ""))):
        if os.path.exists(os.path.join(d, "time.log")) or os.path.exists(os.path.join(d, "run.log")):
            r = summarise(d)
            print("\t".join(r[c] for c in COLUMNS))


if __name__ == "__main__":
    main()
