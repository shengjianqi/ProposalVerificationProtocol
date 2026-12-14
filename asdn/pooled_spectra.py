"""Exact lookup budgets for two records per group and one late control.

Run this file directly for a six-group example. Standard library only.
The parameter p is the probability that the two records in a group differ.
Use Fraction for non-integral probabilities. All costs count actual
one-bit lookups, with at most one lookup per record.
"""
from fractions import Fraction
from math import ceil
from typing import NamedTuple


class Result(NamedTuple):
    success: Fraction
    double: int
    single: int


def _check(groups, p):
    if type(groups) is not int or groups < 1:
        raise ValueError("positive integer group count required")
    if type(p) not in (int, Fraction) or not Fraction(1, 2) <= p <= 1:
        raise ValueError("use an exact probability from 1/2 through 1")


def minimum(groups, p, *, before):
    """Worst-case reads for exact answers with pooling across records."""
    _check(groups, p)
    if groups == 1:
        return 0
    return (1 if p == 1 else 2) * (groups if before else groups - 1)


def frontier(groups, p, budget, *, before):
    """Optimal probability that all answers are correct under a hard cap.

    The control is uniform. A maximizing allocation reads both records in
    'double' groups and one in 'single' groups. Ties use fewer reads first,
    then fewer double reads. After disclosure only noncontrols are read.
    """
    _check(groups, p)
    if type(budget) is not int or budget < 0:
        raise ValueError("nonnegative integer budget required")
    if groups == 1:
        return Result(Fraction(1), 0, 0)
    p = Fraction(p)
    eligible = groups if before else groups - 1
    r = min(budget, minimum(groups, p, before=before))
    low, high = max(0, r-eligible), r//2
    double = low
    if before:
        # The gain from replacing two singles by a double and an empty
        # group decreases with the number of doubles already present.
        if p == Fraction(1, 2):
            double = high
        else:
            threshold = 1/(2*p-1) - (2*groups-r)/p
            double = min(high, max(low, ceil(threshold)))
    single = r - 2*double
    empty = eligible - single - double
    success = (p/2)**empty * p**single
    if before:
        success *= (empty*2/p + single/p + double) / groups
    return Result(success, double, single)


def certify(groups, p, read, *, control=None):
    """Collect sufficient bits. No control argument means a pre-draw plan.

    read(group, member) returns 1 for a strict drop between the first and
    second spectral pairs in that record, otherwise 0. The public pairing
    law is a promise. Inferring the other member works only at p=1.
    """
    _check(groups, p)
    if control is not None and (type(control) is not int or not 0 <= control < groups):
        raise ValueError("invalid control")
    result = {}
    for i in range(groups):
        if i == control or groups == 1:
            continue
        a = read(i, 0)
        if type(a) is not int or a not in (0, 1):
            raise ValueError("not a bit")
        b = 1-a if p == 1 else read(i, 1)
        if type(b) is not int or b not in (0, 1):
            raise ValueError("not a bit")
        result[i] = (1-a, 1-b)
    return result


def decode(groups, control, record):
    """Return the two peak verdicts per group without further access."""
    if type(control) is not int or not 0 <= control < groups:
        raise ValueError("invalid control")
    return tuple((1, 1) if i == control else record[i] for i in range(groups))


if __name__ == "__main__":
    print("p   exact before/after   blind   five after   six before")
    for prob in (Fraction(1, 2), Fraction(99, 100), Fraction(1)):
        n = 6
        print(prob, minimum(n, prob, before=True), minimum(n, prob, before=False),
              frontier(n, prob, 0, before=True).success,
              frontier(n, prob, 5, before=False).success,
              frontier(n, prob, 6, before=True).success)
