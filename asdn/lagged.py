"""Fixed three-step forecasts for aligned scalar histories. No target labels."""

from fractions import Fraction
from math import isfinite, sqrt

from .evidence import _fields, _name, _require


def _finite(value):
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("outside floating point range") from exc
    _require(isfinite(result), "outside floating point range")
    return result


def _history(rows, period, age):
    _require(type(rows) is list, "expected a list of observations")
    values = {}
    for row in rows:
        _fields(row, "end_age_s duration_s value")
        end, duration, v = row["end_age_s"], row["duration_s"], row["value"]
        _require(type(end) is int and end >= 0, "invalid age")
        _require(type(duration) is int and duration > 0, "invalid duration")
        _require(type(v) is int or (type(v) is float and isfinite(v)), "invalid reading")
        if end in values or duration != period:
            return None
        values[end] = Fraction(str(v))
    ages = [age + i * period for i in range(33, -1, -1)]
    if set(values) != set(ages):
        return None
    return [values[t] for t in ages]


def _diff(x):
    return [b - a for a, b in zip(x, x[1:])]


def _center(x):
    mean = sum(x) / len(x)
    return [v - mean for v in x], mean


def _dot(x, y):
    return sum(a * b for a, b in zip(x, y))


def _correlation(x, y):
    a, b = _center(x)[0], _center(y)[0]
    norm2 = _dot(a, a) * _dot(b, b)
    if not norm2:
        return None
    cross = _dot(a, b)
    return (-1 if cross < 0 else 1) * sqrt(cross * cross / norm2)


def _ridge(local, external=None):
    # Direct three-step change. Each feature is the change at the origin.
    y, intercept = _center([b - a for a, b in zip(local[1:-3], local[4:])])
    dl = _diff(local)
    x, mx = _center(dl[:-3])
    xx, xy = _dot(x, x), _dot(x, y)
    # Penalize each slope by its column sum of squares / 10.
    # Eliminate constant columns, including a missing external predictor.
    if external is None:
        z, dz = [0] * len(x), 0
    else:
        dx = _diff(external)
        z, mz = _center(dx[:-3])
        dz = dx[-1] - mz
    zz, zy, xz = _dot(z, z), _dot(z, y), _dot(x, z)
    a, b = xx * Fraction(11, 10), zz * Fraction(11, 10)
    if a and b:
        det = a * b - xz * xz
        u, v = (b * xy - xz * zy) / det, (a * zy - xz * xy) / det
    else:
        u, v = xy / a if a else 0, zy / b if b else 0
    return local[-1] + intercept + u * (dl[-1] - mx) + v * dz


def predict(view):
    """Use only a prepared local or augmented view. Null predictions abstain."""
    _fields(view, "unit target_duration_s target_offset_s series")
    _name(view["unit"])
    period, offset = view["target_duration_s"], view["target_offset_s"]
    _require(type(period) is int and period > 0, "invalid period")
    _require(type(offset) is int and 0 <= offset <= 2 * period, "invalid lead")
    series = view["series"]
    _require(type(series) is dict and set(series) in ({"s0"}, {"s0", "s1"}),
             "expected one local and at most one external series")
    age = 2 * period - offset
    out = dict(unit=view["unit"], persistence=None, local_ridge=None,
               augmented_ridge=None, forward=None, reverse=None,
               directional=None, forward_only=None)
    local = _history(series["s0"], period, age)
    if local is None:
        return dict(out, status="local_window_unavailable")
    base = _finite(_ridge(local))
    out.update(persistence=_finite(local[-1]), local_ridge=base)
    if "s1" not in series:
        return dict(out, status="local_only")
    external = _history(series["s1"], period, age)
    if external is None:
        return dict(out, status="external_window_unavailable")
    out["augmented_ridge"] = _finite(_ridge(local, external))
    dl, dx = _diff(local), _diff(external)
    f = _correlation(dx[:-3], dl[3:])
    r = _correlation(dl[:-3], dx[3:])
    out.update(forward=f, reverse=r)
    if f is None or r is None:
        return dict(out, status="undefined_correlation")
    step = _finite(dx[-1] / 2)
    out.update(directional=base + max(0, f - r) * step,
               forward_only=base + max(0, f) * step)
    _require(isfinite(out["directional"]) and isfinite(out["forward_only"]),
             "forecast overflow")
    return dict(out, status="complete")
