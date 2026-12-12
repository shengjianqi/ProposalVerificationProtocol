"""Run the workflow receipt commands against a local fixture commit."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from asdn.workflow import workflow
from check_release import clean_head, git


ROOT = Path(__file__).resolve().parent


class WorkflowReceipt(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.repo = self.home / "reviewed copy"
        self.receipt = self.home / "workflow.json"
        self.repo.mkdir()
        shutil.copytree(ROOT/"asdn", self.repo/"asdn",
                        ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("check_release.py", "pvp.py", "record.py"):
            shutil.copyfile(ROOT/name, self.repo/name)
        git(self.repo, "init", "-q")
        git(self.repo, "add", "--", "asdn", "check_release.py", "pvp.py", "record.py")
        git(self.repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-qm", "synthetic fixture")
        self.head = clean_head(self.repo)

    def cli(self, action, *args, error=None, revision=None, path=None):
        proc = subprocess.run(
            [sys.executable, "-B", "-S", "-m", "asdn.receipt", action, path or self.receipt,
             "--revision", revision or self.head, *args], cwd=self.repo,
            capture_output=True, text=True, timeout=45)
        if error is None:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn("Traceback", proc.stderr)
        self.assertIn(error, proc.stderr)

    def test_roundtrip_and_separate_supplied_folder(self):
        folder = self.home / "supplied"
        example = workflow(folder, create=True, pvp=True)
        receipt = self.cli("create")
        self.assertEqual(receipt["commit"], self.head)
        self.assertEqual(receipt["tree"], git(self.repo, "rev-parse", "HEAD^{tree}"))
        self.assertEqual(receipt["workflow"], example)
        self.assertEqual(receipt, self.cli("verify", "--folder", "../supplied"))
        (folder/"rev1.json").write_text("{}", encoding="utf8")
        self.cli("verify", "--folder", folder, error="unexpected rev1.json")
        self.assertEqual(clean_head(self.repo), self.head)

    def test_mismatched_commit_and_local_edits(self):
        for ref in ("HEAD", self.head[:8], "0"*40):
            self.cli("create", revision=ref, error="full commit ID")
        (self.repo/"asdn"/"examples"/"menu.json").write_text("{}", encoding="utf8")
        self.cli("create", error="clean checkout")
        self.assertFalse(self.receipt.exists())

    def test_reject_changed_metadata_and_duplicate_keys(self):
        original = self.cli("create")
        for key, value in (("commit", "HEAD"), ("tree", "0"*40), ("command", "unused")):
            changed = dict(original, **{key: value})
            self.receipt.write_text(json.dumps(changed), encoding="ascii")
            self.cli("verify", error="receipt differs")
        original["workflow"]["pvp"]["reported_only"] = 1
        self.receipt.write_text(json.dumps(original), encoding="ascii")
        self.cli("verify", error="receipt differs")
        self.receipt.write_text('{"tree":0,"tree":1}', encoding="ascii")
        self.cli("verify", error="duplicate field")

    def test_keep_receipt_separate_and_never_replace(self):
        self.cli("create", path=self.repo/"local.json", error="outside the checkout")
        self.cli("create", "--folder", self.home, error="outside the example")
        self.receipt.write_bytes(b"keep")
        self.cli("create", error="workflow.json")
        self.assertEqual(self.receipt.read_bytes(), b"keep")
