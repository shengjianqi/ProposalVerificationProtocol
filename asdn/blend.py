"""Outcome-free absolute-loss bounds against a family of fixed forecasts."""

from fractions import Fraction as F

from .evidence import _digest, _fields, _name, _require
from .forecast import _number


def _clip(value):
    return max(F(0), min(F(1), value))


def _median(ordered, total):
    mass = F(0)
    for value, weight in ordered:
        mass += weight
        if 2 * mass >= total:
            return _clip(value)
    raise AssertionError("empty weighted median")


def screen(rows, *, minimum_gain):
    """Compare effective forecasts with all shared blends of two fixed rules.

    The maximum is over arbitrary real outcomes, one per unique task.
    All forecasts, positive weights and the margin must be fixed beforehand.
    """
    _require(type(rows) is list and rows, "expected a nonempty list of forecasts")
    delta = _number(minimum_gain)
    _require(delta >= 0, "negative minimum gain")
    seen = set()
    unit = None
    shifts = []
    ratios = []
    total = F(0)
    independent = F(0)
    for row in rows:
        _fields(row, "id unit weight base alternative proposal")
        _name(row["id"])
        _name(row["unit"])
        _require(row["id"] not in seen, "duplicate target")
        seen.add(row["id"])
        if unit is None:
            unit = row["unit"]
        _require(row["unit"] == unit, "inconsistent units")
        w, b, a, p = (_number(row[k]) for k in ("weight", "base", "alternative", "proposal"))
        _require(w > 0, "expected positive weight")
        total += w
        d, change = a - b, p - b
        shifts.append((w, d, change))
        if d:
            ratios.append((change / d, w * abs(d)))
        independent += w * max(F(0), min(a, b) - p, p - max(a, b))

    lo, hi = F(0), F(1)
    if ratios:
        ratios.sort()
        mass = sum(w for _, w in ratios)
        lo = _median(ratios, mass)
        hi = _median(reversed(ratios), mass)
    bound = sum(w * abs(change - lo * d) for w, d, change in shifts) / total
    return dict(
        format="asdn.blend.v1",
        unit=unit,
        rows_sha256=_digest(rows),
        targets=len(rows),
        minimum_gain=str(delta),
        closest_shared_coefficients=[str(lo), str(hi)],
        shared_max_gain=str(bound),
        per_target_max_gain=str(independent / total),
        can_exceed_minimum=bound > delta,
    )


def compatible(rows, *, tolerance):
    """Find all shared blends matching every point within an absolute tolerance."""
    eps = _number(tolerance)
    _require(eps >= 0, "negative tolerance")
    # Reuse the existing forecast schema. Every row constrains the interval,
    # irrespective of its positive weight in a mean-loss comparison.
    validated = screen(rows, minimum_gain=0)
    lo, hi = F(0), F(1)
    lower_id = upper_id = None
    single = None
    for row in rows:
        b, a, p = (_number(row[key]) for key in ("base", "alternative", "proposal"))
        if a == b:
            if abs(p - b) > eps and single is None:
                single = row["id"]
            continue
        left, right = sorted(((p - b - eps) / (a - b), (p - b + eps) / (a - b)))
        if (left > 1 or right < 0) and single is None:
            single = row["id"]
        if left > lo:
            lo, lower_id = left, row["id"]
        if right < hi:
            hi, upper_id = right, row["id"]
    witness = []
    if single is not None:
        witness = [single]
    elif lo > hi:
        witness = [lower_id, upper_id]
    return dict(format="asdn.compatible.v1", rows_sha256=validated["rows_sha256"],
                unit=validated["unit"], tolerance=str(eps),
                coefficients=None if witness else [str(lo), str(hi)],
                conflict=witness)
