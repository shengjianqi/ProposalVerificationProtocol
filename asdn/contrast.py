"""Two Gaussian observations with a shared, unknown linear coefficient."""

from fractions import Fraction as F
from math import isfinite, sqrt
from statistics import NormalDist

from .evidence import _digest, _fields, _name, _require
from .forecast import _number


def _z(numerator, variance):
    try:
        magnitude = sqrt(numerator ** 2 / variance)
    except OverflowError as exc:
        raise ValueError("contrast outside floating point range") from exc
    _require(isfinite(magnitude) and (magnitude or not numerator),
             "contrast outside floating point range")
    return -magnitude if numerator < 0 else magnitude


def plan(rows, *, correlation, size):
    """Lock a one-sided contrast before observing either target."""
    _require(type(rows) is list and len(rows) == 2, "expected two targets")
    rho, alpha = _number(correlation), _number(size)
    _require(-1 < rho < 1, "singular or invalid correlation")
    _require(0 < alpha < 1 and 0 < float(alpha) < 1, "invalid test size")
    steps, shifts, scales = [], [], []
    for row in rows:
        _fields(row, "id unit base alternative proposal sigma")
        _name(row["id"])
        _name(row["unit"])
        b, a, p, sd = (_number(row[k]) for k in ("base", "alternative", "proposal", "sigma"))
        _require(sd > 0, "expected positive standard deviation")
        _require(min(b, a) <= p <= max(b, a), "proposal outside endpoint interval")
        steps.append(a - b)
        shifts.append(p - b)
        scales.append(sd)
    _require(rows[0]["id"] != rows[1]["id"], "repeated target")
    _require(rows[0]["unit"] == rows[1]["unit"], "unit mismatch")
    u, v = -steps[1], steps[0]
    signal = u * shifts[0] + v * shifts[1]
    if signal < 0:
        u, v, signal = -u, -v, -signal
    x, y = u * scales[0], v * scales[1]
    variance = x*x + y*y + 2*rho*x*y
    normal = NormalDist()
    cutoff = -normal.inv_cdf(float(alpha))
    separation = _z(signal, variance) if signal else 0.0
    return dict(
        format="asdn.contrast.v1", rows_sha256=_digest(rows),
        correlation=str(correlation), size=str(size),
        coefficients=[str(u), str(v)], variance=str(variance),
        status="test" if signal else "indistinguishable",
        separation=separation, critical_z=cutoff,
        rejection_under_null=float(alpha) if signal else 0.0,
        power=normal.cdf(separation - cutoff) if signal else 0.0,
    )


def evaluate(rows, locked, observations):
    """Replay a trusted plan, then apply it to two readings in the planned unit."""
    _require(type(locked) is dict, "invalid plan")
    expected = plan(rows, correlation=locked.get("correlation"), size=locked.get("size"))
    _require(_digest(expected) == _digest(locked), "plan differs from replay")
    _require(type(observations) is dict and set(observations) == {r["id"] for r in rows},
             "expected one observation for each planned target")
    residuals = []
    for row in rows:
        reading = observations[row["id"]]
        _fields(reading, "unit value")
        _require(reading["unit"] == row["unit"], "unit mismatch")
        residuals.append(_number(reading["value"]) - _number(row["base"]))
    if expected["status"] == "indistinguishable":
        return dict(decision="abstain", z=None)
    u, v = map(F, expected["coefficients"])
    z = _z(u * residuals[0] + v * residuals[1], F(expected["variance"]))
    return dict(decision="reject" if z > expected["critical_z"] else "do_not_reject", z=z)
