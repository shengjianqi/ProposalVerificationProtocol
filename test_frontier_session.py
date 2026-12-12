"""Replay the deterministic benchmark trees as frozen ASDN sessions."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from asdn import bridge, dependence, revise, session
from asdn.frontier import frontier, policy_table


X = dict(id="x1", experiment="X", bit=1)
Z = dict(id="z1", experiment="Z", bit=1)


class FrontierSessions(unittest.TestCase):
    def test_replay_every_branch_through_three_trials(self):
        def walk(table, obs, node):
            run = session.replay(session.build(table, obs))
            if isinstance(node, str):
                self.assertIsNone(run["pending"])
                if node == "hit":
                    self.assertEqual(run["status"], "model_conflict")
                    self.assertIsNone(run["rounds"][-1]["posterior"])
                else:
                    self.assertEqual(run["status"], "budget_exhausted")
                    weights = run["rounds"][-1]["posterior"] if obs else table["weights"]
                    self.assertEqual(F(weights["ABC".index(node)]), max(map(F, weights)))
                return
            self.assertEqual(run["pending"]["experiment"], node[0])
            self.assertEqual(run["pending"]["rule"], "frontier")
            for bit in (0, 1):
                item = dict(id=str(len(obs)), experiment=node[0], bit=bit)
                walk(table, obs+[item], node[1+bit])

        for budget in range(4):
            for index, node in enumerate(frontier(budget).values()):
                walk(policy_table(budget, index), [], node)

    def test_unvisited_branches_and_metadata_are_frozen(self):
        run = session.build(policy_table(2, 0), [X])
        for key, value in (("error", "0"), ("detection", "0"), ("shifted_p_one_Z", "1"),
                           ("vertex", False), ("budget", 3), ("schedule", []),
                           ("tree", tuple(run["table"]["tree"]))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                session.replay(dict(run, table=dict(run["table"], **{key: value})))
        altered = deepcopy(run)
        altered["table"]["tree"][1][1] = "B"
        with self.assertRaisesRegex(ValueError, "benchmark"):
            session.replay(altered)
        altered = deepcopy(run)
        altered["table"]["menu"][0]["cost"] = True
        with self.assertRaisesRegex(ValueError, "benchmark"):
            session.replay(altered)
        for invalid in (-1, True, 3):
            with self.assertRaises(ValueError):
                policy_table(2, invalid)

    def test_prefix_and_stop(self):
        table = policy_table(2, 0)
        before = session.build(table, [X])
        other = session.build(policy_table(2, 1), [X])
        self.assertEqual(before["pending"], other["pending"])
        with self.assertRaisesRegex(ValueError, "changed table"):
            session.replay(other, before)
        with self.assertRaisesRegex(ValueError, "unexpected experiment"):
            session.build(table, [X, dict(Z, experiment="Y")])
        with self.assertRaisesRegex(ValueError, "after stop"):
            session.build(table, [X, Z, dict(X, id="late")])
        for row in dependence.compare(before)["copy_probability"].values():
            self.assertEqual(row["next_experiment"], "Z")

    def test_conflict_maps_to_report_and_revision(self):
        table = policy_table(2, 0)
        before = session.build(table, [X])
        after = session.replay(session.build(table, [X, Z]), before)
        claim = bridge.proposal(before, "trial")
        report = bridge.report(before, after, "trial")
        result = bridge.match(before, after, [claim, report], "trial", checking=True)
        self.assertTrue(result["reported_only"])
        self.assertEqual(result["state"], "challenged")
        child = revise.replay(after, revise.build(after, 1))["run"]
        self.assertEqual(child["pending"]["experiment"], "Z")
        self.assertEqual(child["rounds"], [])

    def test_standalone_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(Path(__file__).resolve().parent/"asdn", root/"asdn",
                            ignore=shutil.ignore_patterns("__pycache__"))

            def cli(*args, code=0):
                proc = subprocess.run([sys.executable, "-B", "-S", "-m", "asdn.session",
                                       *args], cwd=root, capture_output=True, text=True)
                self.assertEqual(proc.returncode, code, proc.stderr)
                if not code:
                    return json.loads(proc.stdout)
                self.assertNotIn("Traceback", proc.stderr)

            start = ("start-frontier", "a.json", "--budget", "2", "--vertex", "0")
            self.assertEqual(cli(*start)["pending"]["experiment"], "X")
            cli(*start, code=2)
            step = cli("observe", "a.json", "b.json", "--id", "x1",
                       "--experiment", "X", "--bit", "1")
            self.assertEqual(step["pending"]["experiment"], "Z")
            for bit, leaf in (("0", "C"), ("1", "hit")):
                path = bit+".json"
                end = cli("observe", "b.json", path, "--id", "z1",
                          "--experiment", "Z", "--bit", bit)
                self.assertEqual(end["decision"], leaf)
                self.assertEqual(cli("replay", path, "--extends", "b.json"), end)
