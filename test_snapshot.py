"""Exercise snapshot provenance in a disposable, independent Git repository."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.log = self.repo / "my log.json"
        self.manifest = self.repo / "snapshot.json"
        self.events = json.loads((ROOT / "examples/phase.json").read_text(encoding="utf-8"))
        self.git("init", "-q")
        self.save(self.log, self.events[:2])
        self.initial = self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def commit(self):
        self.git("add", "--", self.log.name)
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "test log")
        return self.git("rev-parse", "HEAD")

    @staticmethod
    def save(path, value):
        path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")

    def cli(self, action, *options, error=None):
        result = subprocess.run(
            [sys.executable, str(ROOT / "snapshot.py"), action, self.log.name,
             self.manifest.name, *options], cwd=self.repo, capture_output=True,
            text=True, timeout=15,
        )
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn(error, result.stderr)

    def test_replay_previous_revision_after_append(self):
        receipt = self.cli("create")
        self.assertEqual(receipt["commit"], self.initial)
        self.assertEqual(receipt["events"], 2)
        raw = subprocess.check_output(["git", "show", "HEAD:" + self.log.name], cwd=self.repo)
        self.assertEqual(receipt["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(receipt["format"], "pvp.snapshot.v1")
        self.assertEqual(receipt["protocol_version"], "0.1.0")
        self.assertEqual(receipt["path"], self.log.name)
        self.assertEqual(self.cli("verify"), receipt)
        self.save(self.log, self.events)
        self.commit()
        self.cli("verify", error="mismatch")
        self.assertEqual(self.cli("verify", "--revision", self.initial), receipt)

    def test_modified_history_or_invalid_tail(self):
        self.cli("create")
        self.events[0]["scope"] = "Another assumption"
        self.save(self.log, self.events)
        self.cli("verify", error="prefix")
        self.save(self.log, [self.events[0], self.events[0]])
        self.cli("verify", error="duplicate event ID")

    def test_create_requires_committed_contents_and_new_file(self):
        self.save(self.log, self.events)
        self.cli("create", error="uncommitted")
        self.assertFalse(self.manifest.exists())
        self.save(self.log, self.events[:2])
        self.cli("create")
        data = self.manifest.read_bytes()
        self.cli("create", error="already exists")
        self.assertEqual(self.manifest.read_bytes(), data)

    def test_receipt_is_data_only(self):
        original = self.cli("create")
        for key, value in (("commit", "--help"), ("path", "../elsewhere.json"),
                           ("events", 2.0), ("protocol_version", "0.0.0"),
                           ("source_sha256", "a" * 64), ("trace_sha256", "b" * 64),
                           ("extra", True)):
            with self.subTest(key=key):
                self.save(self.manifest, {**original, key: value})
                self.cli("verify", error="mismatch")
        self.manifest.write_text('{"events":2,"events":2}', encoding="utf-8")
        self.cli("verify", error="duplicate field")

    def test_require_full_commit_and_tracked_log(self):
        for revision in ("--help", self.initial[:7], self.git("rev-parse", "HEAD^{tree}")):
            self.cli("create", "--revision=" + revision, error="commit")
        self.log = self.repo / "absent.json"
        self.cli("create", error="blob")

    def test_reject_paths_outside_checkout(self):
        result = subprocess.run([sys.executable, str(ROOT / "snapshot.py"), "create",
                                 "../absent.json", self.manifest.name],
                                cwd=self.repo, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 2)
        self.assertIn("repository-relative", result.stderr)
        self.assertFalse(self.manifest.exists())

    def test_reject_redirected_log(self):
        alias = self.repo / "alias.json"
        try:
            alias.symlink_to(self.log)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        self.log = alias
        self.cli("create", error="symlinks")
        self.assertFalse(self.manifest.exists())
