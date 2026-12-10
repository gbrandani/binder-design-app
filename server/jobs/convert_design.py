"""From the design model's output file to what the rest of the job runner reads (python of the RFD4 environment, PYTHONNOUSERSITE=1 and -I).

Usage:
    python convert_design.py <generated.cif> <out_design.pdb> <out_design_info.json> [--no-hotspots]

Writes
  <out_design.pdb>        the design as a PDB file: chain A = binder first, then the target chains in the order of the design file; protein atoms only, no
                          hydrogens, coordinates exactly as the model wrote them (B-factor and occupancy columns reset: the design file's values do not fit the PDB format)
  <out_design_info.json>  binder sequence, target chain sequences (chain ids as in the design file: the model names the binder A and the target chains
                          B, C, ... in the order of the contig), the hotspot atoms as the model recorded them in its output, and four numbers of the DESIGN
                          alone: hotspot_atoms_total, hotspot_atoms_within_4p5_designed, design_contact_target_atoms, design_min_distance.

The code of the first part is that of pipeline/target_set/make_validation_inputs.py and of the second part that of pipeline/target_set/summarise_s0.py,
kept in the same order and with the same rounding; server/tools/check_runner_equals_demo.py checks that for the 28 designs of the S0 pilot the outputs
are identical to the files of the demo data. With --no-hotspots the job gave no hotspot: the model's hotspot annotation is not read and the two hotspot
numbers are null (what the annotation holds when nothing was asked has not been tested).
"""
import json, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
import biotite.structure.io.pdb as pdbio
from atomworks.io import parse
from rfproteina.utils.parse_presets import ANNOTATED_CIF
from rfproteina.conditions import C_HOT

THREE = dict(ALA="A", ARG="R", ASN="N", ASP="D", CYS="C", GLN="Q", GLU="E", GLY="G", HIS="H", ILE="I", LEU="L", LYS="K", MET="M", PHE="F",
             PRO="P", SER="S", THR="T", TRP="W", TYR="Y", VAL="V")


def convert(cif_path, pdb_path, hotspots_given=True):
    aa0 = parse(cif_path, config=ANNOTATED_CIF)["assemblies"]["1"][0]
    aa = aa0[aa0.element != "H"]
    chains = list(dict.fromkeys(aa.chain_id.tolist()))
    if "A" not in chains or len(chains) < 2:
        raise ValueError(f"the design file has chains {chains}; expected the binder A and at least one target chain")
    tchains = [c for c in chains if c != "A"]
    seqs = {}
    for c in ["A"] + tchains:
        ca = aa[(aa.chain_id == c) & (aa.atom_name == "CA")]
        bad = [str(n) for n in ca.res_name if str(n) not in THREE]
        if bad:
            raise ValueError(f"chain {c} of the design has residues that are not standard amino acids: {bad[:5]}")
        seqs[c] = "".join(THREE[str(n)] for n in ca.res_name)
    sub = aa[np.isin(aa.chain_id, ["A"] + tchains)]
    sub = sub[np.concatenate([np.where(sub.chain_id == c)[0] for c in ["A"] + tchains])]  # binder first, then the target chains in file order
    sub.hetero[:] = False
    sub.set_annotation("b_factor", np.zeros(sub.array_length(), dtype=float))
    sub.set_annotation("occupancy", np.ones(sub.array_length(), dtype=float))
    if not np.isfinite(sub.coord).all():
        raise ValueError("the design file has non-finite coordinates")
    f = pdbio.PDBFile()
    f.set_structure(sub)
    f.write(pdb_path)

    # design-side numbers (summarise_s0.py): from the design file alone, no predictor
    binder = aa0[aa0.chain_id == "A"]
    tgt = aa0[np.isin(aa0.chain_id, tchains) & (aa0.element != "H")]
    bh = binder[binder.element != "H"]
    D = np.linalg.norm(tgt.coord[:, None] - bh.coord[None], axis=-1)
    info = dict(binder_sequence=seqs["A"], target_chains={c: seqs[c] for c in tchains},
                design_contact_target_atoms=int((D.min(1) <= 4.5).sum()), design_min_distance=round(float(D.min()), 2),
                hotspots=[], hotspot_atoms_total=None, hotspot_atoms_within_4p5_designed=None)
    if hotspots_given:
        hot = np.asarray(C_HOT.annotation(aa0, default="generate")).astype(bool) & np.isin(aa0.chain_id, tchains)
        hd = np.linalg.norm(aa0.coord[hot][:, None] - bh.coord[None], axis=-1).min(1) if hot.any() else np.array([])
        info["hotspot_atoms_total"] = int(hot.sum())
        info["hotspot_atoms_within_4p5_designed"] = int((hd <= 4.5).sum())
        by = {}
        h = aa0[hot & (aa0.element != "H")]
        for c, r, n, a in zip(h.chain_id, h.res_id, h.res_name, h.atom_name):
            by.setdefault((str(c), int(r), str(n)), []).append(str(a))
        info["hotspots"] = [dict(chain=k[0], res_id=k[1], res_name=k[2], atoms=v) for k, v in sorted(by.items())]
    return info


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cif, pdb, out = args
    info = convert(cif, pdb, hotspots_given="--no-hotspots" not in sys.argv)
    with open(out, "w") as fh:
        json.dump(info, fh, indent=1)
        fh.write("\n")
    print(f"binder {len(info['binder_sequence'])} residues; target chains {', '.join(f'{c} {len(s)}' for c, s in info['target_chains'].items())}; "
          f"hotspot atoms {info['hotspot_atoms_total']} ({info['hotspot_atoms_within_4p5_designed']} within 4.5 A); contacts {info['design_contact_target_atoms']} target atoms")
