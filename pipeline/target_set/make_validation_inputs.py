"""Prepare the validators' inputs for designs written by the design model (target-set plan, S0 validation step).

Usage (python of the RFD4 environment, PYTHONNOUSERSITE=1 and -I):
    python make_validation_inputs.py <s0_manifest.tsv> <runs_dir> <out_dir>

For every row of the S0 manifest whose run folder holds a design file (*_generated.cif) it writes
    <out_dir>/input_pdbs/<id>.pdb   the design as a PDB file: chain A = binder, the target chains with the letters they have in the design file
                                    (protein atoms only, hydrogens removed, written exactly as the design model wrote them)
    <out_dir>/manifest.tsv          the columns that pipeline/benchmark/run_esmfold2.py and run_af2.py read (binder_id, pdb, target_chains,
                                    binder_chain, target_seq ("/" between chains), binder_seq, A_length = binder residues, B_length = target
                                    residues, in_pilot = 1, in_shuffle_control = 0) plus target, variant, seed and the number of residue-number
                                    gaps inside the target chains (the validators fold the residues that are present, in order, as the benchmark did).
Refuses to overwrite files that exist. Reads files only; no network, no GPU.
"""
import csv, os, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
import biotite.structure as struc
import biotite.structure.io.pdb as pdbio
from atomworks.io import parse
from rfproteina.utils.parse_presets import ANNOTATED_CIF

manifest, runs_dir, out_dir = sys.argv[1:4]
pdb_dir = os.path.join(out_dir, "input_pdbs")
os.makedirs(pdb_dir, exist_ok=True)
out_manifest = os.path.join(out_dir, "manifest.tsv")
if os.path.exists(out_manifest):
    sys.exit(f"{out_manifest} exists; not overwriting")
three = dict(ALA="A", ARG="R", ASN="N", ASP="D", CYS="C", GLN="Q", GLU="E", GLY="G", HIS="H", ILE="I", LEU="L", LYS="K", MET="M", PHE="F",
             PRO="P", SER="S", THR="T", TRP="W", TYR="Y", VAL="V")
with open(manifest) as fh:
    rows = list(csv.DictReader(fh, delimiter="\t"))
cols = ["binder_id", "pdb", "target_chains", "binder_chain", "target_seq", "binder_seq", "A_length", "B_length", "in_pilot", "in_shuffle_control",
        "target", "variant", "seed", "target_gap_count"]
out_rows = []
for m in rows:
    run = os.path.basename(m["run_name"])
    cifs = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(runs_dir, run, "out")) for f in fs if f.endswith("_generated.cif")]
    if not cifs:
        print(f"{run}: no design file, skipped")
        continue
    assert len(cifs) == 1, (run, cifs)
    aa = parse(cifs[0], config=ANNOTATED_CIF)["assemblies"]["1"][0]
    aa = aa[aa.element != "H"]
    chains = list(dict.fromkeys(aa.chain_id.tolist()))
    assert chains[0] == "A" or "A" in chains, (run, chains)
    tchains = [c for c in chains if c != "A"]
    seqs, gaps = {}, 0
    for c in ["A"] + tchains:
        ca = aa[(aa.chain_id == c) & (aa.atom_name == "CA")]
        bad = [str(n) for n in ca.res_name if str(n) not in three]
        assert not bad, (run, c, bad[:5])
        seqs[c] = "".join(three[str(n)] for n in ca.res_name)
        if c != "A":
            gaps += int((np.diff(ca.res_id) != 1).sum())
    sub = aa[np.isin(aa.chain_id, ["A"] + tchains)]
    sub = sub[np.concatenate([np.where(sub.chain_id == c)[0] for c in ["A"] + tchains])]  # binder first, then the target chains in file order
    sub.hetero[:] = False
    # the design file's B-factor and occupancy columns do not fit the PDB format; the validators do not use them
    sub.set_annotation("b_factor", np.zeros(sub.array_length(), dtype=float))
    sub.set_annotation("occupancy", np.ones(sub.array_length(), dtype=float))
    assert np.isfinite(sub.coord).all(), run
    name = f"{m['target']}__{m['variant']}__seed{m['seed']}"
    pdb_path = os.path.join(pdb_dir, name + ".pdb")
    if os.path.exists(pdb_path):
        sys.exit(f"{pdb_path} exists; not overwriting")
    f = pdbio.PDBFile()
    f.set_structure(sub)
    f.write(pdb_path)
    out_rows.append(dict(binder_id=name, pdb=name + ".pdb", target_chains=",".join(tchains), binder_chain="A", target_seq="/".join(seqs[c] for c in tchains),
                         binder_seq=seqs["A"], A_length=len(seqs["A"]), B_length=sum(len(seqs[c]) for c in tchains), in_pilot=1, in_shuffle_control=0,
                         target=m["target"], variant=m["variant"], seed=m["seed"], target_gap_count=gaps))
with open(out_manifest, "w") as fh:
    w = csv.DictWriter(fh, cols, delimiter="\t")
    w.writeheader()
    w.writerows(out_rows)
print(len(out_rows), "designs written to", out_dir)
