"""One arbitrary probe, width three. Exact maximum weighted load at every length.

Take r consecutive pairs of old join bits, each in {00,01,10}. Give
weight 2 to each 11 BETWEEN pairs, multiplicatively. Let Z_r denote total
weight. Z_0=1, Z_1=3 and Z_{r+1}=3Z_r+Z_{r-1}: the extra copy occurs
on appending 10 to a row ending in 1. Such rows end in 01 and have total
weight Z_{r-1}. The questions are all adjacent ORs (failure indicators).
Fix a message. Its policy outputs a constant or one signed projection
for each question, with arbitrary address, repetition and signs.

Claim A(r): weight correct on all questions is at most 2^r.
Claim B(r): of that weight, at most 2^(r-1) ends in one.
For r=1 no unary rule gives OR on all three rows, and only 01 ends in
one. For r=2, A follows by the four-bit check below. To prove B at any
larger r, the last pair must be 01, of unit extension weight. Drop the
two terminal questions and replace all references to that pair by
constants. Apply A(r-1). No conditional independence is assumed.

To prove A for r>=3 remove k=1 or 2 terminal pairs. Write z for the
prefix, u for its last bit, and x for the 2k terminal bits. There are
2k questions involving x, starting with the crossing from u. Each
answer is either a signed coordinate of x or an external answer y_j(z)
(any signed prefix bit or constant). A candidate (u,x) must satisfy
every local decision. At success every external y_j is also fixed by
the true OR of its two endpoints. The extension weight is

    m(u,x) = (1+u*x[0]) times (1+x[1]*x[2] if k=2 else 1).

The finite lemma below supplies a list of substitutions. Each recovers
x coordinatewise by constants or signed projections of u and the y_j.
Some entries apply only to u=1. For each candidate at least m(u,x)
applicable entries recover x on its required external answers. Charge
one for an unrestricted entry and half for an entry restricted to u=1.
The list costs at most 2^k. Use k=1 unless BOTH terminal decisions read
outside the final pair (constants included). In that case use k=2.
Then the last two decisions may refer to the nearer pair or to z but
never to the final pair. These are exactly the forms checked below.

For each entry substitute its outputs into ALL prefix decisions that
read x. Every resulting decision still uses at most one signed prefix
bit: only one output coordinate is needed and composition preserves
this class. Questions are evaluated counterfactually in the proof.
The actual decoder gets no extra probes. For fixed z different successful
x cannot claim the same entry. Summing against prefix weights, the
successful load is at most the sum of the reduced loads. A(r-k) bounds
an unrestricted term by 2^(r-k), and B(r-k) halves this for u=1.
The list cost proves A(r), including cycles between prefix and suffix.

The load bound is attained: always read the odd-indexed endpoint.
Exactly those rows with all even bits zero succeed, each with weight one.
For N old joins take r=floor(N/2), fixing a leftover join to zero.
Any full code must handle this subset and its internal questions, so
the message count is at least Z_r/2^r. A public append changes nothing
in this restriction. The limiting rate is at least
log2((3+sqrt(13))/4)/2. Attaining the maximum load for a single policy
does not imply a matching cover by policies.
"""
from functools import lru_cache
from itertools import product
from math import log2, sqrt

PAIRS = ((0, 0), (0, 1), (1, 0))


def total(r):
    z, next_z = 1, 3
    for _ in range(r):
        z, next_z = next_z, 3*next_z + z
    return z


def mass(row):
    return (1+row[0]*row[1]) * (1+row[2]*row[3] if len(row) == 5 else 1)


def cases(k):
    """Group identical supports with the same external positions.

    A star permits an arbitrary constant or signed prefix bit. Letters
    a,b,c,d denote terminal bits in order. Capitals denote complements.
    """
    rows = tuple((u,) + sum(p, ()) for u in (0, 1) for p in product(PAIRS, repeat=k))
    states = {("", rows): ""}
    forms = (["*abAB"]*2 if k == 1 else ["*abcdABCD"]*2 + ["*abAB"]*2)
    for j, alphabet in enumerate(forms):
        updated = {}
        for (external, support), plan in states.items():
            for c in alphabet:
                if c == "*":
                    updated[external + "ijkl"[j], support] = plan+c
                else:
                    pos = " abcd".index(c.lower())
                    kept = tuple(x for x in support
                                 if (x[pos] ^ c.isupper()) == max(x[j:j+2]))
                    if kept:
                        updated[external, kept] = plan+c
        states = updated
    return states


def candidates(external, rows):
    """Produce trial substitutions. Dominated hit sets can be discarded."""
    full = (1 << len(rows))-1
    cols = [sum(1 << i for i, x in enumerate(rows) if x[j])
            for j in range(len(rows[0]))]
    labels = "u"+external
    inputs = [cols[0]]
    for c in external:
        j = "ijkl".index(c)
        inputs.append(cols[j] | cols[j+1])
    values = [0, full, *inputs, *(full ^ m for m in inputs)]
    letters = "01"+labels+labels.upper()
    words = {full: ""}
    for target in cols[1:]:
        trial = {mask: word+c for m, word in words.items()
                 for c, v in zip(letters, values) if (mask := m & (full ^ target ^ v))}
        words = {}
        for mask in sorted(trial, key=lambda m: bin(m).count("1"), reverse=True):
            if not any(mask & y == mask for y in words):
                words[mask] = trial[mask]
    return [(m & scope, cost, word) for m, word in words.items()
            for scope, cost in ((cols[0], 1), (full, 2)) if m & scope]


def find(external, rows):
    """Integer multicover. Costs in units of one half."""
    options = candidates(external, rows)
    per_row = [[o for o in options if o[0] >> i & 1] for i in range(len(rows))]

    @lru_cache(None)
    def search(need, budget):
        if not any(need):
            return ()
        if max((2-x[0])*w for x, w in zip(rows, need)) > budget:
            return None
        j = min((i for i, w in enumerate(need) if w),
                key=lambda i: (len(per_row[i]), -need[i]))
        for mask, cost, word in per_row[j]:
            if cost <= budget:
                child = tuple(w - ((mask >> i) & 1) if w else 0 for i, w in enumerate(need))
                result = search(child, budget-cost)
                if result is not None:
                    return ((cost, word),) + result
        return None

    return search(tuple(map(mass, rows)), 2 << (len(rows[0])//2))


def verify(external, rows, rules):
    """Verify words directly without search masks."""
    n = len(rows[0])-1
    if rules is None or sum(c for c, _ in rules) > 2 << (n//2):
        raise AssertionError("no certificate within budget")
    for row in rows:
        lookup = {"0": 0, "1": 1, "u": row[0]}
        for c in external:
            j = "ijkl".index(c)
            lookup[c] = row[j] | row[j+1]
        lookup.update({c.upper(): 1-v for c, v in lookup.items() if c.isalpha()})
        hits = 0
        for cost, word in rules:
            if cost not in (1, 2) or len(word) != n or set(word)-lookup.keys():
                raise AssertionError("invalid rule")
            if cost == 2 or row[0]:
                hits += tuple(lookup[c] for c in word) == row[1:]
        if hits < mass(row):
            raise AssertionError(("undercovered", row))


def certify():
    base = [(a+b, 1+a[1]*b[0]) for a, b in product(PAIRS, repeat=2)]
    def correct(row, plan):
        bits = (0, 1, *row, *(1-v for v in row))
        return all(bits[p] == (row[j] | row[j+1]) for j, p in enumerate(plan))
    maximum = max(sum(w for row, w in base if correct(row, plan))
                  for plan in product(range(10), repeat=3))
    if maximum != 4:
        raise AssertionError("invalid base case")
    counts = []
    for k in (1, 2):
        verified = 0
        for (e, rows), plan in cases(k).items():
            if k == 1 and plan == "**":
                continue
            verify(e, rows, find(e, rows))
            verified += 1
        counts.append(verified)
    return maximum, *counts


def necessary(n):
    if type(n) is not int or n < 2:
        raise ValueError("need at least two joins")
    r = n // 2
    return (total(r)-1).bit_length() - r


# '1' always reports failure, 'a' through 'g' return the indexed drop.
# Candidate generation: solve a fractional cover on local policies, then
# add violated policies by intersecting their per-question correctness sets.
COPIES = {
    "111111": 2, "11111f": 2, "111deg": 6, "111df1": 2, "111dff": 2,
    "11ceeg": 1, "1bce11": 6, "1bce1f": 6, "1bceeg": 7, "1bd111": 2,
    "1bd11f": 2, "1bddeg": 6, "1bddf1": 2, "1bddff": 2, "ac1111": 6,
    "ac111f": 6, "ac11eg": 12, "ac1df1": 6, "ac1dff": 6, "acce11": 1,
    "acce1f": 1, "acceeg": 10, "accef1": 7, "acceff": 7, "acd1eg": 6,
    "b11111": 2, "b1111f": 2, "b11deg": 6, "b11df1": 2, "b11dff": 2,
    "b1ceeg": 1, "bbce11": 6, "bbce1f": 6, "bbceeg": 7, "bbd111": 2,
    "bbd11f": 2, "bbddeg": 6, "bbddf1": 2, "bbddff": 2,
}

def coverage(x):
    failures = tuple(a | b for a, b in zip(x, x[1:]))
    return sum(count for row, count in COPIES.items()
               if tuple(1 if c == "1" else x[ord(c)-97] for c in row) == failures)


def bit_bound(n):
    """Sufficient bits by the overlapping construction alone."""
    if type(n) is not int or n < 2:
        raise ValueError("need at least two old joins")
    q, r = divmod(n-1, 6)
    k = ((6*q+2)*41**q + 8**q-1) // 8**q if q else 1
    return (k-1).bit_length() + r



def check_cover():
    """Rows are policies on six questions spanning seven consecutive bits."""
    if any(len(s) != 6 or set(s) - set("1abcdefg") or type(w) is not int or w <= 0
           for s, w in COPIES.items()):
        raise AssertionError("invalid policy")
    result = sum(COPIES.values()), min(map(coverage, product((0, 1), repeat=7)))
    if result != (164, 32):
        raise AssertionError("invalid coverage")
    return result


if __name__ == "__main__":
    print("Base load, single and double deletion cases:", certify())
    print("Policy copies and minimum coverage:", check_cover())
    print("Lower and upper limiting rates:", log2((3+sqrt(13))/4)/2, log2(41/8)/6)
    print("Lower and upper bit bounds for 601 joins:", necessary(601), bit_bound(601))
