"""Optimal fixed-length messages for the paired spectra in POOLED_SPECTRA.md.

width=1 means guaranteed opposition, width=2 means full support.
The public layout is fixed before the spectra and the control are selected.
All stored and requested bits denote first-join drops.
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
