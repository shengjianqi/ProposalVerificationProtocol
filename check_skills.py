"""Optional Agent Skills reference checks in disposable projects."""
from pathlib import Path
import tempfile
import unittest

from skills_ref import read_properties, validate

from manage_skill import HOSTS, ROOT, SKILLS, manage


class SkillContract(unittest.TestCase):
    def metadata(self, directory):
        self.assertEqual(validate(directory), [], str(directory))
        props = read_properties(directory)
        self.assertEqual(props.name, directory.name)
        self.assertTrue(props.description.strip())
        return props.name, props.description

    def test_source_install_and_update(self):
        for skill in SKILLS:
            source = self.metadata(ROOT / "skills" / skill)
            for host, directory in HOSTS.items():
                with self.subTest(skill=skill, host=host), tempfile.TemporaryDirectory() as tmp:
                    project = Path(tmp).resolve() / "empty project"
                    project.mkdir()
                    folder = project / directory / "skills" / skill
                    for action in ("install", "update"):
                        manage(action, host, skill, project)
                        self.assertEqual(self.metadata(folder), source)
                        manage("check", host, skill, project)
                    manage("remove", host, skill, project)
                    self.assertFalse(folder.exists())

    def test_rejects_missing_description_and_wrong_folder_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "example"
            folder.mkdir()
            path = folder / "SKILL.md"
            for front in ("name: example", "name: mismatch\ndescription: Example skill"):
                path.write_text(f"---\n{front}\n---\nBody\n", encoding="utf8")
                self.assertTrue(validate(folder), front)


if __name__ == "__main__":
    unittest.main()
