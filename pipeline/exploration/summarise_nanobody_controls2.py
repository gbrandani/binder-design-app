"""Table of the second ESMFold2 series (run 2026-12-04): esmfold2_series2_summary.tsv from <results folder>/esmfold2_series2/*.json (kept as run).
Usage: python summarise_nanobody_controls2.py <results folder, e.g. results/2026-12-nanobody-tests>
Series: vhhcrop_fast / vhhfull_fast (nanobody designs, cropped / full-length target, fast model, with shuffled control), native_std / vhhfull_std (non-fast model).
fnat etc. as defined in compare_structures.py. The native_std comparison for the 8 native complexes is in compare_esmfold2_native_std_main.json."""
import json, os, sys
R = os.path.join(sys.argv[1], "esmfold2_series2")
J = lambda n: json.load(open(os.path.join(R, n)))
rows = []
def add(series, results, cmp, shuf=None):
    for d, m in results.items():
        c = cmp.get(d, {}); s = (shuf or {}).get(d, {})
        rows.append([series, d, m["binder_len"], m["target_len"], m["plddt_binder"], m["ptm"], m["iptm"], m["i_pae_A"], s.get("iptm", ""), s.get("i_pae_A", ""),
                     c.get("target_rmsd", ""), c.get("binder_fold", ""), c.get("binder_placed", ""), c.get("fnat", ""), c.get("n_contacts", "")])
res = lambda n: {r["design"]: r for r in J(n)["results"]}
cmpd = lambda n: {r["entry"]: r for r in J(n)}
for v in ("vhhcrop_fast", "vhhfull_fast"):
    add(v, res(f"esmfold2_{v}_main.json"), cmpd(f"compare_esmfold2_{v}_main.json"), res(f"esmfold2_{v}_shuffle.json"))
nat = {}; nat.update(res("esmfold2_native_AB_std_main.json")); nat.update(res("esmfold2_native_AC_std_main.json"))
add("native_std", nat, cmpd("compare_esmfold2_native_std_main.json"))
add("vhhfull_std", res("esmfold2_vhhfull_std_main.json"), cmpd("compare_esmfold2_vhhfull_std_main.json"))
hdr = ["series", "entry", "binder_len", "target_len", "plddt_binder", "ptm", "iptm", "i_pae_A", "shuffled_iptm", "shuffled_i_pae_A", "target_rmsd_A", "binder_fold_rmsd_A", "binder_placed_rmsd_A", "fnat", "n_ref_contacts"]
with open(os.path.join(sys.argv[1], "esmfold2_series2_summary.tsv"), "w") as f:
    f.write("\t".join(hdr) + "\n")
    for r in rows: f.write("\t".join(str(x) for x in r) + "\n")
print(len(rows), "rows written")
