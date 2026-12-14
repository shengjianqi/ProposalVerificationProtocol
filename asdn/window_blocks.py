"""Width three, one query-dependent probe. A counterexample to rate 1/2.

Let d be the N old drop bits. A query on neighbors i,i+1 fails iff
d[i] OR d[i+1]. Each row below computes the six failure bits of some
seven-bit histories. B reports failure without reading. L and R read
the respective endpoint and report that bit. Exhausting 128 inputs
shows that their union covers every history. The rows were found by
searching for a set cover. No optimality of this cover is assumed.

Use seven-bit groups separated by one verbatim bit. A boundary edge
has a known endpoint. Any residual tail stores its odd-indexed bits
and thus has the same property. The final edge with the new bit always
has a known endpoint too. In every case at most one old bit is read.

For N = 8q+r, 0 <= r < 8, there are 14^q times T(r) messages,
T(7) = 7 and T(r) = 2^floor(r/2) otherwise. Pack the entire index
before rounding once. Thus the limiting rate is log2(14)/8 < 1/2.
This upper bound permits a public decoder and charges only the
fixed-length index. It does not recover all windows with one probe.
"""

ROWS = ("BLRBLR", "BLRLRB", "LRBBLR", "LRBLRB", "RLLRLR", "LRLRRL", "RBLRRL")


def group_index(group):
    for i, row in enumerate(ROWS):
        if all((a or b) == (op == "B" or (a if op == "L" else b))
               for op, a, b in zip(row, group, group[1:])):
            return i
    raise AssertionError("uncovered group")


def layout(n):
    if type(n) is not int or n < 2:
        raise ValueError("need at least two old joins")
    q, r = divmod(n, 8)
    tail = 7 if r == 7 else 1 << (r // 2)
    return q, r, tail, 14**q * tail


def encode(drops):
    n = len(drops)
    q, r, tail, size = layout(n)
    if any(type(x) is not bool for x in drops):
        raise ValueError("use Boolean drops")
    rank = 0
    for start in range(0, 8*q, 8):
        digit = 2*group_index(drops[start:start+7]) + drops[start+7]
        rank = 14*rank + digit
    suffix = drops[8*q:]
    last = (group_index(suffix) if r == 7 else
            sum(int(x) << i for i, x in enumerate(suffix[1::2])))
    return format(rank*tail + last, f"0{(size-1).bit_length()}b")


def peak(message, n, start, new_drop, read):
    """Answer just this query. The callback is the only archive interface."""
    q, r, tail, size = layout(n)
    if (type(message) is not str or len(message) != (size-1).bit_length()
            or set(message) - {"0", "1"} or int(message, 2) >= size):
        raise ValueError("invalid rank")
    if type(start) is not int or not 0 <= start < n or type(new_drop) is not bool:
        raise ValueError("invalid query")
    if start == n-1:
        return not (new_drop or read(start))
    prefix, last = divmod(int(message, 2), tail)
    block, j = divmod(start, 8)
    if block < q:
        digit = prefix // (14**(q-1-block)) % 14
        if j >= 6:
            return not (digit % 2 or read(start + (j == 7)))
        row = digit // 2
    elif r == 7:
        row = last
    else:
        return not ((last >> (j//2)) & 1 or read(start + (j % 2)))
    op = ROWS[row][j]
    return not (op == "B" or read(start + (op == "R")))
