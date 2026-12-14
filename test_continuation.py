"""Offline controller tests. The transport is scripted, no agent is contacted."""

import json
import tempfile
import unittest
from pathlib import Path

from asdn.continuation import Continuation, check_rule


OLD = ["A"] + ["undecided"] * 3 + ["B"] * 3
NEW = ["A"] + ["neither"] * 3 + ["B"] * 3
PUBLIC = dict(n=6, threshold=4, question="Which cases are covered?", record="Six binary decisions.")


def response(action, labels=None):
    v = dict(action=action, reason="synthetic test")
    if action != "stop":
        v["question"] = "What follows?"
    if labels is not None:
        v["labels"] = labels
    return json.dumps(v).encode()


class Script:
    def __init__(self):
        self.sent = []
        self.pending = {}

    def submit(self, request, body):
        self.sent.append(body)
        step = [response("check", OLD), response("challenge"),
                response("revise", NEW), response("stop")][len(body["history"])]
        self.pending[request] = dict(request=request, raw=step, audit="clean")
        return None

    def lookup(self, request):
        return self.pending.get(request)


class Controller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.run = Continuation(self.path, "private-id", PUBLIC, 5)
        self.start = self.run.replay()["head"]

    def test_restart_every_step(self):
        adapter = Script()
        state = self.run.replay()
        for _ in range(8):
            fresh = Continuation(self.path, "private-id", PUBLIC, 5)
            state = fresh.tick(state["head"], adapter)
        self.assertEqual((state["status"], state["calls"]), ("agent_stop", 4))
        self.assertEqual(state["history"][0]["result"]["counts"]["undecided"], 41)
        self.assertEqual(state["history"][2]["result"]["counts"]["correct"], 64)
        self.assertEqual(adapter.sent[3]["history"], state["history"][:3])
        self.assertNotIn("private-id", json.dumps(adapter.sent))
        self.assertEqual(self.run.tick(state["head"], adapter), state)
        self.assertEqual(len(adapter.sent), 4)

    def test_crash_after_submission_and_stale_callback(self):
        class Crash(Script):
            def submit(self, request, body):
                super().submit(request, body)
                raise TimeoutError()
        transport = Crash()
        with self.assertRaises(TimeoutError):
            self.run.tick(self.start, transport)
        pending = self.run.replay()
        self.assertEqual(pending["status"], "lookup_only")
        with self.assertRaises(ValueError):
            self.run.reserve(pending["head"])
        with self.assertRaises(ValueError):
            self.run.receive(self.start, b"{}", "clean")
        ready = self.run.tick(pending["head"], transport)
        self.assertEqual(ready["calls"], 1)
        self.assertEqual(len(transport.sent), 1)
        with self.assertRaises(ValueError):
            self.run.receive(pending["head"], response("stop"), "clean")

    def test_ambiguous_delivery_does_not_retry(self):
        token, _ = self.run.reserve(self.start)
        transport = Script()
        self.assertEqual(self.run.tick(token, transport)["status"], "lookup_only")
        self.assertEqual(transport.sent, [])

    def test_missing_audit_blocks_and_preserves_first(self):
        req, _ = self.run.reserve(self.start)
        raw = response("stop")
        state = self.run.receive(req, raw)
        self.assertEqual(state["status"], "audit_stop")
        self.assertIn(raw.hex(), (self.path / "000.answer.json").read_text())
        with self.assertRaises(ValueError):
            self.run.reserve(state["head"])

    def test_budget_is_not_an_agent_stop(self):
        run = Continuation(self.path, "run", PUBLIC, 1)
        req, _ = run.reserve(run.replay()["head"])
        state = run.receive(req, response("check", NEW), "clean")
        self.assertEqual(state["status"], "budget_stop")
        with self.assertRaises(ValueError):
            self.run.replay()
        with self.assertRaises(ValueError):
            run.reserve(state["head"])

    def test_first_successor_can_challenge_inherited_evidence(self):
        req, _ = self.run.reserve(self.start)
        result = self.run.receive(req, response("challenge"), "clean")
        self.assertEqual(result["status"], "ready")
        _, body = self.run.reserve(result["head"])
        self.assertEqual(body["history"][0]["action"], "challenge")

    def test_first_successor_can_revise_inherited_rule(self):
        req, _ = self.run.reserve(self.start)
        state = self.run.receive(req, response("revise", NEW), "clean")
        self.assertEqual(state["history"][0]["result"]["counts"]["correct"], 64)

    def test_no_untrusted_budget(self):
        req, _ = self.run.reserve(self.start)
        state = self.run.receive(req, b'{"action":"stop","reason":"ok","limit":99}', "clean")
        self.assertEqual(state["status"], "invalid_stop")
        (self.path / "002.request.json").write_text("{}")
        with self.assertRaises(ValueError):
            self.run.replay()

    def test_duplicate_rule_stops(self):
        req, _ = self.run.reserve(self.start)
        state = self.run.receive(req, response("check", OLD), "clean")
        req, _ = self.run.reserve(state["head"])
        state = self.run.receive(req, response("revise", OLD), "clean")
        self.assertEqual(state["status"], "invalid_stop")

    def test_scope_and_counterexamples(self):
        self.assertEqual(check_rule(3, 2, ["A","neither","A","B"])["conflicting_k"], [2])
        for n, t, labels in [(True,1,NEW), (6,0,NEW), (6,4,["B"]), (13,4,["A"]*14)]:
            with self.assertRaises(ValueError):
                check_rule(n, t, labels)
        with self.assertRaises(ValueError):
            self.run.reserve(None)
