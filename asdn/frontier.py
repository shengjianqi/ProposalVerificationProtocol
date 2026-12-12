"""Exact error and detection tradeoffs for the synthetic X, Y, Z benchmark."""
import argparse
from fractions import Fraction as F
from functools import lru_cache
import json

from .compare import CONTROL, MENU, SHIFT, compare


MAX_TRIALS = 8
TABLE_FORMAT = "asdn.frontier.v1"


def upper_boundary(points):
    """Increasing error and detection, with strictly decreasing segment slopes."""
    best = {}
    for error, detection in points:
        if error not in best or detection > best[error]:
            best[error] = detection
    hull = []
    for x, y in sorted(best.items()):
        if hull and y <= hull[-1][1]:
            continue
        while len(hull) >= 2:
            a, b = hull[-2]
            c, d = hull[-1]
            if (d-b)*(x-c) > (y-d)*(c-a):
                break
            hull.pop()
        hull.append((x, y))
    return tuple(hull)


def frontier(budget):
    """Map each (error, detection) vertex to one attaining decision tree."""
    if type(budget) is not int or not 0 <= budget <= MAX_TRIALS:
        raise ValueError(f"expected an integer budget from 0 to {MAX_TRIALS}")

    @lru_cache(None)
    def visit(left, prior):
        if not left:
            return {(1-max(prior), F(0)): "ABC"[prior.index(max(prior))]}
        points = {}
        for action in MENU:
            if action == CONTROL:
                # Z is always zero under the reference. Under the shift a hit
                # ends the run, and only a miss reaches the continuation.
                for (e, d), tree in visit(left-1, prior).items():
                    points.setdefault((e, SHIFT+(1-SHIFT)*d), ("Z", tree, "hit"))
                continue
            # X and Y have identical branch probabilities in both worlds.
            one = tuple(w*p for w, p in zip(prior, action.predictions))
            p = sum(one)
            zeros = visit(left-1, tuple((w-x)/(1-p) for w, x in zip(prior, one)))
            ones = visit(left-1, tuple(x/p for x in one))
            for (e, d), zero in zeros.items():
                for (f, g), one_tree in ones.items():
                    pair = ((1-p)*e+p*f, (1-p)*d+p*g)
                    points.setdefault(pair, (action.name, zero, one_tree))
        return {pair: points[pair] for pair in upper_boundary(points)}

    return visit(budget, (F(1, 3),)*3)


def detection_limit(vertices, cap):
    """Highest detection with reference error at most cap, allowing mixtures."""
    if cap < vertices[0][0]:
        raise ValueError("infeasible error cap")
    for (x, y), (u, v) in zip(vertices, vertices[1:]):
        if cap < u:
            return y + (cap-x)*(v-y)/(u-x)
    return vertices[-1][1]


def policy_table(budget, vertex):
    """Freeze one deterministic benchmark tree and its complete forecast menu."""
    plans = frontier(budget)
    if type(vertex) is not int or not 0 <= vertex < len(plans):
        raise ValueError(f"expected a vertex index from 0 to {len(plans)-1}")
    (error, detection), tree = tuple(plans.items())[vertex]
    return dict(format=TABLE_FORMAT, models=list("ABC"), weights=["1/3"]*3,
                budget=budget, vertex=vertex, tree=json.loads(json.dumps(tree)),
                error=str(error), detection=str(detection), shifted_p_one_Z=str(SHIFT),
                menu=[dict(name=a.name, cost=a.cost, p_one=list(map(str, a.predictions)))
                      for a in MENU])


def report(budget, trees=False):
    plans = frontier(budget)
    vertices = tuple(plans)
    policies = compare(budget)
    for scores in policies.values():
        limit = detection_limit(vertices, scores["error"])
        scores.update(max_detection=limit, detection_gap=limit-scores["detection"])
    rows = [dict(error=e, detection=d) for e, d in vertices]
    if trees:
        for row, plan in zip(rows, plans.values()):
            row["tree"] = plan
    return {"synthetic": True, "budget": budget, "randomization": True,
            "vertices": rows,
            "policies": policies}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, choices=range(MAX_TRIALS+1), default=6)
    parser.add_argument("--trees", action="store_true",
                        help="include an attaining decision tree for each vertex")
    print(json.dumps(report(**vars(parser.parse_args())), default=str, indent=2))
