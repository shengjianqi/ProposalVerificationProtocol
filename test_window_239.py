"""Public certificate for width-three windows and one late lookup."""
import unittest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from asdn import window_239_verify as cover


class WindowCoverTests(unittest.TestCase):
    def test_integer_certificate(self):
        limit = cover.verify()
        self.assertLess(limit, 2**239)
        self.assertEqual(limit, 882442140292916367708737441476737478327525083466020367882615007031626965)

    def test_reject_missing_rows_including_reflections(self):
        for part, i in (("first", 0), ("middle", 1), ("middle", 3), ("last", 2)):
            with self.subTest(part=part, row=i):
                rows = cover.read_rows(cover.WEIGHTS)
                rows[part][i].clear()
                with self.assertRaises(AssertionError):
                    cover.check_blocks(rows)

    def test_reject_invalid_actions_and_weights(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bad.txt"
            for line in ("middle 0 0 LLLLLLLX 1", "first 4 4 LLLLLLLL 1",
                         "last 0 0 RRRRRRRR -1"):
                with self.subTest(line=line):
                    path.write_text(line, encoding="ascii")
                    with self.assertRaises(AssertionError):
                        cover.verify(path)

    def test_actions_cover_any_two_inputs(self):
        pairs = list(product((0, 1), repeat=2))
        allowed = {h: {a for a in cover.ACTIONS if cover.run(a, h) == (max(h),)}
                   for h in pairs}
        for h, g in product(pairs, repeat=2):
            self.assertTrue(allowed[h] & allowed[g])
        self.assertEqual(allowed[0, 1] & allowed[1, 0], {"1"})
        self.assertFalse(allowed[0, 0] & allowed[0, 1] & allowed[1, 0])

    def test_minimal_representatives_preserve_hits(self):
        # Check the monotone extension on all five-join histories.
        for h in product((0, 1), repeat=5):
            target = cover.answers(h)
            base = min(x for x in product(*(range(b+1) for b in h))
                       if cover.answers(x) == target)
            for rule in product(cover.ACTIONS, repeat=4):
                if cover.run(rule, base) == target:
                    self.assertEqual(cover.run(rule, h), target)


if __name__ == "__main__":
    unittest.main()
