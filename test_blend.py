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


class TestCompatibility(unittest.TestCase):
    def test_intersection_closed_boundary_and_reverse_step(self):
        from asdn.blend import compatible
        rows = [row(1, 0, 2, 0), row(2, 2, 0, 0), row(3, 5, 5, 6)]
        report = compatible(rows, tolerance=1)
        self.assertEqual(report["coefficients"], ["1/2", "1/2"])
        self.assertEqual(report["conflict"], [])
        self.assertEqual(report["rows_sha256"], screen(rows, minimum_gain=0)["rows_sha256"])
        self.assertEqual(compatible(rows[:2], tolerance="0.999")["conflict"], ["2", "1"])

    def test_single_takes_precedence_and_ties_are_stable(self):
        from asdn.blend import compatible
        pair = [row("a", 1, 0, 0), row("b", 0, 1, 0), row("c", 0, 1, 0)]
        self.assertEqual(compatible(pair, tolerance=0)["conflict"], ["a", "b"])
        for extra in (row("d", 2, 2, 3), row("d", 0, 1, 2), row("d", 2, 0, -1)):
            report = compatible(pair + [extra], tolerance=0)
            self.assertIsNone(report["coefficients"])
            self.assertEqual(report["conflict"], ["d"])
        self.assertEqual(compatible([row("z", 2, 2, 2)], tolerance=0)["coefficients"], ["0", "1"])

    def test_integer_pairs_exhaustive(self):
        from asdn.blend import compatible
        # All endpoints for these signed steps lie on the half grid or outside.
        triples = list(itertools.product(range(-1, 2), repeat=3))
        for x, y in itertools.product(triples, repeat=2):
            rows = [row(1, *x), row(2, *y)]
            for eps in (0, 1):
                report = compatible(rows, tolerance=eps)
                def feasible(group):
                    return [t for t in (F(0), F(1, 2), F(1))
                            if all(abs(r["base"] + t*(r["alternative"] - r["base"])
                                       - r["proposal"]) <= eps for r in group)]
                fits = feasible(rows)
                if fits:
                    self.assertEqual(report["coefficients"], [str(fits[0]), str(fits[-1])])
                    self.assertFalse(report["conflict"])
                else:
                    self.assertIsNone(report["coefficients"])
                    subset = [r for r in rows if r["id"] in report["conflict"]]
                    self.assertFalse(feasible(subset))
                    for r in subset:
                        self.assertTrue(feasible([other for other in subset if other != r]))

    def test_reject_bad_inputs(self):
        from asdn.blend import compatible
        a = row(1, 0, 1, 1)
        for bad in (-1, True, 0.1):
            with self.assertRaises(ValueError):
                compatible([a], tolerance=bad)
        for bad in ([], [a, a], [a, dict(row(2, 0, 1, 1), unit="v")]):
            with self.assertRaises(ValueError):
                compatible(bad, tolerance=0)
