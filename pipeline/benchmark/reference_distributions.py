"""Reference distributions of the ESMFold2-Fast metrics for experimentally tested binders, non-binders and shuffled-sequence controls.

This is a DESCRIPTIVE companion to analyse.py (deviation 20 of docs/logbook/2026-12-04_binder-benchmark-plan.md); it ranks nothing, applies no
threshold and does not test anything. It produces the tables from which the app's optional reference overlay (docs/app-design.md section 7)
is drawn. The metric names are those of the app (server/metrics.json) and are computed as pipeline/target_set/failure_profile.py computes them.

Usage (python of the ESMFold2 client environment; numpy and pandas; run with -I and PYTHONNOUSERSITE=1):
    python reference_distributions.py --manifest manifest.tsv --esm-dir runs/esmfold2_full --esm-control runs/esmfold2_control --out-dir DIR
    add --permute-labels SEED   to test the code: labels are shuffled within each source, every output is marked RANDOM LABELS

Groups (all from ESMFold2-Fast, one prediction per design, sequences only, no template, no MSA):
  binder      designs with an experimental binder label (label 1) in the 13 eligible strata (a stratum = a source experiment)
  non_binder  designs tested and found not to bind (label 0), same strata
  shuffled    the 200 control designs whose binder sequence was shuffled (same composition, fixed seed); labels play no role
  unshuffled  the same 200 designs with their real sequence (the paired comparison for 'shuffled'; labels mixed)
Populations: each stratum alone; all_eligible (13 strata, pooled over designs); without_FGFR2 (12; 'Cao et al FGFR2' holds most binders);
and equal_stratum_weight (the 13 strata, each design weighted by 1 / the number of designs of its group in its stratum, so that every stratum
counts once in each group); equal_stratum_weight_not_prefiltered is the same for the 7 strata whose designs were not pre-filtered by AF2 before
ordering (the plan's headline population P-fair; added after the first real-label run, see the logbook entry). WHY: with scrambled labels the pooled binder and non-binder distributions still differ, because strata differ in
their share of binders and in their typical values (found by the code test, logbook 2026-12-09_benchmark-reference). A pooled comparison of
groups therefore mixes the effect of the label with the effect of the stratum; the within-stratum and equal-weight versions do not.
Percentiles: the weighted version of the Hazen definition (the value at cumulative position (sum of weights up to it - half its weight) / total weight,
interpolated linearly); with equal weights it equals numpy.percentile(method="hazen"). The same function is used everywhere.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder
import ipsae  # noqa: E402

LARGE = "Cao et al FGFR2"
# app metric id -> (where it comes from)
METRICS = ["plddt_binder", "binder_fold_rmsd", "binder_placement_rmsd", "target_rmsd", "ipae_mean", "ipae_min_pair",
           "ipsae_d0res", "ipsae_d0chn", "ipsae_d0dom", "iptm", "ptm", "binder_length"]
FROM_RESULTS = {"plddt_binder": "plddt_binder", "binder_fold_rmsd": "rmsd_binder_fold", "binder_placement_rmsd": "rmsd_binder_placed",
                "target_rmsd": "rmsd_target", "iptm": "iptm", "ptm": "ptm"}
QUANTILES = [("p10", 10), ("p25", 25), ("median", 50), ("p75", 75), ("p90", 90)]


def summarise(values, weights=None):
    """n (non-missing), missing, n_eff (effective number of designs, (sum w)^2 / sum w^2), weighted mean, sd (reliability weights; n-1 when equal),
    min, p10, p25, median, p75, p90, max. Missing values (NaN or None) are left out together with their weights."""
    v = np.array(values, dtype=float)
    w = np.ones(len(v)) if weights is None else np.asarray(weights, float)
    keep = ~np.isnan(v)
    out = {"n": int(keep.sum()), "missing": int(len(v) - keep.sum())}
    v, w = v[keep], w[keep]
    if len(v) == 0:
        return {**out, "n_eff": 0.0, **{k: np.nan for k in ("mean", "sd", "min", "p10", "p25", "median", "p75", "p90", "max")}}
    order = np.argsort(v, kind="stable")
    v, w = v[order], w[order]
    tot = w.sum()
    out["n_eff"] = float(tot ** 2 / (w ** 2).sum())
    mean = float((w * v).sum() / tot)
    out["mean"] = mean
    denom = tot - (w ** 2).sum() / tot
    out["sd"] = float(np.sqrt((w * (v - mean) ** 2).sum() / denom)) if len(v) > 1 and denom > 0 else np.nan
    out["min"] = float(v[0])
    pos = (np.cumsum(w) - 0.5 * w) / tot
    for name, q in QUANTILES:
        out[name] = float(np.interp(q / 100.0, pos, v))
    out["max"] = float(v[-1])
    return out


def stratum_group_weights(df):
    """weight of each design = 1 / (number of designs with the same label in the same source), so that each stratum counts once in each group"""
    n = df.groupby(["source", "label"])["label"].transform("size")
    return (1.0 / n).values


def permute_within_source(labels, sources, seed):
    """labels shuffled inside each source (the number of binders per source is kept)"""
    lab = np.asarray(labels).copy()
    rng = np.random.default_rng(seed)
    for src in pd.unique(sources):
        ix = np.where(np.asarray(sources) == src)[0]
        lab[ix] = rng.permutation(lab[ix])
    return lab


def equal_weight_gap(df, metric):
    """median of the binders minus median of the non-binders, equal weight per stratum (see stratum_group_weights)"""
    w = stratum_group_weights(df)
    lab = df.label.values.astype(bool)
    return summarise(df[metric].values[lab], w[lab])["median"] - summarise(df[metric].values[~lab], w[~lab])["median"]


def gap_noise_band(df, metrics, n_perm=200, seed=20261209):
    """For each metric: the observed equal-weight median gap and the spread of the same gap when the labels are shuffled within each stratum
    n_perm times. The band says how large a gap arises from chance alone with these strata and these numbers of binders; it is a measure of
    noise, not a significance test, and it says nothing about whether a gap of any size matters."""
    rng_seeds = np.random.SeedSequence(seed).generate_state(n_perm)
    rows = []
    null = {m: [] for m in metrics}
    for sd in rng_seeds:
        e = df.assign(label=permute_within_source(df.label.values, df.source.values, int(sd)))
        for m in metrics:
            null[m].append(equal_weight_gap(e, m))
    for m in metrics:
        v = np.array(null[m], float)
        rows.append({"metric": m, "observed_gap": equal_weight_gap(df, m), "noise_mean": float(np.nanmean(v)), "noise_sd": float(np.nanstd(v, ddof=1)),
                     "noise_2.5%": float(np.nanpercentile(v, 2.5)), "noise_97.5%": float(np.nanpercentile(v, 97.5)), "permutations": n_perm})
    return pd.DataFrame(rows)


def load_metrics(run_dir, manifest):
    """one row per design of a run: the app's ESMFold2 metrics. PAE-based ones are recomputed from the saved matrix, as failure_profile.py does."""
    rows = {}
    for line in open(os.path.join(run_dir, "results.jsonl")):
        j = json.loads(line)
        rows[j["design"]] = j
    out = {}
    for name, r in rows.items():
        if "error" in r:
            continue
        nt = int(r["target_len"])
        pae = np.load(os.path.join(run_dir, "arrays", name + ".npz"))["pae"].astype(float)
        cross = np.concatenate([pae[:nt, nt:].ravel(), pae[nt:, :nt].ravel()])
        ip = ipsae.ipsae_target_binder(pae, nt)
        m = {app: r.get(src) for app, src in FROM_RESULTS.items()}
        m["ipae_mean"] = float((pae[:nt, nt:].mean() + pae[nt:, :nt].mean()) / 2)
        m["ipae_min_pair"] = float(cross.min())
        for k in ("d0res", "d0chn", "d0dom"):
            m[f"ipsae_{k}"] = float(ip[f"ipsae_{k}_min"])  # the smaller of the two directions, as in the app
        m["binder_length"] = int(r["binder_len"])
        m["_i_pae_A_reported"] = r.get("i_pae_A")
        out[name] = m
    df = pd.DataFrame.from_dict(out, orient="index")
    df.index.name = "design"
    return df, len(rows), len(rows) - len(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--esm-dir", required=True)
    ap.add_argument("--esm-control", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--permute-labels", type=int, default=None)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    M = pd.read_csv(args.manifest, sep="\t").sort_values("binder_id").reset_index(drop=True)
    M["label"] = M.label.astype(bool)
    mark = "real labels"
    if args.permute_labels is not None:
        M["label"] = permute_within_source(M.label.values, M.source.values, args.permute_labels)
        mark = "RANDOM LABELS (code test, seed %d)" % args.permute_labels
    M = M.set_index("binder_id")

    real, n_rows, n_err = load_metrics(args.esm_dir, M)
    ctrl, c_rows, c_err = load_metrics(args.esm_control, M)
    # consistency checks of the data (stop if one fails)
    assert set(real.index) <= set(M.index) and set(ctrl.index) <= set(M.index)
    assert M.loc[ctrl.index, "in_shuffle_control"].astype(int).eq(1).all(), "a control design is not marked in_shuffle_control in the manifest"
    assert (real["binder_length"] == M.loc[real.index, "A_length"]).all(), "binder length of the run differs from the manifest"
    diff = (real["ipae_mean"] - real["_i_pae_A_reported"]).abs().max()
    assert diff < 0.01, f"interface PAE recomputed from the matrix differs from the runner's value by {diff}"

    real = real.join(M[["source", "target_id", "label", "eligible_stratum", "prefiltered_source"]])
    ctrl = ctrl.join(M[["source", "target_id", "label", "eligible_stratum", "prefiltered_source"]])
    elig = real[real.eligible_stratum.astype(int) == 1]
    groups_pop = {"all_eligible": elig, "without_FGFR2": elig[elig.source != LARGE]}

    rows, per = [], []
    for pop, df in groups_pop.items():
        for gname, sub in (("binder", df[df.label]), ("non_binder", df[~df.label])):
            for m in METRICS:
                rows.append({"population": pop, "group": gname, "metric": m, "strata": int(sub.source.nunique()), **summarise(sub[m])})
    notpre = elig[elig.prefiltered_source.astype(int) == 0]
    eq_pops = {"equal_stratum_weight": elig, "equal_stratum_weight_not_prefiltered": notpre}
    for pop, df in eq_pops.items():
        for gname, flag in (("binder", True), ("non_binder", False)):
            sub = df[df.label == flag]
            w = stratum_group_weights(df)[(df.label == flag).values]
            for m in METRICS:
                rows.append({"population": pop, "group": gname, "metric": m, "strata": int(sub.source.nunique()), **summarise(sub[m], w)})
    for gname, sub in (("shuffled", ctrl), ("unshuffled", real.loc[ctrl.index])):
        for m in METRICS:
            rows.append({"population": "control_200", "group": gname, "metric": m, "strata": int(sub.source.nunique()), **summarise(sub[m])})
    for src, sub in elig.groupby("source"):
        for gname, s2 in (("binder", sub[sub.label]), ("non_binder", sub[~sub.label])):
            for m in METRICS:
                per.append({"stratum": src, "target": sub.target_id.iloc[0], "group": gname, "metric": m, **summarise(s2[m])})
    pd.DataFrame(rows).to_csv(os.path.join(args.out_dir, "summary_pooled.tsv"), sep="\t", index=False, float_format="%.4f")
    pd.DataFrame(per).to_csv(os.path.join(args.out_dir, "summary_per_stratum.tsv"), sep="\t", index=False, float_format="%.4f")

    # within each stratum: median of the binders minus median of the non-binders, and how many strata go each way
    ws = []
    for pop, df in (("13_eligible_strata", elig), ("7_not_prefiltered_strata", notpre)):
        for m in METRICS:
            d = []
            for src, sub in df.groupby("source"):
                d.append(float(sub.loc[sub.label, m].astype(float).median() - sub.loc[~sub.label, m].astype(float).median()))
            d = np.array(d)
            ws.append({"population": pop, "metric": m, "strata": len(d), "median_over_strata_of_(binder_median_minus_non_binder_median)": float(np.median(d)),
                       "strata_binders_higher": int((d > 0).sum()), "strata_binders_lower": int((d < 0).sum()), "strata_equal": int((d == 0).sum())})
    pd.DataFrame(ws).to_csv(os.path.join(args.out_dir, "within_stratum_shift.tsv"), sep="\t", index=False, float_format="%.4f")

    bands = []
    for pop, df in eq_pops.items():
        bands.append(gap_noise_band(df, METRICS).assign(population=pop))
    pd.concat(bands)[["population", "metric", "observed_gap", "noise_mean", "noise_sd", "noise_2.5%", "noise_97.5%", "permutations"]].to_csv(
        os.path.join(args.out_dir, "equal_weight_gap_with_noise_band.tsv"), sep="\t", index=False, float_format="%.4f")

    # paired comparison on the 200 control designs: value with the shuffled sequence minus value with the real sequence
    pr = []
    both = ctrl.index.intersection(real.index)
    for m in METRICS:
        d = (ctrl.loc[both, m] - real.loc[both, m]).astype(float)
        pr.append({"metric": m, "n_pairs": int(d.notna().sum()), "median_real": float(real.loc[both, m].median()), "median_shuffled": float(ctrl.loc[both, m].median()),
                   "median_difference_shuffled_minus_real": float(d.median()), "fraction_shuffled_lower": float((d < 0).mean()), "fraction_shuffled_higher": float((d > 0).mean())})
    pd.DataFrame(pr).to_csv(os.path.join(args.out_dir, "shuffled_vs_same_designs.tsv"), sep="\t", index=False, float_format="%.4f")

    vals = pd.concat([real.assign(group=np.where(real.label, "binder", "non_binder")), ctrl.assign(group="shuffled")])
    vals[["group", "source", "target_id", "eligible_stratum", "prefiltered_source"] + METRICS].to_csv(os.path.join(args.out_dir, "values_per_design.tsv"), sep="\t", float_format="%.4f")

    cfg = {"mode": mark, "args": vars(args), "runs": {"real": {"rows": n_rows, "errors": n_err}, "control": {"rows": c_rows, "errors": c_err}},
           "designs": {"eligible": int(len(elig)), "binders": int(elig.label.sum()), "non_binders": int((~elig.label).sum()), "strata": int(elig.source.nunique()),
                       "control": int(len(ctrl))},
           "models_in_results": sorted(set(json.loads(l)["model"] for l in open(os.path.join(args.esm_dir, "results.jsonl")))),
           "interface_pae_check_max_abs_difference": float(diff)}
    json.dump(cfg, open(os.path.join(args.out_dir, "config.json"), "w"), indent=1)
    print(mark, json.dumps(cfg["designs"]), "models:", cfg["models_in_results"], "| max |ipae recomputed - reported| = %.5f" % diff)


if __name__ == "__main__":
    main()
