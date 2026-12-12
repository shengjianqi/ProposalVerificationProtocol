"""Build new PVP logs or inspect the current evidence for one proposal."""
import argparse
import json
from pathlib import Path
import sys

from pvp import read, replay, require


def write_new(path, records):
    # Check the entire candidate before opening the destination.
    replay(records)
    data = json.dumps(records, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
    except FileExistsError as exc:
        raise ValueError("output already exists, choose a new file") from exc
    return {"events": len(records)}


def inspect_claim(records, claim):
    trace = replay(records)
    events = {event["id"]: event for event in records}
    require(claim in events and events[claim]["op"] == "propose", "unknown claim")
    results = {row["id"]: row for row in trace}
    latest = next(row for row in reversed(trace) if row["claim"] == claim)
    active = []
    for key in latest["active"]:
        result = {k: results[key][k] for k in ("action", "gain", "reported_only")
                  if k in results[key]}
        active.append({"event": events[key], "result": result})
    return {"events": len(records), "proposal": events[claim],
            "state": latest["state"], "active": active}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="write a new empty log")
    init.add_argument("output", type=Path)
    append = commands.add_parser("append", help="extend a log into a new file")
    append.add_argument("base", type=Path)
    append.add_argument("output", type=Path)
    append.add_argument("events", type=Path, nargs="+", help="one event object per file")
    inspect = commands.add_parser("inspect", help="show one proposal and its active evidence")
    inspect.add_argument("log", type=Path)
    inspect.add_argument("claim")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect_claim(read(args.log), args.claim)
        elif args.command == "init":
            result = write_new(args.output, [])
        else:
            base = read(args.base)
            require(isinstance(base, list), "expected an event array")
            result = write_new(args.output, base + [read(path) for path in args.events])
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        print(f"record error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
