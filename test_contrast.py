import math
import unittest

from asdn.contrast import evaluate, plan


def row(i, alternative, proposal, sigma=1):
    return dict(id=i, unit="u", base=0, alternative=alternative,
                proposal=proposal, sigma=sigma)


def readings(a, b):
    return {"a": dict(unit="u", value=a), "b": dict(unit="u", value=b)}


class TestContrast(unittest.TestCase):
    def setUp(self):
        self.rows = [row("a", 3, 0), row("b", 3, 3)]

    def lock(self, rows=None, rho=0):
        return plan(self.rows if rows is None else rows, correlation=rho, size="0.05")

    def test_complementary_pair(self):
        p = self.lock(rho="0.5")
        self.assertAlmostEqual(p["critical_z"], 1.64485362695)
        self.assertAlmostEqual(p["separation"], 3)
        self.assertAlmostEqual(p["power"], math.erfc((p["critical_z"]-3)/math.sqrt(2))/2)
        self.assertEqual(evaluate(self.rows, p, readings(0, 3))["decision"], "reject")
        self.assertEqual(evaluate(self.rows, p, readings(0, -3))["decision"], "do_not_reject")
        self.assertAlmostEqual(self.lock()["separation"], 3/math.sqrt(2))

    def test_shared_coefficient_cancels_and_order_is_irrelevant(self):
        rows = [row("a", -2, -1, 2), row("b", 4, 4, 3)]
        for order in (rows, rows[::-1]):
            p = self.lock(order, "0.25")
            self.assertEqual(p["variance"], "124")
            self.assertAlmostEqual(p["separation"], 4/math.sqrt(124))
            for t in (-8, 0, 1, 7):
                out = evaluate(order, p, readings(-1-2*t, 4+4*t))
                self.assertAlmostEqual(out["z"], p["separation"])

    def test_abstention(self):
        for rows in [[row("a", 0, 0), row("b", 0, 0)],
                     [row("a", -2, -1), row("b", 4, 2)],
                     [row("a", 0, 0), row("b", 2, 1)]]:
            p = self.lock(rows)
            self.assertEqual(p["power"], 0)
            self.assertEqual(p["rejection_under_null"], 0)
            self.assertEqual(evaluate(rows, p, readings(7, -7))["decision"], "abstain")

    def test_replay_and_units(self):
        p = self.lock()
        with self.assertRaises(ValueError):
            evaluate(self.rows, dict(p, critical_z=0), readings(0, 3))
        with self.assertRaises(ValueError):
            evaluate(self.rows[::-1], p, readings(0, 3))
        for data in [{}, dict(readings(1, 2), a=dict(unit="v", value=2)), readings(None, 1)]:
            with self.assertRaises(ValueError):
                evaluate(self.rows, p, data)

    def test_invalid_plan(self):
        for rho in (-1, 1, 2, "nan", False):
            with self.assertRaises(ValueError):
                self.lock(rho=rho)
        for patch in [dict(id="b"), dict(sigma=0), dict(unit="v"), dict(value=0),
                      dict(proposal=4), dict(base=0.0)]:
            with self.assertRaises(ValueError):
                self.lock([dict(self.rows[0], **patch), self.rows[1]])
        for size in ("0", 1, -1):
            with self.assertRaises(ValueError):
                plan(self.rows, correlation=0, size=size)
