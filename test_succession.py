import unittest
from asdn.succession_demo import synthetic, geomagnetic_counts, window_comparison
import tempfile
from pathlib import Path
from asdn.succession import Session, view, stage, pending, summary, parse, origin


class Tests(unittest.TestCase):
    def test_fixed_rule_on_both_windows(self):
        windows = window_comparison()
        self.assertEqual(windows["apr05_07"]["daily_counts"], [2, 1, 0])
        self.assertEqual(windows["apr12_14"]["daily_counts"], [1, 2, 0])
        for window in windows.values():
            self.assertEqual(window["placements_by_hits"], [162, 61, 1])
            self.assertEqual(window["at_least_one"], 7 * 8 + 7 - 1)
            self.assertEqual(window["total"], 28 * 8)

    def test_demo_restarts_and_filters_each_branch(self):
        result = synthetic(self.path / "demo")
        self.assertEqual(result["summary"]["charged"], 4)
        self.assertEqual(result["summary"]["distinct"], 3)
        self.assertEqual(
            [v["parent_visible"] for v in result["trace"]],
            [False, False, True, False, True, True],
        )
        self.assertEqual(
            [v["own_indices"] for v in result["trace"][-2:]], [[3, 4], [2, 3]]
        )
        self.assertEqual(synthetic(self.path / "second"), result)
        with self.assertRaises(FileExistsError):
            synthetic(self.path / "demo")

    def test_aggregate_calculation(self):
        counts = geomagnetic_counts()
        p = counts["parent"]
        self.assertEqual((p["tail"], p["total"], p["probability"]), (264, 448, "33/56"))
        self.assertEqual(
            p["histogram"],
            {
                "0/3": 66,
                "0/4": 64,
                "1/3": 44,
                "1/4": 10,
                "2/3": 50,
                "2/4": 138,
                "3/3": 8,
                "3/4": 58,
                "4/4": 10,
            },
        )
        self.assertEqual(
            counts["forward"], {"tail": 62, "total": 224, "probability": "31/112"}
        )

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name) / "s"
        self.cfg = dict(
            source="artificial",
            pilot=[[0, [1, 2]]],
            menu=[2, 3, 4, 5],
            parent={"Q": "one"},
            observed=[[1, [91, 92]]],
            cap=2,
            actors=["a", "b"],
            early="a",
            proof="0" * 64,
        )
        self.db = Session(self.path)
        self.h = self.db.start(self.cfg)

    def s(self):
        return Session(self.path).load(self.h)

    def answer(self, a, raw=b'{"request":[2]}', result="ok"):
        self.h = self.db.answer(self.h, a, view(self.s(), a), raw, result=result)

    def commit(self):
        self.answer("a")
        self.answer("b")

    def test_hidden_value_invariance(self):
        changed = dict(self.cfg, observed=[[1, ["marker", 85]]], proof="a" * 64)
        other = Session(self.path / "diff")
        oh = other.start(changed)
        for a in ("a", "b"):
            v = view(other.load(oh), a)
            self.assertEqual(view(self.s(), a), v)
            self.assertFalse(
                {"proof", "early", "observed", "actors", "head"} & v.keys()
            )
            oh = other.answer(oh, a, v, b'{"request":[3]}')
            self.answer(a)
        self.assertEqual(view(self.s(), "b"), view(other.load(oh), "b"))
        self.assertNotEqual(view(self.s(), "a"), view(other.load(oh), "a"))
        self.assertEqual(view(self.s(), "b")["measured"], [1])
        self.assertNotIn("parent_values", view(self.s(), "b"))

    def test_prospective_barrier(self):
        self.answer("a")
        with self.assertRaises(ValueError):
            view(self.s(), "a")
        with self.assertRaises(ValueError):
            pending(self.s())
        with self.assertRaises(ValueError):
            self.db.put(self.h, rows=[[2, 5]])
        self.assertNotIn("parent_values", view(self.s(), "b"))

    def test_failed_branch(self):
        self.commit()
        self.answer("a", b'{"request":[2,3,4]}')
        self.assertEqual(self.s()["stopped"]["a"]["reason"], "invalid")
        self.answer("b")
        self.assertEqual(pending(self.s()), [2])
        self.h = self.db.put(self.h, rows=[[2, [1, 1]]])
        self.answer("b", b'{"decision":"uncertain"}')
        self.assertEqual(summary(self.s())["returned"], ["b"])
        self.assertEqual(summary(self.s())["charged"], 1)

    def test_stop_and_timeout(self):
        self.answer("a", b'{"stop":"no feasible question"}')
        self.answer("b", b"", "timeout")
        report = summary(self.s())
        self.assertEqual(report["charged"], 0)
        self.assertEqual(report["stopped"]["a"]["reason"], "stop")
        self.assertEqual(report["stopped"]["b"]["reason"], "timeout")
        with self.assertRaises(ValueError):
            self.db.put(self.h, report=dict(report, charged=1))
        self.h = self.db.put(self.h, report=report)
        self.assertEqual(stage(self.s()), "closed")
        with self.assertRaises(ValueError):
            self.db.put(self.h, report=report)

    def test_wrong_recipient_and_mutation(self):
        self.commit()
        with self.assertRaises(ValueError):
            view(self.s(), "c")
        with self.assertRaises(ValueError):
            self.db.answer(self.h, "b", view(self.s(), "a"), b"{}")
        v = view(self.s(), "a")
        v["pilot"][0][1][0] = 999
        with self.assertRaises(ValueError):
            self.db.answer(self.h, "a", v, b"{}")

    def test_disjoint_and_overlap(self):
        self.commit()
        self.answer("a", b'{"request":[2,3]}')
        with self.assertRaises(ValueError):
            pending(self.s())
        self.answer("b", b'{"request":[3,4]}')
        self.assertEqual(pending(self.s()), [2, 3, 4])
        for bad in (
            [[2, 1]],
            [[2, 1], [3, 1], [4, 1], [5, 1]],
            [[2, 1], [3, 1], [4, 1], [4, 2]],
        ):
            with self.assertRaises(ValueError):
                self.db.put(self.h, rows=bad)
        self.h = self.db.put(self.h, rows=[[2, "one"], [3, "common"], [4, "other"]])
        self.assertEqual(view(self.s(), "a")["own_values"], [[2, "one"], [3, "common"]])
        self.assertEqual(
            view(self.s(), "b")["own_values"], [[3, "common"], [4, "other"]]
        )
        self.assertEqual(view(self.s(), "b")["parent_values"], self.cfg["observed"])
        self.answer("a", b"invalid")
        self.answer("b", b'{"claim":"uncertain"}')
        self.assertEqual(summary(self.s())["returned"], ["b"])
        self.assertEqual(summary(self.s())["stopped"]["a"]["reason"], "invalid")
        self.assertEqual(summary(self.s())["charged"], 4)
        self.assertEqual(summary(self.s())["distinct"], 3)

    def test_first_answer_and_stale_head(self):
        old = self.h
        self.answer("a", b'{"request":[2],"request":[4]}')
        with self.assertRaises(ValueError):
            self.db.load(old)
        with self.assertRaises(ValueError):
            self.answer("a")
        self.assertEqual(self.s()["stopped"]["a"]["reason"], "invalid")
        f = self.path / "step-01.json"
        self.assertIn(b'"request":[4]', bytes.fromhex(parse(f.read_bytes())["raw"]))
        f.write_text(f.read_text().replace("726571", "616161"))
        with self.assertRaises(ValueError):
            self.s()

    def test_domain(self):
        for bad in ([2, 2], [0, 2], [1], [2.0], [True]):
            with self.assertRaises(ValueError):
                origin(dict(self.cfg, menu=bad))
        self.answer("a", b'{"request":[2,2]}')
        self.answer("b", b'{"request":[true]}')
        self.assertEqual(summary(self.s())["charged"], 0)


if __name__ == "__main__":
    unittest.main()
