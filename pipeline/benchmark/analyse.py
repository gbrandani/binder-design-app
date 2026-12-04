"""Analysis of the binder benchmark, as fixed in docs/logbook/2026-12-04_binder-benchmark-plan.md (sections S1-S7 and missing values).

Usage (python of the ESMFold2 client environment; numpy, pandas, scipy, scikit-learn; run with -I and PYTHONNOUSERSITE=1):
    python analyse.py --manifest manifest.tsv --table final_dataset.csv --af2-dir runs/af2_full --esm-dir runs/esmfold2_full \
        --af2-control runs/af2_control --esm-control runs/esmfold2_control --out-dir results_dir
    add --permute-labels 1   to test the code: labels are shuffled within each source, the outputs are marked RANDOM LABELS
    add --boot 100           for a quick run (the plan uses 2000 resamples)

Everything is computed per stratum (= source experiment) and only then averaged (macro average, every stratum counts once).
A score is "higher = more likely a binder": metrics where lower is better are multiplied by -1 (directions fixed in METRICS below).
"""
import argparse, gzip, json, os, subprocess, sys
import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder
import stats, ipsae

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--table", required=True)
ap.add_argument("--af2-dir", default=None)
ap.add_argument("--esm-dir", default=None)
ap.add_argument("--af2-control", default=None)
ap.add_argument("--esm-control", default=None)
ap.add_argument("--out-dir", required=True)
ap.add_argument("--boot", type=int, default=2000)
ap.add_argument("--seed", type=int, default=20261204)
ap.add_argument("--draws", type=int, default=10000)
ap.add_argument("--permute-labels", type=int, default=None, help="test mode: shuffle the labels within each source with this seed")
args = ap.parse_args()
os.makedirs(args.out_dir, exist_ok=True)
LARGE = "Cao et al FGFR2"  # the one stratum with 59% of the designs; every population is also given without it
PRIMARY_OURS = ("ours_af2_i_pae", "ours_esm_i_pae")

# ---------------------------------------------------------------- data
M = pd.read_csv(args.manifest, sep="\t").sort_values("binder_id").reset_index(drop=True)
M["label"] = M.label.astype(bool)
if args.permute_labels is not None:
    rng_p = np.random.default_rng(args.permute_labels)
    for src, ix in M.groupby("source").indices.items():
        M.loc[ix, "label"] = rng_p.permutation(M.label.values[ix])
    print("RANDOM LABELS: labels shuffled within each source (seed %d)" % args.permute_labels)
TABLE = {  # table column: (name, direction, group)
    "af2_pae_interaction": ("tbl_af2ig_ipae", -1, "primary"), "colab_ipae": ("tbl_colab_ipae", -1, "primary"),
    "af3_ipae": ("tbl_af3_ipae", -1, "primary"), "boltz1_ipae": ("tbl_boltz1_ipae", -1, "primary"),
    "af2_plddt_binder": ("tbl_af2ig_plddt_binder", 1, "exploratory"), "RMSD_complex_input_af2": ("tbl_af2ig_rmsd_input", -1, "exploratory"),
    "boltz1_complex_ipde_avg": ("tbl_boltz1_ipde", -1, "exploratory"),
    "input_rosetta_interface_dG": ("base_rosetta_dG", -1, "baseline"), "input_rosetta_interface_sc": ("base_rosetta_sc", 1, "baseline"),
    "A_length": ("base_binder_length", 1, "baseline"),
}
for pre in ("colab", "af3", "boltz1"):
    for c, d in ((f"{pre}_iptm_avg", 1), (f"{pre}_ipSAE_min", 1), (f"{pre}_ipSAE_max", 1), (f"{pre}_pDockQ2_min", 1), (f"{pre}_pDockQ2_max", 1),
                 (f"{pre}_LIS", 1), (f"RMSD_complex_input_{pre}", -1)):
        TABLE[c] = ("tbl_" + c, d, "exploratory")
T = pd.read_csv(args.table, usecols=["binder_id"] + list(TABLE), low_memory=False).drop_duplicates("binder_id").set_index("binder_id")
X = pd.DataFrame(index=M.binder_id)
METRICS = {}  # name -> (direction, group)
for c, (name, d, g) in TABLE.items():
    X[name] = T[c].reindex(X.index).astype(float).values
    METRICS[name] = (d, g)


def load_run(path, prefix, cols, ipsae_variants):
    """results.jsonl of a run -> DataFrame indexed by design; metrics renamed to <prefix>_<name>; ipSAE from the saved PAE matrices"""
    rows = {}
    for line in open(os.path.join(path, "results.jsonl")):
        j = json.loads(line)
        rows[j["design"]] = j
    ok = {k: v for k, v in rows.items() if "error" not in v}
    R = pd.DataFrame.from_dict(ok, orient="index")
    out = pd.DataFrame(index=R.index)
    for src, (name, d, g) in cols.items():
        if src in R:
            out[f"{prefix}_{name}"] = R[src].astype(float)
    ip = {}
    for k, v in ok.items():
        a = np.load(os.path.join(path, "arrays", k + ".npz"))
        if a["pae"].size:
            full = ipsae.ipsae_target_binder(a["pae"].astype(float), int(v["target_len"]))
            ip[k] = {f"{prefix}_{n}": full[n] for n in ipsae_variants}
    out = out.join(pd.DataFrame.from_dict(ip, orient="index"))
    return out, len(rows), len(rows) - len(ok), R


IPS = [f"ipsae_{d}_{m}" for d in ("d0res", "d0chn", "d0dom") for m in ("min", "max")]
AF2_COLS = {"i_pae_A": ("i_pae", -1, "primary"), "i_ptm": ("i_ptm", 1, "exploratory"), "plddt_binder": ("plddt_binder", 1, "exploratory"),
            "ptm": ("ptm", 1, "exploratory"), "rmsd_to_design": ("rmsd", -1, "exploratory")}
ESM_COLS = {"i_pae_A": ("i_pae", -1, "primary"), "iptm": ("iptm", 1, "exploratory"), "plddt_binder": ("plddt_binder", 1, "exploratory"),
            "ptm": ("ptm", 1, "exploratory"), "rmsd_binder_placed": ("rmsd_placed", -1, "exploratory"), "rmsd_binder_fold": ("rmsd_fold", -1, "exploratory")}
runs_info = {}
raw = {}
for tag, path, cols in (("af2", args.af2_dir, AF2_COLS), ("esm", args.esm_dir, ESM_COLS)):
    if not path:
        continue
    df, n_rows, n_err, R = load_run(path, f"ours_{tag}", cols, IPS)
    raw[tag] = R
    runs_info[tag] = dict(designs_in_results=n_rows, errors=n_err)
    for c in df.columns:
        X[c] = df[c].reindex(X.index).astype(float).values
        base = c.replace(f"ours_{tag}_", "")
        d, g = next(((v[1], v[2]) for v in cols.values() if v[0] == base), (1, "exploratory"))
        METRICS[c] = (d, g)
names = list(X.columns)
dirs = np.array([METRICS[n][0] for n in names], float)
S = X.values * dirs  # higher = more likely binder

# derived: combination of the two primary metrics and the complete-case versions of the singles (plan S3)
have_both = all(p in X for p in PRIMARY_OURS)
if have_both:
    ia, ie = names.index(PRIMARY_OURS[0]), names.index(PRIMARY_OURS[1])
    both = ~np.isnan(S[:, ia]) & ~np.isnan(S[:, ie])
    comb = np.full(len(M), np.nan)
    for src, ix in M.groupby("source").indices.items():
        ix = ix[both[ix]]
        if len(ix):
            comb[ix] = (rankdata(S[ix, ia]) + rankdata(S[ix, ie])) / 2 / len(ix)  # within-stratum rank percentile, complete cases
    S = np.column_stack([S, comb, np.where(both, S[:, ia], np.nan), np.where(both, S[:, ie], np.nan)])
    for n in ("derived_rank_mean", "derived_af2_i_pae_cc", "derived_esm_i_pae_cc"):
        names.append(n)
        METRICS[n] = (1, "derived")
names = list(names)
dirs = np.concatenate([dirs, np.ones(len(names) - len(dirs))])  # derived scores are already 'higher = better'
k = len(names)
y_all = M.label.values
src_names = sorted(M.source.unique())
strata = {s: np.where(M.source.values == s)[0] for s in src_names}
elig = {s: bool(M.eligible_stratum.values[strata[s][0]]) for s in src_names}
prefilt = {s: bool(M.prefiltered_source.values[strata[s][0]]) for s in src_names}
target_of = {s: M.target_id.values[strata[s][0]] for s in src_names}
POPS = {"P-fair": [s for s in src_names if elig[s] and not prefilt[s]], "P-all": [s for s in src_names if elig[s]]}
POPS["P-fair_without_FGFR2"] = [s for s in POPS["P-fair"] if s != LARGE]
POPS["P-all_without_FGFR2"] = [s for s in POPS["P-all"] if s != LARGE]
print(f"{len(M)} designs, {len(src_names)} strata, {k} metrics; populations:", {p: len(v) for p, v in POPS.items()}, "| runs:", runs_info, flush=True)
group = {n: METRICS[n][1] for n in names}
shortlist = [n for n in names if group[n] in ("primary", "derived")]  # AP and enrichment bootstrap only for these


def md(df, floatfmt=3):
    df = df.copy()
    cols = [df.index.name or "index"] + list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for i, r in df.iterrows():
        cells = [str(i)] + [("%.*f" % (floatfmt, v) if isinstance(v, (float, np.floating)) and not np.isnan(v) else ("" if isinstance(v, (float, np.floating)) else str(v))) for v in r]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


report = []
mark = "RANDOM LABELS (code test)" if args.permute_labels is not None else "real labels"
report.append(f"# Binder benchmark analysis ({mark})\n")
report.append(f"manifest {args.manifest}; table {args.table}; runs {runs_info}; bootstrap {args.boot}; seed {args.seed}\n")

# ---------------------------------------------------------------- S1 per stratum, bootstrap, macro
rng_master = [np.random.SeedSequence([args.seed, i]) for i in range(len(src_names))]
point = {}   # stratum -> (k,) AUC
boot = {}    # eligible stratum -> (B, k) AUC
idx_boot = {}
for i, s in enumerate(src_names):
    ix = strata[s]
    point[s] = stats.auc_cols(S[ix], y_all[ix])
    if elig[s]:
        idx_boot[s] = stats.boot_indices(len(ix), args.boot, np.random.default_rng(rng_master[i]))
        boot[s] = stats.boot_cols(stats.auc_cols, S[ix], y_all[ix], idx_boot[s])
print("S1 bootstrap done", flush=True)
rows = []
for s in src_names:
    for j, n in enumerate(names):
        rows.append(dict(stratum=s, target=target_of[s], metric=n, auc=point[s][j], n=len(strata[s]), binders=int(y_all[strata[s]].sum()), eligible=elig[s], prefiltered=prefilt[s]))
pd.DataFrame(rows).to_csv(os.path.join(args.out_dir, "per_stratum_auc.tsv"), sep="\t", index=False)
macro_point, macro_boot = {}, {}
for p, ss in POPS.items():
    if not ss:
        continue
    macro_point[p] = stats.macro(np.stack([point[s] for s in ss]))
    macro_boot[p] = stats.macro(np.stack([boot[s] for s in ss]))
    lo, hi = stats.ci(macro_boot[p])
    miss = [int(np.isnan(S[np.concatenate([strata[s] for s in ss]), j]).sum()) for j in range(k)]
    T1 = pd.DataFrame(dict(group=[group[n] for n in names], macro_auc=macro_point[p], ci_lo=lo, ci_hi=hi, strata=len(ss), designs=int(sum(len(strata[s]) for s in ss)), missing=miss), index=names)
    T1.index.name = "metric"
    T1.to_csv(os.path.join(args.out_dir, f"macro_auc_{p}.tsv"), sep="\t")
    report.append(f"\n## S1 macro AUC, population {p} ({len(ss)} strata, {T1.designs.iloc[0]} designs); 95% interval from {args.boot} paired bootstrap resamples\n")
    report.append(md(T1[T1.group.isin(["primary", "derived", "baseline"])]))
    report.append("\n(exploratory metrics: see macro_auc_%s.tsv; %d of them; whatever ranks first there is an exploratory finding)\n" % (p, int((T1.group == "exploratory").sum())))

# primary contrasts
contr = []
for p in ("P-fair", "P-all", "P-fair_without_FGFR2", "P-all_without_FGFR2"):
    if p not in macro_boot:
        continue
    mb, mp = macro_boot[p], macro_point[p]

    def add(label, a, b=None):
        if a not in names or (b is not None and b not in names):
            return
        ja = names.index(a)
        if b is None:
            d_b, d_p = mb[:, ja] - 0.5, mp[ja] - 0.5
        else:
            jb = names.index(b)
            d_b, d_p = mb[:, ja] - mb[:, jb], mp[ja] - mp[jb]
        lo, hi = np.nanpercentile(d_b, [2.5, 97.5])
        contr.append(dict(population=p, contrast=label, difference=d_p, ci_lo=lo, ci_hi=hi, excludes_zero=bool(lo > 0 or hi < 0)))

    add("AF2 interface PAE - ESMFold2-Fast interface PAE (macro AUC)", *PRIMARY_OURS)
    for a in PRIMARY_OURS:
        add(f"{a} - 0.5", a)
    add("combination (rank mean) - AF2 alone (complete cases)", "derived_rank_mean", "derived_af2_i_pae_cc")
    add("combination (rank mean) - ESMFold2-Fast alone (complete cases)", "derived_rank_mean", "derived_esm_i_pae_cc")
C = pd.DataFrame(contr)
if len(C):
    C.to_csv(os.path.join(args.out_dir, "contrasts.tsv"), sep="\t", index=False)
    report.append("\n## Primary contrasts (plan S1 and S3); headline population is P-fair\n")
    C2 = C.set_index("population")
    C2.index.name = "population"
    report.append(md(C2))

# AP and enrichment for the shortlist (bootstrap on the same resamples)
sl = [names.index(n) for n in shortlist]
for fn, label in ((stats.ap_cols, "ap"), (stats.enrichment_cols, "enrichment_top10")):
    pt_s = {s: fn(S[strata[s]][:, sl], y_all[strata[s]]) for s in src_names}
    bt_s = {s: stats.boot_cols(fn, S[strata[s]][:, sl], y_all[strata[s]], idx_boot[s]) for s in src_names if elig[s]}
    out = []
    for p, ss in POPS.items():
        if not ss:
            continue
        mp, mb = stats.macro(np.stack([pt_s[s] for s in ss])), stats.macro(np.stack([bt_s[s] for s in ss]))
        lo, hi = stats.ci(mb)
        for j, n in enumerate(shortlist):
            out.append(dict(population=p, metric=n, value=mp[j], ci_lo=lo[j], ci_hi=hi[j]))
    pd.DataFrame(out).to_csv(os.path.join(args.out_dir, f"macro_{label}.tsv"), sep="\t", index=False)
print("AP/enrichment done", flush=True)

# ---------------------------------------------------------------- S2 thresholds (leave one target out) and the literature threshold
loto = []
for p in ("P-fair", "P-all"):
    ss = POPS[p]
    targets = sorted({target_of[s] for s in ss})
    for n in shortlist:
        j = names.index(n)
        for t in targets:
            tr = [s for s in ss if target_of[s] != t]
            te = [s for s in ss if target_of[s] == t]
            if not tr:
                continue
            th = stats.threshold_at_fpr([S[strata[s], j] for s in tr], [y_all[strata[s]] for s in tr], 0.2)
            ix = np.concatenate([strata[s] for s in te])
            tpr, fpr, n1, n0 = stats.pass_rates(S[ix, j], y_all[ix], th)
            loto.append(dict(population=p, metric=n, held_out_target=t, threshold=th * dirs[j], tpr=tpr, fpr=fpr, binders=n1, non_binders=n0))
    if have_both:  # "both pass" at the two single thresholds (plan S3)
        for t in targets:
            tr = [s for s in ss if target_of[s] != t]
            te = [s for s in ss if target_of[s] == t]
            ths = [stats.threshold_at_fpr([S[strata[s], j] for s in tr], [y_all[strata[s]] for s in tr], 0.2) for j in (ia, ie)]
            ix = np.concatenate([strata[s] for s in te])
            ok = ~np.isnan(S[ix, ia]) & ~np.isnan(S[ix, ie])
            pas = (S[ix, ia] >= ths[0]) & (S[ix, ie] >= ths[1])
            yy = y_all[ix][ok]
            loto.append(dict(population=p, metric="both_pass_af2_esm", held_out_target=t, threshold=np.nan, tpr=float(pas[ok][yy].mean()) if yy.any() else np.nan,
                             fpr=float(pas[ok][~yy].mean()) if (~yy).any() else np.nan, binders=int(yy.sum()), non_binders=int((~yy).sum())))
L = pd.DataFrame(loto)
if len(L):
    L.to_csv(os.path.join(args.out_dir, "loto_thresholds.tsv"), sep="\t", index=False)
    Lm = L.groupby(["population", "metric"]).agg(mean_tpr=("tpr", "mean"), mean_fpr=("fpr", "mean"), targets=("tpr", "size"))
    Lm["lr_plus"] = Lm.mean_tpr / Lm.mean_fpr
    Lm.to_csv(os.path.join(args.out_dir, "loto_summary.tsv"), sep="\t")
    report.append("\n## S2 leave-one-target-out thresholds (20% false-positive rate on the training targets); mean over held-out targets\n")
    report.append(md(Lm.reset_index().set_index("population")))

# literature threshold for interface PAE metrics: pass = interface PAE below 10 A (score >= -10)
lit = []
for n in ("ours_af2_i_pae", "ours_esm_i_pae", "tbl_af2ig_ipae", "tbl_af3_ipae", "tbl_colab_ipae", "tbl_boltz1_ipae"):
    if n not in names:
        continue
    j = names.index(n)
    for p in ("P-fair", "P-all"):
        for s in POPS[p]:
            tpr, fpr, n1, n0 = stats.pass_rates(S[strata[s], j], y_all[strata[s]], -10.0)
            lit.append(dict(population=p, metric=n, stratum=s, tpr=tpr, fpr=fpr, binders=n1, non_binders=n0))
if lit:
    Lt = pd.DataFrame(lit)
    Lt.to_csv(os.path.join(args.out_dir, "threshold_10A_per_stratum.tsv"), sep="\t", index=False)
    Ls = Lt.groupby(["population", "metric"]).agg(mean_tpr=("tpr", "mean"), mean_fpr=("fpr", "mean"), strata=("tpr", "size"))
    Ls["lr_plus"] = Ls.mean_tpr / Ls.mean_fpr
    report.append("\n## Interface PAE below 10 A (the literature threshold), mean over strata\n")
    report.append(md(Ls.reset_index().set_index("population")))

# ---------------------------------------------------------------- S4 picking simulation
sim = []
for p in ("P-fair", "P-all"):
    for s in POPS[p]:
        for n in shortlist:
            j = names.index(n)
            h, r, ph, pr = stats.pick_simulation(S[strata[s], j], y_all[strata[s]], draws=args.draws, rng=np.random.default_rng([args.seed, 7, names.index(n)]))
            sim.append(dict(population=p, stratum=s, metric=n, hits=h, hits_random=r, p_hit=ph, p_hit_random=pr))
if sim:
    Sm = pd.DataFrame(sim)
    Sm.to_csv(os.path.join(args.out_dir, "pick_simulation_per_stratum.tsv"), sep="\t", index=False)
    Ss = Sm.groupby(["population", "metric"]).agg(hits=("hits", "mean"), hits_random=("hits_random", "mean"), p_hit=("p_hit", "mean"), p_hit_random=("p_hit_random", "mean"))
    report.append("\n## S4 design 20, pick the best 5: binders among the 5 picks (mean over strata)\n")
    report.append(md(Ss.reset_index().set_index("population")))

# ---------------------------------------------------------------- S6a reproduction of the table's AF2 values, S6b controls
if "ours_af2_i_pae" in X:
    a, b = X["ours_af2_i_pae"].values, X["tbl_af2ig_ipae"].values
    m = ~np.isnan(a) & ~np.isnan(b)
    rho = pd.Series(a[m]).corr(pd.Series(b[m]), method="spearman")
    rep = pd.DataFrame(dict(n=[int(m.sum())], spearman=[rho], median_abs_difference_A=[float(np.median(np.abs(a[m] - b[m])))]))
    rep.to_csv(os.path.join(args.out_dir, "af2_reproduction.tsv"), sep="\t", index=False)
    report.append("\n## S6a our AF2 interface PAE against the dataset's AF2 interface PAE\n")
    report.append(md(rep.set_index("n")))
ctrl = []
for tag, path, cols in (("af2", args.af2_control, AF2_COLS), ("esm", args.esm_control, ESM_COLS)):
    if not path or not os.path.exists(os.path.join(path, "results.jsonl")):
        continue
    df, n_rows, n_err, _ = load_run(path, f"ours_{tag}", cols, IPS)
    for c in [c for c in df.columns if c.endswith("_i_pae") or c.endswith("_iptm") or c.endswith("_i_ptm") or "ipsae_d0res_min" in c]:
        if c not in names:
            continue
        j = names.index(c)
        d = dirs[j]
        real = X[c].reindex(df.index).values
        shuf = df[c].values
        for p in ("P-fair", "P-all"):
            th = stats.threshold_at_fpr([S[strata[s], j] for s in POPS[p]], [y_all[strata[s]] for s in POPS[p]], 0.2)
            ctrl.append(dict(metric=c, population=p, n=int(len(df)), median_real=float(np.nanmedian(real)), median_shuffled=float(np.nanmedian(shuf)),
                             threshold_20pct_fpr=th * d, pass_rate_real_same_designs=float((real * d >= th)[~np.isnan(real)].mean()), pass_rate_shuffled=float((shuf * d >= th)[~np.isnan(shuf)].mean())))
if ctrl:
    Cn = pd.DataFrame(ctrl)
    Cn.to_csv(os.path.join(args.out_dir, "shuffle_control.tsv"), sep="\t", index=False)
    report.append("\n## S6b shuffled-sequence control: pass rates at the 20%-false-positive threshold of each population\n")
    report.append(md(Cn.set_index("metric")))

# ---------------------------------------------------------------- missing values: failed = worst
sens = []
for n in PRIMARY_OURS + ("derived_rank_mean",):
    if n not in names:
        continue
    j = names.index(n)
    col = S[:, j].copy()
    col[np.isnan(col)] = np.nanmin(col) - 1.0
    for p in ("P-fair", "P-all"):
        aucs = [stats.auc_cols(col[strata[s]], y_all[strata[s]])[0] for s in POPS[p]]
        sens.append(dict(metric=n, population=p, macro_auc_failed_as_worst=float(np.nanmean(aucs)), macro_auc_failed_dropped=float(macro_point[p][j]),
                         failed=int(np.isnan(S[:, j]).sum())))
if sens:
    pd.DataFrame(sens).to_csv(os.path.join(args.out_dir, "missing_sensitivity.tsv"), sep="\t", index=False)

# ---------------------------------------------------------------- config and report
try:
    commit = subprocess.run(["git", "-C", os.path.dirname(os.path.abspath(__file__)), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
except Exception:
    commit = ""
json.dump(dict(args=vars(args), code_commit=commit, label_mode=mark, runs=runs_info, populations={p: v for p, v in POPS.items()}, metrics={n: dict(direction=METRICS[n][0], group=METRICS[n][1]) for n in names}),
          open(os.path.join(args.out_dir, "config.json"), "w"), indent=1)
open(os.path.join(args.out_dir, "report.md"), "w").write("\n".join(report) + "\n")
print("written", args.out_dir)
