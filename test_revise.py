"""Check prospective model revision, including attempts to reuse old evidence."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from asdn import revise, session


MENU = Path(__file__).resolve().parent / "asdn" / "examples" / "menu.json"
HISTORY = [dict(id="s1", experiment="X", bit=0), dict(id="s2", experiment="Y", bit=1),
           dict(id="s3", experiment="Z", bit=1)]
REPEAT = dict(id="s4", experiment="Z", bit=0)


class Revision(unittest.TestCase):
    def setUp(self):
        self.table = session.read(MENU)
        self.parent = session.build(self.table, HISTORY)

    def test_frozen_child_has_no_retrospective_scores(self):
        snapshot = deepcopy(self.parent)
        revision = revise.build(self.parent, 2)
        self.assertEqual(snapshot, self.parent)
        self.assertEqual(revision["parent_sha256"],
                         "48f8d1c3e9a2a3f4d7951d89769478b88a4c8828c81673bdd3c8188cf0a0aa9d")
        child = revision["run"]
        self.assertEqual(child["rounds"], [])
        self.assertEqual(child["pending"]["experiment"], "Z")
        self.assertEqual(child["pending"]["p_one"], ["1/4", "3/4"] * 3)
        self.assertEqual(child["pending"]["prior"], ["3/26"]*2 + ["9/26"]*2 + ["1/26"]*2)
        child["table"]["menu"][0]["p_one"][0] = "0"
        self.assertEqual(snapshot, self.parent)

    def test_new_bit_determines_direction_and_preserves_other_forecasts(self):
        for bit in (0, 1):
            result = revise.build(self.parent, 2, [dict(REPEAT, bit=bit)])
            run = revise.replay(self.parent, result)["run"]
            row = run["rounds"][0]
            weights = list(map(F, row["posterior"]))
            self.assertEqual(sum(weights[1::2]), F(3 if bit else 1, 4))
            self.assertEqual([a+b for a, b in zip(weights[::2], weights[1::2])],
                             [F(3, 13), F(9, 13), F(1, 13)])
            self.assertEqual(run["pending"]["experiment"], "Y")
            self.assertEqual(run["pending"]["p_one"], ["1/4"]*2 + ["3/4"]*2 + ["1/4"]*2)

    def test_rejects_reuse_even_in_replayed_child(self):
        for old in HISTORY:
            forged = revise.build(self.parent, 2)
            forged["run"] = session.build(forged["run"]["table"],
                                          [dict(REPEAT, id=old["id"])])
            with self.assertRaisesRegex(ValueError, "already used"):
                revise.replay(self.parent, forged)

    def test_omits_inactive_models_and_handles_unexpected_zero(self):
        self.table.update(weights=["0", "1", "0"], schedule=["Z"])
        self.table["menu"][2]["p_one"] = ["0", "1", "0"]
        old = session.build(self.table, [REPEAT])
        child = revise.build(old, 1)["run"]
        self.assertEqual(child["table"]["models"], ["m1.low", "m1.high"])
        self.assertEqual(child["pending"]["prior"], ["1/2", "1/2"])
        self.assertEqual(child["pending"]["p_one"], ["1/4", "3/4"])

    def test_rejects_inapplicable_rule_or_unfunded_repeat(self):
        for history in (HISTORY[:2], HISTORY[:2]+[dict(HISTORY[2], bit=0)]):
            with self.assertRaisesRegex(ValueError, "conflict"):
                revise.build(session.build(self.table, history), 2)
        for budget in (0, True, -1):
            with self.assertRaisesRegex(ValueError, "budget"):
                revise.build(self.parent, budget)

    def test_rejects_replaced_parent_rule_or_forecast(self):
        original = revise.build(self.parent, 2)
        other = session.build(self.table, HISTORY[:2]+[dict(HISTORY[2], id="other")])
        with self.assertRaisesRegex(ValueError, "does not match"):
            revise.replay(other, original)
        forged = deepcopy(original["run"]["table"])
        forged["menu"][0]["p_one"][0] = "1"
        for edit in (dict(rule="other"), dict(run=session.build(forged))):
            with self.assertRaisesRegex(ValueError, "does not match"):
                revise.replay(self.parent, dict(original, **edit))

    def test_trusted_prefix_binds_budget_and_bits(self):
        base = revise.build(self.parent, 2, [REPEAT])
        for alternative in (revise.build(self.parent, 3, [REPEAT]),
                            revise.build(self.parent, 2, [dict(REPEAT, bit=1)])):
            revise.replay(self.parent, alternative)
            with self.assertRaisesRegex(ValueError, "history"):
                revise.replay(self.parent, alternative, base)

    def test_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent, start, first, second = [Path(tmp) / str(i) for i in range(4)]
            parent.write_text(json.dumps(self.parent), encoding="utf8")

            def cli(command, *args, ok=True):
                proc = subprocess.run([sys.executable, "-m", "asdn.revise", command,
                                       parent, *args], text=True, capture_output=True)
                self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
                if ok:
                    return json.loads(proc.stdout)
                self.assertNotIn("Traceback", proc.stderr)

            cli("start", start, "--budget", "2")
            cli("start", start, "--budget", "2", ok=False)
            cli("observe", start, first, "--id", "s3", "--experiment", "Z", "--bit", "0",
                ok=False)
            self.assertFalse(first.exists())
            cli("observe", start, first, "--id", "s4", "--experiment", "Z", "--bit", "0")
            cli("observe", first, second, "--id", "s5", "--experiment", "Y", "--bit", "1")
            self.assertEqual(cli("replay", second, "--extends", start)["status"],
                             "budget_exhausted")
