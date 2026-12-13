import itertools
import unittest
from fractions import Fraction as F

from asdn.blend import screen


def row(i, b, a, p, weight=1):
    return dict(id=str(i), base=b, alternative=a, proposal=p, weight=weight, unit="u")


class TestBlend(unittest.TestCase):
    def test_shared_vs_separate(self):
        rows = [row(1, 0, 1, 0), row(2, 0, 1, 1)]
        out = screen(rows, minimum_gain="0.5")
        self.assertEqual(out["closest_shared_coefficients"], ["0", "1"])
        self.assertEqual(out["shared_max_gain"], "1/2")
        self.assertEqual(out["per_target_max_gain"], "0")
        self.assertFalse(out["can_exceed_minimum"])
        self.assertTrue(screen(rows, minimum_gain="0.49")["can_exceed_minimum"])

    def test_exact_match_signed_steps(self):
        rows = [row(1, 4, 1, 3), row(2, -2, 4, 0), row(3, 8, 8, 8)]
        out = screen(rows, minimum_gain=0)
        self.assertEqual(out["closest_shared_coefficients"], ["1/3", "1/3"])
        self.assertEqual(out["shared_max_gain"], "0")
        self.assertFalse(out["can_exceed_minimum"])

    def test_clipping_and_zero_step(self):
        for p, endpoint in [(-1, "0"), (2, "1")]:
            out = screen([row(1, 0, 1, p)], minimum_gain=0)
            self.assertEqual(out["closest_shared_coefficients"], [endpoint, endpoint])
            self.assertEqual(out["shared_max_gain"], "1")
            self.assertEqual(out["per_target_max_gain"], "1")
        out = screen([row(1, 4, 4, "3.125")], minimum_gain=0)
        self.assertEqual(out["closest_shared_coefficients"], ["0", "1"])
        self.assertEqual(out["shared_max_gain"], "7/8")

    def test_weights_and_step_size(self):
        rows = [row(1, 0, 1, 0, 2), row(2, 0, 3, "1.5"), row(3, 5, 5, 7)]
        out = screen(rows, minimum_gain=0)
        self.assertEqual(out["closest_shared_coefficients"], ["1/2", "1/2"])
        self.assertEqual(out["shared_max_gain"], "3/4")
        self.assertEqual(out["per_target_max_gain"], "1/2")

    def test_brute_force_outcomes_and_coefficients(self):
        # For integer endpoints 0..2 and integer outcomes, every breakpoint
        # in the constrained blend is 0, 1/2 or 1. Work in doubled units.
        triples = list(itertools.product(range(3), repeat=3))
        for pair in itertools.product(triples, repeat=2):
            out = screen([row(i, *t) for i, t in enumerate(pair)], minimum_gain=0)
            scores = []
            for targets in itertools.product(range(3), repeat=2):
                losses = [[abs(2*(y-b) - k*(a-b)) - 2*abs(y-p)
                           for k in range(3)] for y, (b, a, p) in zip(targets, pair)]
                scores.append((min(map(sum, zip(*losses))), sum(map(min, losses))))
            self.assertEqual(F(out["shared_max_gain"]), F(max(s[0] for s in scores), 4))
            self.assertEqual(F(out["per_target_max_gain"]), F(max(s[1] for s in scores), 4))

    def test_bad_data(self):
        base = row(1, 0, 1, 1)
        for rows in [[], [base, base], [base, dict(base, id="2", unit="v")]]:
            with self.assertRaises(ValueError):
                screen(rows, minimum_gain=0)
        for patch in [dict(proposal=None), dict(weight=0), dict(weight=-1),
                      dict(base=True), dict(id=""), dict(target=1)]:
            with self.assertRaises(ValueError):
                screen([dict(base, **patch)], minimum_gain=0)
        with self.assertRaises(ValueError):
            screen([base], minimum_gain=-1)
