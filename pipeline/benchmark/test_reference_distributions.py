"""Tests of the pure parts of reference_distributions.py.  Run: python -I pipeline/benchmark/test_reference_distributions.py  (numpy and pandas)"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference_distributions as rd  # noqa: E402


class Summarise(unittest.TestCase):
    def test_known_values(self):
        s = rd.summarise(list(range(1, 101)))
        self.assertEqual(s["n"], 100)
        self.assertEqual(s["missing"], 0)
        self.assertAlmostEqual(s["mean"], 50.5)
        self.assertAlmostEqual(s["median"], 50.5)
        self.assertAlmostEqual(s["p10"], 10.5)   # Hazen: the (n q + 0.5)-th value
        self.assertAlmostEqual(s["p90"], 90.5)
        self.assertAlmostEqual(s["n_eff"], 100.0)
        self.assertAlmostEqual(s["sd"], 29.011491975882016)
        self.assertEqual((s["min"], s["max"]), (1.0, 100.0))

    def test_equal_weights_match_numpy_hazen(self):
        x = np.random.default_rng(3).normal(size=57)
        s = rd.summarise(x)
        for k, q in rd.QUANTILES:
            self.assertAlmostEqual(s[k], float(np.percentile(x, q, method="hazen")))
        self.assertAlmostEqual(s["sd"], float(x.std(ddof=1)))

    def test_weights_move_the_median(self):
        # two values, the larger one weighted 3 times: the weighted median lies between, closer to the larger
        s = rd.summarise([0.0, 10.0], [1.0, 3.0])
        self.assertAlmostEqual(s["mean"], 7.5)
        self.assertAlmostEqual(s["median"], 10.0 * (0.5 - 0.125) / (0.625 - 0.125))  # positions 0.125 and 0.625
        self.assertAlmostEqual(s["n_eff"], 16 / 10)

    def test_missing_values_are_counted_and_left_out(self):
        s = rd.summarise([1.0, np.nan, 3.0, None])
        self.assertEqual((s["n"], s["missing"]), (2, 2))
        self.assertAlmostEqual(s["mean"], 2.0)

    def test_empty_and_single(self):
        self.assertEqual(rd.summarise([np.nan])["n"], 0)
        self.assertTrue(np.isnan(rd.summarise([np.nan])["median"]))
        one = rd.summarise([5.0])
        self.assertEqual(one["median"], 5.0)
        self.assertTrue(np.isnan(one["sd"]))


class Weights(unittest.TestCase):
    def test_each_stratum_counts_once_per_group(self):
        import pandas as pd
        df = pd.DataFrame({"source": ["a"] * 4 + ["b"] * 2, "label": [True, False, False, False, True, False]})
        w = rd.stratum_group_weights(df)
        for lab in (True, False):
            for src in ("a", "b"):
                self.assertAlmostEqual(w[((df.source == src) & (df.label == lab)).values].sum(), 1.0)


class NoiseBand(unittest.TestCase):
    def frame(self, shift):
        import pandas as pd
        rng = np.random.default_rng(5)
        rows = []
        for s in range(5):
            for i in range(60):
                lab = i < 10  # 10 binders, 50 non-binders in every stratum
                base = 3.0 * s + rng.normal()          # strata differ a lot from each other
                rows.append({"source": f"s{s}", "label": lab, "x": base + (shift if lab else 0.0), "y": base + rng.normal() * 0.1})
        return pd.DataFrame(rows)

    def test_real_difference_is_outside_the_band_and_none_is_inside(self):
        df = self.frame(shift=4.0)
        r = rd.gap_noise_band(df, ["x", "y"], n_perm=100, seed=1).set_index("metric")
        self.assertGreater(r.loc["x", "observed_gap"], r.loc["x", "noise_97.5%"])
        self.assertTrue(r.loc["y", "noise_2.5%"] <= r.loc["y", "observed_gap"] <= r.loc["y", "noise_97.5%"] or abs(r.loc["y", "observed_gap"]) < 0.5)
        self.assertLess(abs(r.loc["x", "noise_mean"]), 1.0)

    def test_pooling_would_mislead_and_equal_weight_does_not(self):
        import pandas as pd
        # three strata of different level (0, 5, 10); the share of binders rises with the level: a pooled gap appears with no label effect.
        # (three strata, not two: the median of an equal mixture of two separated groups is not stable)
        rows = []
        rng = np.random.default_rng(2)
        for s, level, nb in (("lo", 0.0, 5), ("mid", 5.0, 25), ("hi", 10.0, 45)):
            for i in range(50):
                rows.append({"source": s, "label": i < nb, "x": level + rng.normal()})
        df = pd.DataFrame(rows)
        pooled = df.x[df.label].median() - df.x[~df.label].median()
        self.assertGreater(abs(pooled), 3.0)
        self.assertLess(abs(rd.equal_weight_gap(df, "x")), 1.5)


class Permute(unittest.TestCase):
    def test_binders_per_source_are_kept_and_labels_move(self):
        src = np.array(["a"] * 10 + ["b"] * 10)
        lab = np.array([True] * 3 + [False] * 7 + [True] * 6 + [False] * 4)
        new = rd.permute_within_source(lab, src, 1)
        self.assertEqual(new[:10].sum(), 3)
        self.assertEqual(new[10:].sum(), 6)
        self.assertFalse((new == lab).all())
        self.assertTrue((rd.permute_within_source(lab, src, 1) == new).all())  # same seed, same result


if __name__ == "__main__":
    unittest.main()
