from copy import deepcopy
import json
import unittest

from asdn.attempts import audit
from asdn.forecast import ARMS
from asdn.packets import fingerprint, issue, respond


class Attempts(unittest.TestCase):
    def setUp(self):
        self.req = dict(as_of="2025-01-01T00:00:00Z", target_start="2025-01-02T00:00:00Z",
                        target_end="2025-01-03T00:00:00Z", unit="u", local=["L"], external=["X"])
        self.study = dict(task="demo", quantity="value", budget_s=10, minimum_gain=0,
                          fallback="1.25", methods={a: a for a in ARMS})
        self.jobs, self.manifest = issue(self.req, [], self.study)
        self.issue = fingerprint(self.manifest)
        self.logs = {}
        self.args = dict(claim="Test", assumptions="Same scale", challenge="Check error")
        for arm, packet in self.jobs.items():
            raw = json.dumps(respond(packet, point=3, **self.args))
            self.logs[arm] = dict(issue_sha256=self.issue, packet_sha256=fingerprint(packet),
                                  started=self.req["as_of"], closed="2025-01-01T00:00:20Z",
                                  arrivals=[dict(received="2025-01-01T00:00:10Z", raw=raw)])
        self.first = self.logs[ARMS[0]]["arrivals"]

    def run_audit(self, first=None, closed=None):
        return audit(self.req, [], self.manifest, self.logs, issue_hash=self.issue,
                     first_hashes=first or {a: fingerprint(t["arrivals"][0])
                                            if t["arrivals"] else None
                                            for a, t in self.logs.items()},
                     trace_hashes=closed or {a: fingerprint(t) for a, t in self.logs.items()})

    def test_same_second_retry_does_not_replace_abstention(self):
        original = deepcopy(self.first[0])
        self.first[0]["raw"] = json.dumps(respond(self.jobs[ARMS[0]], point=None,
                                                 abstention_reason="No data", **self.args))
        self.first.append(original)
        out = self.run_audit()
        self.assertEqual(out["predicted"], 3)
        self.assertEqual(out["strict_replay"]["screen"]["abstentions"], [ARMS[0]])
        record = out["arms"][ARMS[0]]
        self.assertEqual(record["status"], "abstained")
        self.assertEqual(record["abstention_reason"], "No data")
        self.assertEqual(record["arrivals"], 2)
        self.assertEqual(record["effective_point"], "5/4")

    def test_failures_stay_in_denominator(self):
        self.first.clear()
        self.logs[ARMS[1]]["arrivals"][0]["received"] = "2025-01-01T00:00:11Z"
        self.logs[ARMS[2]]["arrivals"][0]["raw"] = "invalid"
        result = self.run_audit()
        self.assertEqual(result["predicted"], 1)
        self.assertIsNone(result["strict_replay"])
        self.assertEqual([r["status"] for r in result["arms"].values()],
                         ["no_response", "late", "malformed", "predicted"])

    def test_bad_first_payload(self):
        original = deepcopy(self.first[0])
        self.first.append(original)
        for raw in ("null", "{}", "NaN", original["raw"].replace('"point": 3', '"point": 2, "point": 3')):
            self.first[0]["raw"] = raw
            self.assertEqual(self.run_audit()["arms"][ARMS[0]]["status"], "malformed")

    def test_custody_errors_do_not_use_fallback(self):
        closed = {a: fingerprint(t) for a, t in self.logs.items()}
        first = {a: fingerprint(t["arrivals"][0]) for a, t in self.logs.items()}
        self.first[0]["raw"] = self.logs[ARMS[2]]["arrivals"][0]["raw"]
        with self.assertRaisesRegex(ValueError, "misrouted"):
            self.run_audit()
        self.first.clear()
        with self.assertRaisesRegex(ValueError, "committed"):
            self.run_audit(first=first)
        with self.assertRaisesRegex(ValueError, "changed trace"):
            self.run_audit(closed=closed)
        del self.logs[ARMS[0]]
        with self.assertRaises(ValueError):
            self.run_audit(first, closed)

    def test_clock_and_order(self):
        self.first.append(dict(received="2025-01-01T00:00:09Z", raw="{}"))
        with self.assertRaisesRegex(ValueError, "arrival order"):
            self.run_audit()
        self.first.clear()
        for close in ("2025-01-01T00:00:10Z", self.req["target_start"]):
            self.logs[ARMS[0]]["closed"] = close
            with self.assertRaisesRegex(ValueError, "window"):
                self.run_audit()
