import json
from pathlib import Path
import unittest

from pvp import fields, read, replay


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.events = read(Path(__file__).parent / "examples" / "phase.json")
        self.report = dict(op="verify", id="note", target="gain", method="report",
                           evidence=dict(outcome="support", source="fixture",
                                         observation="Synthetic conflicting report"))
        self.withdraw = dict(op="verify", id="undo", target="gain", method="withdraw",
                             evidence=dict(check="note", reason="Fixture retracted"))

    def test_counterexample(self):
        trace = replay(self.events)
        self.assertEqual([x["state"] for x in trace], ["open", "open", "challenged"])
        self.assertEqual(trace[-1]["gain"], "18/25")

    def test_prefix(self):
        self.assertEqual(replay(self.events[:2]), replay(self.events)[:2])

    def test_dispute_and_withdrawal(self):
        trace = replay(self.events + [self.report, self.withdraw])
        self.assertTrue(trace[-2]["reported_only"])
        self.assertEqual(trace[-2]["state"], "disputed")
        self.assertEqual(trace[-1]["state"], "challenged")

    def test_inconclusive(self):
        self.report["evidence"]["outcome"] = "inconclusive"
        self.assertEqual(replay(self.events[:1] + [self.report])[-1]["state"], "open")

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            replay(self.events * 2)
        with self.assertRaises(ValueError):
            json.loads('{"id":"X","id":"Y"}', object_pairs_hook=fields)

    def test_wrong_type_or_domain(self):
        for value in [True, 0, 1.3, "3", 6]:
            self.events[-1]["evidence"]["numerator"] = value
            with self.assertRaises(ValueError):
                replay(self.events)

    def test_no_forward_reference(self):
        with self.assertRaises(ValueError):
            replay([self.report])

    def test_wrong_predicate(self):
        self.events[0]["predicate"] = "other"
        with self.assertRaises(ValueError):
            replay(self.events)

    def test_wrong_target(self):
        other = dict(self.events[0], id="other")
        with self.assertRaises(ValueError):
            replay(self.events + [other, self.report, dict(self.withdraw, target="other")])

    def test_unknown_field(self):
        self.events[0]["accepted"] = True
        with self.assertRaises(ValueError):
            replay(self.events)

    def test_template(self):
        sample = read(Path(__file__).parent / "template" / "log.json")
        self.assertEqual(replay(sample)[-1]["state"], "challenged")


if __name__ == "__main__":
    unittest.main()
