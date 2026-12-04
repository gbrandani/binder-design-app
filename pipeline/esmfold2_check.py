"""ESMFold2 check of binder-target complexes through the Biohub API (the model runs remotely).

Usage (python of the ESMFold2 client environment, PYTHONNOUSERSITE=1; the key is read from an environment variable):
    python esmfold2_check.py [--target A] [--binder B] [--key-var BIOHUB_API_KEY_KU] [--dry-run] design1.cif ...

Inputs are mmCIF files (.cif or .cif.gz) with the target chain and the binder chain, as for af2_check.py.
The two sequences (resolved residues, same extraction as af2_check.py) are folded as a two-chain complex, single
sequence, no template and no initial guess. This is therefore a plain refolding test: does the model, given only
the sequences, put the binder on the target as in the input structure? Reported per input: binder pLDDT, pTM, ipTM,
interface PAE (mean PAE between the two chains, both directions), and the binder C-alpha RMSD to the input structure after
aligning on the target (the same definition as in af2_check.py). With --dry-run nothing is sent: it prints what would be.

What leaves the machine: the two amino-acid sequences of each input, the model name and the folding settings.
The key is never printed or written; error text is scrubbed of it before printing.
"""
import argparse, gzip, io, json, os, random, sys, time
import numpy as np
from Bio.PDB import MMCIFParser
from Bio.Data.IUPACData import protein_letters_3to1 as T31

ap = argparse.ArgumentParser()
ap.add_argument("designs", nargs="+")
ap.add_argument("--target", default="A", help="target chain (one chain)")
ap.add_argument("--binder", default="B")
ap.add_argument("--model", default="esmfold2-fast-2026-05", help="ESMFold2 model name known to the service")
ap.add_argument("--num-loops", type=int, default=None, help="trunk loops (client default 20)")
ap.add_argument("--num-sampling-steps", type=int, default=None, help="diffusion steps (client default 100)")
ap.add_argument("--seed", type=int, default=None, help="not used by the client call; recorded in the JSON only if given")
ap.add_argument("--shuffle-control", action="store_true", help="scramble each binder sequence (negative control, same seed as af2_check.py)")
ap.add_argument("--target-seq-json", default=None, help="JSON {design name: {target_sequence, indices}}: fold this (full-length) target sequence instead of the target chain of the file; indices = 0-based positions of the file's target residues in it (see exploration/vhh_fulllength_prepare.py)")
ap.add_argument("--key-var", default="BIOHUB_API_KEY_KU", help="NAME of the environment variable that holds the API key")
ap.add_argument("--dry-run", action="store_true", help="read inputs, print what would be sent, send nothing")
ap.add_argument("--save-dir", default=None, help="save each predicted complex as <design>_esmfold2.cif here")
ap.add_argument("--out", default=None, help="write the results as JSON here")
args = ap.parse_args()


def read_chains(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as fh:
        s = MMCIFParser(QUIET=True).get_structure("d", io.StringIO(fh.read()))
    return {c.id: c for c in s[0]}


# All standard residues with a C-alpha, in file order. (An earlier version used Biopython's PPBuilder, which silently drops isolated single
# residues such as those of a cropped target with numbering jumps; fixed 2026-12-04, see the logbook.)
def residues(chain):
    return [r for r in chain if r.id[0] == " " and "CA" in r]


def seq_of(chain):
    return "".join(T31.get(r.get_resname().title(), "X") for r in residues(chain))


def ca_coords(chain):
    return np.array([r["CA"].coord for r in residues(chain)])


def binder_rmsd(ref_t, ref_b, pre_t, pre_b):
    """binder CA RMSD (predicted vs reference) after the least-squares superposition (Kabsch) of the predicted target CA onto the reference target CA"""
    assert len(ref_t) == len(pre_t) and len(ref_b) == len(pre_b), (len(ref_t), len(pre_t), len(ref_b), len(pre_b))
    mp, mr = pre_t.mean(0), ref_t.mean(0)
    u, _, vt = np.linalg.svd((pre_t - mp).T @ (ref_t - mr))
    rot = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    moved = (pre_b - mp) @ rot + mr
    return float(np.sqrt(((moved - ref_b) ** 2).sum(-1).mean()))


override = json.load(open(args.target_seq_json)) if args.target_seq_json else {}
plan = []
for path in args.designs:
    chains = read_chains(path)
    assert args.target in chains and args.binder in chains, f"{path}: chains {list(chains)} (want {args.target}, {args.binder})"
    tseq, bseq = seq_of(chains[args.target]), seq_of(chains[args.binder])
    name = os.path.basename(path).replace(".cif.gz", "").replace(".cif", "")
    tidx = None
    if name in override:
        tseq, tidx = override[name]["target_sequence"], override[name]["indices"]
        assert len(tidx) == len(ca_coords(chains[args.target])), name
    if args.shuffle_control:
        letters = list(bseq)
        random.Random(0).shuffle(letters)
        bseq = "".join(letters)
    plan.append(dict(path=path, name=name, tseq=tseq, bseq=bseq, tidx=tidx,
                     ref_t=ca_coords(chains[args.target]), ref_b=ca_coords(chains[args.binder])))
    print(f"{plan[-1]['name']}: target {len(tseq)} aa, binder {len(bseq)} aa, total {len(tseq) + len(bseq)} tokens", flush=True)

if args.dry_run:
    print("dry run: nothing sent. model:", args.model, "| key variable:", args.key_var, "| set:", bool(os.environ.get(args.key_var)))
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
if args.num_loops is not None: cfg["num_loops"] = args.num_loops
if args.num_sampling_steps is not None: cfg["num_sampling_steps"] = args.num_sampling_steps
config = FoldingConfig(**cfg)
client = esmfold2_client(model=args.model, token=key)
if args.save_dir:
    os.makedirs(args.save_dir, exist_ok=True)

results = []
for p in plan:
    nt, nb = len(p["tseq"]), len(p["bseq"])
    spi = StructurePredictionInput(sequences=[ProteinInput(id="A", sequence=p["tseq"]), ProteinInput(id="B", sequence=p["bseq"])])
    t = time.time()
    try:
        res = client.fold_all_atom(spi, config=config)
    except Exception as e:  # network, quota, guardrail ...
        res = e
    sec = time.time() - t
    if isinstance(res, list):
        res = res[0]
    if isinstance(res, (Exception, ESMProteinError)):
        row = dict(design=p["name"], binder_len=nb, target_len=nt, error=scrub(f"{type(res).__name__}: {res}")[:400], sec=round(sec, 1))
        results.append(row)
        print(json.dumps(row), flush=True)
        continue
    cif = res.complex.to_mmcif()
    if args.save_dir:
        open(os.path.join(args.save_dir, p["name"] + "_esmfold2.cif"), "w").write(cif)
    pred = {c.id: c for c in MMCIFParser(QUIET=True).get_structure("p", io.StringIO(cif))[0]}
    ids = list(pred)
    plddt = res.plddt.detach().cpu().numpy().reshape(-1) if res.plddt is not None else None
    pae = res.pae.detach().cpu().numpy() if res.pae is not None else None
    pae = pae.reshape(pae.shape[-2], pae.shape[-1]) if pae is not None else None
    row = dict(design=p["name"], binder_len=nb, target_len=nt, chains_returned=ids,
               plddt_binder=None if plddt is None else round(float(plddt[nt:nt + nb].mean()), 3),
               plddt_target=None if plddt is None else round(float(plddt[:nt].mean()), 3),
               ptm=None if res.ptm is None else round(float(res.ptm), 3), iptm=None if res.iptm is None else round(float(res.iptm), 3),
               i_pae_A=None if pae is None else round(float((pae[:nt, nt:nt + nb].mean() + pae[nt:nt + nb, :nt].mean()) / 2), 1),
               rmsd_to_input=None, sec=round(sec, 1), sequence_binder=p["bseq"], sequence_target=p["tseq"])
    try:
        pt = np.array([r["CA"].coord for r in pred[ids[0]] if "CA" in r])  # all predicted residues, in order
        assert len(pt) == nt, (len(pt), nt)
        if p["tidx"] is not None:
            pt = pt[p["tidx"]]  # the residues of the input structure's target within the full-length target
        row["rmsd_to_input"] = round(binder_rmsd(p["ref_t"], p["ref_b"], pt, ca_coords(pred[ids[1]])), 2)
    except Exception as e:
        row["rmsd_note"] = scrub(f"{type(e).__name__}: {e}")[:200]
    results.append(row)
    print(json.dumps({k: row[k] for k in row if not k.startswith("sequence")}), flush=True)

if args.out:
    json.dump(dict(model=args.model, config=cfg, results=results), open(args.out, "w"), indent=1)
