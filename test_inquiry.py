"""Synthetic fixtures for the indexed inquiry journal."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from asdn.inquiry import VERSION, ZERO, Journal, classify, digest, parse, publish


class Released:
    def __init__(self, pairs):
        self.source = digest(pairs)
        self.values = dict(pairs)
        self.reads = []

    def read(self, k):
        self.reads.append(k)
        return self.values[k]


def cfg(provider):
    return {
        "version": VERSION,
        "mode": "historical",
        "actor": "fixture",
        "parent": ZERO,
        "source": provider.source,
        "scope": "Test values",
        "pilot": [[0, 0]],
        "available": [1, 2, 3],
        "budget": 2,
        "per_test": 2,
        "tests": 2,
        "context": {},
    }


def test_blob(rows):
    return json.dumps(
        {
            "decision": "test",
            "reason": "test",
            "question": "compare",
            "A": "a",
            "B": "b",
            "criterion": "smaller error",
            "rows": rows,
        }
    ).encode()


def worker(tmp, phase):
    # Hard exit immediately after write but before the caller receives confirmation.
    from asdn import inquiry as journal

    def crash_after(path, obj):
        publish(path, obj)
        if obj["op"] == phase:
            os._exit(73)

    journal.publish = crash_after
    j = Journal(tmp)
    p = Released([[1, 0.12], [2, 0.21]])
    s = j.start(cfg(p))
    token, _ = j.dispatch(s["head"])
    s = j.receive(token, test_blob([[1, 0.1, 0.2]]))
    s = j.decide(s["head"])
    j.release(s["head"], p)


class Runtime(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.d = Path(self.t.name)
        self.p = Released([[1, 0.12], [2, 0.21], [3, 0.37]])
        self.j = Journal(self.d)
        self.start = self.j.start(cfg(self.p))
        self.token, self.msg = self.j.dispatch(self.start["head"])

    def submit(self, raw):
        result = self.j.receive(self.token, raw)
        return self.j.decide(result["head"])

    def test_crash_recovery(self):
        for op, want in [
            ("start", "ready"),
            ("dispatch", "awaiting"),
            ("reply", "received"),
            ("decision", "committed"),
            ("release", "ready"),
        ]:
            with self.subTest(op=op), tempfile.TemporaryDirectory() as tmp:
                r = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(Path(__file__).resolve()),
                        "worker",
                        tmp,
                        op,
                    ],
                    check=False,
                    timeout=15,
                )
                self.assertEqual(r.returncode, 73)
                j = Journal(tmp)
                s = j.replay()
                self.assertEqual(s["phase"], want)
                self.assertEqual(s["remaining"], 1 if op == "release" else 2)
                self.assertEqual(s["reserved"], int(op == "decision"))
                if op == "dispatch":
                    with self.assertRaises(ValueError):
                        j.dispatch(s["head"])
                if op == "reply":
                    with self.assertRaises(ValueError):
                        j.receive(s["head"], b"{}")
                    self.assertEqual(j.decide(s["head"])["phase"], "committed")
                if op == "release":
                    with self.assertRaises(ValueError):
                        j.release(s["head"], self.p)

    def test_no_early_handoff(self):
        with self.assertRaises(ValueError):
            self.j.handoff(self.token)

    def test_precommit(self):
        with self.assertRaises(ValueError):
            self.j.release(self.token, self.p)
        self.assertEqual(self.p.reads, [])
        self.assertNotIn("0.12", self.msg)

    def test_first_bad_reply(self):
        raw = b'{"decision":"stop","reason":"first","reason":"second"}'
        s = self.submit(raw)
        self.assertEqual(s["phase"], "invalid")
        self.assertEqual(
            bytes.fromhex(
                parse((self.d / "000003.json").read_bytes())["value"]["raw_hex"]
            ),
            raw,
        )
        with self.assertRaises(ValueError):
            self.j.receive(self.token, b"{}")
        with self.assertRaises(ValueError):
            self.j.dispatch(s["head"])

    def test_unavailable(self):
        for rows in [
            [[0, 1, 2]],
            [[4, 1, 2]],
            [[1, 0, 2], [1, 1, 2]],
            [[i, 1, 2] for i in (1, 2, 3)],
            [[True, 1, 2]],
            [[1, 1, 1]],
            [[1, float("inf"), 0]],
        ]:
            self.assertEqual(
                classify(test_blob(rows).hex(), self.j.replay())[0], "invalid"
            )

    def test_interrupted_lookup(self):
        s = self.submit(test_blob([[1, 0, 1], [2, 0, 1]]))
        with (
            patch.object(
                self.p, "read", side_effect=[0.12, RuntimeError("interrupted")]
            ),
            self.assertRaises(RuntimeError),
        ):
            self.j.release(s["head"], self.p)
        self.assertEqual(self.j.replay(), s)
        out = self.j.release(s["head"], self.p)
        self.assertEqual(out["remaining"], 0)
        self.assertEqual(out["task"], "assess")
        with self.assertRaises(ValueError):
            self.j.release(s["head"], self.p)
        self.assertEqual(self.p.reads, [1, 2])

    def test_invalid_source(self):
        s = self.submit(test_blob([[1, 0, 1]]))
        other = Released([[1, 2]])
        with self.assertRaises(ValueError):
            self.j.release(s["head"], other)
        self.assertEqual(other.reads, [])

    def test_budget_and_reuse(self):
        s = self.submit(test_blob([[1, 0, 1]]))
        s = self.j.release(s["head"], self.p)
        self.assertEqual(s["limit"], 1)
        self.assertEqual(classify(test_blob([[1, 0, 1]]).hex(), s)[0], "invalid")
        self.assertEqual(
            classify(test_blob([[2, 0, 1], [3, 0, 1]]).hex(), s)[0], "invalid"
        )

    def test_stop(self):
        s = self.submit(b'{"decision":"stop","reason":"done"}')
        self.assertEqual(s["phase"], "stopped")
        with self.assertRaises(ValueError):
            self.j.dispatch(s["head"])
        with self.assertRaises(ValueError):
            self.j.release(s["head"], self.p)

    def test_source_replay(self):
        s = self.submit(test_blob([[1, 0, 1]]))
        s = self.j.release(s["head"], self.p)
        self.p.values[0] = 0
        self.assertEqual(self.j.verify_source(s["head"], self.p), s)
        self.p.values[1] = 0.17
        with self.assertRaises(ValueError):
            self.j.verify_source(s["head"], self.p)

    def test_changed_event(self):
        f = self.d / "000002.json"
        f.write_bytes(f.read_bytes().replace(b"fixture", b"other"))
        with self.assertRaises(ValueError):
            self.j.replay()

    def test_truncated_chain(self):
        (self.d / "000002.json").unlink()
        with self.assertRaises(ValueError):
            self.j.replay(self.token)

    def test_missing_event(self):
        (self.d / "000001.json").unlink()
        with self.assertRaises(ValueError):
            self.j.replay()

    def test_pinned_head_required(self):
        with self.assertRaises(ValueError):
            self.j.receive(None, b"{}")
        s = self.submit(test_blob([[1, 0, 1]]))
        for head in (None, self.token):
            with self.assertRaises(ValueError):
                self.j.release(head, self.p)
        self.assertEqual(self.p.reads, [])
        self.assertEqual(self.j.replay(s["head"]), s)

    def test_projected_handoff(self):
        s = self.submit(test_blob([[1, 0, 1]]))
        s = self.j.release(s["head"], self.p)
        j = Journal(self.d)
        token, msg = j.dispatch(s["head"])
        record = json.loads(msg.split("\n", 1)[1])
        self.assertEqual(record["history"], s["history"])
        self.assertEqual(record["available"], [2, 3])
        self.assertNotIn("0.21", msg)
        self.assertNotIn(self.p.source, msg)
        s = j.receive(token, test_blob([[2, 0, 1]]))
        s = j.decide(s["head"])
        s = j.release(s["head"], self.p)
        token, msg = j.dispatch(s["head"])
        self.assertEqual(json.loads(msg.split("\n", 1)[1])["available"], [])
        s = j.receive(
            token, b'{"claim":"local","evidence":"two points","limits":"short"}'
        )
        s = j.decide(s["head"])
        self.assertEqual(s["phase"], "complete")
        state = j.handoff(s["head"])
        self.assertEqual(set(state), {"scope", "pilot", "history", "assessment"})
        self.assertEqual(state["history"], s["history"])
        self.assertEqual(state["assessment"], s["decision"])
        self.assertNotIn("0.37", json.dumps(state))
        self.assertEqual(j.replay(s["head"])["remaining"], 0)
        with self.assertRaises(ValueError):
            j.dispatch(s["head"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        worker(*sys.argv[2:])
    else:
        unittest.main()
