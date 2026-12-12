"""Check standalone sessions without importing the PVP reader."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from asdn.session import build, read, replay


MENU = Path(__file__).resolve().parent / "asdn" / "examples" / "menu.json"
X = dict(id="s1", experiment="X", bit=0)
Y = dict(id="s2", experiment="Y", bit=1)
Z = dict(id="s3", experiment="Z", bit=1)


class Sessions(unittest.TestCase):
    def setUp(self):
        self.table = read(MENU)

    def test_freeze_score_and_condition(self):
        first = build(self.table)
        second = build(self.table, [X])
        third = replay(build(self.table, [X, Y]), first)
        self.assertEqual(first["pending"], third["rounds"][0]["plan"])
        self.assertEqual(second["pending"], third["rounds"][1]["plan"])
        self.assertEqual(second["pending"]["variance_per_cost"], "3/49")
        self.assertEqual(third["rounds"][0]["brier"], ["1/16", "1/16", "9/16"])
        self.assertEqual(third["pending"]["prior"], ["3/13", "9/13", "1/13"])
        self.assertEqual(third["pending"]["variance_per_cost"], "0")

    def test_conflict_keeps_evidence_without_a_posterior(self):
        conflict = replay(build(self.table, [X, Y, Z]))
        self.assertEqual(conflict["status"], "model_conflict")
        self.assertEqual(conflict["remaining"], 0)
        self.assertIsNone(conflict["pending"])
        self.assertIsNone(conflict["rounds"][2]["posterior"])
        self.assertEqual(conflict["rounds"][2]["observation"], Z)
        self.assertEqual(conflict["rounds"][2]["brier"], ["1"] * 3)
        with self.assertRaisesRegex(ValueError, "after stop"):
            build(dict(self.table, budget=7), [X, Y, Z, X])
        ordinary = build(self.table, [X, Y, dict(Z, bit=0)])
        self.assertEqual(ordinary["status"], "budget_exhausted")

    def test_schedule_and_affordability(self):
        self.table["menu"][0]["cost"] = 4
        self.assertEqual(build(self.table)["pending"]["experiment"], "Y")
        self.table["schedule"] = ["Y", "X"]
        self.assertEqual(build(self.table, [Y])["status"], "schedule_unaffordable")
        self.table["weights"] = ["0", "1", "0"]
        self.table["schedule"] = []
        self.assertEqual(build(self.table)["status"], "no_disagreement")
        self.assertEqual(build(dict(self.table, budget=0))["status"], "budget_exhausted")

    def test_strict_validation(self):
        for changes in (dict(models=["A", "B", "A"]), dict(weights=["1"]),
                        dict(weights=["0", "1/0", "1"]), dict(budget=True),
                        dict(weights=["0", "1", "1"]), dict(schedule=["Q"]),
                        dict(format="unknown"), dict(extra=1), dict(menu=[])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                build(dict(self.table, **changes))
        for row in (dict(cost=True), dict(cost=0), dict(name="Y"),
                    dict(p_one=["0", "2", "1"]), dict(p_one=[0, 0, 1])):
            table = deepcopy(self.table)
            table["menu"][0].update(row)
            with self.assertRaises(ValueError):
                build(table)
        for bad in (dict(Y, id="s1"), dict(Y, bit=True), dict(Y, experiment="Z")):
            with self.assertRaises(ValueError):
                build(self.table, [X, bad])

    def test_recompute_every_field(self):
        for path, replacement in ((("pending", "p_one"), ["1"] * 3),
                                  (("remaining",), True),
                                  (("rounds", 0, "plan", "experiment"), "Y"),
                                  (("rounds", 1, "posterior"), None),
                                  (("rounds", 1, "brier"), [])):
            run = build(self.table, [X, Y])
            target = run
            for name in path[:-1]:
                target = target[name]
            self.assertNotEqual(json.dumps(target[path[-1]]), json.dumps(replacement))
            target[path[-1]] = replacement
            with self.assertRaisesRegex(ValueError, "does not replay"):
                replay(run)

    def test_anchor_rejects_valid_alternatives(self):
        base = build(self.table, [X])
        for run in (build(self.table), build(self.table, [dict(X, bit=1)]),
                    build(dict(self.table, budget=4), [X])):
            replay(run)
            with self.assertRaisesRegex(ValueError, "changed"):
                replay(run, base)

    def test_commands(self):
        def cli(*args, ok=True):
            proc = subprocess.run([sys.executable, "-m", "asdn.session", *args],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
            if ok:
                return json.loads(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)

        with tempfile.TemporaryDirectory() as directory:
            files = [Path(directory) / str(i) for i in range(4)]
            cli("start", MENU, files[0])
            original = files[0].read_bytes()
            cli("start", MENU, files[0], ok=False)
            for i, obs in enumerate((X, Y, Z)):
                cli("observe", files[i], files[i+1], "--experiment", obs["experiment"],
                    "--id", obs["id"], "--bit", str(obs["bit"]))
            self.assertEqual(original, files[0].read_bytes())
            self.assertEqual(cli("replay", files[3], "--extends", files[1])["status"],
                             "model_conflict")
            bad = Path(directory) / "bad"
            for text in ('{"a":1,"a":2}', '{"a":NaN}', '{"a":1.0}', 'null'):
                bad.write_text(text, encoding="utf8")
                cli("replay", files[3], "--extends", bad, ok=False)
