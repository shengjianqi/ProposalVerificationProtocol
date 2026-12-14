"""Check uncompressed terminal policies separately from the certificate search."""
from itertools import product
import unittest

from asdn import window_rate as endpoint


def direct_cases(k):
    # Include 0, 1 as local decisions in this check by instantiating
    # each star with both possible returned values. All correlations
    # (including repeated bits and opposite signs) are subsets of these.
    alphabet = ["*abAB"]*2 if k == 1 else ["*abcdABCD"]*2 + ["*abAB"]*2
    for p in product(*alphabet):
        if p == ("*", "*"):
            continue
        e = "".join(c for c, op in zip("ijkl", p) if op == "*")
        records = []
        for x in product((0, 1), repeat=2*k+1):
            if any(x[j] and x[j+1] for j in range(1, len(x)-1, 2)):
                continue
            raw = dict(zip("abcd", x[1:]))
            raw.update(dict(zip("ABCD", (1-b for b in x[1:]))))
            if all(op == "*" or raw[op] == int(x[j]+x[j+1] > 0)
                   for j, op in enumerate(p)):
                records.append(x)
        yield p, e, tuple(sorted(records))


class Endpoint(unittest.TestCase):
    def test_exhaustive_substitution(self):
        self.assertEqual(endpoint.certify(), (4, 19, 619))
        for k in (1, 2):
            tables = {(e, tuple(sorted(rows))): endpoint.find(e, rows)
                      for (e, rows), plan in endpoint.cases(k).items()
                      if plan != "**"}
            used = set()
            count = 0
            for plan, e, rows in direct_cases(k):
                count += 1
                if not rows:
                    continue
                used.add((e, rows))
                rules = tables[e, rows]
                self.assertLessEqual(sum(cost for cost, _ in rules), 2**(k+1))
                for row in rows:
                    u, *bits = row
                    ref = {"0": 0, "1": 1, "u": u, "U": 1-u}
                    for j, op in enumerate(plan):
                        if op == "*":
                            v = max(row[j:j+2])
                            ref["ijkl"[j]] = v
                            ref["IJKL"[j]] = 1-v
                    hits = sum([ref[c] for c in word] == bits
                               for cost, word in rules if u or cost == 2)
                    weight = 2**sum(row[j] == row[j+1] == 1
                                    for j in range(0, 2*k, 2))
                    self.assertGreaterEqual(hits, weight)
            self.assertEqual(count, 24 if k == 1 else 2025)
            self.assertEqual(used, set(tables))


    def test_bases(self):
        for k, expected in ((1, 2), (2, 4)):
            inputs = [x for x in product((0, 1), repeat=2*k)
                      if not any(x[j]*x[j+1] for j in range(0, 2*k, 2))]
            def score(row, plan):
                outputs = (0, 1) + row + tuple(1-v for v in row)
                if any(outputs[c] != max(row[j:j+2]) for j, c in enumerate(plan)):
                    return 0
                return 1 + int(k == 2 and row[1]*row[2])
            best = max(sum(score(x, p) for x in inputs)
                       for p in product(range(2+4*k), repeat=2*k-1))
            self.assertEqual(best, expected)

    def test_upper_bound(self):
        self.assertEqual(endpoint.check_cover(), (164, 32))
        def hits(x):
            return sum(n for r, n in endpoint.COPIES.items()
                       if all((c == "1" or x["abcdefg".index(c)]) == max(x[j:j+2])
                              for j, c in enumerate(r)))
        counts = {x: hits(x) for x in product((0, 1), repeat=7)}
        self.assertEqual(min(counts[x[:7]] * counts[x[6:]]
                             for x in product((0, 1), repeat=13)), 1024)
        self.assertEqual(endpoint.bit_bound(601), 245)

    def test_negative_control(self):
        rows = tuple((u,)+a+b for u in (0, 1)
                     for a, b in product(endpoint.PAIRS, repeat=2))
        rules = endpoint.find("ijkl", rows)
        with self.assertRaises(AssertionError):
            endpoint.verify("ijkl", rows, rules[:-1])

    def test_rounding(self):
        self.assertEqual(endpoint.necessary(601), 217)
        for n in range(2, 606):
            b = endpoint.necessary(n)
            r = n//2
            self.assertLess(2**(b+r-1), endpoint.total(r))
            self.assertLessEqual(endpoint.total(r), 2**(b+r))


if __name__ == "__main__":
    unittest.main()
