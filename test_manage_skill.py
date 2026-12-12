"""Exercise only disposable project directories, without launching an agent."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import manage_skill as manager


class ProjectSkills(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "empty project"
        self.project.mkdir()
        self.skill = "propose-claim"
        self.folder = self.project / ".agents" / "skills" / self.skill

    def command(self, *args, ok=True):
        proc = subprocess.run([sys.executable, "-B", *args], cwd=self.project,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        if ok:
            return json.loads(proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)

    def manage(self, action, **kwargs):
        return self.command(manager.ROOT / "manage_skill.py", action, "codex",
                            self.skill, self.project, **kwargs)

    def test_both_hosts_outside_checkout(self):
        claim, verify = json.loads((manager.ROOT / "template/log.json").read_text(encoding="utf8"))
        for name, event in (("proposal.json", claim), ("report.json", verify)):
            (self.project / name).write_text(json.dumps(event), encoding="utf8")
        for host, directory in (("codex", ".agents"), ("claude", ".claude")):
            paths = {}
            for skill in manager.SKILLS:
                folder = Path(directory) / "skills" / skill
                manager.manage("install", host, skill, self.project)
                guide = (self.project / folder / "SKILL.md").read_text(encoding="utf8")
                self.assertIn(f"name: {skill}\n", guide)
                self.assertIn(f"python -B {folder.as_posix()}/record.py", guide)
                self.assertIn(f"{folder.as_posix()}/PROTOCOL.md", guide)
                self.assertIn(f"python -B {folder.as_posix()}/pvp.py", guide)
                paths[skill] = folder
            p, v = paths["propose-claim"], paths["verify-claim"]
            empty, prior, log = [host + suffix for suffix in ("0.json", "1.json", "2.json")]
            self.command(p / "record.py", "init", empty)
            self.command(p / "record.py", "append", empty, prior, "proposal.json")
            self.assertEqual(self.command(p / "pvp.py", prior, "--extends", empty)[0]["state"],
                             "open")
            self.command(v / "record.py", "inspect", prior, claim["id"])
            self.command(v / "record.py", "append", prior, log, "report.json")
            result = self.command(v / "pvp.py", log, "--extends", prior)[-1]
            self.assertTrue(result["reported_only"])
            self.assertEqual(result["state"], "challenged")
            for skill in paths:
                for action in ("check", "update", "remove"):
                    manager.manage(action, host, skill, self.project)
                self.assertFalse((self.project / paths[skill]).exists())
            self.assertTrue((self.project / log).is_file())

    def test_installed_protocol_from_project_root(self):
        for host, directory in manager.HOSTS.items():
            for skill in manager.SKILLS:
                with self.subTest(host=host, skill=skill):
                    manager.manage("install", host, skill, self.project)
                    prefix = f"{directory}/skills/{skill}/"
                    folder = self.project / prefix
                    doc = (folder / "PROTOCOL.md").read_text(encoding="utf8")
                    self.assertIn(f"python -B {prefix}pvp.py --version", doc)
                    self.assertIn(f"python -B {prefix}record.py init NEW", doc)
                    self.assertNotRegex(doc, r"python (?:pvp|record)\.py")
                    self.assertIn("from the PVP source checkout", doc)
                    for path in ("examples/phase.json", "test_pvp.py", "schemas/pvp-"):
                        self.assertIn("PVP source checkout, `" + path, doc)
                    for link in re.findall(r"\]\(([^)]+)\)", doc):
                        self.assertTrue((folder / link).is_file(), link)
                    trace = self.command(prefix + "pvp.py", prefix + "template.json")
                    self.assertEqual(trace[-1]["state"], "challenged")
                    manager.manage("check", host, skill, self.project)

    def test_cli_and_changed_source(self):
        self.manage("install")
        self.manage("install", ok=False)
        self.manage("check")
        source = self.project / "new checkout"
        for name in ("pvp.py", "record.py", "PROTOCOL.md", "template/log.json",
                     "skills/propose-claim/SKILL.md"):
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(manager.ROOT / name, source / name)
        (source / "PROTOCOL.md").write_text("Test revision\n", encoding="utf8")
        with patch.object(manager, "ROOT", source.resolve()):
            with self.assertRaisesRegex(ValueError, "differs"):
                manager.manage("check", "codex", self.skill, self.project)
            manager.manage("update", "codex", self.skill, self.project)
            manager.manage("check", "codex", self.skill, self.project)
        self.assertEqual((self.folder / "PROTOCOL.md").read_bytes(), b"Test revision\n")
        self.manage("check", ok=False)
        self.manage("update")
        self.manage("check")
        self.manage("remove")

    def test_bad_source_description_cannot_replace_a_working_skill(self):
        self.manage("install")
        guide = (manager.ROOT / "skills" / self.skill / "SKILL.md").resolve()
        original = Path.read_text
        for description in ("", "description:   ", "description: " + "x"*1025):
            def read(path, **kwargs):
                if path == guide:
                    return f"---\nname: {self.skill}\n{description}\n---\nBody\n"
                return original(path, **kwargs)

            with patch.object(Path, "read_text", read), self.assertRaisesRegex(
                    ValueError, "description"):
                manager.manage("update", "codex", self.skill, self.project)
            self.manage("check")

    def test_preserves_local_edits(self):
        self.manage("install")
        path = self.folder / "SKILL.md"
        path.write_text("custom", encoding="utf8")
        for action in ("check", "update", "remove"):
            self.manage(action, ok=False)
            self.assertEqual(path.read_bytes(), b"custom")

    def test_preserves_unmanaged_files(self):
        self.manage("install")
        note = self.folder / "user.json"
        note.write_bytes(b"keep")
        for action in ("update", "remove"):
            self.manage(action, ok=False)
        self.assertEqual(note.read_bytes(), b"keep")

    def test_refuses_unowned_directory(self):
        self.folder.mkdir(parents=True)
        for action in ("install", "update", "remove"):
            self.manage(action, ok=False)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_rejects_redirected_host(self):
        external = self.project.parent / "other"
        external.mkdir()
        try:
            (self.project / ".agents").symlink_to(external, target_is_directory=True)
        except OSError:
            self.skipTest("directory links unavailable")
        self.manage("install", ok=False)
        self.assertEqual(list(external.iterdir()), [])

    def test_rollback_if_activation_fails(self):
        self.manage("install")
        rename = Path.rename

        def fail_activation(path, dest):
            if path.name == "new":
                raise OSError("simulated activation failure")
            return rename(path, dest)

        with patch.object(Path, "rename", fail_activation), self.assertRaises(OSError):
            manager.manage("update", "codex", self.skill, self.project)
        self.manage("check")
