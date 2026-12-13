import math
import unittest
from datetime import datetime, timedelta
from itertools import accumulate

from asdn.evidence import prepare
from asdn.lagged import predict


def history(local, external=None):
    def rows(values):
        return [dict(duration_s=2, end_age_s=69 - 2*i, value=v)
                for i, v in enumerate(values)]

    series = {"s0": rows(local)}
    if external is not None:
        series["s1"] = rows(external)
    return dict(unit="degC", target_duration_s=2, target_offset_s=1, series=series)


class TestLagged(unittest.TestCase):
    def test_negative_reverse_alone_can_activate(self):
        dl = [0]*33
        dl[3:5] = dl[28:30] = [1, -1]
        dx = [0]*3 + [-v for v in dl[:-3]]
        view = history(list(accumulate([0]+dl)), list(accumulate([0]+dx)))
        out = predict(view)
        self.assertEqual(out["status"], "complete")
        self.assertEqual((out["forward"], out["reverse"]), (0, -1))
        self.assertEqual(out["forward_only"], out["local_ridge"])
        self.assertAlmostEqual(out["directional"] - out["local_ridge"], 0.5)

    def test_matched_scale_and_sign(self):
        seq = [0, 1, 0, -1]*10
        out = predict(history(seq[:34], seq[3:37]))
        self.assertEqual((out["forward"], out["reverse"]), (1, -1))
        self.assertAlmostEqual(out["directional"] - out["local_ridge"], 1)
        self.assertAlmostEqual(out["forward_only"] - out["local_ridge"], 0.5)
        back = predict(history(seq[3:37], seq[:34]))
        self.assertEqual(back["directional"], back["local_ridge"])

    def test_direct_prediction_and_constant_columns(self):
        out = predict(history(range(34), [8]*34))
        self.assertEqual(out["status"], "undefined_correlation")
        self.assertEqual(out["persistence"], 33)
        self.assertEqual(out["local_ridge"], 36)
        self.assertEqual(out["augmented_ridge"], 36)
        self.assertIsNone(out["directional"])
        self.assertIsNone(out["forward_only"])

    def test_quadratic_and_collinear(self):
        # At origin i, change x=2i-1 and three-step change y=3x+12.
        # Training mean x=30, mean y=102. Latest x=65.
        local = [i*i for i in range(34)]
        out = predict(history(local, local))
        self.assertAlmostEqual(out["local_ridge"], 1089 + 102 + 35*3/1.1)
        self.assertAlmostEqual(out["augmented_ridge"], 1089 + 102 + 35*3/1.05)
        self.assertEqual(out["directional"], out["local_ridge"])
        self.assertEqual(out["forward_only"], out["local_ridge"] + 32.5)

    def test_incomplete_or_wrong_window(self):
        for change in ("missing", "shift", "duplicate", "duration"):
            view = history(range(34), range(34))
            rows = view["series"]["s1"]
            if change == "missing":
                rows.pop()
            elif change == "shift":
                rows[0]["end_age_s"] += 1
            elif change == "duplicate":
                rows.append(rows[0])
            else:
                rows[0]["duration_s"] = 1
            out = predict(view)
            self.assertEqual(out["status"], "external_window_unavailable")
            self.assertEqual(out["local_ridge"], 36)
            self.assertIsNone(out["augmented_ridge"])
        self.assertEqual(predict(history(range(33)))["status"], "local_window_unavailable")

    def test_bad_inputs(self):
        for bad in (True, math.inf, math.nan, "0", 10**400):
            with self.assertRaises(ValueError):
                predict(history([bad]*34))
        for patch in (dict(target_offset_s=5), dict(target_duration_s=True),
                      dict(series={"s1": []}), dict(answer=123)):
            with self.assertRaises(ValueError):
                predict(dict(history(range(34)), **patch))

    def test_as_of_boundary(self):
        def stamp(hours):
            return (datetime(2025, 1, 1) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")

        req = dict(unit="degC", local=["L"], external=["X"], as_of=stamp(-12),
                   target_start=stamp(0), target_end=stamp(24))
        ledger = [dict(series=k, start=stamp(h-24), end=stamp(h),
                       available=stamp(h+36), unit="degC", value=i*i+j,
                       source_sha256="b"*64)
                  for j, k in enumerate(["L", "X"])
                  for i, h in enumerate(range(-35*24, -24, 24))]

        def run(external):
            return predict(prepare(req, ledger, external=external)[0])

        local, full = run(False), run(True)
        self.assertEqual(local["status"], "local_only")
        self.assertEqual(local["local_ridge"], full["local_ridge"])
        self.assertEqual(full["status"], "complete")
        ledger[-1]["available"] = stamp(-11)
        self.assertEqual(run(True)["status"], "external_window_unavailable")
        self.assertEqual(run(False), local)
