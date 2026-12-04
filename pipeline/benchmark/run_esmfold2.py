"""ESMFold2 (Biohub API) over the designs of the binder benchmark; resumable. See docs/logbook/2026-12-04_binder-benchmark-plan.md.

Usage (python of the ESMFold2 client environment, PYTHONNOUSERSITE=1 and -I; the key is read from an environment variable):
    python run_esmfold2.py --manifest manifest.tsv --pdb-dir input_pdbs/ --out-dir runs/esmfold2_pilot --subset pilot
    python run_esmfold2.py ... --subset control --shuffle      # negative control: binder sequence scrambled (seed 0, as in af2_check.py)
    python run_esmfold2.py ... --subset all

Each design is folded as one complex: the target chains (one chain, or the parts listed in the manifest) followed by the binder;
single sequence, no MSA, no template, no initial guess, one prediction. Per design the script appends one line to results.jsonl and
saves the predicted complex (structures/<id>.cif.gz) and the PAE matrix, per-residue pLDDT and pair-chain ipTM (arrays/<id>.npz).
A design that already has a line without an error is skipped, so the run can be stopped and started again; --retry-errors tries
the failed ones once more. The API caches results, a repeated call costs little.

What leaves the machine: the amino-acid sequences of the target and binder of each design (published designs), the model name and
the folding settings, with the key of the operator. The key is never printed or written; error text is scrubbed of it.
"""
import argparse, concurrent.futures as cf, csv, datetime, gzip, io, json, os, random, sys, threading, time
import numpy as np
from Bio.PDB import MMCIFParser, PDBParser

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--pdb-dir", required=True)
ap.add_argument("--out-dir", required=True)
ap.add_argument("--subset", choices=["pilot", "control", "all"], default="pilot")
ap.add_argument("--shuffle", action="store_true", help="scramble each binder sequence (use with --subset control)")
ap.add_argument("--model", default="esmfold2-fast-2026-05")
ap.add_argument("--key-var", default="BIOHUB_API_KEY_KU", help="NAME of the environment variable that holds the API key")
ap.add_argument("--workers", type=int, default=1, help="calls in parallel")
ap.add_argument("--max-per-minute", type=float, default=30.0, help="start at most this many calls per minute over all workers (the service allows 40 per minute for the fast model and answers 429 above that)")
ap.add_argument("--limit", type=int, default=None, help="at most this many designs (after skipping the done ones)")
ap.add_argument("--retry-errors", action="store_true")
ap.add_argument("--max-consecutive-errors", type=int, default=8, help="stop the run after this many failures in a row")
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

rows = list(csv.DictReader(open(args.manifest), delimiter="\t"))
flag = {"pilot": "in_pilot", "control": "in_shuffle_control"}.get(args.subset)
todo = [r for r in rows if flag is None or r[flag] == "1"]
os.makedirs(os.path.join(args.out_dir, "structures"), exist_ok=True)
os.makedirs(os.path.join(args.out_dir, "arrays"), exist_ok=True)
res_path = os.path.join(args.out_dir, "results.jsonl")
done = {}
if os.path.exists(res_path):
    for line in open(res_path):
        j = json.loads(line)
        done[j["design"]] = j
skip = {k for k, v in done.items() if "error" not in v or not args.retry_errors}
todo = [r for r in todo if r["binder_id"] not in skip]
if args.limit:
    todo = todo[: args.limit]
print(f"{args.subset}: {len(todo)} designs to run, {len(done)} already in results.jsonl; model {args.model}; workers {args.workers}", flush=True)
if args.dry_run:
    for r in todo[:5]:
        print(" ", r["binder_id"], "| target chains", [len(c) for c in r["target_seq"].split("/")], "| binder", len(r["binder_seq"]))
    sys.exit(0)

key = os.environ.get(args.key_var, "")
if not key:
    sys.exit(f"environment variable {args.key_var} is not set")


def scrub(x):
    return str(x).replace(key, "<key>")


from esm.sdk import esmfold2_client
from esm.sdk.api import FoldingConfig, ESMProteinError
from esm.utils.structure.input_builder import ProteinInput, StructurePredictionInput

cfg = dict(include_pae=True, include_pair_chains_iptm=True)
config = FoldingConfig(**cfg)
client = esmfold2_client(model=args.model, token=key)


def ca_of(chains):
    return np.array([r["CA"].coord for c in chains for r in c if r.id[0] == " " and "CA" in r])


def kabsch(mobile, fixed):
    mm, mf = mobile.mean(0), fixed.mean(0)
    u, _, vt = np.linalg.svd((mobile - mm).T @ (fixed - mf))
    rot = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    return lambda x: (x - mm) @ rot + mf


def rmsd(a, b):
    return float(np.sqrt(((a - b) ** 2).sum(-1).mean()))


def run_one(r):
    name = r["binder_id"]
    tparts = r["target_seq"].split("/")
    bseq = r["binder_seq"]
    if args.shuffle:
        letters = list(bseq)
        random.Random(0).shuffle(letters)
        bseq = "".join(letters)
    ids = [chr(65 + i) for i in range(len(tparts) + 1)]
    spi = StructurePredictionInput(sequences=[ProteinInput(id=i, sequence=s) for i, s in zip(ids, tparts + [bseq])])
    t = time.time()
    try:
        res = client.fold_all_atom(spi, config=config)
    except Exception as e:  # network, quota, guardrail, size ...
        res = e
    sec = round(time.time() - t, 1)
    if isinstance(res, list):
        res = res[0]
    base = dict(design=name, subset=args.subset, shuffled=args.shuffle, model=args.model, config=cfg, binder_len=len(bseq),
                target_len=sum(len(s) for s in tparts), n_target_chains=len(tparts), sec=sec,
                time=datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    if isinstance(res, (Exception, ESMProteinError)):
        return dict(base, error=scrub(f"{type(res).__name__}: {res}")[:400])
    nt, nb = base["target_len"], base["binder_len"]
    cif = res.complex.to_mmcif()
    with gzip.open(os.path.join(args.out_dir, "structures", name + ".cif.gz"), "wt") as fh:
        fh.write(cif)
    plddt = None if res.plddt is None else res.plddt.detach().cpu().numpy().reshape(-1)
    pae = None if res.pae is None else res.pae.detach().cpu().numpy()
    pae = None if pae is None else pae.reshape(pae.shape[-2], pae.shape[-1])
    pci = None if res.pair_chains_iptm is None else res.pair_chains_iptm.detach().cpu().numpy()
    np.savez_compressed(os.path.join(args.out_dir, "arrays", name + ".npz"),
                        pae=np.zeros(0) if pae is None else pae.astype(np.float16),
                        plddt=np.zeros(0) if plddt is None else plddt.astype(np.float16),
                        pair_chains_iptm=np.zeros(0) if pci is None else pci)
    out = dict(base, ptm=None if res.ptm is None else round(float(res.ptm), 4), iptm=None if res.iptm is None else round(float(res.iptm), 4),
               plddt_binder=None if plddt is None else round(float(plddt[nt:nt + nb].mean()), 4),
               plddt_target=None if plddt is None else round(float(plddt[:nt].mean()), 4),
               i_pae_A=None if pae is None else round(float((pae[:nt, nt:nt + nb].mean() + pae[nt:nt + nb, :nt].mean()) / 2), 3),
               pair_chains_iptm_shape=None if pci is None else list(pci.shape))
    try:  # binder placement against the design model: binder C-alpha RMSD after superposing the target
        inp = {c.id: c for c in PDBParser(QUIET=True).get_structure("i", os.path.join(args.pdb_dir, r["pdb"]))[0]}
        ref_t, ref_b = ca_of([inp[c] for c in r["target_chains"].split(",")]), ca_of([inp[r["binder_chain"]]])
        pred = list(MMCIFParser(QUIET=True).get_structure("p", io.StringIO(cif))[0])
        pt, pb = ca_of(pred[:-1]), ca_of(pred[-1:])
        assert len(pt) == len(ref_t) and len(pb) == len(ref_b), (len(pt), len(ref_t), len(pb), len(ref_b))
        f = kabsch(pt, ref_t)
        out.update(rmsd_binder_placed=round(rmsd(f(pb), ref_b), 3), rmsd_target=round(rmsd(f(pt), ref_t), 3),
                   rmsd_binder_fold=round(rmsd(kabsch(pb, ref_b)(pb), ref_b), 3))
    except Exception as e:
        out["rmsd_note"] = scrub(f"{type(e).__name__}: {e}")[:200]
    return out


lock = threading.Lock()
rate_lock = threading.Lock()
next_slot = [0.0]


def wait_for_slot():
    with rate_lock:
        now = time.time()
        start = max(now, next_slot[0])
        next_slot[0] = start + 60.0 / args.max_per_minute
    time.sleep(max(0.0, start - now))


consec = 0
stop = False
n_ok = n_err = 0
t0 = time.time()


def worker(r):
    global consec, stop, n_ok, n_err
    if stop:
        return
    wait_for_slot()
    out = run_one(r)
    with lock:
        with open(res_path, "a") as fh:
            fh.write(json.dumps(out) + "\n")
        if "error" in out:
            n_err += 1
            consec += 1
            print(json.dumps({k: out[k] for k in ("design", "binder_len", "target_len", "error", "sec")}), flush=True)
            if consec >= args.max_consecutive_errors:
                stop = True
                print(f"stopping: {consec} failures in a row", flush=True)
        else:
            n_ok += 1
            consec = 0
            if (n_ok + n_err) % 25 == 0 or (n_ok + n_err) <= 3:
                print(f"{n_ok + n_err}/{len(todo)} done, {n_err} errors, {(time.time() - t0) / (n_ok + n_err):.1f} s per design", flush=True)


with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
    list(ex.map(worker, todo))
print(f"finished: {n_ok} ok, {n_err} errors, {time.time() - t0:.0f} s", flush=True)
