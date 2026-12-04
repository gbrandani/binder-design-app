"""Statistics of the binder benchmark (plain functions on arrays; see docs/logbook/2026-12-04_binder-benchmark-plan.md).

Convention everywhere: a score is "higher = more likely a binder". The caller multiplies metrics where lower is better by -1.
Labels y are boolean. Scores may contain NaN (a design a predictor failed on); NaN designs are dropped per metric.
"""
import numpy as np
from scipy.stats import rankdata
from sklearn.metrics import average_precision_score


def auc_cols(S, y):
    """ROC AUC (ties count 1/2) of every column of S (n x k) against y; NaN where a column has no positives or no negatives."""
    S = np.asarray(S, float)
    if S.ndim == 1:
        S = S[:, None]
    y = np.asarray(y, bool)
    out = np.full(S.shape[1], np.nan)
    nan = np.isnan(S)
    ok = ~nan.any(0)
    n1 = int(y.sum())
    n0 = len(y) - n1
    if ok.any() and n1 > 0 and n0 > 0:
        r = rankdata(S[:, ok], axis=0)
        out[ok] = (r[y].sum(0) - n1 * (n1 + 1) / 2) / (n1 * n0)
    for j in np.where(~ok)[0]:
        m = ~nan[:, j]
        yy = y[m]
        a1 = int(yy.sum())
        a0 = len(yy) - a1
        if a1 > 0 and a0 > 0:
            r = rankdata(S[m, j])
            out[j] = (r[yy].sum() - a1 * (a1 + 1) / 2) / (a1 * a0)
    return out


def ap_cols(S, y):
    """average precision of every column (NaN designs dropped per column)"""
    S = np.asarray(S, float)
    if S.ndim == 1:
        S = S[:, None]
    y = np.asarray(y, bool)
    out = np.full(S.shape[1], np.nan)
    for j in range(S.shape[1]):
        m = ~np.isnan(S[:, j])
        if m.sum() and y[m].any() and (~y[m]).any():
            out[j] = average_precision_score(y[m], S[m, j])
    return out


def enrichment_cols(S, y, frac=0.1):
    """hit rate among the top `frac` of each column divided by the base rate (NaN designs dropped per column)"""
    S = np.asarray(S, float)
    if S.ndim == 1:
        S = S[:, None]
    y = np.asarray(y, bool)
    out = np.full(S.shape[1], np.nan)
    for j in range(S.shape[1]):
        m = ~np.isnan(S[:, j])
        yy, ss = y[m], S[m, j]
        if len(yy) and yy.any():
            k = max(1, int(np.ceil(frac * len(yy))))
            top = np.argsort(-ss, kind="stable")[:k]
            out[j] = yy[top].mean() / yy.mean()
    return out


def boot_indices(n, B, rng):
    """B bootstrap resamples (with replacement) of n designs; the same indices are used for every metric so that differences are paired"""
    return rng.integers(0, n, size=(B, n))


def boot_cols(fn, S, y, idx):
    """fn (auc_cols, ap_cols ...) on every resample: array (B, k)"""
    return np.stack([fn(S[i], y[i]) for i in idx])


def macro(values):
    """mean over strata (axis 0) ignoring NaN; values: (n_strata, ...)"""
    with np.errstate(all="ignore"):
        return np.nanmean(values, axis=0)


def ci(boot, level=0.95):
    a = (1 - level) / 2
    return np.nanpercentile(boot, [100 * a, 100 * (1 - a)], axis=0)


def threshold_at_fpr(scores, labels, fpr=0.2):
    """pass = score >= t. t is chosen so that the fraction of non-binders that pass is `fpr`, every stratum counting equally
    (scores, labels: lists with one array per stratum). NaN scores are ignored."""
    s_all, w_all = [], []
    for s, y in zip(scores, labels):
        s, y = np.asarray(s, float), np.asarray(y, bool)
        m = ~np.isnan(s) & ~y
        if m.sum():
            s_all.append(s[m])
            w_all.append(np.full(m.sum(), 1.0 / m.sum()))
    if not s_all:
        return float("nan")
    s_all, w_all = np.concatenate(s_all), np.concatenate(w_all)
    w_all = w_all / w_all.sum()
    order = np.argsort(-s_all, kind="stable")
    cw = np.cumsum(w_all[order])
    j = min(int(np.searchsorted(cw, fpr - 1e-12)), len(cw) - 1)
    return float(s_all[order][j])


def pass_rates(scores, y, t):
    """(true-positive rate, false-positive rate, n binders, n non-binders) of the rule score >= t; NaN designs dropped"""
    s, y = np.asarray(scores, float), np.asarray(y, bool)
    m = ~np.isnan(s)
    s, y = s[m], y[m]
    if np.isnan(t):
        return np.nan, np.nan, int(y.sum()), int((~y).sum())
    p = s >= t
    n1, n0 = int(y.sum()), int((~y).sum())
    return (float(p[y].mean()) if n1 else np.nan), (float(p[~y].mean()) if n0 else np.nan), n1, n0


def pick_simulation(scores, y, n_pool=20, n_pick=5, draws=10000, rng=None):
    """draw n_pool designs at random from the stratum, take the n_pick best by score, count binders.
    returns (mean hits of the metric, mean hits of random picks, P(at least one hit) of the metric, same for random picks)"""
    rng = rng or np.random.default_rng(0)
    s, y = np.asarray(scores, float), np.asarray(y, bool)
    m = ~np.isnan(s)
    s, y = s[m], y[m]
    n = len(s)
    if n < n_pool:
        return (np.nan,) * 4
    pool = np.argpartition(rng.random((draws, n)), n_pool - 1, axis=1)[:, :n_pool]
    ps, py = s[pool], y[pool]
    top = np.argpartition(-ps, n_pick - 1, axis=1)[:, :n_pick]
    hits = np.take_along_axis(py, top, axis=1).sum(1)
    rand = py.mean(1) * n_pick  # expected hits of n_pick random picks from this pool
    k = py.sum(1)  # binders in each pool; P(no hit among n_pick random picks) is hypergeometric
    p_rand = 1 - np.prod([np.maximum(0, n_pool - k - i) / (n_pool - i) for i in range(n_pick)], axis=0)
    return float(hits.mean()), float(rand.mean()), float((hits > 0).mean()), float(p_rand.mean())
