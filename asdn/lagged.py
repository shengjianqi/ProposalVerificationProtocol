"""Direct multi-step forecasts for aligned scalar histories. No target labels."""

from fractions import Fraction
from math import isfinite, sqrt

from .evidence import _fields, _gap, _name, _require, _utc, prepare


def _finite(value):
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("outside floating point range") from exc
    _require(isfinite(result), "outside floating point range")
    return result


def _history(rows, period, age, horizon):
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
    if len(values) != 31 + horizon:
        return None
    ages = [age + i * period for i in range(30 + horizon, -1, -1)]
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


def _ridge(local, horizon, external=None):
    # Direct horizon-step change. Each feature is the change at the origin.
    y, intercept = _center([b - a for a, b in zip(local[1:-horizon], local[horizon+1:])])
    dl = _diff(local)
    x, mx = _center(dl[:-horizon])
    xx, xy = _dot(x, x), _dot(x, y)
    # Penalize each slope by its column sum of squares / 10.
    # Eliminate constant columns, including a missing external predictor.
    if external is None:
        z, dz = [0] * len(x), 0
    else:
        dx = _diff(external)
        z, mz = _center(dx[:-horizon])
        dz = dx[-1] - mz
    zz, zy, xz = _dot(z, z), _dot(z, y), _dot(x, z)
    a, b = xx * Fraction(11, 10), zz * Fraction(11, 10)
    if a and b:
        det = a * b - xz * xz
        u, v = (b * xy - xz * zy) / det, (a * zy - xz * xy) / det
    else:
        u, v = xy / a if a else 0, zy / b if b else 0
    return local[-1] + intercept + u * (dl[-1] - mx) + v * dz


def predict(view, *, horizon=3):
    """Use only a prepared local or augmented view. Null predictions abstain."""
    _fields(view, "unit target_duration_s target_offset_s series")
    _name(view["unit"])
    period, offset = view["target_duration_s"], view["target_offset_s"]
    _require(type(period) is int and period > 0, "invalid period")
    _require(type(horizon) is int and horizon >= 1, "invalid horizon")
    _require(type(offset) is int and 0 <= offset <= (horizon - 1) * period, "invalid lead")
    series = view["series"]
    _require(type(series) is dict and set(series) in ({"s0"}, {"s0", "s1"}),
             "expected one local and at most one external series")
    age = (horizon - 1) * period - offset
    out = dict(unit=view["unit"], persistence=None, local_ridge=None,
               augmented_ridge=None, forward=None, reverse=None,
               directional=None, forward_only=None)
    local = _history(series["s0"], period, age, horizon)
    if local is None:
        return dict(out, status="local_window_unavailable")
    base = _finite(_ridge(local, horizon))
    out.update(persistence=_finite(local[-1]), local_ridge=base)
    if "s1" not in series:
        return dict(out, status="local_only")
    external = _history(series["s1"], period, age, horizon)
    if external is None:
        return dict(out, status="external_window_unavailable")
    out["augmented_ridge"] = _finite(_ridge(local, horizon, external))
    dl, dx = _diff(local), _diff(external)
    f = _correlation(dx[:-horizon], dl[horizon:])
    r = _correlation(dl[:-horizon], dx[horizon:])
    out.update(forward=f, reverse=r)
    if f is None or r is None:
        return dict(out, status="undefined_correlation")
    step = _finite(dx[-1] / 2)
    out.update(directional=base + max(0, f - r) * step,
               forward_only=base + max(0, f) * step)
    _require(isfinite(out["directional"]) and isfinite(out["forward_only"]),
             "forecast overflow")
    return dict(out, status="complete")


def common_window(request, ledger, *, min_horizon, max_horizon):
    """Custodian only. Return a shared ledger and private audit, or None and audit."""
    return _window(request, ledger, min_horizon, max_horizon, True)


def local_window(request, ledger, *, min_horizon, max_horizon):
    """Choose the newest permitted local origin without inspecting external releases."""
    return _window(request, ledger, min_horizon, max_horizon, False)


def _window(request, ledger, min_horizon, max_horizon, external):
    records = list(ledger)
    view, receipt = prepare(request, records, external=external)
    _require(len(request["local"]) == 1 and (not external or len(request["external"]) == 1),
             "expected one local and, for a common window, one external series")
    keys = request["local"] + (request["external"] if external else [])
    period = view["target_duration_s"]
    _require(type(min_horizon) is int and type(max_horizon) is int
             and 1 <= min_horizon <= max_horizon
             and (min_horizon - 1) * period >= view["target_offset_s"],
             "invalid horizon range")
    target = _utc(request["target_end"])
    by_step = {alias: {} for alias in view["series"]}
    for row in receipt["selected"]:
        end = _utc(row["end"])
        step, remainder = divmod(_gap(end, target), period)
        _require(not remainder and _gap(_utc(row["start"]), end) == period,
                 "unaligned series")
        if not row["withdrawn"]:
            by_step[row["alias"]][step] = (row["series"], row["end"], row["available"])
    shared = set.intersection(*(set(series) for series in by_step.values()))
    h = min((k for k in shared if min_horizon <= k <= max_horizon), default=None)
    audit = dict(min_horizon=min_horizon, max_horizon=max_horizon,
                 horizon=h, receipt=receipt)
    if h is None:
        return None, dict(audit, status="no_common_end" if external else "no_local_end")
    required = range(h, 2*h+31)
    missing = {alias: sum(k not in series for k in required)
               for alias, series in by_step.items()}
    if any(missing.values()):
        return None, dict(audit, status="incomplete_history", missing=missing)
    keep = {series[k] for series in by_step.values() for k in required}
    cutoff = _utc(request["as_of"])
    selected = [row for row in records if row["series"] in keys
                and _utc(row["available"]) <= cutoff
                and (row["series"], row["end"], row["available"]) in keep]
    return selected, dict(audit, status="ready")
