"""Checks of stats.py and ipsae.py on synthetic data (run: python test_stats.py). No benchmark data is used."""
import math
import numpy as np
from scipy.stats import norm
from sklearn.metrics import roc_auc_score, average_precision_score
import stats, ipsae

rng = np.random.default_rng(1)

# AUC: equals sklearn on data with ties and NaN; planted shift d gives Phi(d / sqrt 2); permuted labels give 0.5
S = np.round(rng.normal(size=(300, 4)), 1)
y = rng.random(300) < 0.2
S[rng.random(300) < 0.05, 1] = np.nan
got = stats.auc_cols(S, y)
for j in range(4):
    m = ~np.isnan(S[:, j])
    assert abs(got[j] - roc_auc_score(y[m], S[m, j])) < 1e-12, j
d = 1.0
n = 40000
y = rng.random(n) < 0.3
x = rng.normal(size=n) + d * y
assert abs(stats.auc_cols(x, y)[0] - norm.cdf(d / math.sqrt(2))) < 0.01
assert abs(stats.auc_cols(x, rng.permutation(y))[0] - 0.5) < 0.01
assert np.isnan(stats.auc_cols(x[:5], np.zeros(5, bool))[0])

# AP equals sklearn; enrichment of a perfect score is 1 / base rate for top fraction <= base rate
y = rng.random(200) < 0.1
x = rng.normal(size=200)
assert abs(stats.ap_cols(x, y)[0] - average_precision_score(y, x)) < 1e-12
assert abs(stats.enrichment_cols(y.astype(float) + 1e-3 * rng.random(200), y, 0.05)[0] - 1 / y.mean()) < 1e-9

# threshold at a false-positive rate: one stratum, then two strata of unequal size (each counts equally)
x0 = rng.normal(size=5000)
t = stats.threshold_at_fpr([x0], [np.zeros(5000, bool)], 0.2)
assert abs((x0 >= t).mean() - 0.2) < 0.002
a, b = rng.normal(size=1000), rng.normal(loc=3, size=9000)
t = stats.threshold_at_fpr([a, b], [np.zeros(1000, bool), np.zeros(9000, bool)], 0.2)
assert abs(((a >= t).mean() + (b >= t).mean()) / 2 - 0.2) < 0.01
tpr, fpr, n1, n0 = stats.pass_rates(np.array([1., 2, 3, 4, np.nan]), np.array([0, 0, 1, 1, 1], bool), 2.5)
assert (tpr, fpr, n1, n0) == (1.0, 0.0, 2, 2)

# pick simulation: a score equal to the label picks every binder available; random picks match 5 x base rate and the hypergeometric P(hit)
y = rng.random(400) < 0.1
hits, rand, p_hit, p_rand = stats.pick_simulation(y.astype(float) + 1e-6 * rng.random(400), y, draws=4000, rng=np.random.default_rng(2))
assert abs(rand - 5 * y.mean()) < 0.05 and hits > rand and p_hit > p_rand
exp_p = 1 - np.mean([math.comb(20 - k, 5) / math.comb(20, 5) if 20 - k >= 5 else 0 for k in np.random.default_rng(3).hypergeometric(int(y.sum()), len(y) - int(y.sum()), 20, 20000)])
assert abs(p_rand - exp_p) < 0.02, (p_rand, exp_p)
h2, r2, _, _ = stats.pick_simulation(rng.normal(size=400), y, draws=4000, rng=np.random.default_rng(4))
assert abs(h2 - r2) < 0.06  # an uninformative score is no better than random picks


# ipSAE: independent loop implementation of the reference formulas
def ref_ipsae(pae, a, b, cutoff):
    def d0f(L):
        L = float(L)
        return max(1.0, 1.24 * (L - 15) ** (1 / 3) - 1.8) if L > 27 else 1.0
    def d0a(L):
        return max(1.0, 1.24 * (max(26.0, L) - 15) ** (1 / 3) - 1.8)
    res = {}
    valid = {i: [j for j in b if pae[i][j] < cutoff] for i in a}
    n0dom = sum(1 for i in a if valid[i]) + len({j for i in a for j in valid[i]})
    for name, d0 in (("d0chn", d0f(len(a) + len(b))), ("d0dom", d0f(n0dom)), ("d0res", None)):
        best = 0.0
        for i in a:
            if valid[i]:
                dd = d0a(len(valid[i])) if d0 is None else d0
                best = max(best, sum(1 / (1 + (pae[i][j] / dd) ** 2) for j in valid[i]) / len(valid[i]))
        res[name] = best
    return res


for trial in range(5):
    nt, nb = int(rng.integers(30, 120)), int(rng.integers(30, 90))
    P = rng.uniform(0, 31, size=(nt + nb, nt + nb))
    P[:nt, nt:] *= rng.uniform(0.1, 1)  # some low-error cross-chain entries
    got = ipsae.ipsae_directed(P, np.arange(nt), np.arange(nt, nt + nb), 10.0)
    ref = ref_ipsae(P, list(range(nt)), list(range(nt, nt + nb)), 10.0)
    for k in ref:
        assert abs(got[k] - ref[k]) < 1e-9, (trial, k, got[k], ref[k])
assert abs(ipsae.ipsae_directed(np.zeros((100, 100)), np.arange(50), np.arange(50, 100))["d0chn"] - 1.0) < 1e-12
assert ipsae.ipsae_directed(np.full((100, 100), 30.0), np.arange(50), np.arange(50, 100))["d0res"] == 0.0
full = ipsae.ipsae_target_binder(np.random.default_rng(5).uniform(0, 31, (80, 80)), 50)
assert full["ipsae_d0res_min"] <= full["ipsae_d0res_avg"] <= full["ipsae_d0res_max"]
# calibration of the macro-average bootstrap interval: uninformative scores in strata of realistic sizes; the 95% interval of the
# macro AUC must contain 0.5 in about 95% of the replicates, and with a planted effect the interval must contain the true macro AUC
sizes, rates = [105, 139, 66, 132, 250, 77, 99, 99], [0.03, 0.05, 0.09, 0.09, 0.09, 0.09, 0.09, 0.09]


def one_replicate(rng, shift, B=150):
    ss, ys, bt = [], [], []
    for n, r in zip(sizes, rates):
        y = rng.random(n) < r
        y[:3] = True  # at least a few binders per stratum, as in the eligible strata
        ss.append((rng.normal(size=n) + shift * y)[:, None]), ys.append(y)
        bt.append(stats.boot_cols(stats.auc_cols, ss[-1], y, stats.boot_indices(n, B, rng)))
    point = stats.macro(np.stack([stats.auc_cols(s, y) for s, y in zip(ss, ys)]))[0]
    lo, hi = stats.ci(stats.macro(np.stack(bt)))
    return point, lo[0], hi[0]


for shift in (0.0, 1.0):
    truth = norm.cdf(shift / math.sqrt(2))
    rng2 = np.random.default_rng(10)
    res = [one_replicate(rng2, shift) for _ in range(120)]
    cover = np.mean([lo <= truth <= hi for _, lo, hi in res])
    assert cover >= 0.89, (shift, cover)  # nominal 0.95; 120 replicates give a Monte Carlo error of about 0.02
    print(f"calibration, shift {shift}: the 95% interval contained the true macro AUC {truth:.3f} in {100 * cover:.0f}% of 120 replicates")
print("all checks passed")
