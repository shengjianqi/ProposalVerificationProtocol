import io
import unittest
from decimal import Decimal

from asdn.solar_replay import USED, audit, compare, extract


class SolarReplay(unittest.TestCase):
    def test_selection_and_digest(self):
        rows = [f"{2000 + i // 12};{1 + i % 12};0;1.0;0.3;10;1\n" for i in sorted(USED)]
        values = extract(io.StringIO("".join(rows)))
        self.assertEqual(len(values), 32)
        with self.assertRaisesRegex(ValueError, "differ"):
            audit(values)
        for case in (
            rows[:-1],
            [*rows, rows[0]],
            [rows[0].replace(";1\n", ";0\n"), *rows[1:]],
        ):
            with self.assertRaises(ValueError):
                extract(io.StringIO("".join(case)))

    def test_both_outcomes_and_ties(self):
        values = {k: Decimal(0) for k in range(9)}
        values[4] = Decimal(8)
        self.assertEqual(compare(values, 4), ([20, 0], [0, 4], "B", 2))
        for i in (2, 3, 5, 6):
            values[i] = Decimal(8 - 2 * abs(i - 4))
        self.assertEqual(compare(values, 4), ([0, 20], [4, 0], "A", -3))
        for i in (2, 3, 5, 6):
            values[i] /= 2
        self.assertEqual(compare(values, 4), ([10, 10], [0, 0], "inconclusive", 0))
