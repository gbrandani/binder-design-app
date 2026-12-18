#!/usr/bin/env python3
"""Tables and figures from results/designs.tsv (written by summarise_survey.py): how the designs of a survey depend on target, condition and validator. Continuous numbers only.

    /home/brandani/anaconda3/envs/esm-env/bin/python -I analyse_survey.py --results RUN/results [--site-features site_features.tsv]

Writes into --results: report_tables.md (per condition: median of each metric over targets; per target: lit and the other conditions, paired by seed), validators.png (ESMFold2 against AF2: iPAE and
placement RMSD, one point per design), conditions.png (per metric, the paired difference to 'lit' of each condition, one point per target = median over the seeds of the target).
No threshold, no verdict, no ranking of targets (targets are listed in the order of the queue).
"""
import argparse, csv, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("--results", required=True)
ap.add_argument("--site-features", default=None)
a = ap.parse_args()
d = pd.read_csv(os.path.join(a.results, "designs.tsv"), sep="\t")
d = d[d.target.notna()]
num = [c for c in d.columns if c.startswith(("esm_", "af2_"))]
d[num] = d[num].apply(pd.to_numeric, errors="coerce")
KEY = ["esm_ipae_mean", "esm_binder_placement_rmsd", "esm_epitope_recovery", "esm_plddt_binder", "af2_i_pae_A", "af2_binder_placed", "af2_epitope_recovery", "af2_binder_fold"]
KEY = [k for k in KEY if k in d.columns]
conds = ["lit", "nohot", "decoy5", "wide", "decoy", "auto", "rfd4bench", "lit_pilot"]
order = list(dict.fromkeys(d.sort_values("job").target))   # queue order = job order
out = ["# Survey tables (generated; continuous numbers, no verdicts)", "", f"{len(d)} designs, {d.target.nunique()} targets. Median over designs of each group.", ""]
out += ["## Per condition (median over all designs of the condition)", "", "| condition | designs | targets | " + " | ".join(KEY) + " |", "|---|---|---|" + "---|" * len(KEY)]
for c in conds:
    g = d[d.condition == c]
    if len(g):
        out.append(f"| {c} | {len(g)} | {g.target.nunique()} | " + " | ".join(f"{g[k].median():.2f}" for k in KEY) + " |")
out += ["", "## Per target (median over the seeds of each condition)", ""]
for k in ("esm_ipae_mean", "esm_binder_placement_rmsd", "af2_i_pae_A", "af2_binder_placed"):
    if k not in d.columns:
        continue
    out += [f"### {k}", "", "| target | " + " | ".join(c for c in conds if (d.condition == c).any()) + " |", "|---|" + "---|" * sum((d.condition == c).any() for c in conds)]
    for t in order:
        row = [f"{d[(d.target == t) & (d.condition == c)][k].median():.1f}" if len(d[(d.target == t) & (d.condition == c)][k].dropna()) else "" for c in conds if (d.condition == c).any()]
        out.append(f"| {t} | " + " | ".join(row) + " |")
    out.append("")
open(os.path.join(a.results, "report_tables.md"), "w").write("\n".join(out) + "\n")
# validators agreement
v = d.dropna(subset=["esm_ipae_mean", "af2_i_pae_A"])
if len(v) > 3:
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.5))
    ax[0].scatter(v.esm_ipae_mean, v.af2_i_pae_A, s=12, alpha=.6, color="#2a6fb0"); ax[0].set_xlabel("ESMFold2 interface PAE (A)"); ax[0].set_ylabel("AF2 interface PAE (A)")
    w = d.dropna(subset=["esm_binder_placement_rmsd", "af2_binder_placed"])
    ax[1].scatter(w.esm_binder_placement_rmsd.clip(upper=50), w.af2_binder_placed.clip(upper=50), s=12, alpha=.6, color="#2a6fb0"); ax[1].set_xlabel("ESMFold2 binder placement RMSD (A, capped at 50)"); ax[1].set_ylabel("AF2 binder placement RMSD (A, capped at 50)")
    for x in ax:
        x.spines[["top", "right"]].set_visible(False)
    r = v[["esm_ipae_mean", "af2_i_pae_A"]].corr(method="spearman").iloc[0, 1]
    ax[0].set_title(f"{len(v)} designs, Spearman rho = {r:.2f}", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(a.results, "validators.png"), dpi=130); plt.close(fig)
# paired differences to lit per target (median over seeds)
rows = []
for t in order:
    base = d[(d.target == t) & (d.condition == "lit")].set_index("seed")
    for c in conds[1:]:
        g = d[(d.target == t) & (d.condition == c)].set_index("seed")
        if len(base) and len(g):
            for k in KEY:
                x = (g[k] - base[k]).dropna()
                if len(x):
                    rows.append((t, c, k, float(x.median())))
if rows:
    p = pd.DataFrame(rows, columns=["target", "condition", "metric", "delta"])
    ks = [k for k in KEY if (p.metric == k).any()]
    fig, axs = plt.subplots(1, len(ks), figsize=(2.6 * len(ks), 4), sharey=True)
    axs = np.atleast_1d(axs)
    cs = [c for c in conds[1:] if (p.condition == c).any()]
    for ax, k in zip(axs, ks):
        for i, c in enumerate(cs):
            y = p[(p.metric == k) & (p.condition == c)].delta
            ax.scatter(np.full(len(y), i) + np.random.default_rng(0).uniform(-.12, .12, len(y)), y, s=14, alpha=.7, color="#2a6fb0")
            ax.hlines(y.median(), i - .25, i + .25, color="#333", lw=1.5)
        ax.axhline(0, color="#bbb", lw=.8); ax.set_xticks(range(len(cs))); ax.set_xticklabels(cs, rotation=60, fontsize=8); ax.set_title(k.replace("_", " "), fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("condition minus lit (median over seeds), one point per target")
    fig.tight_layout(); fig.savefig(os.path.join(a.results, "conditions.png"), dpi=130); plt.close(fig)
    p.to_csv(os.path.join(a.results, "condition_minus_lit.tsv"), sep="\t", index=False)
print("written to", a.results)
