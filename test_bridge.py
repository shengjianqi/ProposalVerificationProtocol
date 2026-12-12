"""Checks of the ASDN mapping through the unchanged PVP reader."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pvp
from asdn import bridge, session


ROOT = Path(__file__).resolve().parent
MENU = ROOT / "asdn" / "examples" / "menu.json"
BITS = [dict(id="s1", experiment="X", bit=0), dict(id="s2", experiment="Y", bit=1),
        dict(id="s3", experiment="Z", bit=1)]


class Mapping(unittest.TestCase):
    def setUp(self):
        self.table = session.read(MENU)
        self.before = session.build(self.table, BITS[:2])
        self.after = session.build(self.table, BITS)
        self.claim = bridge.proposal(self.before, "control")
        self.event = bridge.match(self.before, self.after, [self.claim], "control",
                                  checking=False)

    def check(self, log):
        return bridge.match(self.before, self.after, log, "control", checking=True)

    def test_exact_report_among_other_events(self):
        base = pvp.read(ROOT / "examples" / "phase.json")
        records = base + [self.claim, self.event] + pvp.read(ROOT / "template" / "log.json")
        result = self.check(records)
        self.assertEqual(result["events"], len(records))
        self.assertTrue(result["reported_only"])
        self.assertEqual(result["state"], "challenged")
        self.assertEqual(result["outcome"], "challenge")
        self.assertIn("mass 0.", self.event["evidence"]["observation"])
        self.assertEqual(pvp.compare_prefix(records, base)[len(base)+1]["action"], "challenge")

    def test_nonzero_mass_is_inconclusive(self):
        empty = session.build(self.table)
        first = session.build(self.table, BITS[:1])
        claim = bridge.proposal(empty, "x")
        event = bridge.match(empty, first, [claim], "x", checking=False)
        self.assertIn("mass 7/12.", event["evidence"]["observation"])
        self.assertEqual(event["evidence"]["outcome"], "inconclusive")
        self.assertEqual(pvp.replay([claim, event])[-1]["state"], "open")
        expected = session.build(self.table, BITS[:2] + [dict(BITS[2], bit=0)])
        self.assertEqual(bridge.report(self.before, expected, "control")["evidence"]["outcome"],
                         "inconclusive")

    def test_zero_weight_model_cannot_rescue_a_prediction(self):
        table = dict(self.table, weights=["1", "0", "0"], schedule=["X"])
        table["menu"][0]["p_one"] = ["0", "1", "1"]
        before = session.build(table)
        after = session.build(table, [dict(BITS[0], bit=1)])
        self.assertEqual(bridge.report(before, after, "x")["evidence"]["outcome"], "challenge")

    def test_requires_one_extension(self):
        first = session.build(self.table, BITS[:1])
        other = session.build(dict(self.table, budget=5), BITS)
        edited = deepcopy(self.after)
        edited["rounds"][-1]["plan"]["p_one"][0] = "1"
        for old, new in ((self.before, self.before), (first, self.after),
                         (self.before, other), (self.before, edited)):
            with self.assertRaises(ValueError):
                bridge.report(old, new, "control")
        with self.assertRaises(ValueError):
            bridge.proposal(self.after, "done")

    def test_valid_pvp_edits_can_break_mapping(self):
        for field, value in (("outcome", "support"), ("source", "anonymous"),
                             ("observation", "different text")):
            event = deepcopy(self.event)
            event["evidence"][field] = value
            pvp.replay([self.claim, event])
            with self.assertRaisesRegex(ValueError, "matching active report"):
                self.check([self.claim, event])
        with self.assertRaisesRegex(ValueError, "proposal does not match"):
            self.check([dict(self.claim, scope="changed"), self.event])
        with self.assertRaisesRegex(ValueError, "duplicate event ID"):
            bridge.match(self.before, self.after, [self.claim, self.event], "control",
                         checking=False)

    def test_withdrawn_report_fails_and_dispute_is_visible(self):
        support = dict(self.event, id="other", evidence=dict(
            outcome="support", source="test fixture", observation="synthetic assertion"))
        records = [self.claim, self.event, support]
        self.assertEqual(self.check(records)["state"], "disputed")
        records.append(dict(op="verify", method="withdraw", id="w", target="control",
                            evidence=dict(check=self.event["id"], reason="test fixture")))
        with self.assertRaisesRegex(ValueError, "matching active report"):
            self.check(records)

    def test_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args, ok=True):
                proc = subprocess.run([sys.executable, "-m", "asdn.bridge", *args],
                                      text=True, capture_output=True, cwd=ROOT)
                self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
                if ok:
                    return json.loads(proc.stdout)
                self.assertNotIn("Traceback", proc.stderr)

            old, new, log, claim, report = [Path(tmp) / str(n) for n in range(5)]
            old.write_text(json.dumps(self.before), encoding="utf8")
            new.write_text(json.dumps(self.after), encoding="utf8")
            run("propose", old, "control", claim)
            log.write_text(json.dumps([pvp.read(claim)]), encoding="utf8")
            run("report", old, new, log, "control", report)
            run("report", old, new, log, "control", report, ok=False)
            run("check", old, new, log, "control", ok=False)
            log.write_text(json.dumps([pvp.read(claim), pvp.read(report)]), encoding="utf8")
            self.assertEqual(run("check", old, new, log, "control")["state"], "challenged")
