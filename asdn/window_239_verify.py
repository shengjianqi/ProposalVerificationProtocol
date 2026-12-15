"""Check a 239-bit upper bound with Python integers and no optimizer.

Input is a binary string of length 601. The question, revealed after
encoding, asks for the OR of any two consecutive bits. A public table
entry prescribes L (read the left bit), R (read the right bit) or 1
(output one without reading) separately for each question. Complement
the answer if testing absence of a drop. The table is allowed to be
large. This script verifies existence, not a storage-efficient lookup.

The text witness lists part, incoming state, outgoing state, eight
actions and a numerator in units of 10^-8. State 4 denotes the start.
The terminal state is labelled 0. Missing incoming rows 1 and 3 are
specified by interchanging R and 1 in the first action of rows 0 and 2.
We check those rows too. Choose a path of 75 rules and concatenate
their actions, multiplying weights along it. Sum weights if paths agree.
All choices are public and independent of the input.

For a suffix starting at y, let k count initial zeros among its centres
(bits at odd offsets). Let a(0..3)=(0,.24265887,.31515678,1/3) and
a(k+4)=(85+a(k))/256. Every a lies between 0 and 1/3. In state i the
required weight of correct suffix paths is 1 + slope(y,i)*a(k).
The terminal empty set of questions has weight one. If a block has a
nonzero centre, k is determined within it. Otherwise prepend four zeros
in the recurrence. The required and supplied weights are affine in the
tail parameter, so checking 0 and 1/3 suffices. The endpoint is shared.
Induct from right to left using nonnegative weights. At the start every
history gets at least one. Removing all correctness filters gives the
total mass F by ordinary matrix multiplication.

A minimal input in its OR class has a zero next to every one. Otherwise
that one can be deleted. Conversely a neighbouring zero makes deleting
it impossible, even together with other deletions. Any input dominates
some minimal one with unchanged answers. All actions are monotone and
bounded above by OR, so a rule correct on the smaller input also works
on the larger one. Count only these minimal inputs for greedy covering.

At each step pick an action string hitting most uncovered minimal inputs,
breaking ties in the order L,R,1. By averaging with the fractional cover,
at most the fraction 1-1/F remains. The finite binomial estimate below
bounds the residual after T steps by 2F. Pair survivors lexicographically
and duplicate a singleton. At each question two inputs together forbid
at most two actions. Use the first common correct action. Transmit the
index of the first correct rule in the resulting deterministic table.
"""
from fractions import Fraction
from itertools import product
from math import ceil
from pathlib import Path

D = 10**8
ACTIONS = "LR1"
WEIGHTS = Path(__file__).with_name("window_239_weights.txt")


def read_rows(path):
    rows = {"first": [[]], "middle": [[] for _ in range(4)],
            "last": [[] for _ in range(4)]}
    for line in path.read_text(encoding="ascii").splitlines():
        part, src, dst, rule, weight = line.split()
        i, j, w = map(int, (src, dst, weight))
        assert (i == 4 if part == "first" else i in (0, 2))
        assert 0 <= j < (1 if part == "last" else 4) and w > 0
        assert len(rule) == 8 and set(rule) <= set(ACTIONS)
        if part == "first":
            i = 0
        else:
            other = {"L": "L", "R": "1", "1": "R"}[rule[0]] + rule[1:]
            rows[part][i+1].append((j, other, w))
        rows[part][i].append((j, rule, w))
    return rows


def answers(h):
    return tuple(x | y for x, y in zip(h, h[1:]))


def run(rule, h):
    return tuple(x if act == "L" else y if act == "R" else 1
                 for act, x, y in zip(rule, h, h[1:]))


def matrix(rows, part, correct=None):
    result = []
    for row in rows[part]:
        out = [0] * (1 if part == "last" else 4)
        for j, rule, w in row:
            if correct is None or rule in correct:
                out[j] += w
        result.append(out)
    return result


def slope(y, i):
    return ((1, -1, 0, -2), (-1, 1, -2, 0))[y][i]


def check_blocks(rows):
    rules = {r for group in rows.values() for row in group for _, r, _ in row}
    cache = {}
    for h in product((0, 1), repeat=9):
        target = answers(h)
        correct = {r for r in rules if run(r, h) == target}
        matrices = {p: matrix(rows, p, correct) for p in rows}
        cache[h] = matrices
        k = next((m for m in range(4) if h[2*m+1]), 4)
        for part, mat in matrices.items():
            for z in ((0,) if part == "last" else (0, 1)):
                # z = 3 times the tail parameter. Work in units 1/(768 D).
                alpha = (0, 768*24265887, 768*31515678, 256*D, (255+z)*D)[k]
                for i, row in enumerate(mat):
                    want = 768*D
                    if part != "first":
                        want += slope(h[0], i)*alpha
                    got = sum(w*256*(3+slope(h[-1], j)*z) for j, w in enumerate(row))
                    assert got >= want, (part, h, i, z, got, want)
    return cache


def compose(matrices):
    v = [1]
    for mat in matrices:
        assert len(v) == len(mat)
        v = [sum(x*y for x, y in zip(v, col)) for col in zip(*mat)]
    assert len(v) == 1
    return v[0]


def seams(cache):
    # Direct two-block test includes every possible 17-bit input.
    for h, parts in cache.items():
        row = parts["first"][0]
        for tail in product((0, 1), repeat=8):
            end = cache[(h[-1],)+tail]["last"]
            assert sum(x*y[0] for x, y in zip(row, end)) >= D**2
    for period in ("0", "1", "011", "01011", "101000011", "00010100101111"):
        h = tuple(int(period[i % len(period)]) for i in range(601))
        blocks = [cache[h[j:j+9]] for j in range(0, 600, 8)]
        mats = [blocks[0]["first"]]+[b["middle"] for b in blocks[1:-1]]+[blocks[-1]["last"]]
        assert compose(mats) >= D**75


def minimal_count(n):
    # Track the last two bits and forbid 111. Exclude 11 at either end.
    counts = {"00": 1, "01": 1, "10": 1, "11": 0}
    for _ in range(n-2):
        counts = {t: sum(v for s, v in counts.items()
                         if s[1] == t[0] and s+t[1] != "111") for t in counts}
    return sum(v for t, v in counts.items() if t != "11")


def short_checks():
    for n in range(2, 10):
        bases = []
        for h in product((0, 1), repeat=n):
            if all(not x or answers(h[:i]+(0,)+h[i+1:]) != answers(h)
                   for i, x in enumerate(h)):
                bases.append(h)
        assert len(bases) == minimal_count(n)
        for a, b in product(bases, repeat=2):
            rule = "".join(next(c for c in ACTIONS
                                if all(run(c, h[i:i+2]) == answers(h[i:i+2])
                                       for h in (a, b))) for i in range(n-1))
            assert run(rule, a) == answers(a) and run(rule, b) == answers(b)


def size(rows):
    first, mid, end = (matrix(rows, p) for p in ("first", "middle", "last"))
    # For b >= 2 blocks the same weight is first * mid^(b-2) * end,
    # with each factor divided by D. A positive price vector bounds its
    # growth by O(rate^b). Reducing <= 2^(8b+1) histories to <= 2F by
    # greedy covering adds at most a linear factor in b. Pad with zeros
    # to the next 8b+1 if necessary. Original queries use only original
    # bits. The asymptotic upper bound is log2(rate)/8 bits per old bit.
    price = (100000, 100000, 82919, 82919)
    rate = Fraction(847705, 100000)
    for row, p in zip(mid, price):
        assert sum(w*v for w, v in zip(row, price)) <= D*rate*p
    assert rate**2500 < 2**7709  # log2(rate)/8 < 7709/20000
    F = Fraction(compose([first]+[mid]*73+[end]), D**75)
    assert F > 1
    m = minimal_count(601)
    x = Fraction(821, 4)
    steps = ceil(x*F)+300
    # (1-1/F)^(-steps) >= (1+1/F)^steps.
    # Each of the first 301 binomial terms is >= x^j / j!
    # since (steps-j+1)/F >= x for j <= 300.
    term = total = Fraction(1)
    for j in range(1, 301):
        term *= x/j
        total += term
    assert m < 2*F*total
    limit = steps+ceil(F)
    assert limit < 2**239
    return limit


def verify(path=WEIGHTS):
    """Return an exact upper bound on the number of public table entries."""
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    certificate = read_rows(path)
    seams(check_blocks(certificate))
    short_checks()
    return size(certificate)


if __name__ == "__main__":
    bound = verify()
    print("Maximum rules from the integer estimate:", bound)
    print("Spare indices:", 2**239-bound)
    print("Checked 512 local inputs, 131072 two-block inputs and six full strings.")
    print("601 old joins: at most 239 bits. Limiting rate below 0.38545 bits per join.")
