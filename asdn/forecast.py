"""Outcome-free feasibility of four continuous point forecasts for one target."""

from fractions import Fraction as F
from itertools import combinations
import re

from .evidence import _digest, _fields, _name, _require, prepare

ARMS = ("agent_local", "agent_augmented", "fixed_local", "fixed_augmented")


def _number(value):
    """Exact decimal inputs. Keep rounding decisions with the submitting method."""
    text = str(value)
    _require(
        type(value) in (str, int)
        and len(text) <= 80
        and re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", text),
        "expected an integer or decimal string",
    )
    return F(text)


def _envelope(points, delta):
    def margins(y):
        al, ax, fl, fx = (abs(y - p) for p in points)
        return al - ax - delta, fx - ax, (al - ax) - (fl - fx)

    # All loss differences are constant outside the range of forecasts.
    # Between forecasts, the lower envelope of three lines reaches a maximum
    # at an endpoint or an intersection. Enumerate both using exact arithmetic.
    knots = sorted(set(points))
    candidates = set(knots)
    for left, right in zip(knots, knots[1:]):
        start, end = margins(left), margins(right)
        for i, j in combinations(range(3), 2):
            a, b = start[i] - start[j], end[i] - end[j]
            if a * b < 0:
                candidates.add(left + (right - left) * a / (a - b))
    upper = [max(column) for column in zip(*(margins(y) for y in knots))]
    joint = max(min(margins(y)) for y in candidates)
    return upper, joint


def screen(request, ledger, submissions, *, minimum_gain, fallback):
    """Bind four submissions to two as-of views. No evaluation outcome is an input."""
    _fields(submissions, " ".join(ARMS))
    delta = _number(minimum_gain)
    _require(delta >= 0, "negative minimum gain")
    base = _number(fallback)
    records = list(ledger)
    receipts = [prepare(request, records, external=arm)[1] for arm in (False, True)]
    points = []
    abstentions = []
    for arm in ARMS:
        entry = submissions[arm]
        _fields(entry, "view_sha256 unit point claim assumptions challenge")
        for field in ("claim", "assumptions", "challenge"):
            _name(entry[field])
        _require(entry["unit"] == request["unit"], "forecast unit mismatch")
        expected = receipts[int(arm.endswith("_augmented"))]["view_sha256"]
        _require(entry["view_sha256"] == expected, "forecast bound to wrong evidence")
        if entry["point"] is None:
            abstentions.append(arm)
            points.append(base)
        else:
            points.append(_number(entry["point"]))
    upper, joint = _envelope(points, delta)
    return dict(
        format="asdn.forecast.v1",
        unit=request["unit"],
        request_sha256=_digest(request),
        submission_sha256=_digest(submissions),
        receipt_sha256=[_digest(receipt) for receipt in receipts],
        minimum_gain=str(delta),
        fallback=str(base),
        abstentions=abstentions,
        effective_points=dict(zip(ARMS, map(str, points))),
        agent_changed=points[0] != points[1],
        matches_augmented_reference=points[1] == points[3],
        separate_maxima=dict(
            zip(
                ("own_gain_above_minimum", "augmented_advantage", "gain_difference"),
                map(str, upper),
            )
        ),
        max_joint_margin=str(joint),
        possible_for_one_target=joint > 0,
    )


def grid_advantage(proposal, references, *, spacing, origin=0, minimum_gain=0):
    """Best simultaneous absolute-error gain on a predeclared reporting grid."""
    p, step, anchor, delta = map(_number, (proposal, spacing, origin, minimum_gain))
    _require(step > 0 and delta >= 0, "invalid grid spacing or minimum gain")
    _require(type(references) is dict and references, "expected named reference points")
    for name in references:
        _name(name)
    points = {name: _number(value) for name, value in references.items()}
    lower = anchor + ((p - anchor) // step) * step
    # Each distance difference is nondecreasing up to p and nonincreasing
    # afterwards. The pointwise minimum preserves both monotonicities.
    candidates = [lower] if lower == p else [lower, lower + step]

    def gain(y):
        return min(abs(y - b) for b in points.values()) - abs(y - p)

    witness = max(candidates, key=gain)
    best = gain(witness)
    return dict(continuous_upper=str(gain(p)), grid_upper=str(best),
                example_outcome=str(witness), strictly_possible=best > delta,
                binding=sorted(name for name, b in points.items()
                               if abs(witness - b) - abs(witness - p) == best))
