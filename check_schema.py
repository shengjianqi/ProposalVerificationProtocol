"""Development-only checks. The offline reader does not import jsonschema."""
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator

from pvp import PROTOCOL_VERSION, read, replay


ROOT = Path(__file__).resolve().parent


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = read(ROOT / "schemas" / f"pvp-{PROTOCOL_VERSION}.schema.json")
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema)
        cls.proposal, cls.ideal, cls.counter = read(ROOT / "examples/phase.json")
        cls.claim, cls.report = read(ROOT / "template/log.json")
        cls.withdraw = dict(op="verify", id="w", target=cls.claim["id"], method="withdraw",
                            evidence=dict(check=cls.report["id"], reason="fixture correction"))

    def test_valid_logs(self):
        logs = [[], [self.claim, self.report, self.withdraw]]
        logs.append([read(path) for path in sorted((ROOT / "examples/averages").glob("*.json"))])
        for directory in ("examples", "template"):
            logs.extend(read(path) for path in sorted((ROOT / directory).glob("*.json")))
        for log in logs:
            with self.subTest(log=log):
                self.validator.validate(log)
                replay(log)

    def test_invalid_structure(self):
        bad = [None, {}, [None], [dict(self.proposal, id="")],
               [dict(self.proposal, op="accept")], [dict(self.claim, extra=True)],
               [self.claim, dict(self.report, method="unknown")],
               [self.claim, dict(self.report, evidence=dict(self.report["evidence"], outcome="pass"))],
               [self.claim, self.report, dict(self.withdraw, evidence={"check": "v1"})]]
        for field, value in (("N", 65), ("N", True), ("N", 1), ("numerator", 0),
                             ("denominator", 10**9 + 1), ("other", "field")):
            evidence = dict(self.counter["evidence"], **{field: value})
            bad.append([self.proposal, dict(self.counter, evidence=evidence)])
        for log in bad:
            with self.subTest(log=log):
                self.assertFalse(self.validator.is_valid(log))
                with self.assertRaises(ValueError):
                    replay(log)

    def test_replay_only_constraints(self):
        # JSON Schema compares numeric values, so 2.0 satisfies "integer".
        for log in ([self.report], [self.claim, self.claim], [dict(self.claim, scope=" x")],
                    [self.claim, self.withdraw],
                    [self.proposal, dict(self.ideal, evidence=dict(self.ideal["evidence"], N=2.0))],
                    [self.proposal, dict(self.ideal, evidence=dict(self.ideal["evidence"], numerator=2))],
                    [dict(self.proposal, predicate="other"), self.ideal]):
            with self.subTest(log=log):
                self.validator.validate(log)
                with self.assertRaises(ValueError):
                    replay(log)


if __name__ == "__main__":
    unittest.main()
