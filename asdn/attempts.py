"""Custodian audit of first responses and declared fallbacks, before outcomes."""

import json

from .evidence import _fields, _gap, _require, _utc
from .forecast import ARMS, _number
from .packets import _build, fingerprint, receive, reconcile


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate field")
        result[key] = value
    return result


def _invalid_number(value):
    raise ValueError("invalid JSON number")


def _first(trace, packet, issue_hash, as_of, target, first_hash):
    _fields(trace, "issue_sha256 packet_sha256 started closed arrivals")
    _require(trace["issue_sha256"] == issue_hash, "wrong issue")
    _require(trace["packet_sha256"] == fingerprint(packet), "wrong delivery")
    start, close = _utc(trace["started"]), _utc(trace["closed"])
    budget = packet["budget_s"]
    _require(as_of <= start <= close < target and _gap(start, close) > budget,
             "missing full response window")
    events = trace["arrivals"]
    _require(type(events) is list, "missing arrival log")
    previous = start
    for event in events:
        _fields(event, "received raw")
        when = _utc(event["received"])
        _require(previous <= when <= close, "inconsistent arrival order")
        _require(type(event["raw"]) is str, "missing raw response")
        previous = when
    if not events:
        _require(first_hash is None, "missing committed first response")
        return "no_response", None
    first = events[0]
    _require(fingerprint(first) == first_hash, "first response differs from commitment")
    try:
        response = json.loads(first["raw"], object_pairs_hook=_unique,
                              parse_constant=_invalid_number)
    except (ValueError, RecursionError):
        response = None
    if type(response) is dict:
        if "packet_sha256" in response:
            _require(response["packet_sha256"] == trace["packet_sha256"], "misrouted reply")
        entry = response.get("entry")
        if type(entry) is dict and "view_sha256" in entry:
            _require(entry["view_sha256"] == fingerprint(packet["view"]), "wrong evidence")
    if _gap(start, _utc(first["received"])) > budget:
        return "late", None
    return "received", response


def audit(request, ledger, manifest, traces, *, issue_hash, first_hashes, trace_hashes):
    """Replay closed records. Missing custody evidence is a hard error."""
    _fields(manifest, "format study tickets as_of target_start bindings")
    _require(fingerprint(manifest) == issue_hash, "changed issue")
    for records in (traces, first_hashes, trace_hashes):
        _fields(records, " ".join(ARMS))
    rows = list(ledger)
    study = manifest["study"]
    jobs, rebuilt = _build(request, rows, study, manifest["tickets"])
    _require(fingerprint(rebuilt) == issue_hash, "cannot replay issue")
    as_of, target = _utc(manifest["as_of"]), _utc(manifest["target_start"])
    details, valid = {}, {}
    for arm in ARMS:
        log = traces[arm]
        _require(fingerprint(log) == trace_hashes[arm], "changed trace")
        state, response = _first(log, jobs[arm], issue_hash, as_of, target, first_hashes[arm])
        arrivals = log["arrivals"]
        reason = None
        point = None
        if state == "received":
            try:
                saved = receive(manifest, arm, jobs[arm], response, started=log["started"],
                                received=arrivals[0]["received"])
            except ValueError:
                state = "malformed"
            else:
                valid[arm] = saved
                point = saved["response"]["entry"]["point"]
                reason = saved["response"]["abstention_reason"]
                state = "abstained" if point is None else "predicted"
        effective = study["fallback"] if point is None else point
        details[arm] = dict(status=state, abstention_reason=reason, arrivals=len(arrivals),
                            effective_point=str(_number(effective)), used_fallback=point is None,
                            trace_sha256=trace_hashes[arm], first_sha256=first_hashes[arm])
    strict = None
    if len(valid) == len(ARMS):
        strict = reconcile(request, rows, manifest, valid, issue_hash=issue_hash,
                           return_hashes={k: fingerprint(v) for k, v in valid.items()})
    return dict(format="asdn.attempts.v1", issue_sha256=issue_hash, arms=details,
                predicted=sum(not d["used_fallback"] for d in details.values()),
                strict_replay=strict)
