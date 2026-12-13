from copy import deepcopy
import json
import unittest

from asdn.forecast import ARMS
from asdn.packets import fingerprint, issue, receive, reconcile, respond


class TestPackets(unittest.TestCase):
    def setUp(self):
        self.req = dict(as_of="2025-01-04T00:00:00Z", target_start="2025-01-05T00:00:00Z",
                        target_end="2025-01-06T00:00:00Z", unit="degC",
                        local=["hidden-L"], external=["hidden-X"])
        local = dict(series="hidden-L", start="2025-01-01T00:00:00Z",
                     end="2025-01-02T00:00:00Z", available="2025-01-03T00:00:00Z",
                     unit="degC", source_sha256="a"*64, value=3)
        self.ledger = [local, dict(local, series="hidden-X", value=17),
                       dict(local, available="2025-01-05T00:00:00Z", value=91234)]
        self.study = dict(task="private-task", quantity="daily maximum", budget_s=60,
                          minimum_gain="0.3", fallback="4.875",
                          methods={a: "private-"+a for a in ARMS})
        self.packets, self.manifest = issue(self.req, iter(self.ledger), self.study)
        self.original = fingerprint(self.manifest)
        self.returns = {}
        self.hashes = {}
        self.args = dict(claim="Synthetic forecast", assumptions="Fixed locations",
                         challenge="Check absolute error.")
        self.time = dict(started=self.req["as_of"], received="2025-01-04T00:01:00Z")
        for i, a in enumerate(ARMS):
            packet = self.packets[a]
            reply = respond(packet, point=i if i else None, **self.args,
                            abstention_reason=None if i else "Insufficient history")
            saved = receive(self.manifest, a, packet, reply, **self.time)
            self.returns[a] = saved
            self.hashes[a] = fingerprint(saved)

    def check(self):
        return reconcile(self.req, self.ledger, self.manifest, self.returns,
                         issue_hash=self.original, return_hashes=self.hashes)

    def test_round_trip(self):
        result = self.check()
        self.assertEqual(result["screen"]["abstentions"], [ARMS[0]])
        self.assertEqual(result["abstention_reasons"][ARMS[0]], "Insufficient history")
        self.assertEqual(result["screen"]["effective_points"][ARMS[0]], "39/8")
        self.study["methods"][ARMS[0]] = "edited"
        self.ledger[-1]["value"] = 999
        self.assertEqual(result, self.check())

    def test_only_one_view(self):
        for name, p in self.packets.items():
            raw = json.dumps(p)
            for marker in ("hidden-", "2025-", "private-", "91234", "a"*64, "4.875"):
                self.assertNotIn(marker, raw)
            self.assertEqual("s1" in p["view"]["series"], name.endswith("_augmented"))
            self.assertEqual(p["view"]["series"]["s0"][0]["value"], 3)
        self.assertEqual(len({fingerprint(p) for p in self.packets.values()}), 4)
        self.assertEqual(self.packets[ARMS[0]]["view"], self.packets[ARMS[2]]["view"])

    def test_reject_swaps_reissue_and_changed_inputs(self):
        a, b = ARMS[0], ARMS[2]
        for p in [self.packets[b], issue(self.req, self.ledger, self.study)[0][a]]:
            with self.assertRaises(ValueError):
                receive(self.manifest, a, self.packets[a], respond(p, point=1, **self.args),
                        **self.time)
        self.ledger[0]["source_sha256"] = "c"*64
        with self.assertRaises(ValueError):
            self.check()

    def test_invalid_replies_and_clocks(self):
        a = ARMS[0]
        p = self.packets[a]
        for point, reason in [(None, None), (1, "abstain"), (True, None)]:
            with self.assertRaises(ValueError):
                respond(p, point=point, abstention_reason=reason, **self.args)
        for times in [dict(self.time, started="2025-01-03T23:59:59Z"),
                      dict(self.time, received="2025-01-04T00:01:01Z"),
                      dict(started="2025-01-04T23:59:59Z", received=self.req["target_start"])]:
            with self.assertRaises(ValueError):
                receive(self.manifest, a, p, respond(p, point=0, **self.args), **times)

    def test_commitments(self):
        a = ARMS[1]
        original = deepcopy(self.returns)
        self.returns[a]["response"]["entry"]["point"] = 33
        with self.assertRaises(ValueError):
            self.check()
        self.returns = original
        self.manifest["study"]["fallback"] = 0
        with self.assertRaises(ValueError):
            self.check()
        for budget in (False, 0, 86400):
            with self.assertRaises(ValueError):
                issue(self.req, self.ledger, dict(self.study, budget_s=budget))
