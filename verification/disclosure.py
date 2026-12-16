"""Exact one-decision calculation. No sampling, files, network or agents."""

from fractions import Fraction
from math import comb


def _binomial(n, hit, miss):
    return [comb(n, k) * hit**k * miss**(n-k) for k in range(n+1)]


def _product(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i+j] += x*y
    return out


def _channels(one, count=32):
    weights = [1]
    for _ in range(count):
        weights = _product(weights, one)
    return weights


def _aligned(hit, miss, reuse):
    # Count prefix hits against the latent direction. If its majority
    # is wrong, reverse the suffix law as well as the prefix score.
    prefix = _binomial(7, hit, miss)
    suffix = _binomial(8, hit, miss)
    weights = [0] * (16 if reuse else 9)
    for k, count in enumerate(prefix):
        start = max(k, 7-k) if reuse else 0
        for j, ways in enumerate(suffix if k >= 4 else suffix[::-1]):
            weights[start+j] += count * ways
    return _channels(weights)


def tail(weights, cutoff):
    return Fraction(sum(weights[cutoff:]), sum(weights))


def critical_value(null):
    """Smallest integer cutoff with upper tail at most 1/20."""
    total, above = sum(null), 0
    for i in reversed(range(len(null))):
        if 20 * (above + null[i]) > total:
            return i+1
        above += null[i]
    raise ValueError("empty null law")


def matched_power(null, signal):
    cutoff = critical_value(null)
    lottery = (Fraction(1, 20) - tail(null, cutoff)) * sum(null) / null[cutoff-1]
    return tail(signal, cutoff) + lottery * signal[cutoff-1] / sum(signal)


def comparison():
    """Return rule, cutoff, actual size, power and optional size-matched power."""
    null = _aligned(1, 1, True)
    signal = _aligned(3, 2, True)
    naive = critical_value(_binomial(480, 1, 1))
    yield "naive", naive, tail(null, naive), tail(signal, naive), None
    for name, law, alt in (("fresh", _aligned(1, 1, False), _aligned(3, 2, False)),
                           ("adjusted", null, signal)):
        c = critical_value(law)
        yield name, c, tail(law, c), tail(alt, c), matched_power(law, alt)


def selective_filing():
    """Use the cutoff for an independent last direction after seeing its sign."""
    majority = [0, 0, 0, 0, 35, 21, 7, 1]
    shared = _product(_channels(majority, 31), _binomial(256, 1, 1))
    independent = _product(shared, _binomial(7, 1, 1))
    cutoff = critical_value(independent)
    filed = tail(_product(shared, majority), cutoff)
    return cutoff, filed / 2, filed


def main():
    print("rule      cutoff    null risk      power    power at 5% size")
    for name, c, size, power, matched in comparison():
        last = "     invalid" if matched is None else f"{float(matched):12.4%}"
        print(f"{name:9} {c:6} {float(size):12.4%} {float(power):10.4%} {last}")
    c, started, filed = selective_filing()
    print(f"One omitted sign, cutoff {c}, file only on agreement")
    print(f"Null risk per start {float(started):.5%}, per filing {float(filed):.5%}")


if __name__ == "__main__":
    main()
