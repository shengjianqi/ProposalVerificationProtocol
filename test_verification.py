"""Public arithmetic and syntax tests. No research run or participant records."""

from fractions import Fraction
from math import comb
from pathlib import Path
import unittest

from verification import disclosure
from verification.detector_banks import BoundForecast, Codes, tie_probability
from verification.detector_task import DetectorTask
from verification.detector_service import DetectorService


class DisclosureTests(unittest.TestCase):
    def test_exact_rates(self):
        rows = list(disclosure.comparison())
        self.assertEqual([(r[0], r[1]) for r in rows],
                         [("naive", 259), ("fresh", 142), ("adjusted", 291)])
        self.assertEqual([f"{float(r[2]):.4%}" for r in rows],
                         ["96.6648%", "4.5656%", "4.3677%"])
        self.assertEqual([f"{float(r[3]):.4%}" for r in rows],
                         ["99.8688%", "38.0015%", "47.7583%"])
        self.assertIsNone(rows[0][4])
        self.assertEqual([f"{float(r[4]):.4%}" for r in rows[1:]],
                         ["39.4255%", "49.9213%"])

    def test_filing_is_selective(self):
        cutoff, start, filed = disclosure.selective_filing()
        self.assertEqual(cutoff, 290)
        self.assertEqual(filed, 2 * start)
        self.assertLess(start, Fraction(1, 20))
        self.assertGreater(filed, Fraction(1, 20))
        self.assertEqual(filed, disclosure.tail(disclosure._aligned(1, 1, True), 290))

    def test_fresh_null_matches_direct_binomial(self):
        fresh = disclosure._aligned(1, 1, False)
        self.assertEqual(fresh, [comb(256, k) * 2**224 for k in range(257)])
        self.assertEqual(disclosure.matched_power(fresh, fresh), Fraction(1, 20))


class DetectorTests(unittest.TestCase):
    codes = Codes("Q1", "Q0", "F1", "F0")

    def test_template_and_question_limits(self):
        template = (Path(__file__).parent / "verification" / "V120_PUBLIC.txt").read_text(
            encoding="ascii")
        rules = DetectorTask(self.codes, "syntax", "first", template).chain.rules
        self.assertIn("Question Q1 takes three", rules.first_packet())
        self.assertIn("Answer 5/1", rules._render_second("Q0", "F0", "5/1"))
        with self.assertRaises(ValueError):
            rules._render_second("Q1", "F0", "5/1")
        with self.assertRaises(ValueError):
            DetectorTask(self.codes, "syntax", "first", template + "changed")
        self.assertIsNone(rules._parse_request("STOP"))
        self.assertIsNone(rules._parse_decision("STOP", "F1"))
        self.assertEqual(rules._parse_decision("REPLACE F0", "F1"), ("REPLACE", "F0"))
        with self.assertRaises(ValueError):
            rules._parse_request("STOP\n")

    def test_direction_and_cutoff(self):
        high, low = (BoundForecast(self.codes, f) for f in ("F1", "F0"))
        for k, chance in ((230, 0), (231, tie_probability()), (232, 1)):
            pairs = ((1, 1),) * k + ((1, -1),) * (383-k)
            self.assertEqual(high.score(pairs).confirmation_probability, chance)
            self.assertEqual(low.score(pairs).favorable, 383-k)
            self.assertEqual(high.score(pairs).mean_loss_reduction,
                             Fraction(7*k - 9*(383-k), 64*383))
        with self.assertRaises(ValueError):
            low.score(pairs[:-1])

    def test_exact_boundary_by_successive_convolution(self):
        counts = [1]
        for _ in range(383):
            counts = [7*a + 9*b for a, b in zip(counts + [0], [0] + counts)]
        mass = sum(counts[232:]) + counts[231]*tie_probability()
        self.assertEqual(mass / sum(counts), Fraction(1, 20))

    def test_journal_requires_an_absolute_path(self):
        with self.assertRaises(ValueError):
            DetectorService(Path("relative"), "syntax", "example", None)
