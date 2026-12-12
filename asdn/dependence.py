"""Rescore a synthetic session assuming occasional copies of the last reading."""
import argparse
from fractions import Fraction as F
import json

from . import session
from .demo import Experiment


def _score(run, rate):
    weights, menu = session.parse_table(run["table"])
    last = {}

    def conditional(action):
        if action.name not in last:
            return action
        copied = last[action.name]
        probabilities = tuple(rate*copied + (1-rate)*p for p in action.predictions)
        return Experiment(action.name, action.cost, probabilities)

    # Hold the actual sequence of experiments fixed even if this law would
    # have led the selector to ask a different question earlier.
    likelihood = F(1)
    for obs in session.observations(run):
        name, bit = obs["experiment"], obs["bit"]
        action = conditional(menu[name])
        joint = [w*(p if bit else 1-p) for w, p in zip(weights, action.predictions)]
        mass = sum(joint)
        if not mass:
            return dict(status="model_conflict", first_impossible=obs["id"],
                        likelihood="0", posterior=None, next_experiment=None)
        likelihood *= mass
        weights = tuple(x/mass for x in joint)
        last[name] = bit

    remaining = run["remaining"]
    schedule = run["table"]["schedule"]
    index = len(run["rounds"])
    forced = schedule[index] if index < len(schedule) else None
    options = {name: conditional(action) for name, action in menu.items()}
    status, selected = session.next_step(weights, options, remaining, forced)
    return dict(status=status, first_impossible=None, likelihood=str(likelihood),
                posterior=list(map(str, weights)),
                next_experiment=selected.experiment.name if selected else None)


def compare(run):
    source = session.replay(run)
    return dict(format="asdn.dependence.v1", synthetic=True,
                run_sha256=session.digest(source), models=source["table"]["models"],
                copy_probability={str(r): _score(source, r) for r in (F(0), F(1, 2), F(1))})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(session.read(args.session)), indent=2))
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
