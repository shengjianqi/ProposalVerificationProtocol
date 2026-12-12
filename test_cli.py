"""Offline acceptance tests using the real CLI and temporary event logs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.old = Path(temp.name) / "trusted log.json"
        self.new = Path(temp.name) / "candidate.json"
        self.events = json.loads((ROOT / "examples/phase.json").read_text(encoding="utf-8"))
        self.write(self.old, self.events[:2])
        self.write(self.new, self.events)

    @staticmethod
    def write(path, events):
        path.write_text(json.dumps(events), encoding="utf-8")

    def cli(self, *options, error=None):
        result = subprocess.run(
            [sys.executable, str(ROOT / "pvp.py"), str(self.new), *options],
            capture_output=True, text=True, timeout=10,
        )
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            return json.loads(result.stdout)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn(error, result.stderr)

    def test_append_and_equivalent_formatting(self):
        self.old.write_text(json.dumps(self.events[:2], indent=4, sort_keys=True),
                            encoding="utf-8-sig")
        self.assertEqual(self.cli("--extends", self.old), self.cli())
        self.assertEqual(self.cli("--extends", self.old)[-1]["gain"], "18/25")

    def test_empty_and_unchanged_baselines(self):
        for previous in ([], self.events):
            self.write(self.old, previous)
            self.assertEqual(self.cli("--extends", self.old), self.cli())

    def test_hidden_edit_with_unchanged_trace(self):
        original = self.cli()
        self.events[0]["scope"] = "Different assumptions"
        self.write(self.new, self.events)
        self.assertEqual(self.cli(), original)
        self.cli("--extends", self.old, error="changed event 1")

    def test_truncation_and_reordering(self):
        self.write(self.new, self.events[:1])
        self.cli("--extends", self.old, error="shorter")
        self.write(self.new, [self.events[i] for i in (0, 2, 1)])
        self.cli("--extends", self.old, error="changed event 2")

    def test_both_logs_require_full_validation(self):
        self.write(self.old, self.events + [self.events[0]])
        self.cli("--extends", self.old, error="baseline")
        self.write(self.old, self.events[:2])
        self.write(self.new, self.events + [self.events[0]])
        self.cli("--extends", self.old, error="event 4")
        self.cli("--extends", self.old, "--at", "1", error="--at")

    def test_boolean_cannot_replace_integer(self):
        self.events[1]["evidence"]["numerator"] = True
        self.write(self.new, self.events)
        self.cli("--extends", self.old, error="expected integers")

    def test_malformed_input(self):
        for raw in (b"\xff", b'[{"id":"a","id":"b"}]', b"[NaN]", b"[" * 5000):
            with self.subTest(raw=raw[:16]):
                self.new.write_bytes(raw)
                self.cli("--extends", self.old, error="invalid log")


if __name__ == "__main__":
    unittest.main()
