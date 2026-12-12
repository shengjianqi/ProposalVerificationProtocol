"""Exact finite-budget comparison of synthetic measurement policies."""
import argparse
from fractions import Fraction as F
from functools import lru_cache
import json

from .demo import Experiment, example_menu, plan, update


CONTROL = Experiment("Z", 1, (F(0),)*3)
MENU = example_menu() + (CONTROL,)
POLICIES = ("cycle", "uniform", "greedy", "guarded")
SHIFT = F(1, 3)
MAX_BUDGET = 12


def choices(policy, step, prior):
    """Pairs of action probability and action, before seeing the next outcome."""
    if policy == "uniform":
        return tuple((F(1, len(MENU)), a) for a in MENU)
    if policy == "cycle":
        return ((F(1), MENU[step % len(MENU)]),)
    if policy == "guarded" and step % 3 == 2:
        return ((F(1), CONTROL),)
    return ((F(1), plan(prior, MENU).experiment),)


def evaluate(policy, budget):
    """Return two probabilities under different, explicitly specified laws."""
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    if type(budget) is not int or not 0 <= budget <= MAX_BUDGET:
        raise ValueError(f"expected an integer budget from 0 to {MAX_BUDGET}")

    @lru_cache(None)
    def visit(step, prior):
        if step == budget:
            return 1 - max(prior), F(0)
        error = detected = F(0)
        for weight, experiment in choices(policy, step, prior):
            if experiment == CONTROL:
                # Under the reference family Z always returns zero. Under the
                # shift a one stops the run. A zero leaves relative weights intact.
                loss, hit = visit(step + 1, prior)
                error += weight * loss
                detected += weight * (SHIFT + (1-SHIFT)*hit)
                continue
            frozen = plan(prior, (experiment,))
            p = sum(x*y for x, y in zip(prior, experiment.predictions))
            for bit, probability in ((0, 1-p), (1, p)):
                loss, hit = visit(step + 1, update(frozen, bit))
                error += weight * probability * loss
                detected += weight * probability * hit
        return error, detected

    error, detection = visit(0, (F(1, 3),)*3)
    return {"error": error, "detection": detection}


def compare(budget):
    return {policy: evaluate(policy, budget) for policy in POLICIES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, choices=range(MAX_BUDGET + 1), default=6)
    budget = parser.parse_args().budget
    print(json.dumps({"synthetic": True, "budget": budget,
                      "reference_p_one_Z": "0", "shifted_p_one_Z": str(SHIFT),
                      "policies": compare(budget)}, default=str, indent=2))


if __name__ == "__main__":
    main()
