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


class CommonWindowTests(unittest.TestCase):
    def setUp(self):
        def stamp(i):
            return (datetime(2025, 1, 1) - timedelta(days=i)).strftime("%Y-%m-%dT%H:%M:%SZ")

        self.request = dict(local=["L"], external=["X"], unit="u",
                            as_of=stamp(1.5), target_start=stamp(1), target_end=stamp(0))
        self.rows = [dict(series=key, start=stamp(i+1), end=stamp(i), available=stamp(i),
                          value=(46-i)**2, unit="u", source_sha256="a"*64)
                     for key, newest in [("L", 3), ("X", 8)]
                     for i in range(newest, 47)]
        self.cutoff = stamp(1.5)
        self.stamp = stamp

    def window(self, low=3, high=8):
        from asdn.lagged import common_window
        return common_window(self.request, iter(self.rows), min_horizon=low, max_horizon=high)

    def test_same_ends_and_direct_eight_step_fit(self):
        self.rows.append(dict(series="X", available=self.request["target_start"]))
        self.rows.reverse()
        rows, audit = self.window()
        self.assertEqual((audit["status"], audit["horizon"], len(rows)), ("ready", 8, 78))
        a = prepare(self.request, rows, external=False)[0]
        b = prepare(self.request, rows, external=True)[0]
        self.assertEqual(a["series"]["s0"], b["series"]["s0"])
        self.assertEqual(predict(a)["status"], "local_window_unavailable")
        out = predict(b, horizon=8)
        # y=8*x+72. Mean x=30, last x=75. Each slope is shrunk.
        self.assertAlmostEqual(out["local_ridge"], 38**2 + 312 + 45*8/1.1)
        self.assertAlmostEqual(out["augmented_ridge"], 38**2 + 312 + 45*8/1.05)
        self.assertEqual(out["local_ridge"], predict(a, horizon=8)["local_ridge"])
        self.assertEqual(out["persistence"], 38**2)

    def test_cross_correlation_uses_actual_lag(self):
        rows, _ = self.window()
        for row in rows:
            i = int(math.sqrt(row["value"]))
            row["value"] = (i + (8 if row["series"] == "X" else 0))**3
        out = predict(prepare(self.request, rows, external=True)[0], horizon=8)
        self.assertEqual(out["forward"], 1)
        self.assertLess(out["reverse"], 1)

    def test_withdrawal_and_ceiling(self):
        self.assertEqual(self.window(high=7)[1]["status"], "no_common_end")
        self.rows.append(dict(self.rows[-39], available=self.cutoff, value=None))
        self.assertEqual(self.window()[1]["status"], "no_common_end")

    def test_no_search_for_better_window(self):
        # A hole one step behind the joint origin. Older complete runs exist.
        self.rows.append(dict(self.rows[-38], available=self.cutoff, value=None))
        for key in ("L", "X"):
            for i in range(47, 51):
                self.rows.append(dict(self.rows[0], series=key, start=self.stamp(i+1),
                                      end=self.stamp(i), available=self.stamp(i)))
        self.assertEqual(self.window(low=10, high=10)[1]["status"], "ready")
        rows, audit = self.window(high=10)
        self.assertIsNone(rows)
        self.assertEqual((audit["status"], audit["horizon"]), ("incomplete_history", 8))
        self.assertEqual(audit["missing"], {"s0": 0, "s1": 1})

    def test_latest_release_and_value_independent_selection(self):
        revision = dict(self.rows[-39], available=self.cutoff, value=-100)
        self.rows.append(revision)
        rows, audit = self.window()
        self.assertIn(revision, rows)
        self.assertNotIn(self.rows[-40], rows)
        self.assertEqual(len(rows), 78)
        revision["value"] = 500
        self.assertEqual(self.window()[1]["horizon"], audit["horizon"])

    def test_bad_grid_and_horizons(self):
        for h in [True, 0, 1, 1.5, "3"]:
            with self.assertRaises(ValueError):
                predict(history(range(34)), horizon=h)
            with self.assertRaises(ValueError):
                self.window(low=h)
        with self.assertRaises(ValueError):
            self.window(low=9)
        self.rows[0]["start"] = self.rows[1]["start"]
        with self.assertRaises(ValueError):
            self.window()

    def test_unrestricted_local_ignores_external_payloads(self):
        from asdn.lagged import local_window
        bounds = dict(min_horizon=3, max_horizon=8)
        rows, audit = local_window(self.request, self.rows, **bounds)
        self.assertEqual((len(rows), audit["horizon"]), (34, 3))
        self.assertEqual({r["series"] for r in rows}, {"L"})
        view = prepare(self.request, rows, external=False)[0]
        self.assertEqual(predict(view)["persistence"], 43**2)
        self.assertEqual(self.window()[1]["horizon"], 8)
        masked = [r if r["series"] == "L" else {"series": "X"} for r in self.rows]
        self.assertEqual(local_window(self.request, iter(masked), **bounds), (rows, audit))

    def test_local_gap_does_not_reselect_an_older_origin(self):
        from asdn.lagged import local_window
        self.rows.append(dict(self.rows[1], value=None, available=self.cutoff))
        rows, audit = local_window(self.request, self.rows, min_horizon=3, max_horizon=8)
        self.assertIsNone(rows)
        self.assertEqual((audit["status"], audit["horizon"]), ("incomplete_history", 3))
        self.assertEqual(self.window()[1]["status"], "ready")
        rows, audit = local_window(self.request, [], min_horizon=3, max_horizon=8)
        self.assertIsNone(rows)
        self.assertEqual(audit["status"], "no_local_end")
