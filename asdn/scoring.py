"""Absolute-error comparisons with a separate check for unsubmitted predictions."""

from fractions import Fraction as F
import re

from .attempts import audit
from .evidence import _digest, _fields, _require, _utc
from .forecast import ARMS, _number


def _comparisons(errors, missing, delta):
    # A missing prediction has an unknown absolute error in [0, infinity).
    # Each error has the same sign wherever it appears across these margins.
    weights = dict(own_gain_above_minimum=(1, -1, 0, 0),
                   augmented_advantage=(0, -1, 0, 1),
                   gain_difference=(1, -1, -1, 1))
    system, bounds = {}, {}
    for name, signs in weights.items():
        offset = -delta if name == "own_gain_above_minimum" else F(0)
        terms = list(zip(signs, errors, missing))
        system[name] = str(offset + sum(s * e for s, e, _ in terms))
        known = offset + sum(s * e for s, e, absent in terms if not absent)
        bounds[name] = dict(
            lower=None if any(s < 0 and m for s, _, m in terms) else str(known),
            upper=None if any(s > 0 and m for s, _, m in terms) else str(known),
        )
    return system, bounds


def score(request, ledger, manifest, traces, *, issue_hash, first_hashes, trace_hashes,
          outcome):
    """Replay the closed audit and check one custodian-provided target version."""
    report = audit(request, ledger, manifest, traces, issue_hash=issue_hash,
                   first_hashes=first_hashes, trace_hashes=trace_hashes)
    _fields(outcome, "issue_sha256 series start end available unit value source_sha256")
    _require(outcome["issue_sha256"] == issue_hash, "wrong issue")
    _require(outcome["series"] == request["local"][0] and outcome["unit"] == request["unit"]
             and outcome["start"] == request["target_start"]
             and outcome["end"] == request["target_end"], "wrong target")
    _require(_utc(outcome["available"]) >= _utc(outcome["end"]), "premature target")
    _require(type(outcome["source_sha256"]) is str
             and re.fullmatch("[a-f0-9]{64}", outcome["source_sha256"]), "invalid source hash")
    y = _number(outcome["value"])
    delta = _number(manifest["study"]["minimum_gain"])
    points = [F(report["arms"][k]["effective_point"]) for k in ARMS]
    missing = [report["arms"][k]["used_fallback"] for k in ARMS]
    errors = [abs(y - p) for p in points]
    system, bounds = _comparisons(errors, missing, delta)

    def gap(i, j):
        return None if missing[i] or missing[j] else str(abs(points[i] - points[j]))

    return dict(
        format="asdn.score.v1", unit=request["unit"], issue_sha256=issue_hash,
        audit_sha256=_digest(report), outcome_sha256=_digest(outcome),
        status={k: report["arms"][k]["status"] for k in ARMS},
        submitted_gaps=dict(agent_change=gap(0, 1), augmented_difference=gap(1, 3),
                            local_difference=gap(0, 2)),
        system_errors=dict(zip(ARMS, map(str, errors))), system_margins=system,
        completion_bounds=bounds,
    )
