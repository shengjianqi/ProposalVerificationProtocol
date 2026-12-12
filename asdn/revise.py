"""Generate and prospectively test a small replacement family after conflict."""
import argparse
from fractions import Fraction
import json

from . import session
from .session import require


def split_table(parent, budget):
    """Split each active model's pre-conflict weight across two trial forecasts."""
    old = session.replay(parent)
    require(old["status"] == "model_conflict", "expected a model conflict")
    last = old["rounds"][-1]["plan"]
    require(type(budget) is int and budget >= last["cost"],
            "new budget must cover one repeat of the conflicting experiment")
    prior = list(map(Fraction, last["prior"]))
    active = [i for i, weight in enumerate(prior) if weight]
    menu = []
    for row in old["table"]["menu"]:
        if row["name"] == last["experiment"]:
            forecasts = ["1/4", "3/4"] * len(active)
        else:
            forecasts = [row["p_one"][i] for i in active for _ in range(2)]
        menu.append(dict(row, p_one=forecasts))
    return dict(format="asdn.table.v1", budget=budget, menu=menu,
                models=[f"m{i}.{level}" for i in active for level in ("low", "high")],
                weights=[str(prior[i]/2) for i in active for _ in range(2)],
                schedule=[last["experiment"]])


def build(parent, budget, observations=()):
    table = split_table(parent, budget)
    child = session.build(table, observations)
    old_ids = {obs["id"] for obs in session.observations(parent)}
    require(all(obs["id"] not in old_ids for obs in session.observations(child)),
            "observation ID already used in parent")
    return dict(format="asdn.revision.v1", parent_sha256=session.digest(parent),
                rule="split.quarters.v1", run=child)


def replay(parent, revision, base=None):
    session.fields(revision, "format parent_sha256 rule run")
    child = session.replay(revision["run"])
    expected = build(parent, child["table"]["budget"], session.observations(child))
    require(revision == expected, "revision does not match parent and split rule")
    if base is not None:
        previous = replay(parent, base)
        session.replay(child, previous["run"])
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    start.add_argument("parent")
    start.add_argument("output")
    start.add_argument("--budget", required=True, type=int)
    observe = commands.add_parser("observe")
    observe.add_argument("parent")
    observe.add_argument("revision")
    observe.add_argument("output")
    observe.add_argument("--id", required=True)
    observe.add_argument("--experiment", required=True)
    observe.add_argument("--bit", required=True, choices=["0", "1"])
    check = commands.add_parser("replay")
    check.add_argument("parent")
    check.add_argument("revision")
    check.add_argument("--extends")
    args = parser.parse_args()
    try:
        parent = session.read(args.parent)
        if args.command == "start":
            result = build(parent, args.budget)
        elif args.command == "observe":
            previous = replay(parent, session.read(args.revision))["run"]
            obs = dict(id=args.id, experiment=args.experiment, bit=int(args.bit))
            result = build(parent, previous["table"]["budget"],
                           session.observations(previous) + [obs])
        else:
            base = session.read(args.extends) if args.extends is not None else None
            require(args.extends is None or base is not None, "invalid base")
            result = replay(parent, session.read(args.revision), base)
        if args.command != "replay":
            with open(args.output, "x", encoding="utf8") as stream:
                json.dump(result, stream, indent=2)
                stream.write("\n")
        summary = {k: result["run"][k] for k in ("status", "remaining", "pending")}
        print(json.dumps(dict(summary, parent_sha256=result["parent_sha256"])))
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
