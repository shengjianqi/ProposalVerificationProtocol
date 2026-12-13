"""Synthetic pre-outcome checks for a continuous endpoint."""

from fractions import Fraction as F
from itertools import product
import unittest
from asdn.forecast import ARMS, _envelope, screen
from asdn.evidence import prepare


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.req = dict(
            as_of="2020-01-03T00:00:00Z",
            target_start="2020-01-04T00:00:00Z",
            target_end="2020-01-05T00:00:00Z",
            unit="degC",
            local=["a"],
            external=["b"],
        )
        self.rows = [
            dict(
                series="b",
                start="2020-01-01T00:00:00Z",
                end="2020-01-02T00:00:00Z",
                available="2020-01-03T00:00:00Z",
                unit="degC",
                value=-0.25,
                source_sha256="a" * 64,
            )
        ]
        self.inputs = [
            prepare(self.req, self.rows, external=arm)[1]["view_sha256"]
            for arm in (False, True)
        ]
        self.sub = {
            arm: dict(
                view_sha256=self.inputs[i % 2],
                unit="degC",
                point=pred,
                claim="Synthetic forecast",
                assumptions="Fixed pilot",
                challenge="Higher absolute loss",
            )
            for i, (arm, pred) in enumerate(zip(ARMS, [0, 1, 3, 2]))
        }

    def run_screen(self, delta=0):
        return screen(self.req, self.rows, self.sub, minimum_gain=delta, fallback=1)

    def test_individual_gains_can_disagree(self):
        report = self.run_screen()
        self.assertTrue(all(F(v) > 0 for v in report["separate_maxima"].values()))
        self.assertFalse(report["possible_for_one_target"])
        self.assertEqual(report["max_joint_margin"], "0")

    def test_abstain_and_tie(self):
        self.sub["agent_local"]["point"] = None
        row = self.run_screen()
        self.assertEqual(row["abstentions"], ["agent_local"])
        self.assertFalse(row["agent_changed"])
        self.sub["fixed_augmented"]["point"] = "1.00"
        self.assertTrue(self.run_screen()["matches_augmented_reference"])

    def test_threshold_is_strict(self):
        self.sub["fixed_local"]["point"] = 0
        self.assertTrue(self.run_screen("0.25")["possible_for_one_target"])
        self.assertFalse(self.run_screen("1.00")["possible_for_one_target"])

    def test_wrong_view_and_future_changes(self):
        old = self.run_screen()
        self.rows.append(
            dict(self.rows[0], available="2020-02-01T00:00:00Z", value=777)
        )
        self.assertEqual(self.run_screen(), old)
        self.sub["agent_local"]["view_sha256"] = self.inputs[1]
        with self.assertRaises(ValueError):
            self.run_screen()

    def test_invalid(self):
        for change in (
            dict(point=True),
            dict(unit="K"),
            dict(point="NaN"),
            dict(challenge=""),
            dict(outcome=1),
        ):
            before = self.sub["agent_local"]
            self.sub["agent_local"] = dict(before, **change)
            with self.assertRaises(ValueError):
                self.run_screen()
            self.sub["agent_local"] = before
        with self.assertRaises(ValueError):
            self.run_screen(-1)

    def test_all_small_integer_forecasts(self):
        # Slopes of pairwise line differences divide 12. A twelfth grid
        # includes every intersection for integer forecasts and thresholds.
        for points in product(range(4), repeat=4):
            for d in (0, 1):
                scores = []
                for y in range(-12, 49):
                    a, b, c, e = [abs(12 * x - y) for x in points]
                    scores.append((a - b - 12 * d, e - b, a - b - c + e))
                upper, best = _envelope(list(map(F, points)), F(d))
                self.assertEqual(best * 12, max(map(min, scores)))
                self.assertEqual([x * 12 for x in upper], list(map(max, zip(*scores))))
