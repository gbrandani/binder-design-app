"""Markdown tables from the failure-profile table of failure_profile.py (descriptive only; no threshold, no test).

Usage (python 3 with numpy; -I):
    python summarise_profile.py <profile.tsv>

Prints (1) one row per design with the main columns of both predictors, (2) per target and variant the median and the range of the main
columns, (3) the rank correlation (Spearman, computed here from ranks) between the two predictors over all designs for the interface PAE,
the ipTM and the binder pLDDT, and (4) in how many designs each predictor has the lower mean interface PAE.
"""
import csv, sys
import numpy as np

rows = list(csv.DictReader(open(sys.argv[1]), delimiter="\t"))
f = lambda r, k: float(r[k]) if r.get(k, "") not in ("", None) else np.nan
MAIN = [("binder_len", "len"), ("esm_plddt_binder", "E pLDDT"), ("af2_plddt_binder", "A pLDDT"), ("esm_binder_fold", "E fold"), ("af2_binder_fold", "A fold"),
        ("esm_binder_placed", "E placed"), ("af2_binder_placed", "A placed"), ("esm_target_rmsd", "E tgt"), ("af2_target_rmsd", "A tgt"),
        ("esm_ipae_mean", "E iPAE"), ("af2_ipae_mean", "A iPAE"), ("esm_ipae_min_pair", "E iPAEmin"), ("af2_ipae_min_pair", "A iPAEmin"),
        ("esm_iptm", "E ipTM"), ("af2_iptm", "A ipTM"), ("esm_ipsae_d0res_min", "E ipSAE"), ("af2_ipsae_d0res_min", "A ipSAE"),
        ("esm_epitope_recovery", "E epi"), ("af2_epitope_recovery", "A epi")]
print("E = ESMFold2-Fast, A = AF2 initial guess. pLDDT 0-1; fold, placed, tgt, iPAE, iPAEmin in Angstrom; ipSAE and ipTM 0-1; epi = epitope recovery 0-1.\n")
print("| design | " + " | ".join(h for _, h in MAIN) + " |")
print("|" + "---|" * (len(MAIN) + 1))
for r in rows:
    print(f"| {r['design']} | " + " | ".join("" if np.isnan(f(r, k)) else (f"{f(r, k):.0f}" if k == "binder_len" else f"{f(r, k):.2f}" if abs(f(r, k)) < 10 else f"{f(r, k):.1f}") for k, _ in MAIN) + " |")
print("\nPer target and variant: median [min-max]\n")
print("| target | variant | n | " + " | ".join(h for k, h in MAIN if k != "binder_len") + " |")
print("|" + "---|" * (len(MAIN) + 2))
groups = {}
for r in rows:
    groups.setdefault((r["target"], r["variant"]), []).append(r)
for (t, v), rs in groups.items():
    cells = []
    for k, h in MAIN:
        if k == "binder_len":
            continue
        x = np.array([f(r, k) for r in rs])
        x = x[~np.isnan(x)]
        cells.append("" if len(x) == 0 else f"{np.median(x):.2f} [{x.min():.2f}-{x.max():.2f}]")
    print(f"| {t} | {v} | {len(rs)} | " + " | ".join(cells) + " |")


def ranks(x):
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    for u in np.unique(x):  # average ranks for ties
        m = x == u
        r[m] = r[m].mean()
    return r


print("\nAgreement of the two predictors over all designs with both results\n")
for k, name in (("ipae_mean", "mean interface PAE"), ("iptm", "ipTM"), ("plddt_binder", "binder pLDDT"), ("binder_placed", "binder placement RMSD")):
    a = np.array([f(r, "esm_" + k) for r in rows])
    b = np.array([f(r, "af2_" + k) for r in rows])
    ok = ~np.isnan(a) & ~np.isnan(b)
    if ok.sum() > 2:
        rho = np.corrcoef(ranks(a[ok]), ranks(b[ok]))[0, 1]
        print(f"- {name}: Spearman rho = {rho:.2f} (n = {ok.sum()})")
a = np.array([f(r, "esm_ipae_mean") for r in rows])
b = np.array([f(r, "af2_ipae_mean") for r in rows])
ok = ~np.isnan(a) & ~np.isnan(b)
print(f"- mean interface PAE lower in ESMFold2 than in AF2 in {(a[ok] < b[ok]).sum()} of {ok.sum()} designs")
