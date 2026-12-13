import unittest
from fractions import Fraction as F
from itertools import product

from asdn.forecast import grid_advantage


class TestGridAdvantage(unittest.TestCase):
    def test_grid_can_rule_out_a_joint_win(self):
        report = grid_advantage("0.5", {"left": 0, "right": 1}, spacing=1)
        self.assertEqual(report, dict(continuous_upper="1/2", grid_upper="-1/2",
                                      example_outcome="0", strictly_possible=False,
                                      binding=["left"]))
        for point in (0, 1):
            self.assertTrue(grid_advantage("0.5", {"only": point}, spacing=1)["strictly_possible"])

    def test_exact_threshold_and_duplicate_controls(self):
        report = grid_advantage("-0.3", {"z": "-0.2", "a": "-0.4"},
                                origin="0.1", spacing="0.2", minimum_gain="0.1")
        self.assertEqual(report["grid_upper"], "1/10")
        self.assertFalse(report["strictly_possible"])
        self.assertEqual(report["binding"], ["a", "z"])
        same = grid_advantage("-0.3", {"a": "-0.3", "b": "-0.3"}, spacing=1)
        self.assertEqual(same["grid_upper"], "0")

    def test_exhaustive_against_finite_span_including_both_tails(self):
        for p, a, b in product(range(-4, 5), repeat=3):
            for step in (2, 3):
                out = grid_advantage(p, {"a": a, "b": b}, spacing=step, origin=1)
                def score(x):
                    return min(abs(x - a), abs(x - b)) - abs(x - p)
                best = max(score(1 + step*i) for i in range(-6, 7))
                self.assertEqual(F(out["grid_upper"]), best)
                self.assertEqual(score(F(out["example_outcome"])), best)
                self.assertLessEqual(best, F(out["continuous_upper"]))

    def test_reject_missing_or_invalid_inputs(self):
        for refs in ({}, {"x": None}, {"": 0}, [1, 2]):
            with self.assertRaises(ValueError):
                grid_advantage(0, refs, spacing=1)
        for args in (dict(spacing=0), dict(spacing=-1), dict(spacing=True),
                     dict(spacing=1, origin=1.1), dict(spacing=1, minimum_gain=-1)):
            with self.assertRaises(ValueError):
                grid_advantage(0, {"a": 1}, **args)
