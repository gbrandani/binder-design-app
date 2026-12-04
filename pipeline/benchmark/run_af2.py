"""AF2 check (initial guess, as in af2_check.py) over the designs of the binder benchmark; resumable.
See docs/logbook/2026-12-04_binder-benchmark-plan.md.

Usage (python with jax + colabdesign, PYTHONNOUSERSITE=1 and -I):
    python run_af2.py --manifest manifest.tsv --pdb-dir input_pdbs/ --out-dir runs/af2_pilot --subset pilot
    python run_af2.py ... --subset control --shuffle        # negative control: binder sequence scrambled (seed 0, as in af2_check.py)
    python run_af2.py ... --subset all

Same settings as af2_check.py: AF2 model 1 ptm, single sequence (no MSA), the target as template, the design pose as initial guess,
3 recycles, one prediction per design. Differences in how it is run, not in what is computed: one model object is kept for all designs
with the same target and binder length (designs are sorted so that each shape is compiled once), and the XLA compilation cache is
kept on disk. Per design one line is appended to results.jsonl and the predicted complex (structures/<id>.pdb.gz) and the PAE
matrix in Angstrom and per-residue pLDDT (arrays/<id>.npz) are saved. A design with a line without an error is skipped on restart.
"""
import argparse, csv, datetime, functools, gzip, json, os, random, sys, time, types

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--pdb-dir", required=True)
ap.add_argument("--out-dir", required=True)
ap.add_argument("--subset", choices=["pilot", "control", "all"], default="pilot")
ap.add_argument("--shuffle", action="store_true")
ap.add_argument("--recycles", type=int, default=3)
ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--retry-errors", action="store_true")
ap.add_argument("--data-dir", default=os.environ.get("AF2_DATA_DIR", "/media/brandani/data/tools/af2"), help="folder that contains params/")
ap.add_argument("--jax-cache", default=os.environ.get("JAX_CACHE_DIR", None), help="folder for the persistent XLA compilation cache (default: none)")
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
todo.sort(key=lambda r: (r["target_seq"], int(r["A_length"]), r["binder_id"]))  # one compilation per (target, binder length)
if args.limit:
    todo = todo[: args.limit]
shapes = len({(r["target_seq"], r["A_length"]) for r in todo})
print(f"{args.subset}: {len(todo)} designs to run in {shapes} shapes, {len(done)} already in results.jsonl", flush=True)
if args.dry_run:
    sys.exit(0)

os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")  # the desktop shares the GPU
import numpy as np
import jax

# ColabDesign 1.1.1 predates removal of these jax aliases (see setups/ubuntu/envs/af2-overlay.md); same shims as af2_check.py
for _name in ("tree_map", "tree_leaves", "tree_flatten", "tree_unflatten", "tree_structure"):
    if not hasattr(jax, _name):
        setattr(jax, _name, getattr(jax.tree_util, _name))
import jax.numpy as jnp

_orig_clip = jnp.clip


def _clip(a, a_min=None, a_max=None, **kw):
    return _orig_clip(a, a_min, a_max, **kw)


jnp.clip = _clip


def _wraps(fun, docstr=None, **kw):
    def deco(f):
        f = functools.wraps(fun)(f)
        if docstr:
            f.__doc__ = docstr
        return f

    return deco


if not hasattr(jax, "util"):
    jax.util = types.SimpleNamespace(wraps=_wraps)
if args.jax_cache:
    os.makedirs(args.jax_cache, exist_ok=True)
    jax.config.update("jax_compilation_cache_dir", args.jax_cache)
from colabdesign.af import mk_afdesign_model

print("device:", jax.devices()[0], "| jax", jax.__version__, "| recycles", args.recycles, "| shuffled", args.shuffle, flush=True)
model, model_key = None, None
n_ok = n_err = 0
t0 = time.time()
for r in todo:
    name = r["binder_id"]
    key = (r["target_seq"], r["A_length"])
    seq = r["binder_seq"]
    if args.shuffle:
        letters = list(seq)
        random.Random(0).shuffle(letters)
        seq = "".join(letters)
    base = dict(design=name, subset=args.subset, shuffled=args.shuffle, recycles=args.recycles, binder_len=len(seq),
                time=datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    try:
        new_shape = key != model_key
        t = time.time()
        if new_shape:
            model = None  # let the old one go before the next is built
            model = mk_afdesign_model(protocol="binder", use_multimer=False, initial_guess=True, data_dir=args.data_dir, debug=False)
            model_key = key
        model.prep_inputs(pdb_filename=os.path.join(args.pdb_dir, r["pdb"]), chain=r["target_chains"], binder_chain=r["binder_chain"],
                          rm_target_seq=False)
        tl = int(model._target_len)
        assert tl == int(r["B_length"]) and len(seq) == int(r["A_length"]), (tl, r["B_length"], len(seq), r["A_length"])
        model.predict(seq=seq, num_models=1, models=[0], num_recycles=args.recycles, verbose=False)
        sec = time.time() - t
        lg = {k: float(v) for k, v in model.aux["log"].items() if np.ndim(v) == 0}
        pae = np.asarray(model.aux["pae"]).reshape(tl + len(seq), tl + len(seq))  # Angstrom already (the scalar log entries are PAE / 31; checked 2026-12-04)
        plddt = np.asarray(model.aux["plddt"]).reshape(-1)
        nb = len(seq)
        model.save_pdb(os.path.join(args.out_dir, "structures", name + ".pdb"), get_best=False)
        with open(os.path.join(args.out_dir, "structures", name + ".pdb"), "rb") as fh, gzip.open(os.path.join(args.out_dir, "structures", name + ".pdb.gz"), "wb") as out:
            out.write(fh.read())
        os.remove(os.path.join(args.out_dir, "structures", name + ".pdb"))
        np.savez_compressed(os.path.join(args.out_dir, "arrays", name + ".npz"), pae=pae.astype(np.float16), plddt=plddt.astype(np.float16))
        out = dict(base, target_len=tl, new_shape=new_shape, sec=round(sec, 1),
                   plddt=round(lg.get("plddt", float("nan")), 4), ptm=round(lg.get("ptm", float("nan")), 4), i_ptm=round(lg.get("i_ptm", float("nan")), 4),
                   pae_A=round(lg.get("pae", float("nan")) * 31, 3), i_pae_A=round(lg.get("i_pae", float("nan")) * 31, 3),
                   rmsd_to_design=round(lg.get("rmsd", float("nan")), 3),
                   plddt_binder=round(float(plddt[tl:].mean()), 4), plddt_target=round(float(plddt[:tl].mean()), 4),
                   i_pae_A_from_matrix=round(float((pae[:tl, tl:].mean() + pae[tl:, :tl].mean()) / 2), 3))
        n_ok += 1
    except Exception as e:  # out of memory, parsing, shape mismatch ...
        out = dict(base, error=f"{type(e).__name__}: {e}"[:400])
        n_err += 1
        model, model_key = None, None  # start the next design from a fresh model
    with open(res_path, "a") as fh:
        fh.write(json.dumps(out) + "\n")
    if "error" in out:
        print(json.dumps({k: out[k] for k in ("design", "error")}), flush=True)
    elif (n_ok + n_err) % 25 == 0 or (n_ok + n_err) <= 3:
        print(f"{n_ok + n_err}/{len(todo)} done, {n_err} errors, {(time.time() - t0) / (n_ok + n_err):.1f} s per design", flush=True)
try:
    print("peak JAX GPU memory: %.2f GiB" % (jax.devices()[0].memory_stats()["peak_bytes_in_use"] / 2**30))
except Exception as e:
    print("memory_stats unavailable:", e)
print(f"finished: {n_ok} ok, {n_err} errors, {time.time() - t0:.0f} s", flush=True)
