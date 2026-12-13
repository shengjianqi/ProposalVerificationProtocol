"""Regression checks. All records below are synthetic."""

from fractions import Fraction as F
from itertools import product
import json
from math import factorial
from pathlib import Path
import unittest

from asdn.discovery import advance, design
from asdn.candidates import generate


def load(name):
    return json.loads(
        (
            Path(__file__).parent / "asdn/examples/discovery" / (name + ".json")
        ).read_bytes()
    )


class TestLoop(unittest.TestCase):
    def setUp(self):
        self.t, self.h = load("task"), load("candidate")

    def plan(self):
        return design(self.t, self.h)

    def test_reproduce(self):
        p = self.plan()
        self.assertTrue(p["screen"][0]["distinct_from_each_reference"])
        self.assertAlmostEqual(p["adaptive_expected_bits"], 0.30145148819880263)
        witness = p["pair_limits"][-1]["cheapest_disagreement"]
        self.assertEqual(
            witness,
            dict(cost=1, if_observed=[], query="cross1", predict_one=["1/4", "3/4"]),
        )
        self.assertEqual(p["next"], "cross1")
        self.assertEqual(p["weights"], ["3/23", "10/23", "10/23"])
        self.assertEqual(p["options"][0]["predict_one"], ["1/2", "1/4", "3/4"])
        self.assertAlmostEqual(p["adaptive_expected_bits"], p["fixed_expected_bits"])
        q = advance(self.t, self.h, p, "cross1", 0)
        self.assertEqual(q["weights"], ["3/23", "15/23", "5/23"])
        v = advance(self.t, self.h, q, "cross2", 1)
        self.assertEqual(v["weights"], ["18/193", "315/386", "35/386"])
        self.assertEqual(v["remaining"], 0)
        self.assertEqual(v["status"], "no_affordable_record")

    def test_opposite_reading(self):
        p = self.plan()
        a, b = (advance(self.t, self.h, p, p["next"], y) for y in (0, 1))
        self.assertEqual(a["weights"][1], b["weights"][2])
        self.assertNotEqual(a["weights"][1], b["weights"][1])

    def test_joint_only(self):
        self.t["history"] = []
        self.t["menu"] = self.t["menu"][:2]
        self.t["budget"] = 1
        self.assertEqual(self.plan()["status"], "indistinguishable")
        self.t["budget"] = 2
        p = self.plan()
        self.assertTrue(all(r["immediate_bits"] == 0 for r in p["options"]))
        self.assertGreater(p["adaptive_expected_bits"], 0)
        self.assertEqual(p["unseparated_pairs"], [["shared", "instrument"]])
        self.assertEqual(p["screen"][0]["equivalent_references"], ["shared"])
        self.assertEqual(p["pair_limits"][-1]["cheapest_disagreement"]["cost"], 2)
        self.assertEqual(
            len(p["pair_limits"][-1]["cheapest_disagreement"]["if_observed"]), 1
        )

    def test_confounded(self):
        self.t["references"] = self.t["references"][1:]
        self.t["menu"] = self.t["menu"][:1]
        p = self.plan()
        self.assertIsNone(p["next"])
        self.assertEqual(p["pair_limits"][0]["min_equal_prior_error"], "1/2")

    def test_rules(self):
        report = generate(self.t)
        self.assertEqual(len(report["trials"]), 2)
        self.assertTrue(report["selected"])
        self.assertEqual(report["selected"]["models"][0]["group_by"], ["instrument"])
        self.assertEqual(design(self.t, report["selected"])["next"], "cross1")
        self.t["menu"] = self.t["menu"][:1]
        self.assertIsNone(generate(self.t)["selected"])

    def test_rule_audit(self):
        report = generate(self.t, self.h)
        row = report["audit"]["comparisons"][0]
        self.assertTrue(row["distinct_from_each_reference"])
        self.assertEqual(row["rule_status"], "equivalent")
        self.assertEqual(row["vs_rule_tv"], "0")
        self.h["models"][0]["group_by"] = ["instrument", "condition"]
        other = generate(self.t, self.h)
        self.assertEqual(report["trials"], other["trials"])
        self.assertEqual(report["selected"], other["selected"])
        self.assertEqual(other["audit"]["comparisons"][0]["rule_status"], "separable")
        self.t["menu"] = self.t["menu"][:1]
        self.assertEqual(
            generate(self.t, self.h)["audit"]["comparisons"][0]["rule_status"],
            "abstained",
        )

    def test_cli_replay(self):
        import subprocess
        import sys
        import tempfile

        here = Path(__file__).parent
        sample = here / "asdn/examples/discovery"

        def run(module, *args):
            return subprocess.run(
                [sys.executable, "-B", "-m", "asdn." + module, *map(str, args)],
                cwd=here,
                capture_output=True,
                text=True,
            )

        with tempfile.TemporaryDirectory() as tmp:
            task = sample / "task.json"
            model = sample / "candidate.json"
            first, second, trial = [
                Path(tmp) / name for name in ("one", "two", "audit")
            ]
            proc = run("discovery", task, model, first)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(run("discovery", task, model, first).returncode, 2)
            self.assertEqual(
                run(
                    "discovery", task, model, second, "--observe", first, "repeat", 1
                ).returncode,
                2,
            )
            self.assertFalse(second.exists())
            proc = run(
                "discovery", task, model, second, "--observe", first, "cross1", 0
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(second.read_bytes())["next"], "cross2")
            proc = run("candidates", task, trial, "--compare", model)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(
                json.loads(trial.read_bytes())["audit"]["comparisons"][0]["vs_rule_tv"],
                "0",
            )

    def test_invalid_proposal(self):
        self.h["models"][0]["challenge"] = ""
        with self.assertRaises(ValueError):
            self.plan()
        self.h = load("candidate")
        self.h["models"][0]["group_by"] = ["condition"]
        with self.assertRaises(ValueError):
            self.plan()

    def test_changed_task(self):
        p = self.plan()
        self.t["budget"] = 1
        with self.assertRaises(ValueError):
            advance(self.t, self.h, p, "cross1", 0)

    def test_cost(self):
        self.t["menu"][1]["cost"] = 3
        p = self.plan()
        self.assertNotIn("cross1", [r["id"] for r in p["options"]])
        self.t["budget"] = 0
        self.assertIsNone(self.plan()["next"])

    def test_reject_reveal(self):
        p = self.plan()
        with self.assertRaises(ValueError):
            advance(self.t, self.h, p, "repeat", 1)
        q = advance(self.t, self.h, p, "cross1", 1)
        with self.assertRaises(ValueError):
            advance(self.t, self.h, q, "cross1", 0)
        p["weights"][0] = "0"
        with self.assertRaises(ValueError):
            advance(self.t, self.h, p, "cross1", 1)
        self.t["menu"][0]["y"] = 1
        with self.assertRaises(ValueError):
            self.plan()

    def test_pair_limits_by_exhaustive_trees(self):
        # Independently integrate Bernoulli probabilities and enumerate every two-query policy.
        menu = self.t["menu"]

        def likelihood(rows, col):
            value = F(1)
            for k in set(x[col] for x, y in rows):
                ys = [y for x, y in rows if x[col] == k]
                value *= F(
                    factorial(sum(ys)) * factorial(len(ys) - sum(ys)),
                    factorial(1 + len(ys)),
                )
            return value

        init = [(r["x"], r["y"]) for r in self.t["history"]]
        base = [likelihood(init, i) for i in range(2)]
        best = F(1, 2)
        for first, zero, one in product(range(len(menu)), repeat=3):
            if first in (zero, one):
                continue
            err = F(0)
            for y, z in product((0, 1), repeat=2):
                rows = init + [(menu[first]["x"], y), (menu[(zero, one)[y]]["x"], z)]
                err += min(likelihood(rows, i) / base[i] for i in range(2)) / 2
            best = min(best, err)
        self.assertEqual(
            best, F(self.plan()["pair_limits"][-1]["min_equal_prior_error"])
        )
        self.assertEqual(best, F(37, 160))


if __name__ == "__main__":
    unittest.main()
