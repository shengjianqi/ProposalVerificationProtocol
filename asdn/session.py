"""Offline, reproducible sessions for small tables of binary forecasts."""
import argparse
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
import re

from .demo import Experiment, Plan, plan, update
from .frontier import TABLE_FORMAT, policy_table


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate field")
    return obj


def reject_number(value):
    raise ValueError("use integers or quoted fractions")


def read(path):
    with open(path, encoding="utf8") as stream:
        return json.load(stream, object_pairs_hook=unique, parse_float=reject_number,
                         parse_constant=reject_number)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()),
            "expected fields " + names)


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value),
            "invalid identifier")
    return value


def vector(values, count):
    require(isinstance(values, list) and len(values) == count, "wrong vector length")
    for x in values:
        require(isinstance(x, str) and re.fullmatch(r"[0-9]{1,12}(/[1-9][0-9]{0,11})?", x),
                "invalid fraction")
    return tuple(map(F, values))


def parse_table(table):
    if isinstance(table, dict) and table.get("format") == TABLE_FORMAT:
        expected = policy_table(table.get("budget"), table.get("vertex"))
        require(table == expected and digest(table) == digest(expected),
                "frontier table does not match benchmark")
        table = dict(format="asdn.table.v1", models=expected["models"],
                     weights=expected["weights"], budget=expected["budget"],
                     menu=expected["menu"], schedule=[])
    fields(table, "format models weights budget schedule menu")
    require(table["format"] == "asdn.table.v1", "unsupported table")
    for key in ("models", "menu", "schedule"):
        require(isinstance(table[key], list), "expected list for " + key)
    models = table["models"]
    require(models and len(set(map(identifier, models))) == len(models),
            "expected distinct model identifiers")
    require(type(table["budget"]) is int and table["budget"] >= 0, "invalid budget")
    weights = vector(table["weights"], len(models))
    menu = []
    for row in table["menu"]:
        fields(row, "name cost p_one")
        menu.append(Experiment(identifier(row["name"]), row["cost"],
                               vector(row["p_one"], len(models))))
    require(menu, "empty menu")
    plan(weights, menu)  # Validate even the actions beyond the budget.
    options = {e.name: e for e in menu}
    for action in table["schedule"]:
        require(action is None or identifier(action) in options, "unknown scheduled action")
    return weights, options


def choose(weights, options, remaining, forced):
    if forced is not None:
        option = options[forced]
        if option.cost > remaining:
            return None
        return plan(weights, [option]) or Plan(option, weights, F(0))
    return plan(weights, [e for e in options.values() if e.cost <= remaining])


def next_step(weights, options, remaining, forced):
    if weights is None:
        return "model_conflict", None
    if remaining < min(e.cost for e in options.values()):
        return "budget_exhausted", None
    selected = choose(weights, options, remaining, forced)
    if selected is None:
        return ("schedule_unaffordable" if forced else "no_disagreement"), None
    return "pending", selected


def tree_node(table, rounds):
    """Follow a validated benchmark tree using only completed observations."""
    node = table["tree"]
    for row in rounds:
        node = node[1 + row["observation"]["bit"]]
    return node


def scheduled_action(table, rounds):
    if table["format"] == TABLE_FORMAT:
        node = tree_node(table, rounds)
        return node[0] if isinstance(node, list) else None
    index = len(rounds)
    schedule = table["schedule"]
    return schedule[index] if index < len(schedule) else None


def build(table, observations=()):
    """Derive the entire run from the initial table and ordered observations."""
    table = deepcopy(table)
    weights, options = parse_table(table)
    remaining = table["budget"]
    rounds, seen = [], set()
    for index in range(len(observations) + 1):
        pending = None
        forced = scheduled_action(table, rounds)
        status, selected = next_step(weights, options, remaining, forced)
        if selected is not None:
            action = selected.experiment
            rule = "scheduled" if forced else "greedy"
            pending = dict(experiment=action.name, cost=action.cost,
                           rule="frontier" if table["format"] == TABLE_FORMAT else rule,
                           prior=list(map(str, weights)),
                           p_one=list(map(str, action.predictions)),
                           variance_per_cost=str(selected.disagreement_per_cost))
        if index == len(observations):
            return dict(format="asdn.run.v1", table=table, rounds=rounds,
                        remaining=remaining, status=status, pending=pending)
        require(pending is not None, "observation after stop")
        obs = deepcopy(observations[index])
        fields(obs, "id experiment bit")
        require(identifier(obs["id"]) not in seen, "duplicate observation")
        seen.add(obs["id"])
        require(obs["experiment"] == action.name, "unexpected experiment")
        bit = obs["bit"]
        require(type(bit) is int and bit in (0, 1), "expected binary observation")
        remaining -= action.cost
        losses = [str((p - bit)**2) for p in action.predictions]
        possible = any(w * (p if bit else 1-p) for w, p in zip(weights, action.predictions))
        weights = update(selected, bit) if possible else None
        rounds.append(dict(plan=pending, observation=obs, brier=losses,
                           posterior=None if weights is None else list(map(str, weights))))


def observations(run):
    return [row["observation"] for row in run["rounds"]]


def replay(run, base=None):
    fields(run, "format table rounds remaining status pending")
    require(isinstance(run["rounds"], list), "expected rounds array")
    for row in run["rounds"]:
        fields(row, "plan observation brier posterior")
    expected = build(run["table"], observations(run))
    # Python equality alone would accept true where the expected integer is 1.
    require(json.dumps(expected, sort_keys=True) == json.dumps(run, sort_keys=True),
            "session does not replay")
    if base is not None:
        replay(base)
        n = len(base["rounds"])
        require(run["table"] == base["table"] and run["rounds"][:n] == base["rounds"],
                "changed table or history")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    start.add_argument("table")
    start.add_argument("output")
    policy = commands.add_parser("start-frontier")
    policy.add_argument("output")
    policy.add_argument("--budget", required=True, type=int)
    policy.add_argument("--vertex", required=True, type=int)
    observe = commands.add_parser("observe")
    observe.add_argument("session")
    observe.add_argument("output")
    observe.add_argument("--id", required=True)
    observe.add_argument("--experiment", required=True)
    observe.add_argument("--bit", required=True, choices=["0", "1"])
    check = commands.add_parser("replay")
    check.add_argument("session")
    check.add_argument("--extends")
    args = parser.parse_args()
    try:
        if args.command == "start":
            result = build(read(args.table))
        elif args.command == "start-frontier":
            result = build(policy_table(args.budget, args.vertex))
        elif args.command == "observe":
            old = replay(read(args.session))
            obs = dict(id=args.id, experiment=args.experiment, bit=int(args.bit))
            result = build(old["table"], observations(old) + [obs])
        else:
            base = read(args.extends) if args.extends is not None else None
            require(args.extends is None or base is not None, "invalid base")
            result = replay(read(args.session), base)
        if args.command != "replay":
            with open(args.output, "x", encoding="utf8") as stream:
                json.dump(result, stream, indent=2)
                stream.write("\n")
        summary = {k: result[k] for k in ("status", "remaining", "pending")}
        if result["table"]["format"] == TABLE_FORMAT and result["pending"] is None:
            summary["decision"] = tree_node(result["table"], result["rounds"])
        print(json.dumps(summary))
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
