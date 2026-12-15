"""Optimal fixed-length messages for the paired spectra in POOLED_SPECTRA.md.

width=1 means guaranteed opposition, width=2 means full support.
The public layout is fixed before the spectra and the control are selected.
Inputs and rereads are first-join drops. A split label may encode parity.
"""
from dataclasses import dataclass


def _bit(value):
    if type(value) is not int or value not in (0, 1):
        raise ValueError("a comparison must be 0 or 1")
    return value


@dataclass(frozen=True)
class Layout:
    groups: int
    width: int
    reads: int

    def __post_init__(self):
        if type(self.groups) is not int or self.groups < 1:
            raise ValueError("expected a positive group count")
        if type(self.width) is not int or self.width not in (1, 2):
            raise ValueError("expected one or two free bits per group")
        if type(self.reads) is not int or self.reads < 0:
            raise ValueError("expected a nonnegative lookup budget")

    @property
    def bits(self):
        """Minimum fixed length in bits, including any leading zeros."""
        if self.groups == 1:
            return 0
        n = self.groups
        return max(0, n * self.width - n * self.reads // (n - 1))

    def addresses(self):
        """Cycle over groups, saving the first member before the second."""
        return tuple((k % self.groups, k // self.groups) for k in range(self.bits))

    def encode(self, drop):
        """The predecessor sees the whole archive but no control index."""
        return tuple(_bit(drop(g, j)) for g, j in self.addresses())

    def answer(self, message, control, lookup):
        """Only missing first joins of noncontrol groups cost a lookup."""
        if type(control) is not int or not 0 <= control < self.groups:
            raise ValueError("unknown control")
        if len(message) != self.bits:
            raise ValueError("wrong message length")
        known = dict(zip(self.addresses(), map(_bit, message)))

        def verdict(g, j):
            if (g, j) in known:
                return 1 - known[g, j]
            return 1 - _bit(lookup(g, j))

        result = []
        for g in range(self.groups):
            if g == control:
                result.append((1, 1))
            else:
                a = verdict(g, 0)
                b = 1 - a if self.width == 1 else verdict(g, 1)
                result.append((a, b))
        return tuple(result)


class ContinuingLayout(Layout):
    """A summary that can accept another group without reading the archive.

    Number free bits in order of arrival, then member order. Leave the first
    'reads' free bits in the archive. All later bits go into the message.
    """

    @property
    def bits(self):
        return max(0, self.groups * self.width - self.reads)

    def addresses(self):
        return tuple(divmod(k, self.width)
                     for k in range(self.reads, self.groups * self.width))

    def append(self, message, new_group):
        """Return the next message given only the old bits and two new drops."""
        if len(message) != self.bits or len(new_group) != 2:
            raise ValueError("wrong message or group length")
        a, b = map(_bit, new_group)
        if self.width == 1 and a == b:
            raise ValueError("new group violates guaranteed opposition")
        skip = max(0, self.reads - self.groups * self.width)
        return tuple(map(_bit, message)) + (a, b)[skip:self.width]


class TerminalLayout(Layout):
    """Stop on arrival of the last group, after minimum continuing prefixes."""

    @property
    def previous_bits(self):
        return max(0, (self.groups - 1) * self.width - self.reads)

    @property
    def bits(self):
        k = self.previous_bits
        return k + min(k, self.width)

    def addresses(self):
        end = (self.groups - 1) * self.width
        old = tuple(divmod(i, self.width) for i in range(self.reads, end))
        new = tuple((self.groups - 1, j)
                    for j in range(min(self.previous_bits, self.width)))
        return old + new

    def close(self, previous, last_group):
        """Accept the ContinuingLayout suffix and the two arriving drops only."""
        if len(previous) != self.previous_bits or len(last_group) != 2:
            raise ValueError("wrong message or group length")
        a, b = map(_bit, last_group)
        if self.width == 1 and a == b:
            raise ValueError("new group violates guaranteed opposition")
        keep = min(self.previous_bits, self.width)
        return tuple(map(_bit, previous)) + (a, b)[:keep]


@dataclass(frozen=True)
class PlannedLayout(Layout):
    """Shortest prefix compatible with the fresh minimum at a known horizon.

    Restricted to the full-support range where minimum continuing prefixes
    would cost an extra bit at the end. The horizon is public from the start.
    """

    horizon: int

    def __post_init__(self):
        super().__post_init__()
        n = self.horizon
        if (type(n) is not int or self.groups > n or self.width != 2
                or not n - 1 <= self.reads <= 2*n - 4):
            raise ValueError("expected full support and a horizon in the one-bit gap")

    @property
    def bits(self):
        return max(0, self.groups + self.horizon - 1 - self.reads)

    def addresses(self):
        return tuple((g, 0) for g in range(self.groups - self.bits, self.groups))

    def append(self, message, new_group):
        if self.groups == self.horizon:
            raise ValueError("the planned horizon has been reached")
        if len(message) != self.bits or len(new_group) != 2:
            raise ValueError("wrong message or group length")
        a, _ = map(_bit, new_group)
        keep = self.groups >= self.reads + 1 - self.horizon
        return tuple(map(_bit, message)) + ((a,) if keep else ())


@dataclass(frozen=True)
class AnyStopLayout(Layout):
    """Full support. The stop flag is supplied when this group arrives."""

    final: bool = False

    def __post_init__(self):
        super().__post_init__()
        if self.width != 2 or type(self.final) is not bool:
            raise ValueError("expected full support and a boolean stop flag")

    @property
    def bits(self):
        if self.final:
            return super().bits
        return self.groups + max(0, self.groups - self.reads)

    def addresses(self):
        stored = tuple((g, j) for g in range(self.groups)
                       for j in range(1 if g < self.reads else 2))
        return stored[:self.bits]

    def receive(self, previous, new_group):
        """Start with (). A final result is for answering only."""
        t = self.groups - 1
        if len(previous) != t + max(0, t - self.reads) or len(new_group) != 2:
            raise ValueError("wrong continuing message or group length")
        a, b = map(_bit, new_group)
        stored = tuple(map(_bit, previous)) + ((a,) if t < self.reads else (a, b))
        return stored[:self.bits]


def inverse_step(groups, reads, rows):
    """Validate one continuing transition. Columns are 00, 01, 10, 11.

    State IDs are dense from zero. Return child -> (parent, possible columns).
    Check successive tables starting at the single empty state.
    """
    count = 1 << AnyStopLayout(groups, 2, reads).bits
    if reads < 2:
        raise ValueError("the characterization requires at least two reads")
    size = 2 if groups <= reads else 1
    if len(rows) != count * size // 4:
        raise ValueError("wrong number of parents")
    back = [None] * count
    for parent, row in enumerate(rows):
        if len(row) != 4 or any(type(c) is not int or not 0 <= c < count for c in row):
            raise ValueError("invalid transition row")
        for child in set(row):
            choices = tuple(i for i, c in enumerate(row) if c == child)
            if len(choices) != size or back[child] is not None:
                raise ValueError("unbalanced split or merged histories")
            back[child] = parent, choices
    return tuple(back)


def stop_message(inverses, reads, state):
    """Normalize a validated continuing ID, then trim to the fresh length."""
    length = Layout(len(inverses), 2, reads).bits
    parts = []
    for back in reversed(inverses):
        state, choices = back[state]
        # The branch containing 00 is always assigned label zero.
        parts.append((int(0 not in choices),) if len(choices) == 2
                     else divmod(choices[0], 2))
    return tuple(bit for part in reversed(parts) for bit in part)[:length]


def answer_splits(rows, reads, message, control, lookup):
    """Use public validated tables and the terminal message alone."""
    n = len(rows)
    if len(message) != Layout(n, 2, reads).bits or not 0 <= control < n:
        raise ValueError("wrong message length or control")
    parent = 0
    result = []
    for g in range(n):
        if g < min(reads, len(message)):
            row = rows[g][parent]
            pair = [i for i in range(4) if (row[i] != row[0]) == _bit(message[g])]
            parent = row[pair[0]]  # Advance even when this is the control.
            if g != control:
                a, b = (divmod(i, 2) for i in pair)
                j = int(a[0] == b[0])
                drops = a if a[j] == _bit(lookup(g, j)) else b
        elif g != control:
            start = reads + 2 * (g - reads) if g >= reads else len(message)
            drops = tuple(_bit(message[start+j]) if start+j < len(message)
                          else _bit(lookup(g, j)) for j in range(2))
        result.append((1, 1) if g == control else tuple(1 - d for d in drops))
    return tuple(result)


if __name__ == "__main__":
    print(f"{'Late read cap':20}", *(f"{r:2}" for r in range(11)))
    for label, width in (("Guaranteed opposites", 1), ("Full support", 2)):
        print(f"{label:20}", *(f"{Layout(6, width, r).bits:2}" for r in range(11)))
    print("Five late reads: static / continuing message lengths")
    for width in (1, 2):
        for n in (6, 7):
            print(f"{width} free bit(s) per group, {n} groups: "
                  f"{Layout(n, width, 5).bits} / {ContinuingLayout(n, width, 5).bits}")
    print("Three full-support groups: fresh / stop after minimum prefixes / continue")
    for r in range(5):
        print(f"{r} read(s):", *(cls(3, 2, r).bits for cls in
                                  (Layout, TerminalLayout, ContinuingLayout)))
    print("Six groups, five reads: prefix / minimum continuing / planned stop")
    for t in range(1, 7):
        print(t, ContinuingLayout(t, 2, 5).bits, PlannedLayout(t, 2, 5, 6).bits)
    print("Five reads, unknown horizon: groups / keep open / finish now")
    for t in range(1, 9):
        print(t, AnyStopLayout(t, 2, 5).bits, AnyStopLayout(t, 2, 5, final=True).bits)
