#!/usr/bin/env python3
"""Median and 10th to 90th percentile of the ESMFold2-Fast numbers of the reference designs, for every design counted once and for every target.

Input: values_per_design.tsv of the reference run (results/2026-12-benchmark-reference/descriptive_real/), one line per design with its group
(binder, non_binder, shuffled), its source experiment and its target. Output (same folder): summary_all_designs.tsv and summary_per_target.tsv.
Standard library only. The percentile rule is the linear interpolation of numpy's default (statistics.quantiles, method "inclusive").

  python3 -I pipeline/benchmark/summary_by_target.py [folder]            # write the two tables of numbers (tsv)
  python3 -I pipeline/benchmark/summary_by_target.py --markdown          # print the two tables as they stand on the Learn page (chapter reference-data)

tests/test_learn_reference.py checks that the chapter contains exactly the printed tables.
"""
import csv
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FOLDER = Path(next((a for a in sys.argv[1:] if not a.startswith("--")), REPO / "results" / "2026-12-benchmark-reference" / "descriptive_real"))
NAMES = {"EGFR": "EGFR", "FGFR2": "FGFR2", "IL10Ra": "IL10Ra", "IL2Ra": "IL2Ra", "IL7Ra": "IL7Ra", "InsulinR": "insulin receptor", "LTK": "LTK", "Mdm2": "Mdm2",
         "Pdl1": "PD-L1", "SARS_CoV2_RBD": "SARS-CoV-2 RBD", "TrkA": "TrkA", "VirB8": "VirB8", "pMHC_NY1": "pMHC NY-ESO", "pMHC_SILSY1": "pMHC SILSY",
         "sntx": "short-chain \u03b1-neurotoxin"}
FEW_BINDERS = 6   # a target with fewer binders is marked with a dagger
DAGGER = "\u2020"
METRICS = ["ipae_mean", "iptm", "plddt_binder", "ipsae_d0res", "binder_fold_rmsd", "binder_placement_rmsd"]
GROUPS = ["binder", "non_binder"]


def summary(values):
    """n, median, 10th and 90th percentile of a list of numbers (None for a missing value is dropped before)."""
    v = sorted(values)
    if not v:
        return dict(n=0, median="", p10="", p90="")
    if len(v) == 1:
        return dict(n=1, median=v[0], p10=v[0], p90=v[0])
    q = statistics.quantiles(v, n=10, method="inclusive")  # nine cut points: 10th ... 90th percentile
    return dict(n=len(v), median=statistics.median(v), p10=q[0], p90=q[8])


def num(x):
    try:
        return float(x)
    except ValueError:
        return None  # empty field: the predictor gave no value for this design


def main():
    rows = [r for r in read_tsv("values_per_design.tsv") if r["group"] in GROUPS]
    assert len(rows) == 3611, len(rows)

    def write(name, key_fields, keyed):
        with open(FOLDER / name, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(key_fields + ["group", "metric", "n_designs", "n_values", "median", "p10", "p90"])
            for key, members in keyed:
                for g in GROUPS:
                    sel = [r for r in members if r["group"] == g]
                    for m in METRICS:
                        s = summary([x for x in (num(r[m]) for r in sel) if x is not None])
                        fmt = lambda x: f"{x:.4f}" if isinstance(x, float) else x
                        w.writerow(list(key) + [g, m, len(sel), s["n"], fmt(s["median"]), fmt(s["p10"]), fmt(s["p90"])])

    write("summary_all_designs.tsv", ["population"], [(("all 3,611 designs, each counted once",), rows)])
    targets = sorted({r["target_id"] for r in rows})
    write("summary_per_target.tsv", ["target"], [((t,), [r for r in rows if r["target_id"] == t]) for t in targets])
    print("wrote", FOLDER / "summary_all_designs.tsv", "and", FOLDER / "summary_per_target.tsv", "|", len(targets), "targets")


def read_tsv(name):
    with open(FOLDER / name, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def per_target_table():
    """The per-target table of the Learn page (markdown): medians of binders / non-binders, from summary_per_target.tsv."""
    T = {}
    for r in read_tsv("summary_per_target.tsv"):
        T.setdefault(r["target"], {})[(r["group"], r["metric"])] = r
    med = lambda t, g, m, d: f"{float(T[t][(g, m)]['median']):.{d}f}"
    out = ["| Target | Binders / non-binders | Mean interface PAE, \u00c5 (binders / non-binders) | ipTM (binders / non-binders) | Binder pLDDT (binders / non-binders) |",
           "| --- | --- | --- | --- | --- |"]
    for t in sorted(T, key=lambda k: NAMES[k].lower()):
        nb, nn = int(T[t][("binder", "ipae_mean")]["n_designs"]), int(T[t][("non_binder", "ipae_mean")]["n_designs"])
        out.append(f"| {NAMES[t]}{DAGGER if nb < FEW_BINDERS else ''} | {nb:,} / {nn:,} | {med(t, 'binder', 'ipae_mean', 1)} / {med(t, 'non_binder', 'ipae_mean', 1)} | "
                   f"{med(t, 'binder', 'iptm', 2)} / {med(t, 'non_binder', 'iptm', 2)} | {med(t, 'binder', 'plddt_binder', 2)} / {med(t, 'non_binder', 'plddt_binder', 2)} |")
    return "\n".join(out)


def pooled_table():
    """The table of all designs pooled (markdown), from summary_all_designs.tsv."""
    A = {(r["group"], r["metric"]): r for r in read_tsv("summary_all_designs.tsv")}
    shown = [("ipae_mean", "Mean interface PAE (\u00c5)", 1), ("iptm", "ipTM", 3), ("ipsae_d0res", "ipSAE (d0res)", 3), ("plddt_binder", "Binder pLDDT", 3),
             ("binder_fold_rmsd", "Binder fold RMSD (\u00c5)", 2), ("binder_placement_rmsd", "Binder placement RMSD (\u00c5)", 2)]
    cell = lambda g, m, d: f"{float(A[(g, m)]['median']):.{d}f} ({float(A[(g, m)]['p10']):.{d}f} to {float(A[(g, m)]['p90']):.{d}f})"
    return "\n".join(["| Metric | Binders | Non-binders |", "| --- | --- | --- |"] + [f"| {lab} | {cell('binder', m, d)} | {cell('non_binder', m, d)} |" for m, lab, d in shown])


if __name__ == "__main__":
    if "--markdown" in sys.argv[1:]:
        print(per_target_table(), pooled_table(), sep="\n\n")
    else:
        main()
