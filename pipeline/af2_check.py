"""AF2 check of RFD4 binder designs: single sequence (no MSA, no database), target as template.

Usage (run with the python that has jax + colabdesign, PYTHONNOUSERSITE=1):
    python af2_check.py [--multimer] [--no-initial-guess] [--target A] [--binder B] design1.cif design2.cif ...

Inputs are RFD4 output mmCIF files (.cif or .cif.gz) holding the target chain and the binder chain.
The binder sequence is read from the file itself, so RFD4's co-designed sequence is what gets checked.
Reports per design: binder pLDDT (0-1), pTM, i_pTM, mean PAE, interface PAE (Angstrom = i_pae * 31),
and the binder C-alpha RMSD to RFD4's own backbone after aligning on the target.
"""
import argparse, functools, gzip, io, json, os, sys, time, types

os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")  # the desktop shares the GPU
import numpy as np
import jax

# ColabDesign 1.1.1 predates removal of these jax aliases (see setups/ubuntu/envs/af2-overlay.md).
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

from Bio.PDB import MMCIFParser, PDBIO, PPBuilder
from colabdesign.af import mk_afdesign_model

ap = argparse.ArgumentParser()
ap.add_argument("designs", nargs="+")
ap.add_argument("--target", default="A", help="target chain(s), comma-separated for a multi-chain target, e.g. B,C")
ap.add_argument("--binder", default="B")
ap.add_argument("--multimer", action="store_true", help="use AF2-multimer v3 (model_1_multimer_v3) instead of model_1_ptm")
ap.add_argument("--no-initial-guess", action="store_true")
ap.add_argument("--shuffle-control", action="store_true", help="scramble each binder sequence (negative control, should fail)")
ap.add_argument("--recycles", type=int, default=3)
ap.add_argument("--data-dir", default=os.environ.get("AF2_DATA_DIR", "/media/brandani/data/tools/af2"), help="folder that contains params/ (default: $AF2_DATA_DIR, else the path on the machine this was written on)")
ap.add_argument("--workdir", default=os.environ.get("AF2_WORKDIR", "/media/brandani/data/tools/rfd4/work/af2_pdb"), help="scratch folder for converted design files (default: $AF2_WORKDIR, else the path on the machine this was written on)")
ap.add_argument("--out", default=None, help="write the results as JSON here")
ap.add_argument("--save-dir", default=None, help="also save each predicted complex as <design>_pred.pdb here (added 2026-12-04; default: not saved)")
args = ap.parse_args()
os.makedirs(args.workdir, exist_ok=True)
if args.save_dir:
    os.makedirs(args.save_dir, exist_ok=True)

print("device:", jax.devices()[0], "| model:", "multimer_v3" if args.multimer else "ptm", "| initial guess:", not args.no_initial_guess, flush=True)
results = []
for path in args.designs:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as fh:
        s = MMCIFParser(QUIET=True).get_structure("d", io.StringIO(fh.read()))
    chains = {c.id: c for c in s[0]}
    assert all(t in chains for t in args.target.split(",")) and args.binder in chains, f"{path}: chains {list(chains)} (want {args.target}, {args.binder})"
    seq = "".join(str(pp.get_sequence()) for pp in PPBuilder().build_peptides(chains[args.binder]))
    if args.shuffle_control:  # negative control: same composition, scrambled order (fixed seed)
        import random
        letters = list(seq)
        random.Random(0).shuffle(letters)
        seq = "".join(letters)
    pdb = os.path.join(args.workdir, os.path.basename(path).replace(".cif.gz", "").replace(".cif", "") + ".pdb")
    io_ = PDBIO()
    io_.set_structure(s)
    io_.save(pdb)

    model = mk_afdesign_model(protocol="binder", use_multimer=args.multimer, initial_guess=not args.no_initial_guess,
                              data_dir=args.data_dir, debug=False)
    model.prep_inputs(pdb_filename=pdb, chain=args.target, binder_chain=args.binder, rm_target_seq=False)
    t = time.time()
    model.predict(seq=seq, num_models=1, models=[0], num_recycles=args.recycles, verbose=False)
    first = time.time() - t
    t = time.time()
    model.predict(seq=seq, num_models=1, models=[0], num_recycles=args.recycles, verbose=False)  # timing without compile
    again = time.time() - t
    if args.save_dir:  # prediction of the second (timed) call; same inputs, same result
        model.save_pdb(os.path.join(args.save_dir, os.path.basename(pdb).replace(".pdb", "") + "_pred.pdb"), get_best=False)
    lg = {k: float(v) for k, v in model.aux["log"].items() if np.ndim(v) == 0}
    row = dict(design=os.path.basename(path), binder_len=len(seq), target_len=int(model._target_len) if hasattr(model, "_target_len") else None,
               plddt=round(lg.get("plddt", float("nan")), 3), ptm=round(lg.get("ptm", float("nan")), 3),
               i_ptm=round(lg.get("i_ptm", float("nan")), 3), pae_A=round(lg.get("pae", float("nan")) * 31, 1),
               i_pae_A=round(lg.get("i_pae", float("nan")) * 31, 1), rmsd_to_design=round(lg.get("rmsd", float("nan")), 2),
               sec_first=round(first, 1), sec_next=round(again, 1), sequence=seq)
    results.append(row)
    print(json.dumps({k: row[k] for k in row if k != "sequence"}), flush=True)

try:
    st = jax.devices()[0].memory_stats()
    print("peak JAX GPU memory: %.2f GiB" % (st["peak_bytes_in_use"] / 2**30))
except Exception as e:
    print("memory_stats unavailable:", e)
if args.out:
    json.dump(results, open(args.out, "w"), indent=1)
