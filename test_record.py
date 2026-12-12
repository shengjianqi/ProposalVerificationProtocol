"""Reproduce the author and reader workflows without using a Git checkout."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / "examples" / "averages"


class RecordTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.events = sorted(EXAMPLE.glob("*.json"))
        self.assertEqual(len(self.events), 4)

    def cli(self, *args, tool="record.py", error=None):
        run = subprocess.run([sys.executable, str(ROOT / tool), *args], cwd=self.work,
                             capture_output=True, text=True, timeout=15)
        if error is None:
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stderr, "")
            return json.loads(run.stdout)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stdout, "")
        self.assertNotIn("Traceback", run.stderr)
        self.assertIn(error, run.stderr)

    def test_from_empty_to_reuse(self):
        self.cli("init", "empty.json")
        self.assertEqual(self.cli("empty.json", tool="pvp.py"), [])
        self.cli("append", "empty.json", "old.json", *self.events[:3])
        old = (self.work / "old.json").read_bytes()
        self.cli("append", "old.json", "new.json", self.events[3])
        self.assertEqual((self.work / "old.json").read_bytes(), old)
        trace = self.cli("new.json", "--extends", "old.json", tool="pvp.py")
        self.assertEqual([row["state"] for row in trace],
                         ["open", "supported", "disputed", "challenged"])
        self.assertEqual(self.cli("new.json", "--at", "3", tool="pvp.py"), trace[:3])
        view = self.cli("inspect", "new.json", "pooled")
        self.assertEqual(view["state"], "challenged")
        self.assertEqual(view["proposal"]["id"], "pooled")
        self.assertEqual(view["events"], 4)
        self.assertEqual(len(view["active"]), 1)
        check = view["active"][0]
        self.assertEqual(check["event"]["id"], "all-readings")
        self.assertTrue(check["result"]["reported_only"])
        self.assertIn("6.5", check["event"]["evidence"]["observation"])

    def test_machine_result_and_unrelated_claim(self):
        log = ROOT / "examples" / "phase.json"
        self.cli("append", log, "combined.json", self.events[0])
        view = self.cli("inspect", "combined.json", "gain")
        self.assertEqual(view["state"], "challenged")
        self.assertEqual([item["result"]["gain"] for item in view["active"]], ["2", "18/25"])
        self.assertEqual(view["active"][0]["result"]["action"], "inconclusive")
        self.assertEqual(self.cli("inspect", "combined.json", "pooled")["active"], [])
        self.cli("inspect", "combined.json", "absent", error="unknown claim")

    def test_invalid_batch_and_overwrite(self):
        self.cli("init", "base.json")
        original = (self.work / "base.json").read_bytes()
        self.cli("init", "base.json", error="already exists")
        self.cli("append", "base.json", "base.json", self.events[0], error="already exists")
        self.assertEqual((self.work / "base.json").read_bytes(), original)
        self.cli("append", "base.json", "bad.json", self.events[0], self.events[3],
                 error="check not active")
        self.cli("append", "base.json", "bad.json", "base.json", error="event object")
        self.assertFalse((self.work / "bad.json").exists())

    def test_bad_tail_cannot_be_hidden_by_inspection(self):
        events = [json.loads(path.read_text(encoding="utf-8")) for path in self.events]
        events.append(events[1])
        (self.work / "edited.json").write_text(json.dumps(events), encoding="utf-8")
        self.cli("inspect", "edited.json", "pooled", error="duplicate event ID")
