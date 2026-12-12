"""Independent synthetic checks of the repeated-reading sensitivity analysis."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from asdn import session
from asdn.dependence import compare


PACKAGE = Path(__file__).resolve().parent / "asdn"


def readings(names, bits):
    return [dict(id=f"r{i}", experiment=name, bit=bit)
            for i, (name, bit) in enumerate(zip(names, bits), 1)]


class Dependence(unittest.TestCase):
    def setUp(self):
        self.table = session.read(PACKAGE / "examples" / "repeats.json")

    def test_posterior_and_next_choice(self):
        run = session.build(self.table, readings("XXX", (1, 1, 1)))
        saved = deepcopy(run)
        report = compare(run)
        self.assertEqual(run, saved)
        self.assertEqual(report["run_sha256"], session.digest(run))
        self.assertEqual(report["models"], ["low", "high"])
        for rate, posterior, likelihood, action in (
                ("0", ["1/28", "27/28"], "7/32", "X"),
                ("1/2", ["25/172", "147/172"], "43/128", "Y"),
                ("1", ["1/4", "3/4"], "1/2", "Y")):
            self.assertEqual(report["copy_probability"][rate],
                             dict(status="pending", first_impossible=None,
                                  likelihood=likelihood, posterior=posterior,
                                  next_experiment=action))

    def test_enumerate_latent_copy_decisions_and_fresh_draws(self):
        # X, Y, X, X. Generate all four fresh bits even when overwritten.
        self.table["schedule"] = list("XYXX")
        masses = {}
        for i, p in enumerate(((F(1, 4), F(1, 3)), (F(3, 4), F(2, 3)))):
            for bits in product((0, 1), repeat=4):
                prob = F(1, 8)  # model prior and two independent fair copy flags
                for bit, q in zip(bits, (p[0], p[1], p[0], p[0])):
                    prob *= q if bit else 1-q
                a, b, c, d = bits
                for third in (a, c):
                    for fourth in (third, d):
                        masses.setdefault((a, b, third, fourth), [0, 0])[i] += prob
        self.assertEqual(len(masses), 16)
        self.assertEqual(sum(map(sum, masses.values())), 1)
        for bits, joint in masses.items():
            run = session.build(self.table, readings("XYXX", bits))
            scores = compare(run)["copy_probability"]
            self.assertEqual(scores["0"]["posterior"], run["rounds"][-1]["posterior"])
            self.assertEqual(scores["1/2"]["posterior"], [str(x/sum(joint)) for x in joint])
            self.assertEqual(scores["1/2"]["likelihood"], str(sum(joint)))
            self.assertEqual(scores["1/2"]["status"], "budget_exhausted")
            self.assertEqual(scores["1"]["first_impossible"],
                             "r3" if bits[2] != bits[0] else "r4" if bits[3] != bits[2] else None)

    def test_replay_before_rescoring(self):
        run = session.build(self.table, readings("XX", (1, 1)))
        run["rounds"][1]["posterior"] = ["1/4", "3/4"]
        with self.assertRaisesRegex(ValueError, "does not replay"):
            compare(run)
        with self.assertRaisesRegex(ValueError, "duplicate observation"):
            session.build(self.table, readings("X", [1])*2)

    def test_conflict_on_first_visit(self):
        original = session.read(PACKAGE / "examples" / "menu.json")
        run = session.build(original, readings("XYZ", (0, 1, 1)))
        for item in compare(run)["copy_probability"].values():
            self.assertEqual(item, dict(status="model_conflict", first_impossible="r3",
                                        likelihood="0", posterior=None, next_experiment=None))

    def test_schedule_and_conditional_agreement(self):
        self.table["menu"].pop()
        obs = readings("X", [0])
        scores = compare(session.build(self.table, obs))["copy_probability"]
        self.assertEqual(scores["1"]["status"], "no_disagreement")
        self.assertEqual(scores["0"]["next_experiment"], "X")
        self.table["schedule"] = [None, "X"]
        scheduled = compare(session.build(self.table, obs))["copy_probability"]
        self.assertEqual(scheduled["1"]["next_experiment"], "X")

    def test_standalone_commands_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(PACKAGE, root/"asdn", ignore=shutil.ignore_patterns("__pycache__"))

            def cli(module, *args, code=0):
                result = subprocess.run([sys.executable, "-B", "-S", "-m", "asdn."+module,
                                         *args], cwd=root, text=True, capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)
                if not code:
                    return json.loads(result.stdout)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)

            cli("session", "start", "asdn/examples/repeats.json", "x0.json")
            for i in range(1, 4):
                cli("session", "observe", f"x{i-1}.json", f"x{i}.json",
                    "--experiment", "X", "--bit", "1", "--id", f"r{i}")
            path = root / "x3.json"
            saved = path.read_bytes()
            self.assertEqual(cli("dependence", path), compare(session.read(path)))
            self.assertEqual(path.read_bytes(), saved)
            path.write_text('{"format":0,"format":1}', encoding="utf8")
            cli("dependence", path, code=2)
