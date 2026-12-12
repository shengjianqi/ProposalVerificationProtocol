"""Offline reference reader for the Proposal Verification Protocol."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys


PROTOCOL_VERSION = "0.1.0"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def exact(record, keys):
    require(isinstance(record, dict) and set(record) == set(keys.split()),
            f"expected fields: {keys}")


def label(x):
    require(isinstance(x, str) and x.strip() == x and x, "expected nonempty string")


def fields(items):
    out = {}
    for key, value in items:
        require(key not in out, f"duplicate field: {key}")
        out[key] = value
    return out


def read(path):
    return decode(Path(path).read_bytes())


def decode(data):
    try:
        return json.loads(data.decode("utf-8-sig"), object_pairs_hook=fields,
                          parse_constant=lambda x: require(False, f"invalid number: {x}"))
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds reader limit") from exc


def gain(claim, evidence):
    """Check the sign of N*v**(2*N-2)-1 using exact arithmetic."""
    exact(evidence, "N numerator denominator")
    require(all(type(x) is int for x in evidence.values()), "expected integers")
    n, a, b = (evidence[k] for k in ("N", "numerator", "denominator"))
    require(2 <= n <= 64 and 0 < a <= b <= 10**9, "witness outside checker bounds")
    result = n * Fraction(a, b)**(2*n-2)
    require(claim["predicate"] == "ghz.uniform_gain.v1", "incompatible predicate")
    return ("challenge" if result <= 1 else "inconclusive"), str(result)


def replay(records):
    require(isinstance(records, list), "expected an event array")
    seen, claims, active, trace = {}, {}, {}, []
    for i, item in enumerate(records, 1):
        try:
            require(isinstance(item, dict), "expected an event object")
            event_id = item.get("id")
            label(event_id)
            require(event_id not in seen, "duplicate event ID")
            if item.get("op") == "propose":
                exact(item, "op id predicate scope challenge")
                for value in item.values():
                    label(value)
                name = event_id
                claims[name] = item
                active[name] = {}
                detail = {"action": "registered"}
            else:
                exact(item, "op id target method evidence")
                require(item["op"] == "verify", "unknown operation")
                name = item["target"]
                label(name)
                require(name in claims, "unknown claim or forward reference")
                method, ev = item["method"], item["evidence"]
                if method == "withdraw":
                    exact(ev, "check reason")
                    label(ev["reason"])
                    label(ev["check"])
                    require(ev["check"] in active[name], "check not active for this claim")
                    del active[name][ev["check"]]
                    detail = {"action": "withdrawn", "check": ev["check"]}
                else:
                    if method == "ghz.witness.v1":
                        result, ratio = gain(claims[name], ev)
                        detail = {"action": result, "gain": ratio}
                    else:
                        require(method == "report", "unknown method")
                        exact(ev, "outcome source observation")
                        for value in ev.values():
                            label(value)
                        result = ev["outcome"]
                        require(result in ("support", "challenge", "inconclusive"),
                                "unknown outcome")
                        detail = {"action": result, "reported_only": True}
                    active[name][event_id] = result
            seen[event_id] = item
            votes = active[name].values()
            state = {(False, False): "open", (True, False): "supported",
                     (False, True): "challenged", (True, True): "disputed"}[
                         ("support" in votes, "challenge" in votes)]
            trace.append(dict(id=event_id, claim=name, state=state,
                              active=list(active[name]), **detail))
        except ValueError as exc:
            raise ValueError(f"event {i}: {exc}") from exc
    return trace


def replay_extension(records, baseline_path):
    """Compare validated events, including evidence omitted from the trace."""
    try:
        baseline = read(baseline_path)
        replay(baseline)
    except (ValueError, OSError) as exc:
        raise ValueError(f"invalid baseline: {exc}") from exc
    return compare_prefix(records, baseline)


def compare_prefix(records, baseline):
    """Replay the candidate and compare it with an already validated baseline."""
    trace = replay(records)
    require(len(records) >= len(baseline), "candidate shorter than baseline")
    for i, event in enumerate(baseline, 1):
        require(records[i - 1] == event, f"changed event {i} in committed prefix")
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"PVP {PROTOCOL_VERSION}")
    parser.add_argument("log", help="JSON event array")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--at", type=int, help="read the first N events")
    mode.add_argument("--extends", metavar="BASELINE",
                      help="require a valid log preserving every baseline event")
    args = parser.parse_args()
    try:
        events = read(args.log)
        if args.at is not None:
            require(isinstance(events, list) and 0 <= args.at <= len(events), "invalid prefix")
            events = events[:args.at]
        trace = (replay_extension(events, args.extends)
                 if args.extends is not None else replay(events))
        print(json.dumps(trace, indent=2))
    except (ValueError, OSError) as exc:
        print(f"invalid log: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
