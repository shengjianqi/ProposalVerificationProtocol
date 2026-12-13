"""Single-runner forecast packets and private, pre-outcome reconciliation."""

from copy import deepcopy
import secrets

from .evidence import _digest, _fields, _gap, _name, _require, _utc, prepare
from .forecast import ARMS, _number, screen


def _build(request, records, study, tickets):
    _fields(study, "task quantity budget_s minimum_gain fallback methods")
    _fields(study["methods"], " ".join(ARMS))
    for name in [study["task"], study["quantity"], *study["methods"].values()]:
        _name(name)
    _require(_number(study["minimum_gain"]) >= 0, "negative minimum gain")
    _number(study["fallback"])
    budget = study["budget_s"]
    _require(type(budget) is int and budget > 0, "invalid time budget")
    _fields(tickets, " ".join(ARMS))
    for token in tickets.values():
        _name(token)
    _require(len(set(tickets.values())) == len(ARMS), "reused ticket")
    packets, bindings = {}, {}
    for arm in ARMS:
        view, private = prepare(request, records, external=arm.endswith("_augmented"))
        _require(len(request["local"]) == 1 and request["external"],
                 "expected one local and at least one external series")
        _require(budget < view["target_offset_s"], "budget must fit before target")
        packet = dict(format="asdn.packet.v1", ticket=tickets[arm], target="s0",
                      quantity=study["quantity"], loss="absolute_error",
                      budget_s=budget, view=view)
        packets[arm] = packet
        bindings[arm] = dict(packet_sha256=_digest(packet), receipt_sha256=_digest(private))
    manifest = dict(format="asdn.issue.v1", study=deepcopy(study), tickets=deepcopy(tickets),
                    as_of=request["as_of"], target_start=request["target_start"],
                    bindings=bindings)
    return packets, manifest


def issue(request, ledger, study):
    """Custodian only. Deliver each packet separately. Keep the manifest private."""
    return _build(request, list(ledger), study, {k: secrets.token_hex(16) for k in ARMS})


def respond(packet, *, point, claim, assumptions, challenge, abstention_reason=None):
    """Construct one response without access to the manifest or other arms."""
    for text in (claim, assumptions, challenge):
        _name(text)
    if point is None:
        _name(abstention_reason)
    else:
        _number(point)
        _require(abstention_reason is None, "reason supplied for a prediction")
    entry = dict(view_sha256=_digest(packet["view"]), unit=packet["view"]["unit"],
                 point=point, claim=claim, assumptions=assumptions, challenge=challenge)
    return dict(packet_sha256=_digest(packet), entry=entry, abstention_reason=abstention_reason)


def receive(manifest, arm, packet, response, *, started, received):
    """Record one response using custodian-supplied UTC times. Archive independently."""
    _require(arm in ARMS, "unknown arm")
    _require(_digest(packet) == manifest["bindings"][arm]["packet_sha256"],
             "wrong packet")
    _fields(response, "packet_sha256 entry abstention_reason")
    entry = response["entry"]
    _fields(entry, "view_sha256 unit point claim assumptions challenge")
    expected = respond(packet, point=entry["point"], claim=entry["claim"],
                       assumptions=entry["assumptions"], challenge=entry["challenge"],
                       abstention_reason=response["abstention_reason"])
    _require(_digest(response) == _digest(expected), "wrong response binding")
    start, end = _utc(started), _utc(received)
    _require(_utc(manifest["as_of"]) <= start <= end < _utc(manifest["target_start"]),
             "outside forecast window")
    _require(_gap(start, end) <= packet["budget_s"], "time budget exceeded")
    return dict(issue_sha256=_digest(manifest), arm=arm, started=started, received=received,
                response=expected)


def fingerprint(record):
    """Save this digest separately at issuance or upon each receipt."""
    return _digest(record)


def reconcile(request, ledger, manifest, returns, *, issue_hash, return_hashes):
    """Replay separately archived returns and run the existing feasibility screen."""
    _fields(manifest, "format study tickets as_of target_start bindings")
    _fields(returns, " ".join(ARMS))
    _fields(return_hashes, " ".join(ARMS))
    _require(_digest(manifest) == issue_hash, "issue commitment mismatch")
    for arm in ARMS:
        _require(_digest(returns[arm]) == return_hashes[arm], "return commitment mismatch")
    records = list(ledger)
    study = manifest["study"]
    packets, rebuilt = _build(request, records, study, manifest["tickets"])
    _require(_digest(manifest) == _digest(rebuilt), "issue differs from replay")
    submissions, reasons = {}, {}
    for arm in ARMS:
        item = returns[arm]
        _fields(item, "issue_sha256 arm started received response")
        check = receive(rebuilt, arm, packets[arm], item["response"],
                        started=item["started"], received=item["received"])
        _require(_digest(check) == _digest(item), "return differs from replay")
        submissions[arm] = check["response"]["entry"]
        reasons[arm] = check["response"]["abstention_reason"]
    result = screen(request, records, submissions, minimum_gain=study["minimum_gain"],
                    fallback=study["fallback"])
    return dict(issue_sha256=_digest(rebuilt), returns_sha256=_digest(returns),
                abstention_reasons=reasons, screen=result)
