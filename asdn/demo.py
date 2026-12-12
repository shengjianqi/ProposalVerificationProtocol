"""A two-round synthetic experiment. All probabilities are exact fractions."""
from dataclasses import dataclass
from fractions import Fraction as F
import json
from typing import Tuple


@dataclass(frozen=True)
class Experiment:
    name: str
    cost: int
    predictions: Tuple[F, ...]


@dataclass(frozen=True)
class Plan:
    experiment: Experiment
    prior: Tuple[F, ...]
    disagreement_per_cost: F


def plan(weights, menu):
    """Choose the largest weighted variance of success probabilities per cost."""
    prior = tuple(F(w) for w in weights)
    if sum(prior) != 1 or any(w < 0 for w in prior):
        raise ValueError("expected nonnegative model weights summing to one")
    best = None
    names = set()
    for option in menu:
        if not option.name or option.name in names:
            raise ValueError("expected distinct experiment names")
        names.add(option.name)
        if type(option.cost) is not int or option.cost <= 0:
            raise ValueError("expected positive integer cost")
        p = tuple(F(x) for x in option.predictions)
        if len(p) != len(prior) or any(x < 0 or x > 1 for x in p):
            raise ValueError("expected one probability per model")
        mean = sum(w*x for w, x in zip(prior, p))
        score = sum(w*(x-mean)**2 for w, x in zip(prior, p)) / option.cost
        if score and (best is None or score > best.disagreement_per_cost):
            best = Plan(Experiment(option.name, option.cost, p), prior, score)
    return best


def update(frozen, outcome):
    """Condition on a new outcome using only the forecasts in the selected plan."""
    if type(outcome) is not int or outcome not in (0, 1):
        raise ValueError("expected a binary outcome")
    p = frozen.experiment.predictions
    mass = [w*(x if outcome else 1-x) for w, x in zip(frozen.prior, p)]
    total = sum(mass)
    if not total:
        raise ValueError("outcome impossible under all positive-weight models")
    return tuple(x/total for x in mass)


def example_menu():
    lo, hi = F(1, 4), F(3, 4)
    return (Experiment("X", 1, (lo, lo, hi)), Experiment("Y", 1, (lo, hi, lo)))


def demo():
    menu = example_menu()
    weights = (F(1, 3),) * 3
    rounds = []
    for observation in (0, 1):
        selected = plan(weights, menu)
        if selected is None:
            break
        weights = update(selected, observation)
        rounds.append({"experiment": selected.experiment.name,
                       "prior": list(map(str, selected.prior)),
                       "p_one": list(map(str, selected.experiment.predictions)),
                       "variance_per_cost": str(selected.disagreement_per_cost),
                       "observation": observation, "posterior": list(map(str, weights))})
    return {"synthetic": True, "models": ["A", "B", "C"], "rounds": rounds}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
