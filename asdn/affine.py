"""Gaussian test of a proposal against an unknown common offset and slope."""

from fractions import Fraction as F
from statistics import NormalDist

from .contrast import _z
from .evidence import _digest, _fields, _name, _require
from .forecast import _number


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _center(x):
    mean = sum(x) / len(x)
    return [v - mean for v in x]


def plan(rows, *, sigma, correlation, size):
    """Freeze a contrast orthogonal to both nuisance directions."""
    _require(type(rows) is list and len(rows) >= 2, "expected at least two targets")
    n = len(rows)
    sd, rho, alpha = map(_number, (sigma, correlation, size))
    _require(sd > 0, "expected positive common standard deviation")
    _require(-F(1, n - 1) < rho < 1, "invalid equicorrelation")
    _require(0 < float(alpha) < 1, "invalid test size")
    seen, steps, changes = set(), [], []
    for row in rows:
        _fields(row, "id unit base alternative proposal")
        _name(row["id"])
        _name(row["unit"])
        _require(row["id"] not in seen, "repeated target")
        seen.add(row["id"])
        _require(row["unit"] == rows[0]["unit"], "unit mismatch")
        b, a, p = (_number(row[k]) for k in ("base", "alternative", "proposal"))
        steps.append(a - b)
        changes.append(p - b)

    x, y = _center(steps), _center(changes)
    xx = _dot(x, x)
    slope = _dot(x, y) / xx if xx else F(0)
    residual = [v - slope * u for u, v in zip(x, y)]
    signal = _dot(residual, residual)
    variance = sd**2 * (1 - rho) * signal
    gap = _z(signal, variance) if signal else 0.0
    normal = NormalDist()
    cutoff = -normal.inv_cdf(float(alpha))
    return dict(
        format="asdn.affine.v1", rows_sha256=_digest(rows),
        sigma=str(sigma), correlation=str(correlation), size=str(size),
        nuisance_rank=2 if xx else 1,
        coefficients=list(map(str, residual)), variance=str(variance),
        status="test" if signal else "indistinguishable",
        separation=gap, critical_z=cutoff,
        rejection_under_null=float(alpha) if signal else 0.0,
        power=normal.cdf(gap - cutoff) if signal else 0.0,
    )


def evaluate(rows, locked, observations):
    """Recompute the trusted plan and use only the predeclared observations."""
    _require(type(locked) is dict, "invalid plan")
    expected = plan(rows, sigma=locked.get("sigma"), correlation=locked.get("correlation"),
                    size=locked.get("size"))
    _require(_digest(expected) == _digest(locked), "plan differs from replay")
    _require(type(observations) is dict and set(observations) == {r["id"] for r in rows},
             "expected one observation for each planned target")
    values = []
    for row in rows:
        reading = observations[row["id"]]
        _fields(reading, "unit value")
        _require(reading["unit"] == row["unit"], "unit mismatch")
        values.append(_number(reading["value"]) - _number(row["base"]))
    if expected["status"] == "indistinguishable":
        return dict(decision="abstain", z=None)
    z = _z(_dot(map(F, expected["coefficients"]), values), F(expected["variance"]))
    return dict(decision="reject" if z > expected["critical_z"] else "do_not_reject", z=z)
