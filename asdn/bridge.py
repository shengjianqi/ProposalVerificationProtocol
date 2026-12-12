"""Map a synthetic ASDN transition to an optional PVP 0.1.0 report."""
import argparse
from fractions import Fraction
import hashlib
import json

import pvp
from record import inspect_claim
from . import session


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def proposal(before, claim):
    frozen = session.replay(before)
    plan = frozen["pending"]
    pvp.require(plan is not None, "expected a pending experiment")
    key = digest(frozen)
    event = dict(
        op="propose", id=claim, predicate="asdn.support.v1." + key,
        scope=(f"Every possible synthetic response to {plan['experiment']} at "
               f"round {len(frozen['rounds'])+1} from ASDN run sha256:{key} "
               "has positive probability under its frozen predictive mixture."),
        challenge="Record a bit with zero probability under that mixture.")
    pvp.replay([event])
    return event


def report(before, after, claim):
    """Only one new observation may be mapped, relative to the trusted plan."""
    pvp.require(before is not None, "missing frozen session")
    run = session.replay(after, before)
    pvp.require(len(run["rounds"]) == len(before["rounds"]) + 1,
                "expected exactly one new observation")
    last = run["rounds"][-1]
    obs, plan = last["observation"], before["pending"]
    one = sum(Fraction(w)*Fraction(p) for w, p in zip(plan["prior"], plan["p_one"]))
    mass = one if obs["bit"] else 1-one
    pvp.require((mass == 0) == (run["status"] == "model_conflict"),
                "observation mass disagrees with replay")
    key = digest(run)
    evidence = dict(outcome="challenge" if mass == 0 else "inconclusive",
                    source="asdn.run.v1 sha256:" + key,
                    observation=(f"Synthetic observation {obs['id']} on {obs['experiment']} "
                                 f"gave bit {obs['bit']} with predictive mass {mass}."))
    return dict(op="verify", id="asdn-report-" + key, target=claim,
                method="report", evidence=evidence)


def match(before, after, records, claim, *, checking):
    expected = proposal(before, claim)
    view = inspect_claim(records, claim)
    pvp.require(view["proposal"] == expected, "proposal does not match frozen session")
    event = report(before, after, claim)
    if checking:
        pvp.require(any(item["event"] == event for item in view["active"]),
                    "no matching active report")
        return dict(claim=claim, check=event["id"], events=view["events"],
                    state=view["state"], outcome=event["evidence"]["outcome"],
                    reported_only=True)
    pvp.replay(records + [event])
    return event


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("propose", "report", "check"):
        cmd = commands.add_parser(name)
        cmd.add_argument("before")
        if name != "propose":
            cmd.add_argument("after")
            cmd.add_argument("log")
        cmd.add_argument("claim")
        if name != "check":
            cmd.add_argument("output")
    args = parser.parse_args()
    try:
        before = session.read(args.before)
        if args.command == "propose":
            result = proposal(before, args.claim)
        else:
            result = match(before, session.read(args.after), pvp.read(args.log),
                           args.claim, checking=args.command == "check")
        if args.command != "check":
            with open(args.output, "x", encoding="utf8") as stream:
                json.dump(result, stream, indent=2)
                stream.write("\n")
            result = {"id": result["id"], "op": result["op"]}
        print(json.dumps(result))
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
