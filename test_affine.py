import itertools
import math
import unittest
from fractions import Fraction as F

from asdn.affine import plan, evaluate


def cohort(steps, shifts):
    return [dict(id=str(i), unit="u", base=i, alternative=i+s, proposal=i+h)
            for i, (s, h) in enumerate(zip(steps, shifts))]


def lock(rows, rho=0):
    return plan(rows, sigma=1, size="0.05", correlation=rho)


def readings(values):
    return {str(i): dict(unit="u", value=None if v is None else i+v) for i, v in enumerate(values)}


class TestAffine(unittest.TestCase):
    def test_pair_rank(self):
        for x, y in itertools.product(range(-2, 3), repeat=2):
            pair = cohort([x, y], [0, 1])
            p = lock(pair)
            self.assertEqual(p["nuisance_rank"], 1 if x == y else 2)
            if x == y:
                self.assertAlmostEqual(p["separation"], 1/math.sqrt(2))
            else:
                self.assertEqual(p["power"], 0)
                self.assertEqual(evaluate(pair, p, readings([0, 9]))["decision"], "abstain")

    def test_third_target_and_null_invariance(self):
        rows = cohort([-3, 0, 3], [0, 0, 3])
        p = lock(rows, "0.5")
        self.assertEqual(p["coefficients"], ["1/2", "-1", "1/2"])
        self.assertAlmostEqual(p["separation"], math.sqrt(3))
        self.assertEqual(evaluate(rows, p, readings([0, 0, 3]))["decision"], "reject")
        for offset, slope in itertools.product(range(-3, 4), repeat=2):
            values = [offset+slope*s for s in (-3, 0, 3)]
            self.assertEqual(evaluate(rows, p, readings(values))["z"], 0)
            values[-1] += 3
            self.assertAlmostEqual(evaluate(rows, p, readings(values))["z"], p["separation"])

    def test_no_signal_and_rounding(self):
        rows = cohort([-2, 0, 1, 3], [-3, 1, 3, 7])
        self.assertEqual(lock(rows)["status"], "indistinguishable")
        rows[-1]["proposal"] = "10.000000000000000001"
        p = lock(rows)
        self.assertEqual(p["status"], "test")
        self.assertLess(p["separation"], 1e-17)
        c = list(map(F, p["coefficients"]))
        self.assertEqual(sum(c), 0)
        self.assertEqual(sum(a*b for a, b in zip(c, [-2, 0, 1, 3])), 0)

    def test_equal_steps_many_targets(self):
        rows = cohort([2]*4, [0, 2, 0, 2])
        self.assertEqual(lock(rows)["nuisance_rank"], 1)
        self.assertAlmostEqual(lock(rows)["separation"], 2)
        self.assertEqual(lock(rows[::-1])["power"], lock(rows)["power"])

    def test_inputs_and_replay(self):
        rows = cohort([1, 2, 3], [0, 0, 3])
        for rho in ("-0.5", 1, "-0.7", False):
            with self.assertRaises(ValueError):
                lock(rows, rho)
        for bad in [rows[:1], rows+rows, rows+[dict(rows[0], id="x", unit="v")]]:
            with self.assertRaises(ValueError):
                lock(bad)
        p = lock(rows)
        for bad in [dict(p, critical_z=0), dict(p, sigma="3"), dict(p, power=1)]:
            with self.assertRaises(ValueError):
                evaluate(rows, bad, readings([0, 1, 2]))
        for bad in [readings([0]), readings([0, 1, None]), readings([0, 1, 2, 3])]:
            with self.assertRaises(ValueError):
                evaluate(rows, p, bad)
