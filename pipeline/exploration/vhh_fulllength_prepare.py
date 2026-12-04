"""Full-length target sequences for the RFD4 nanobody designs (follows vhh_af2_runs.sh; run 2026-12-04).

The RFD4 nanobody example crops its two targets (MZB1 from PDB 7AAH chain A, PMVK from 3CH4 chain B) to a patch of residues; the
residue numbers of the cropped target in the design files are positions in the entity sequence of the PDB entry (SEQRES index, 1-based).
This script checks that for every residue (number and residue type) and writes, per design, the full-length entity sequence and the
0-based positions of the design's target residues in it:  {design name: {"target_sequence": ..., "indices": [...]}}.

Usage: python vhh_fulllength_prepare.py <folder with 7AAH.cif.gz and 3CH4.cif.gz> <folder with the design inference_samples> <out.json>
(python with biopython, e.g. the ESMFold2 client environment)
"""
import glob, gzip, io, json, os, sys
from Bio.Data.IUPACData import protein_letters_3to1 as t31
from Bio.PDB import MMCIFParser
from Bio.PDB.MMCIF2Dict import MMCIF2Dict

pdbdir, samples, out = sys.argv[1:4]
full = {}
for pdb in ("7AAH", "3CH4"):
    d = MMCIF2Dict(io.StringIO(gzip.open(os.path.join(pdbdir, f"{pdb}.cif.gz"), "rt").read()))
    s = d["_entity_poly.pdbx_seq_one_letter_code_can"]
    full[pdb] = "".join(s if isinstance(s, str) else s[0]).replace("\n", "")
res = {}
for path in sorted(glob.glob(os.path.join(samples, "*", "*_generated.cif"))):
    name = os.path.basename(path).replace(".cif", "")
    pdb = "7AAH" if "7AAH" in name else "3CH4"
    chain = MMCIFParser(QUIET=True).get_structure("d", path)[0]["A"]
    idx = []
    for r in chain:
        n = r.id[0] == " " and r.id[1]
        assert n and r.id[2] == " ", (name, r.id)
        assert t31[r.get_resname().title()] == full[pdb][n - 1], (name, n, r.get_resname(), full[pdb][n - 1])
        idx.append(n - 1)
    res[name] = {"target_pdb": pdb, "target_sequence": full[pdb], "indices": idx}
    print(f"{name}: {pdb} full length {len(full[pdb])}, design target residues {len(idx)}, all match by number and type")
json.dump(res, open(out, "w"), indent=1)
