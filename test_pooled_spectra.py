"""Independent finite checks from intensities and adaptive decision trees."""
import unittest
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import product

from asdn.pooled_spectra import certify, decode, frontier, minimum


def spectrum(x):
    return tuple(y for s in (5, x, 27, 54) for y in (s, 2*s))


def is_peak(values, start):
    w = values[2*start:2*start+6]
    return int(any(w[:m+1] == tuple(sorted(w[:m+1])) and
                   w[m:] == tuple(sorted(w[m:], reverse=True)) for m in range(6)))


def tree_oracle(n, p, before):
    """Optimize over partitions induced by actual measurements.

    Integer masses are never rounded. A state is the set of worlds still
    possible on one branch. A branch can stop and choose its most likely
    complete answer separately for each still-possible control. Otherwise
    optimize its two children separately, allowing genuinely adaptive reads.
    """
    examples, weights = [], []
    for xs in product((5, 12), repeat=2*n):
        weight = 1
        for a,b in zip(xs[::2], xs[1::2]):
            weight *= p.numerator if a!=b else p.denominator-p.numerator
        if weight:
            weights.append(weight)
            examples.append(tuple(map(spectrum, xs)))
    all_worlds = tuple(range(len(examples)))
    measurements = {tuple(w[r][2*i+1] > w[r][2*i+2] for w in examples)
                    for r in range(2*n) for i in range(3)}
    outputs = [tuple(tuple(is_peak(s, int(j//2==control)) for j,s in enumerate(w))
                     for w in examples) for control in range(n)]

    @lru_cache(None)
    def best(worlds, cap, questions):
        baseline = 0
        for control in questions:
            freq = Counter()
            for i in worlds:
                freq[outputs[control][i]] += weights[i]
            baseline += max(freq.values())
        if cap == 0:
            return baseline
        for probe in measurements:
            zero = tuple(i for i in worlds if not probe[i])
            if not zero or len(zero) == len(worlds):
                continue
            one = tuple(i for i in worlds if probe[i])
            baseline = max(baseline, best(zero,cap-1,questions)+best(one,cap-1,questions))
        return baseline

    # Probes of already fixed bits never split a state. Here each record
    # has only one nonconstant join, so no extra per-record flag is needed.
    sets = [tuple(range(n))] if before else [(i,) for i in range(n)]
    return [Fraction(sum(best(all_worlds,cap,q) for q in sets),n*sum(weights))
            for cap in range(2*n+1)]


class GroupedSpectra(unittest.TestCase):
    def test_spectra(self):
        for x, expected in ((5, (0,1)), (12, (1,1))):
            self.assertEqual(tuple(is_peak(spectrum(x),j) for j in (0,1)),expected)

    def test_entire_success_curve_against_tree_search(self):
        for n, p, before in product(range(1,4), (Fraction(1,2), Fraction(3,5),
                                  Fraction(2,3), Fraction(99,100), Fraction(1)),
                                  (False,True)):
            with self.subTest(n=n,p=p,before=before):
                brute = tree_oracle(n,p,before)
                self.assertEqual(brute.index(1),minimum(n,p,before=before))
                self.assertEqual(brute,[frontier(n,p,r,before=before).success
                                        for r in range(len(brute))])

    def test_every_six_group_schedule(self):
        n = 6
        for p in (Fraction(1), Fraction(1,2)):
            choices = ((5,12),(12,5)) if p == 1 else tuple(product((5,12),repeat=2))
            count = 0
            for xs in product(choices,repeat=n):
                seen = set()

                def observe(g, j):
                    self.assertNotIn((g,j),seen)
                    seen.add((g,j))
                    x = spectrum(xs[g][j])
                    return int(x[1] > x[2])

                earlier = certify(n,p,observe)
                self.assertEqual(len(seen),minimum(n,p,before=True))
                for control in range(n):
                    seen.clear()
                    later = certify(n,p,observe,control=control)
                    self.assertEqual(len(seen),minimum(n,p,before=False))
                    self.assertFalse(any(g == control for g,j in seen))
                    actual = tuple(tuple(is_peak(spectrum(x),int(g == control)) for x in pair)
                                   for g,pair in enumerate(xs))
                    self.assertEqual(decode(n,control,earlier),actual)
                    self.assertEqual(decode(n,control,later),actual)
                    count += 1
            self.assertEqual(count,384 if p == 1 else 24576)

    def test_concentration_can_beat_spreading(self):
        # For two groups and two early reads, concentration succeeds with
        # 1/2+p/4 while spreading succeeds with p.
        self.assertEqual(frontier(2,Fraction(1,2),2,before=True).double,1)
        self.assertEqual(frontier(2,Fraction(2,3),2,before=True).success,Fraction(2,3))
        self.assertEqual(frontier(2,Fraction(3,4),2,before=True).double,0)

    def test_switch_rule_against_all_allocations(self):
        for n, p, before in product((2, 6, 19),
                                    (Fraction(i,40) for i in range(20,41)),
                                    (False, True)):
            size = n if before else n-1
            best = Fraction(0)
            for budget in range(2*n+1):
                for d in range(budget//2+1):
                    s = budget-2*d
                    u = size-s-d
                    if u < 0:
                        continue
                    # Evaluate each control type directly, without a ratio.
                    if before:
                        val = (u*(p/2)**max(u-1,0)*p**s +
                               s*(p/2)**u*p**max(s-1,0) +
                               d*(p/2)**u*p**s)/n
                    else:
                        val = (p/2)**u*p**s
                    best = max(best,val)
                result = frontier(n,p,budget,before=before)
                self.assertEqual(result.success,best)
                self.assertLessEqual(2*result.double+result.single,budget)

    def test_near_pairing_has_full_support(self):
        p = Fraction(99,100)
        self.assertEqual(frontier(6,p,6,before=True).success,p**5)
        self.assertEqual(minimum(6,p,before=True),12)
        self.assertEqual(minimum(6,p,before=False),10)

    def test_bad_input(self):
        for n,p in ((0,1),(True,1),(2,Fraction(1,3)),(2,1.0),(2,2)):
            with self.assertRaises(ValueError):
                minimum(n,p,before=True)
        with self.assertRaises(ValueError):
            frontier(2,1,-1,before=False)
        with self.assertRaises(ValueError):
            certify(2,1,lambda g,j:2)
