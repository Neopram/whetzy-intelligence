"""Tests for multiple-testing and quantitative uncertainty utilities."""
import unittest

from wi.quant_statistics import (
    benjamini_hochberg, holm_bonferroni,
    moving_block_mean_interval, probabilistic_sharpe_ratio,
)


class QuantStatisticsTests(unittest.TestCase):
    def test_bh_is_monotone_and_preserves_input_order(self):
        result = benjamini_hochberg([0.01, 0.04, 0.03, 0.20])
        self.assertEqual(result["q_values"], [0.04, 0.05333333333333334, 0.05333333333333334, 0.2])
        self.assertEqual(len(result["rejected"]), 4)

    def test_holm_is_more_conservative_than_bh_example(self):
        p_values = [0.001, 0.02, 0.03, 0.2]
        bh = benjamini_hochberg(p_values)
        holm = holm_bonferroni(p_values)
        self.assertLessEqual(holm["rejected_count"], bh["rejected_count"])

    def test_invalid_p_values_are_rejected(self):
        with self.assertRaises(ValueError):
            benjamini_hochberg([0.2, float("nan")])

    def test_block_bootstrap_is_deterministic(self):
        values = [0.001 if i % 4 else -0.0005 for i in range(120)]
        first = moving_block_mean_interval(values, block_size=5, iterations=500, seed=9)
        second = moving_block_mean_interval(values, block_size=5, iterations=500, seed=9)
        self.assertEqual(first, second)
        self.assertLessEqual(first["bootstrap_interval"][0], first["bootstrap_interval"][1])

    def test_psr_is_bounded_and_reports_sample(self):
        values = [0.002 if i % 3 else -0.001 for i in range(120)]
        result = probabilistic_sharpe_ratio(values)
        self.assertEqual(result["observations"], 120)
        self.assertGreaterEqual(result["psr"], 0)
        self.assertLessEqual(result["psr"], 1)

    def test_psr_requires_sufficient_observations(self):
        with self.assertRaises(ValueError):
            probabilistic_sharpe_ratio([0.1] * 10)


if __name__ == "__main__":
    unittest.main()
