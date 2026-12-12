"""Regression checks for the release checker using disposable Git repositories."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import check_release as release


class Candidate(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name).resolve() / "example repo"
        self.source.mkdir()
        release.git(self.source, "init", "-q")
        self.example = self.source / "sample.txt"
        self.example.write_bytes(b"original")
        release.git(self.source, "add", "sample.txt")
        release.git(self.source, "-c", "user.name=Fixture", "-c",
                    "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                    "commit", "-qm", "fixture")
        self.head = release.clean_head(self.source)

    def test_rejects_untracked_and_staged_changes(self):
        extra = self.source / "extra.txt"
        extra.write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "clean checkout"):
            release.check(self.source, False)
        release.git(self.source, "add", "extra.txt")
        with self.assertRaisesRegex(ValueError, "clean checkout"):
            release.check(self.source, False)

    def test_fresh_copy_of_detached_shallow_head(self):
        shallow = self.source.parent / "shallow"
        release.git(self.source, "clone", "--no-local", "--depth=1",
                    str(self.source), str(shallow))
        release.git(shallow, "checkout", "--detach", self.head)

        def inspect(root, temp, commit, schema):
            self.assertEqual(root.parent, temp)
            self.assertNotEqual(root, shallow)
            self.assertEqual(release.clean_head(root), self.head)
            self.assertEqual(commit, self.head)
            self.assertTrue(schema)
            return root

        with patch.object(release, "exercise", inspect):
            isolated = release.check(shallow, True, self.head)
        self.assertFalse(isolated.exists())

    def test_revision_mismatch_precedes_clone_and_execution(self):
        with patch.object(release.tempfile, "TemporaryDirectory") as clone, \
                patch.object(release, "exercise") as exercise:
            for revision in ("", "HEAD", self.head[:12], "0"*len(self.head)):
                with self.subTest(revision=revision), self.assertRaisesRegex(
                        ValueError, "full commit ID"):
                    release.check(self.source, False, revision)
            clone.assert_not_called()
            exercise.assert_not_called()

    def test_cli_rejects_an_earlier_reviewed_commit(self):
        shutil.copyfile(release.__file__, self.source / "check_release.py")
        release.git(self.source, "add", "check_release.py")
        release.git(self.source, "-c", "user.name=Fixture", "-c",
                    "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                    "commit", "-qm", "new head")
        proc = subprocess.run([sys.executable, "-B", "check_release.py",
                               "--revision", self.head], cwd=self.source,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("full commit ID", proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn("Traceback", proc.stderr)

    def test_detects_source_change_during_run(self):
        def change(*args):
            self.example.write_bytes(b"changed")

        with patch.object(release, "exercise", change), self.assertRaisesRegex(
                ValueError, "clean checkout"):
            release.check(self.source, False)
        self.assertEqual(self.example.read_bytes(), b"changed")

    def test_digest_version_and_commit_are_pinned(self):
        receipt = dict(commit=self.head, protocol_version=release.VERSION,
                       source_sha256=release.PHASE_SOURCE, trace_sha256=release.PHASE_TRACE)
        release.validate_phase(receipt, self.head)
        for key in receipt:
            with self.subTest(key=key), self.assertRaises(ValueError):
                release.validate_phase(dict(receipt, **{key: "changed"}), self.head)

    def test_empty_suite_fails_closed(self):
        empty = subprocess.CompletedProcess([], 0, "", "Ran 0 tests in 0s\nOK\n")
        with patch.object(release, "run", return_value=empty), self.assertRaisesRegex(
                ValueError, "no tests"):
            release.suite(self.source, "-m", "unittest")
