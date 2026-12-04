"""ipSAE from a PAE matrix (Dunbrack's definition; reference script https://github.com/DunbrackLab/IPSAE, MIT licence).

Written from the formulas of the reference script ipsae.py (version 4, read 2026-12-04) and checked against it, see the logbook.
For an ordered pair of residue sets (A, B), PAE[i, j] = error of residue j when the structure is aligned on residue i:
  valid[i, j] = PAE[i, j] < cutoff                       (i in A, j in B)
  ipSAE_A->B  = max over i in A of ( mean over valid j of 1 / (1 + (PAE[i, j] / d0)^2) ),  0 for an i without a valid j
with d0 = 1.24 (L - 15)^(1/3) - 1.8, at least 1, and L chosen in three ways:
  d0chn  L = number of residues of A and B together;
  d0dom  L = residues of A with at least one valid j, plus the residues of B with at least one valid i;
  d0res  L = for each i, the number of valid j (the reference floors L at 26 here).
Here A and B are blocks: all the target residues (one or several chains) against the binder.
"""
import numpy as np


def calc_d0(L):
    """d0 for a single L (reference calc_d0): 1.24 (L - 15)^(1/3) - 1.8 for L > 27, else 1; never below 1"""
    L = float(L)
    return max(1.0, 1.24 * (L - 15.0) ** (1.0 / 3.0) - 1.8) if L > 27 else 1.0


def calc_d0_array(L):
    """d0 for an array of L (reference calc_d0_array): L is floored at 26 first"""
    L = np.maximum(26.0, np.asarray(L, float))
    return np.maximum(1.0, 1.24 * np.cbrt(L - 15.0) - 1.8)


def ipsae_directed(pae, a, b, cutoff=10.0):
    """ipSAE a->b for index arrays a, b (rows = aligned residues a, columns = scored residues b); returns dict d0res, d0chn, d0dom"""
    p = np.asarray(pae, float)[np.ix_(a, b)]
    valid = p < cutoff
    out = {}
    n_valid = valid.sum(1)
    d0res = calc_d0_array(n_valid)
    for name, d0 in (("d0res", d0res[:, None]),
                     ("d0chn", calc_d0(len(a) + len(b))),
                     ("d0dom", calc_d0(int((n_valid > 0).sum()) + int((valid.sum(0) > 0).sum())))):
        ptm = 1.0 / (1.0 + (p / d0) ** 2)
        by_res = np.where(n_valid > 0, (ptm * valid).sum(1) / np.maximum(n_valid, 1), 0.0)
        out[name] = float(by_res.max()) if len(by_res) else 0.0
    return out


def ipsae_target_binder(pae, n_target, cutoff=10.0):
    """target tokens first (0..n_target-1), binder tokens after; returns the directed values and their min, max and mean"""
    n = np.asarray(pae).shape[0]
    t, b = np.arange(n_target), np.arange(n_target, n)
    tb, bt = ipsae_directed(pae, t, b, cutoff), ipsae_directed(pae, b, t, cutoff)
    out = {}
    for k in tb:
        out[f"ipsae_{k}_tb"], out[f"ipsae_{k}_bt"] = tb[k], bt[k]
        out[f"ipsae_{k}_min"], out[f"ipsae_{k}_max"], out[f"ipsae_{k}_avg"] = min(tb[k], bt[k]), max(tb[k], bt[k]), (tb[k] + bt[k]) / 2
    return out
