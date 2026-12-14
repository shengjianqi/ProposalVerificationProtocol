"""Machine-checkable lower bound for 10 pairs, width 3, one raw join read.

Index x in [0,512) encodes 9 joins from least to most significant bit.
Each decimal digit is the multiplicity of x in a multiset. The weights
were found with a floating-point LP, followed by rounding. Verification
uses only integer arithmetic. Any nonnegative weights passing the same
test would suffice.

Search recipe (unneeded for verification): maximize the sum of weights
subject to reversal symmetry, a per-input cap of 0.05, and load <= 1 for
each known policy. Start with four choices per question for the failure
indicator: either constant or either internal drop bit. Multiply weights
by 128 and round to the nearest integer. Use the intersection search below
with the ceiling of total weight divided by eight as cutoff. Add surviving
sets as constraints and repeat. The final certificate need not be unique.

Fix a message and ask about one window. Its decoded Boolean answer is a
constant, a join bit, or a complemented join bit. There are 20 options,
including reads outside the window. Choosing independently for all eight
starts describes every possible decoder for this message. The sender may
assign a history to this message only if all eight answers are correct.

For each option store the subset of copies where that answer is right.
Intersect one set per window. Identical intersections have identical
future extensions. Drop intersections with fewer than L copies because no
extension can add copies. Thus an empty final layer proves that *every*
single message covers at most L-1 copies. With L=133, eight messages
together can cover at most 1056 copies, fewer than 1079. This
rules out any three-bit encoding, even one that splits histories sharing
the same no-read answer vector. The four-bit scheme is checked separately.
"""

MULTIPLICITIES = (
    "3360436031603500554045605663000032303320000046605616566040040000"
    "4450546033602400444045605546000033652160445666000000001000000000"
    "6140556033666500440240601660000060606600006556006665466000000000"
    "6665666122006640666666616666120000030040640002400000000000000000"
    "3316436023063500554045606563000013303320000646406561566004000000"
    "3350446033601300550355606663000055544360666160200000002000000000"
    "0600005000045430002003606150000006640000065061003300636040010000"
    "0000001000000000000000100000000000000000000000000000000000000000"
)


def layers(weights=MULTIPLICITIES, limit=133):
    """Exact number of distinct surviving intersections at each depth."""
    if len(weights) != 512 or set(weights) - set("0123456789") or limit < 1:
        raise ValueError("require 512 nonnegative digits and a positive cutoff")
    rows = [x for x, count in enumerate(weights) for _ in range(int(count))]
    universe = (1 << len(rows)) - 1
    joins = [sum(1 << i for i, x in enumerate(rows) if (x >> j) & 1)
             for j in range(9)]
    options = [0, universe, *joins, *(universe ^ b for b in joins)]
    surviving = {universe}
    popcount = getattr(int, "bit_count", lambda x: bin(x).count("1"))
    counts = []
    # Start with four disjoint windows for pruning. All starts are required.
    for start in (0, 2, 4, 6, 7, 5, 3, 1):
        # A window fails exactly when either internal join drops.
        failures = joins[start] | joins[start + 1]
        correct = [failures ^ answer for answer in options]  # peak = not failure
        surviving = {r & m for r in surviving for m in correct
                     if popcount(r & m) >= limit}
        counts.append(len(surviving))
    return counts


def certify():
    """Return the exact load for one message and a lower bound on bits."""
    total = sum(map(int, MULTIPLICITIES))
    counts = layers(limit=133)
    if counts[-1] or not layers(limit=132)[-1]:
        raise AssertionError("single-message bound failed")
    messages = (total + 131) // 132
    return total, 132, (messages - 1).bit_length()


if __name__ == "__main__":
    total, capacity, lower = certify()
    print("Surviving sets by depth for cutoff 133:", layers())
    print("Eight messages cover at most", 8 * capacity, "of", total)
    print("Minimum fixed length is at least", lower, "bits")
