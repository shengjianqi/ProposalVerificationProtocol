"""Generated spectra, finite lower-bound witnesses and cold handoffs."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
import subprocess
import sys
import unittest

from asdn.minimal_windows import single_peak, spectrum
from asdn.persistent_windows import OptimalPairs, certificate


def truth(d, incoming):
    values = spectrum(d + (incoming,))
    return tuple(single_peak(values[i:i+6]) for i in range(0, 2*len(d), 2))


def signature(d):
    return truth(d, False)[:-1], d[-1]


def classes(n):
    result = defaultdict(list)
    for d in product((False, True), repeat=n):
        result[signature(d)].append(d)
    return result


class PersistentWindows(unittest.TestCase):
    def test_lower_bound_witnesses(self):
        start = classes(5)
        self.assertEqual((len(start), len(classes(10))), (16, 265))
        tails = [xs[0] for xs in classes(3).values()]
        self.assertEqual(len(tails), 5)
        for (y, v), (z, w) in combinations(start, 2):
            x, u = start[y, v][0], start[z, w][0]
            if v:
                x, u = u, x
            seen = set()
            for t in tails:
                a, b = (signature(h+(False, True)+t) for h in (x, u))
                c, d = (signature(h+(True, True)+t) for h in (x, u))
                if v != w:
                    self.assertEqual(b, d)
                    self.assertEqual(len({a, b, c}), 2 if y == z else 3)
                self.assertEqual(c == d, y == z)
                self.assertTrue(seen.isdisjoint({a, b, c, d}))
                seen.update((a, b, c, d))
        for t in tails:
            for j in range(5):
                alt = tuple(i != j for i in range(7))
                self.assertEqual(signature(alt+t), signature((True,)*7+t))

        # Relax the probe constraint. Each nonzero word gets at most one
        # partner, with one possible saving per shared terminal value.
        words = sorted({y for y, _ in start if any(y)})
        ends = [{v for z, v in start if z == y} for y in words]

        @lru_cache(None)
        def savings(ids):
            if not ids:
                return 0
            first, rest = ids[0], ids[1:]
            best = savings(rest)
            for j, other in enumerate(rest):
                gain = len(ends[first] & ends[other])
                best = max(best, gain + savings(rest[:j]+rest[j+1:]))
            return best

        self.assertEqual(len(start)-savings(tuple(range(len(words)))), 10)

    def test_cycle_and_all_short_streams(self):
        self.assertEqual(certificate(), [3, 3, 3, 4, 4, 3, 4, 5, 5, 5, 4, 4, 3])
        for n in range(2, 14):
            codec = OptimalPairs(n)
            by_input, assigned = {}, {}
            for d in product((False, True), repeat=n):
                m = codec.encode(d)
                by_input[d] = m
                self.assertEqual(codec.parse(codec.wire(m)), m)
                if n > 2:
                    self.assertEqual(old.update(previous[d[:-1]], d[-1]), m)
                self.assertEqual(assigned.setdefault(signature(d), m), m)
                for incoming in (False, True):
                    calls = []

                    def read(j):
                        self.assertFalse(calls)
                        self.assertIn(j, range(n))
                        calls.append(j)
                        return d[j]

                    self.assertEqual(codec.answers(m, incoming, read), truth(d, incoming))
            self.assertEqual(set(assigned.values()), set(range(codec.count)))
            self.assertLessEqual(codec.count - (len(assigned)+1)//2, 2)
            old, previous = codec, by_input

    def test_long_stream(self):
        drops = tuple((j*j+7*j+5) % 17 < 9 for j in range(10001))
        layout = OptimalPairs(2)
        index = layout.encode(drops[:2])
        a, b, c = 1, 0, 1
        for n in range(2, len(drops)+1):
            if n > 2:
                index = layout.update(index, drops[n-1])
                layout = layout.following()
                a, b, c = a+c, a, b+c
            excess = layout.count - (a+b+2*c+1)//2
            self.assertIn(excess, (1, 2))
            if n % 7 in (5, 6):
                self.assertEqual(excess, 2)
        cold = OptimalPairs(len(drops))
        wire = layout.wire(index)
        self.assertEqual(len(wire), 8114)
        self.assertEqual(cold.answers(cold.parse(wire), False, drops.__getitem__),
                         truth(drops, False))

    def test_restart(self):
        source = """from asdn.persistent_windows import OptimalPairs
t = OptimalPairs(int(input()))
m = t.parse(input())
for bit in input():
    m = t.update(m, bit == '1')
    t = t.following()
print(t.wire(m))"""
        d = tuple((j*j+3*j+1) % 11 < 5 for j in range(601))
        n = 2
        codec = OptimalPairs(n)
        wire = codec.wire(codec.encode(d[:n]))
        for end in (5, 14, 37, 202, 601):
            new = "".join(str(int(bit)) for bit in d[n:end])
            wire = subprocess.check_output(
                [sys.executable, "-B", "-c", source], text=True, timeout=15,
                input=f"{n}\n{wire}\n{new}\n").strip()
            n = end
        codec = OptimalPairs(n)
        self.assertEqual(len(wire), 487)
        self.assertEqual(codec.answers(codec.parse(wire), False, d.__getitem__),
                         truth(d, False))

    def test_invalid_input(self):
        c = OptimalPairs(5)
        for bad in (-1, True, c.count):
            with self.assertRaises(ValueError):
                c.answers(bad, False, lambda j: self.fail("unexpected read"))
        with self.assertRaises(ValueError):
            c.parse("1111")
        with self.assertRaises(ValueError):
            c.update(0, 1)
