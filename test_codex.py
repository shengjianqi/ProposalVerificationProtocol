"""Protocol fixtures for the optional discovery probe. No host required."""
from io import BytesIO
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_codex as probe


class Discovery(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.project = self.home / "project"
        self.project.mkdir()
        self.skills = [dict(name=s, enabled=True, scope="repo", description="example",
                            path=str(self.project / ".agents" / "skills" / s / "SKILL.md"))
                       for s in probe.SKILLS]

    def result(self, skills):
        return {"data": [dict(cwd=str(self.project), errors=[], skills=skills)]}

    def test_refresh_over_one_connection(self):
        replies = [{"id": 1, "result": {}}, {"method": "skills/changed"}]
        for i, items in enumerate(([], self.skills, self.skills, []), 2):
            replies.append({"id": i, "result": self.result(items)})
        server = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(
            b"".join(json.dumps(r).encode() + b"\n" for r in replies)))
        stages = probe.lifecycle(server, self.project)
        self.assertEqual(stages["install"], sorted(probe.SKILLS))
        self.assertEqual(stages["remove"], [])
        sent = [json.loads(line) for line in server.stdin.getvalue().splitlines()]
        self.assertEqual([r["method"] for r in sent],
                         ["initialize", "initialized"] + ["skills/list"] * 4)
        for message in sent[2:]:
            self.assertEqual(message["params"], {"cwds": [str(self.project)],
                                                 "forceReload": True})

    def test_reject_wrong_scope_path_duplicates_and_stale_results(self):
        first, second = self.skills
        for change in (dict(enabled=False), dict(scope="user"), dict(path="other"),
                       dict(description=" ")):
            with self.assertRaises(ValueError):
                probe.validate(self.project, self.result([dict(first, **change), second]), True)
        for items, expected in (([first], True), ([first, second, first], True),
                                ([second], False)):
            with self.assertRaises(ValueError):
                probe.validate(self.project, self.result(items), expected)

    def test_rpc_fails_on_error_or_eof(self):
        for reply in (b'{"id": 4, "error": {}}\n', b'{"id": 7, "result": {}}\n', b""):
            with self.assertRaises(ValueError):
                probe.rpc(SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(reply)),
                          "skills/list", {}, 4)

    def test_environment_does_not_copy_account_settings(self):
        with patch.object(probe.os, "environ", {"OPENAI_API_KEY": "dummy", "CODEX_HOME": "other"}):
            env = probe.environment(self.home)
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertEqual(Path(env["CODEX_HOME"]), self.home / ".codex")
        self.assertEqual(Path(env["USERPROFILE"]), self.home)
        self.assertEqual(Path(env["HOME"]), self.home)
