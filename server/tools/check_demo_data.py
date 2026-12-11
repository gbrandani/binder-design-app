"""Check the demo data of the app (data/demo) against the format and the metrics dictionary.

Usage (python 3; numpy only for --source):
    python check_demo_data.py <demo_dir> <metrics.json> [--source <validation_dir>]

Checks, each reported as one line, exit status 1 if any fails:
  - SHA256SUMS lists exactly the files of the folder (except itself) and every checksum matches;
  - index.json and every job.json parse; every referenced file exists; every file is below 10 MB (the limit above which Hugging Face wants LFS);
  - per design: the metric names are exactly those the dictionary defines for the source esmfold2 or design, no unknown names; values are numbers
    inside the dictionary's range (a null value is allowed only for epitope_recovery, empty when the design has no contact residue);
  - lengths agree: binder sequence length = binder_length = number of binder residues in esmfold2.json; residue count of esmfold2.json = PAE shape = size of the
    .u8 file = length of the per-residue confidence list; design.pdb has as many C-alpha atoms as residues;
  - a job's designs + failed calls = its seeds;
  - no text file contains a user name, a home path, a data-disk path or an e-mail address;
  - with --source: the stored PAE equals the original PAE within half a quantisation step, for every design.
"""
import json, os, re, sys, hashlib

args = [a for a in sys.argv[1:] if not a.startswith("--")]
demo, mpath = args[0], args[1]
source = sys.argv[sys.argv.index("--source") + 1] if "--source" in sys.argv else None
bad = []
def ok(msg):
    print("ok   ", msg)
def fail(msg):
    print("FAIL ", msg)
    bad.append(msg)

dic = {m["id"]: m for m in json.load(open(mpath))["metrics"]}
same = open(os.path.join(demo, "metrics.json"), "rb").read() == open(mpath, "rb").read()
allfiles = sorted(os.path.relpath(os.path.join(dp, f), demo) for dp, _, fs in os.walk(demo) for f in fs)
sums = {}
for line in open(os.path.join(demo, "SHA256SUMS")):
    h, f = line.rstrip("\n").split("  ", 1)
    sums[f] = h
listed, present = set(sums), set(allfiles) - {"SHA256SUMS"}
(ok if listed == present else fail)(f"SHA256SUMS lists the {len(present)} files of the folder" + ("" if listed == present else f" (differences: {sorted(listed ^ present)[:5]})"))
mism = [f for f in sums if f in present and hashlib.sha256(open(os.path.join(demo, f), "rb").read()).hexdigest() != sums[f]]
(ok if not mism else fail)("all checksums match" + ("" if not mism else f": {mism[:5]}"))
(ok if same else fail)("metrics.json in the data folder is identical to the dictionary given")
big = [f for f in allfiles if os.path.getsize(os.path.join(demo, f)) >= 10_000_000]
(ok if not big else fail)("every file is below 10 MB" + ("" if not big else f": {big}"))

index = json.load(open(os.path.join(demo, "index.json")))
n_designs = 0
for jr in index["jobs"]:
    jp = os.path.join(demo, jr["path"])
    job = json.load(open(jp))
    seeds = set(job["inputs"]["seeds"])
    got = {d["seed"] for d in job["designs"]} | {f["seed"] for f in job["failed_calls"]}
    (ok if got == seeds else fail)(f"{job['id']}: {len(job['designs'])} designs + {len(job['failed_calls'])} failed calls cover the seeds {sorted(seeds)}")
    for d in job["designs"]:
        n_designs += 1
        base = os.path.join(demo, d["path"])
        tag = f"{job['id']}/{d['id']}"
        for f in ("design.pdb", "design.cif", "sequence.json", "metrics.json", "esmfold2.cif.gz", "esmfold2.json", "esmfold2_pae.u8"):
            if not os.path.exists(os.path.join(base, f)):
                fail(f"{tag}: missing {f}")
        mj = json.load(open(os.path.join(base, "metrics.json")))
        names = set(mj["metrics"])
        want = set(dic)
        (ok if names == want else fail)(f"{tag}: metric names equal the dictionary" + ("" if names == want else f" (missing {sorted(want - names)}, unknown {sorted(names - want)})"))
        for k, v in mj["metrics"].items():
            if k not in dic:
                continue  # reported above as an unknown name
            if v is None:
                if k != "epitope_recovery":
                    fail(f"{tag}: {k} is null")
                continue
            lo, hi = dic[k]["range"]
            if not isinstance(v, (int, float)) or (lo is not None and v < lo - 1e-9) or (hi is not None and v > hi + 1e-9):
                fail(f"{tag}: {k} = {v} outside {dic[k]['range']}")
        sq = json.load(open(os.path.join(base, "sequence.json")))
        ej = json.load(open(os.path.join(base, "esmfold2.json")))
        nb = len(sq["binder"]); nt = sum(len(s) for s in sq["target_chains"].values()); n = nb + nt
        nbind = sum(1 for r in ej["residues"] if r[0] == "A")
        sizes = dict(binder_length=mj["metrics"]["binder_length"], binder_in_residues=nbind, residues=len(ej["residues"]), pae_shape=ej["pae"]["shape"][0], plddt=len(ej["plddt"]),
                     u8_bytes=os.path.getsize(os.path.join(base, "esmfold2_pae.u8")) ** 0.5, ca_in_pdb=sum(1 for l in open(os.path.join(base, "design.pdb")) if l.startswith("ATOM") and l[12:16].strip() == "CA"))
        exp = dict(binder_length=nb, binder_in_residues=nb, residues=n, pae_shape=n, plddt=n, u8_bytes=float(n), ca_in_pdb=n)
        bad_sz = {k: (sizes[k], exp[k]) for k in sizes if abs(sizes[k] - exp[k]) > 1e-6}
        (ok if not bad_sz else fail)(f"{tag}: lengths agree ({n} residues)" + ("" if not bad_sz else f": {bad_sz}"))
        if source:
            import numpy as np
            name = f"{job['target']}__{job['variant']}__seed{d['seed']}"
            raw = np.load(os.path.join(source, "esmfold2", "arrays", name + ".npz"))["pae"].astype(float)
            q = np.frombuffer(open(os.path.join(base, "esmfold2_pae.u8"), "rb").read(), dtype=np.uint8).reshape(n, n) * ej["pae"]["step_angstrom"]
            err = float(np.abs(q - raw).max())
            (ok if err <= ej["pae"]["step_angstrom"] / 2 + 1e-9 else fail)(f"{tag}: PAE matches the original within half a step (largest error {err:.4f} A)")
pat = re.compile(r"brandani|/home/|/media/|gmail|@[A-Za-z0-9-]+\.[a-z]{2,}", re.I)
hits = []
for f in allfiles:
    if f.endswith((".json", ".pdb", "SHA256SUMS")):
        with open(os.path.join(demo, f), errors="replace") as fh:
            if pat.search(fh.read()):
                hits.append(f)
(ok if not hits else fail)("no user name, home path, data-disk path or e-mail address in the text files" + ("" if not hits else f": {hits[:5]}"))
print(f"{len(index['jobs'])} jobs, {n_designs} designs checked; {len(bad)} failures")
sys.exit(1 if bad else 0)
