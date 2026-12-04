"""Build the manifest of the binder benchmark (see docs/logbook/2026-12-04_binder-benchmark-plan.md).

Usage (python with pandas and biopython; run with -I and PYTHONNOUSERSITE=1):
    python make_manifest.py --table final_dataset.csv --pdb-dir input_pdbs/ --out manifest.tsv

What it does, exactly as fixed in the plan:
  D1  drops rows with no target, binder or sequences;
  D2  drops rows with binder + target above --max-tokens residues (768 = limit of the synchronous ESMFold2 route);
  checks that every design file has chain A and that the residues with a C-alpha of chain A, and of all other chains joined,
      equal the binder sequence and the target sequence of the table (A_seq, B_seq);
  marks a source as *pre-filtered* if at least --prefilter-share of its designs have the dataset's AF2 interface PAE below
      --prefilter-cut Angstrom (a rule on scores only, labels are not used);
  marks a source as *eligible* if it has at least --min-binders binders and --min-designs designs;
  draws the pilot set (one design per target, the --pilot-largest largest designs, then random designs up to --pilot-n; seed
      --pilot-seed) and the shuffle-control set (--control-per-source designs per source, seed --control-seed).
Labels are used only to count binders per source for the eligibility rule. Nothing else here depends on them.
The manifest is a tab-separated file; it holds the sequences, so it stays on the data disk (not in git).
"""
import argparse, hashlib, os, random, sys
import pandas as pd
from Bio.PDB import PDBParser
from Bio.Data.IUPACData import protein_letters_3to1 as T31

ap = argparse.ArgumentParser()
ap.add_argument("--table", required=True)
ap.add_argument("--pdb-dir", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--max-tokens", type=int, default=768)
ap.add_argument("--prefilter-cut", type=float, default=10.0)
ap.add_argument("--prefilter-share", type=float, default=0.85)
ap.add_argument("--min-binders", type=int, default=5)
ap.add_argument("--min-designs", type=int, default=20)
ap.add_argument("--pilot-n", type=int, default=24)
ap.add_argument("--pilot-largest", type=int, default=3)
ap.add_argument("--pilot-seed", type=int, default=1)
ap.add_argument("--control-per-source", type=int, default=10)
ap.add_argument("--control-seed", type=int, default=0)
args = ap.parse_args()

d = pd.read_csv(args.table, low_memory=False)
n0 = len(d)
d = d.dropna(subset=["target_id", "binder", "A_seq", "B_seq", "source"]).copy()
print(f"D1: dropped {n0 - len(d)} rows with missing target, label, sequences or source; {len(d)} left")
d["tokens"] = (d.A_length + d.B_length).astype(int)
big = d.tokens > args.max_tokens
print(f"D2: dropped {int(big.sum())} rows above {args.max_tokens} residues ({int(d[big].binder.sum())} binders)")
d = d[~big].copy()
assert d.binder_id.is_unique


def chain_seqs(path):
    out = {}
    for c in PDBParser(QUIET=True).get_structure("x", path)[0]:
        res = [r for r in c if r.id[0] == " " and "CA" in r]
        out[c.id] = "".join(T31.get(r.get_resname().title(), "X") for r in res)
    return out


def split_target(r):
    """target sequence as a list of chains for the structure predictors that take chains (ESMFold2): the table lists the parts of
    a multi-part target (the pMHC targets: heavy chain, beta-2 microglobulin, peptide) in target_subchain_*_len; in the design files
    they sit in one chain B, in the order of those lengths"""
    lens = [int(x) for x in (r.target_subchain_B_len, r.target_subchain_C_len, r.target_subchain_D_len) if pd.notna(x)]
    if len(lens) < 2:
        return [r.B_seq]
    assert sum(lens) == len(r.B_seq), (r.binder_id, lens, len(r.B_seq))
    out, i = [], 0
    for n in lens:
        out.append(r.B_seq[i:i + n])
        i += n
    return out


rows, problems = [], []
for _, r in d.iterrows():
    path = os.path.join(args.pdb_dir, f"{r.binder_id}.pdb")
    note = ""
    if not os.path.exists(path):
        note = "no file"
        chains = {}
    else:
        chains = chain_seqs(path)
        tchains = [c for c in chains if c != "A"]
        if "A" not in chains:
            note = "no chain A"
        elif chains["A"] != r.A_seq:
            note = "binder sequence differs from the table"
        elif "".join(chains[c] for c in tchains) != r.B_seq:
            note = "target sequence differs from the table"
    tchains = [c for c in chains if c != "A"]
    rows.append(dict(binder_id=r.binder_id, source=r.source, target_id=r.target_id, label=int(bool(r.binder)),
                     A_length=int(r.A_length), B_length=int(r.B_length), tokens=int(r.tokens), pdb=f"{r.binder_id}.pdb",
                     binder_chain="A", target_chains=",".join(tchains), binder_seq=r.A_seq,
                     target_seq="/".join(split_target(r)), file_ok=int(note == ""), note=note,
                     _ipae=r.af2_pae_interaction))
    if note:
        problems.append((r.binder_id, note))
m = pd.DataFrame(rows)
print(f"file check: {int(m.file_ok.sum())} of {len(m)} designs have a file whose sequences equal the table; problems: {len(problems)}")
for p in problems[:10]:
    print("  ", p)
print("target chains in the design files:", m.target_chains.str.count(",").add(1).value_counts().to_dict(),
      "| target chains sent to chain-based predictors:", m.target_seq.str.count("/").add(1).value_counts().to_dict())

# strata: one per source experiment
g = m.groupby("source")
s = pd.DataFrame({"n": g.size(), "binders": g.label.sum(), "share_ipae_lt_cut": g._ipae.apply(lambda x: float((x < args.prefilter_cut).mean()))})
s["eligible"] = (s.binders >= args.min_binders) & (s.n >= args.min_designs)
s["prefiltered"] = s.share_ipae_lt_cut >= args.prefilter_share
m["eligible_stratum"] = m.source.map(s.eligible).astype(int)
m["prefiltered_source"] = m.source.map(s.prefiltered).astype(int)
m["population_fair"] = ((m.eligible_stratum == 1) & (m.prefiltered_source == 0)).astype(int)
print(s.round(2).to_string())
print("eligible strata:", int(s.eligible.sum()), "| designs:", int(s[s.eligible].n.sum()),
      "| P-fair strata:", int((s.eligible & ~s.prefiltered).sum()), "| P-fair designs:", int(s[s.eligible & ~s.prefiltered].n.sum()))

# pilot: one per target, the largest, then random up to pilot-n (labels not used)
rng = random.Random(args.pilot_seed)
ids = sorted(m.binder_id)
pilot = []
for t in sorted(m.target_id.unique()):
    pilot.append(rng.choice(sorted(m[m.target_id == t].binder_id)))
largest =list(m.sort_values(["tokens", "binder_id"], ascending=[False, True]).binder_id)
for b in largest[: args.pilot_largest]:
    if b not in pilot:
        pilot.append(b)
rest = [b for b in ids if b not in set(pilot)]
rng.shuffle(rest)
pilot += rest[: max(0, args.pilot_n - len(pilot))]
m["in_pilot"] = m.binder_id.isin(set(pilot)).astype(int)

# shuffle control: control-per-source random designs per source (labels not used)
rng = random.Random(args.control_seed)
ctrl = []
for src in sorted(m.source.unique()):
    pool = sorted(m[m.source == src].binder_id)
    ctrl += rng.sample(pool, min(args.control_per_source, len(pool)))
m["in_shuffle_control"] = m.binder_id.isin(set(ctrl)).astype(int)
print(f"pilot: {int(m.in_pilot.sum())} designs, targets {m[m.in_pilot == 1].target_id.nunique()}, max tokens {int(m[m.in_pilot == 1].tokens.max())}; "
      f"shuffle control: {int(m.in_shuffle_control.sum())} designs")

m = m.drop(columns=["_ipae"]).sort_values("binder_id")
m.to_csv(args.out, sep="\t", index=False)
print("manifest written:", args.out, "| rows", len(m), "| sha256", hashlib.sha256(open(args.out, "rb").read()).hexdigest())
