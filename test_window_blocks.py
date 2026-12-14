import itertools
import random
import unittest

from asdn.window_blocks import ROWS, encode, layout, peak


def from_scales(a, b):
    middle = 1 if a else 2
    last = middle if b else 2*middle
    values = (1, 2, middle, 2*middle, last, 2*last)
    return any(all(x <= y if i < top else x >= y
                   for i, (x, y) in enumerate(zip(values, values[1:])))
               for top in range(6))


TRUTH = {(a, b): from_scales(a, b)
         for a, b in itertools.product((False, True), repeat=2)}


class Blocks(unittest.TestCase):
    def check_word(self, drops):
        n = len(drops)
        message = encode(drops)
        for start in range(n):
            for new in ((False, True) if start == n-1 else (False,)):
                probes = []

                def read(i):
                    if probes or not 0 <= i < n:
                        self.fail("budget or address")
                    probes.append(i)
                    return drops[i]

                right = new if start == n-1 else drops[start+1]
                got = peak(message, n, start, new, read)
                self.assertIs(got, TRUTH[drops[start], right])
        return message

    def test_exhaustive(self):
        self.assertTrue(all(len(row) == 6 and set(row) <= set("BLR") for row in ROWS))
        for n in range(2, 17):
            used = {self.check_word(x) for x in itertools.product((False, True), repeat=n)}
            self.assertEqual(len(used), layout(n)[-1])

    def test_packing(self):
        rng = random.Random(317)
        for n in range(40, 56):
            for _ in range(48):
                message = self.check_word(tuple(bool(rng.getrandbits(1)) for _ in range(n)))
                if n == 47:
                    self.assertEqual(len(message), 22)
                    self.assertEqual(layout(n)[-1], 3764768)

    def test_invalid_before_probe(self):
        for bad in ("111", "01", "02a", "0000"):
            with self.assertRaises(ValueError):
                peak(bad, 7, 2, False, self.fail)


if __name__ == "__main__":
    unittest.main()
