"""End-to-end checks for the offline five-reading example."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from asdn import revise, session
from asdn.workflow import workflow
from check_release import validate_workflow


ROOT = Path(__file__).resolve().parent


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.folder = self.temp / "example files"

    def cli(self, *args, cwd=ROOT, ok=True):
        proc = subprocess.run([sys.executable, "-B", "-S", *args], cwd=cwd,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        if ok:
            return json.loads(proc.stdout)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn("Traceback", proc.stderr)

    def test_standalone_and_optional_pvp_produce_identical_science_files(self):
        shutil.copytree(ROOT / "asdn", self.temp / "asdn",
                        ignore=shutil.ignore_patterns("__pycache__"))
        module = ("-m", "asdn.workflow")
        self.cli(*module, "create", self.folder, "--pvp", cwd=self.temp, ok=False)
        self.assertFalse(self.folder.exists())
        basic = self.cli(*module, "create", self.folder, cwd=self.temp)
        self.assertEqual(basic, self.cli(*module, "check", self.folder, cwd=self.temp))
        self.assertTrue(basic["synthetic"])
        self.assertIsNone(basic["pvp"])
        self.assertEqual(len(basic["sha256"]), 7)
        self.assertEqual(basic["experiments"], list("XYZZY"))
        self.assertEqual(basic["cost"], 5)
        self.assertEqual(basic["posterior"],
                         ["9/124", "3/124", "81/124", "27/124", "3/124", "1/124"])
        other = self.temp / "with logs"
        result = self.cli(*module, "create", other, "--pvp")
        self.assertEqual(result, self.cli(*module, "check", other, "--pvp"))
        self.assertEqual(len(result["sha256"]), 9)
        for name in basic["sha256"]:
            self.assertEqual((other/name).read_bytes(), (self.folder/name).read_bytes())
        trace = self.cli("pvp.py", other/"checked.json", "--extends", other/"prior.json")
        self.assertEqual(trace[-1]["state"], "challenged")
        self.assertIs(trace[-1]["reported_only"], True)
        evidence = self.cli("-m", "asdn.bridge", "check", other/"run2.json",
                            other/"run3.json", other/"checked.json", "control")
        self.assertEqual(result["pvp"], evidence)
        self.assertEqual(evidence["check"], "asdn-report-" + result["sha256"]["run3.json"])

    def test_reject_valid_but_different_final_observation(self):
        workflow(self.folder, create=True)
        parent = session.read(self.folder/"run3.json")
        path = self.folder/"rev2.json"
        child = session.read(path)["run"]
        obs = session.observations(child)
        obs[-1]["bit"] = 0
        alternative = revise.build(parent, 2, obs)
        revise.replay(parent, alternative, session.read(self.folder/"rev1.json"))
        path.write_text(json.dumps(alternative), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "unexpected rev2.json"):
            workflow(self.folder, create=False)

    def test_creation_order_and_no_overwrite(self):
        summary = workflow(self.folder, create=True, pvp=True)
        self.assertEqual(list(summary["sha256"]),
                         ["run0.json", "run1.json", "run2.json", "prior.json", "run3.json",
                          "checked.json", "rev0.json", "rev1.json", "rev2.json"])
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        self.cli("-m", "asdn.workflow", "create", self.folder, "--pvp", ok=False)
        self.cli("-m", "asdn.workflow", "check", self.folder, ok=False)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def test_release_pin_checks_history_even_when_both_outputs_agree(self):
        summary = workflow(self.folder, create=True, pvp=True)
        path = self.folder / "run0.json"
        data = session.read(path)
        path.write_text(json.dumps(data, sort_keys=True), encoding="utf8")
        validate_workflow(summary, self.folder)
        data["pending"]["cost"] = True
        path.write_text(json.dumps(data), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "snapshot changed: run0"):
            validate_workflow(summary, self.folder)
        summary["sha256"]["run0.json"] = session.digest(data)
        with self.assertRaisesRegex(ValueError, "summary changed"):
            validate_workflow(summary, self.folder)

    def test_reject_extras_missing_files_and_changed_log(self):
        workflow(self.folder, create=True, pvp=True)
        extra = self.folder/"extra"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "extra files"):
            workflow(self.folder, create=False, pvp=True)
        extra.unlink()
        path = self.folder/"checked.json"
        log = session.read(path)
        log[1]["evidence"]["outcome"] = "support"
        path.write_text(json.dumps(log), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "unexpected checked.json"):
            workflow(self.folder, create=False, pvp=True)
        path.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            workflow(self.folder, create=False, pvp=True)
