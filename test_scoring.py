from fractions import Fraction as F
from itertools import product
import json
import unittest

from asdn.forecast import ARMS
from asdn.packets import fingerprint, issue, respond
from asdn.scoring import _comparisons, score


class Scoring(unittest.TestCase):
    def setUp(self):
        self.request = dict(as_of="2025-01-01T00:00:00Z", target_start="2025-01-02T00:00:00Z",
                            target_end="2025-01-03T00:00:00Z", unit="u", local=["L"], external=["X"])
        study = dict(task="demo", quantity="value", budget_s=10, minimum_gain="0.25",
                     fallback="15.375", methods={k: "fixture" for k in ARMS})
        jobs, self.manifest = issue(self.request, [], study)
        self.issue = fingerprint(self.manifest)
        self.logs = {}
        for k, p in zip(ARMS, [3, 5, 3, 5]):
            response = respond(jobs[k], point=p, claim="Fixture",
                               assumptions="Same unit", challenge="Check absolute error")
            arrival = dict(received="2025-01-01T00:00:03Z", raw=json.dumps(response))
            self.logs[k] = dict(issue_sha256=self.issue, packet_sha256=fingerprint(jobs[k]),
                                started=self.request["as_of"], closed="2025-01-01T00:00:15Z",
                                arrivals=[arrival])
        self.outcome = dict(issue_sha256=self.issue, series="L", unit="u", value=5,
                            start=self.request["target_start"], end=self.request["target_end"],
                            available=self.request["target_end"], source_sha256="b"*64)

    def check(self, **changes):
        first = {k: fingerprint(t["arrivals"][0]) if t["arrivals"] else None
                 for k, t in self.logs.items()}
        return score(self.request, [], self.manifest, self.logs, issue_hash=self.issue,
                     first_hashes=first, trace_hashes={k: fingerprint(v) for k, v in self.logs.items()},
                     outcome=dict(self.outcome, **changes))

    def test_identical_methods_with_and_without_failure(self):
        full = self.check()
        self.assertEqual(full["submitted_gaps"]["augmented_difference"], "0")
        self.assertEqual(full["system_margins"]["gain_difference"], "0")
        self.logs["fixed_augmented"]["arrivals"].clear()
        partial = self.check()
        self.assertTrue(all(F(v) > 0 for v in partial["system_margins"].values()))
        self.assertIsNone(partial["submitted_gaps"]["augmented_difference"])
        self.assertEqual(partial["submitted_gaps"]["agent_change"], "2")
        self.assertEqual(partial["completion_bounds"]["gain_difference"],
                         dict(lower="0", upper=None))

    def test_all_missing(self):
        for log in self.logs.values():
            log["arrivals"].clear()
        out = self.check()
        self.assertTrue(all(x is None for x in out["submitted_gaps"].values()))
        self.assertTrue(all(b == dict(lower=None, upper=None)
                            for b in out["completion_bounds"].values()))

    def test_target_binding(self):
        for bad in [dict(issue_sha256="other"), dict(series="X"), dict(value=None),
                    dict(unit="v"), dict(available=self.request["as_of"]),
                    dict(source_sha256=""), dict(end=self.request["as_of"])]:
            with self.assertRaises(ValueError):
                self.check(**bad)

    def test_bounds_all_response_patterns(self):
        original = [2, 4, 1, 3]
        for mask in product([False, True], repeat=4):
            _, bounds = _comparisons(original, mask, F(1, 4))
            for cap in (20, 40):
                possible = []
                for a, b, c, d in product(*[[0, cap] if m else [v]
                                            for m, v in zip(mask, original)]):
                    possible.append([a-b-F(1, 4), d-b, a-b-c+d])
                for bound, values in zip(bounds.values(), zip(*possible)):
                    for key, fn in [("lower", min), ("upper", max)]:
                        if bound[key] is None:
                            self.assertGreater(abs(fn(values)), cap-10)
                        else:
                            self.assertEqual(F(bound[key]), fn(values))
