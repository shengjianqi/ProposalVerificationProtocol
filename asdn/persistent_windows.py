"""Exact uniform overhead of persistent three-pair window summaries.

See PERSISTENCE.md for the model, the lower bound and the construction.
Stable pairs are ordered by the possible final drops A={0}, B={1},
C={0,1}. Inherited child groups have sizes (a+c, a, b+c). Append
new pairs within each group. Each C pair uses two consecutive indices.
Free words and mixed pairs follow the stable blocks.

The public schedule uses the last six answers for live exceptional
words. Keep the seventh symbol until the child has been classified.
Backward traversal recovers the first pairing and its probe address.
No address, side or extension history travels with the index.
"""

from itertools import product
from typing import NamedTuple


def allowed(w):
    if w.endswith("1"):
        return (False,)
    if w.endswith("10"):
        return (True,)
    return (False, True)


def oracle(word):
    """All raw realizations of a short answer word."""
    for x in product((False, True), repeat=len(word)+1):
        if all((not (a or b)) == (s == "1") for a, b, s in zip(x, x[1:], word)):
            yield x


# Public schedule by new length. Each row refers to the last six
# answers (or the full word if shorter), with zero-based local probes.
_SCHEDULE = {
    3: (("11", "01", 0),),
    4: (("100", "001", 1),),
    6: (("10001", "00011", 3),),
    7: (("000100", "000010", 3), ("000011", "000001", 4)),
    9: (("010011", "000001", 4),),
    10: (("100100", "000001", 4), ("000110", "000100", 5)),
    11: (("001111", "000001", 4),),
    12: (("011100", "010010", 3), ("010011", "000001", 4)),
    13: (("111001", "100011", 2),)
}


def residual_step(free, mixed, n):
    """Carry only the exceptional words. Return new stable pairs separately."""
    pool, cross, stable = {}, [], []

    def add(word):
        if word[-6:] in pool:
            raise AssertionError("ambiguous suffix")
        pool[word[-6:]] = word

    for w in free:
        add(w+"0")
        if False in allowed(w):
            add(w+"1")
    for x, c, j in mixed:
        if allowed(x) == (False,):
            stable.append((x+"1", c+"1", j))
            cross.append((x+"0", c+"0", j))
        else:
            stable.append((x+"0", c+"0", j))
            add(c+"1")

    phase = n if n < 7 else 7+(n-7) % 7
    for p, q, pos in _SCHEDULE.get(phase, ()):
        x, y = pool.pop(p), pool.pop(q)
        j = n-1-len(p)+pos
        if allowed(x) == allowed(y):
            stable.append((x, y, j))
        else:
            if len(allowed(x)) == 2:
                x, y = y, x
            if len(allowed(y)) != 2:
                raise AssertionError("disjoint terminal drops")
            cross.append((x, y, j))
    return sorted(pool.values()), sorted(cross), stable


def singleton_count(free, mixed):
    return sum(len(allowed(w)) for w in free) + len(mixed)


def certificate():
    """Check every local separator and one complete cycle of residual states."""
    if not __debug__:
        raise RuntimeError("run the certificate without -O")
    for rows in _SCHEDULE.values():
        for x, y, j in rows:
            left, right = [{d[j] for d in oracle(w)} for w in (x, y)]
            assert left and right and left.isdisjoint(right)
    free, mixed = ["0", "1"], []
    trace = [3]
    states = {}
    for n in range(3, 15):
        free, mixed, stable = residual_step(free, mixed, n)
        for x, y, j in stable + mixed:
            assert len(x) == len(y) == n-1 and 0 <= j < n
            left, right = [{d[j] for d in oracle(w)} for w in (x, y)]
            assert left and right and left.isdisjoint(right)
            if (x, y, j) in stable:
                assert allowed(x) == allowed(y)
            else:
                assert len(allowed(x)) == 1 and len(allowed(y)) == 2
        states[n] = (sorted(w[-6:] for w in free),
                     sorted((x[-6:], y[-6:], j-n) for x, y, j in mixed))
        trace.append(singleton_count(free, mixed))
    assert states[7] == states[14]
    assert max(trace) <= 5
    return trace


def _kind(word):
    return 0 if word.endswith("1") else 1 if word.endswith("10") else 2


def _pair_count(counts):
    a, b, c = counts
    return a+b+2*c


def _pack(counts, group, rank, last):
    a, b, _ = counts
    if group == 0:
        return rank
    if group == 1:
        return a+rank
    return a+b+2*rank+int(last)


def _boolean(bit):
    if type(bit) is not bool:
        raise ValueError("expected a Boolean drop")
    return bit


class _Step(NamedTuple):
    entries: tuple
    births: tuple
    parent: dict
    transitions: tuple


def _entries(free, mixed, n):
    for w in free:
        for v in allowed(w):
            yield (w,), v, None
    for x, c, j in mixed:
        v, = allowed(x)
        yield (x, c), v, n-j
        yield (c,), not v, None


def _build(n, free, mixed):
    entries = tuple((tuple(w[-6:] for w in words), v, delta)
                    for words, v, delta in _entries(free, mixed, n))
    free, mixed, stable = residual_step(free, mixed, n+1)
    births = [[], [], []]
    parent, destinations = {}, {}

    def add(w, v, target):
        key = w[-7:], v
        if key in destinations:
            raise AssertionError("a child key has two owners")
        destinations[key] = target

    for i, (words, v, _) in enumerate(_entries(free, mixed, n+1)):
        for w in words:
            add(w, v, (None, i))
            if parent.setdefault(w[-6:], w[:-1][-6:]) != w[:-1][-6:]:
                raise AssertionError("ambiguous predecessor")
    for x, y, j in stable:
        g = _kind(x)
        index = len(births[g])
        births[g].append(((x[-7:], y[-7:]), n+1-j))
        for w in (x, y):
            for v in allowed(w):
                add(w, v, (g, index))

    def transition(words, v, b):
        answer = "0" if v or b else "1"
        options = {destinations[w+answer, b] for w in words}
        if len(options) != 1:
            raise AssertionError("update needs a hidden bit")
        return options.pop()

    transitions = tuple(tuple(transition(words, v, b) for b in (False, True))
                        for words, v, _ in entries)
    return _Step(entries, tuple(map(tuple, births)), parent, transitions), free, mixed


def _compile():
    steps, free, mixed = {}, ["0", "1"], []
    for n in range(2, 21):
        step, free, mixed = _build(n, free, mixed)
        if n < 14:
            steps[n] = step
        elif step != steps[n-7]:
            raise AssertionError("transition or inverse failed to repeat")
    return steps


_STEPS = _compile()


def _step(n):
    return _STEPS[n if n < 14 else 7+(n-7) % 7]


def _advance(n, counts):
    a, b, c = counts
    x, y, z = _step(n).births
    return a+c+len(x), a+len(y), b+c+len(z)


def _choose(n, words, delta, read):
    if delta is None:
        return words[0]
    first = words[0]
    j = len(first)+1-delta
    # The forced value equals that in the canonical raw realization.
    value = not any(first[i] == "1" for i in (j-1, j) if 0 <= i < len(first))
    return first if _boolean(read(n-delta)) == value else words[1]


class OptimalPairs:
    """A public layout for n old joins. The message is a single integer."""
    __slots__ = ("n", "counts")

    def __init__(self, n):
        if type(n) is not int or n < 2:
            raise ValueError("need at least two joins")
        self.n = n
        self.counts = (0, 0, 0)
        for k in range(2, n):
            self.counts = _advance(k, self.counts)

    def following(self):
        layout = OptimalPairs(2)
        layout.n = self.n+1
        layout.counts = _advance(self.n, self.counts)
        return layout

    @property
    def count(self):
        return _pair_count(self.counts) + len(_step(self.n).entries)

    @property
    def bits(self):
        return (self.count-1).bit_length()

    def _check(self, message):
        if type(message) is not int or not 0 <= message < self.count:
            raise ValueError("invalid message index")
        return message

    def wire(self, message):
        return format(self._check(message), f"0{self.bits}b")

    def parse(self, wire):
        if type(wire) is not str or len(wire) != self.bits or set(wire) - set("01"):
            raise ValueError("invalid fixed-width bit string")
        return self._check(int(wire, 2))

    def _split(self, message):
        self._check(message)
        a, b, c = self.counts
        if message < a:
            return 0, message, False
        if message < a+b:
            return 1, message-a, True
        if message < a+b+2*c:
            return 2, (message-a-b)//2, bool((message-a-b) % 2)
        i = message - a - b - 2*c
        return None, i, _step(self.n).entries[i][1]

    def encode(self, drops):
        if len(drops) != self.n:
            raise ValueError("one Boolean per join required")
        x, y = map(_boolean, drops[:2])
        m = _step(2).entries.index((("0" if x or y else "1",), y, None))
        layout = OptimalPairs(2)
        for v in drops[2:]:
            m = layout.update(m, v)
            layout = layout.following()
        return m

    def update(self, message, incoming):
        _boolean(incoming)
        g, i, v = self._split(message)
        nxt = _advance(self.n, self.counts)
        if g is None:
            step = _step(self.n)
            dest, rank = step.transitions[i][incoming]
            if dest is None:
                return _pair_count(nxt)+rank
            inherited = nxt[dest]-len(step.births[dest])
            return _pack(nxt, dest, inherited+rank, incoming)
        a, b, _ = self.counts
        if not (v or incoming):
            return _pack(nxt, 0, i+(a if g == 2 else 0), False)
        if g == 0:
            return _pack(nxt, 1, i, True)
        return _pack(nxt, 2, i+(b if g == 2 else 0), incoming)

    def answers(self, message, incoming, read):
        _boolean(incoming)
        g, rank, last = self._split(message)
        rev = [not (last or incoming)]
        n, counts = self.n, self.counts
        while g is not None:
            births = _step(n-1).births
            inherited = tuple(c-len(rows) for c, rows in zip(counts, births))
            if rank >= inherited[g]:
                words, delta = births[g][rank-inherited[g]]
                child = _choose(n, words, delta, read)
                rev.append(child[-1] == "1")
                key = child[:-1]
                n -= 1
                break
            rev.append(g == 0)
            u, v, w = inherited
            counts = v, w-u+v, u-v
            a, b, _ = counts
            if g == 0 and rank >= a:
                g, rank = 2, rank-a
            elif g == 1:
                g = 0
            elif g == 2:
                if rank < b:
                    g = 1
                else:
                    rank -= b
            n -= 1
        else:
            words, _, delta = _step(n).entries[rank]
            key = _choose(n, words, delta, read)
        while n > 2:
            rev.append(key[-1] == "1")
            key = _step(n-1).parent[key]
            n -= 1
        rev.append(key[-1] == "1")
        return tuple(reversed(rev))


def main():
    """Construct a stream and verify the final handoff with a fresh layout."""
    print("Singleton signatures, lengths 2 through 14:", certificate())
    drops = tuple((i*i+5*i+2) % 13 < 6 for i in range(601))
    layout = OptimalPairs(2)
    index = layout.encode(drops[:2])
    for bit in drops[2:]:
        index = layout.update(index, bit)
        layout = layout.following()
    wire = layout.wire(index)
    receiver = OptimalPairs(len(drops))
    calls = []

    def read(j):
        calls.append(j)
        return drops[j]

    result = receiver.answers(receiver.parse(wire), False, read)
    truth = tuple(not (a or b) for a, b in zip(drops, drops[1:]+(False,)))
    if result != truth or len(calls) > 1:
        raise AssertionError("handoff failed")
    print(len(drops), "joins,", len(wire), "bits,", len(calls), "lookup,",
          len(result), "answers checked")


if __name__ == "__main__":
    main()
