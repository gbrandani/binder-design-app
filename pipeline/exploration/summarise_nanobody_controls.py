"""Build the two summary tables of the 2026-12-04 control tests from the saved JSON files (run with any python 3; kept as run).

Usage: python summarise_nanobody_controls.py <results folder, e.g. results/2026-12-nanobody-tests>
Reads  <folder>/esmfold2/*.json and <folder>/controls_diag/*.json ; writes <folder>/esmfold2_summary.tsv and <folder>/controls_af2_diag_summary.tsv
"""
import json, os, sys
R = sys.argv[1]
def jl(p): return json.load(open(os.path.join(R, p)))
NA = ""
# ---- ESMFold2
rows = []
sets = [("native", ["native_AB", "native_AC"]), ("pdl1", ["pdl1"]), ("vhh", ["vhh"])]
for label, names in sets:
    cmp = {}
    cf = {"native": "compare_esmfold2_native.json", "pdl1": "compare_esmfold2_pdl1.json", "vhh": "compare_esmfold2_vhh.json"}[label]
    for r in jl("esmfold2/" + cf): cmp[r["entry"]] = r
    for n in names:
        main = {r["design"]: r for r in jl(f"esmfold2/esmfold2_{n}_main.json")["results"]}
        shuf = {r["design"]: r for r in jl(f"esmfold2/esmfold2_{n}_shuffle.json")["results"]}
        for d, m in main.items():
            c = cmp.get(d, {}); s = shuf.get(d, {})
            rows.append([label, d, m["binder_len"], m["target_len"], m.get("plddt_binder"), m.get("ptm"), m.get("iptm"), m.get("i_pae_A"),
                         s.get("iptm"), s.get("i_pae_A"), c.get("target_rmsd"), c.get("binder_fold"), c.get("binder_placed"), c.get("fnat"), c.get("n_contacts")])
hdr = ["set", "entry", "binder_len", "target_len", "plddt_binder", "ptm", "iptm", "i_pae_A", "shuffled_iptm", "shuffled_i_pae_A",
       "target_rmsd_A", "binder_fold_rmsd_A", "binder_placed_rmsd_A", "fnat", "n_ref_contacts"]
with open(os.path.join(R, "esmfold2_summary.tsv"), "w") as f:
    f.write("\t".join(hdr) + "\n")
    for r in rows: f.write("\t".join(NA if x is None else str(x) for x in r) + "\n")
# ---- AF2 diagnostics
rows = []
for mode in ("ptm_main", "multimer_main", "multimer_noguess"):
    cmp = {r["entry"]: r for r in jl(f"controls_diag/compare_af2_{mode}.json")}
    for g in ("AB", "AC"):
        for x in jl(f"controls_diag/af2_native_{g}_{mode}.json"):
            e = x["design"].replace(".cif", ""); c = cmp[e]
            rows.append([mode, e, x["binder_len"], x["target_len"], x["plddt"], x["i_pae_A"], c["target_rmsd"], c["binder_fold"], c["binder_placed"], c["fnat"], c["n_contacts"]])
hdr = ["condition", "entry", "binder_len", "target_len", "plddt_binder", "i_pae_A", "target_rmsd_A", "binder_fold_rmsd_A", "binder_placed_rmsd_A", "fnat", "n_ref_contacts"]
with open(os.path.join(R, "controls_af2_diag_summary.tsv"), "w") as f:
    f.write("\t".join(hdr) + "\n")
    for r in rows: f.write("\t".join(str(x) for x in r) + "\n")
print("written")
