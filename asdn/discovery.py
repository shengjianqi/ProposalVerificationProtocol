"""Small discrete proposal, discrimination and design loop. No outcome file access."""

import argparse
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from math import log2, comb
from pathlib import Path

from . import demo as asdn


def source_hash(path):
    return sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def entropy(w):
    return -sum(float(p) * log2(float(p)) for p in w if p)


def unique(items):
    return all(type(k) is str and k.strip() for k in items) and len(items) == len(
        set(items)
    )


def design(task, proposals, observations=()):
    # A public request contains the whole menu and no unrevealed labels.
    features = task["features"]
    history = task["history"]
    menu = task["menu"]
    references = task["references"]
    require(isinstance(references, list) and references, "missing references")
    require(
        isinstance(proposals["author"], str) and proposals["author"].strip(),
        "missing attribution",
    )
    require(
        isinstance(proposals["models"], list) and proposals["models"],
        "missing candidates",
    )
    for candidate in proposals["models"]:
        require(
            isinstance(candidate.get("challenge"), str)
            and candidate["challenge"].strip(),
            "a candidate needs a challenge",
        )
    models = references + proposals["models"]
    names = [m["id"] for m in models]
    require(
        isinstance(features, list)
        and unique(features)
        and unique(names)
        and len(names) >= 2,
        "invalid feature or model IDs",
    )
    require(unique([r["id"] for r in history + menu]), "duplicate record")
    require(type(task["budget"]) is int and task["budget"] >= 0, "invalid budget")
    for r in history + menu:
        require(
            isinstance(r["x"], list)
            and len(r["x"]) == len(features)
            and all(type(x) is str and x for x in r["x"]),
            "invalid features",
        )
    for r in menu:
        require(
            set(r) == {"id", "x", "cost"} and type(r["cost"]) is int and r["cost"] > 0,
            "unrevealed rows permit only id, feature values and positive integer cost",
        )
    table = {r["id"]: r for r in menu}
    for r in history:
        require(type(r["y"]) is int and r["y"] in (0, 1), "nonbinary pilot")
    groups = []
    for m in models:
        require(
            isinstance(m["claim"], str)
            and m["claim"].strip()
            and isinstance(m["group_by"], list)
            and unique(m["group_by"])
            and set(m["group_by"]) <= set(features),
            "missing claim or invalid grouping",
        )
        groups.append(tuple(sorted(features.index(k) for k in m["group_by"])))
    require(len(set(groups)) == len(groups), "duplicate model")

    def compatible(x, z, g):
        return all(x[i] == z[i] for i in g)

    def predictions(x, rows):
        def estimate(g):
            ys = [y for z, y in rows if compatible(x, z, g)]
            return F(1 + sum(ys), 2 + len(ys))

        return tuple(map(estimate, groups))

    def condition(w, key, p, y):
        cost = table[key]["cost"] if key in table else 1
        mean = sum(wi * pi for wi, pi in zip(w, p))
        variance = sum(wi * (pi - mean) ** 2 for wi, pi in zip(w, p))
        frozen = asdn.Plan(asdn.Experiment(key, cost, p), w, variance / cost)
        return asdn.update(frozen, y)

    pilot = []
    prior = (F(1, len(names)),) * len(names)
    for r in history:
        prior = condition(prior, r["id"], predictions(r["x"], pilot), r["y"])
        pilot.append((r["x"], r["y"]))
    # Treat a renamed copy of a grouping as a malformed submission.
    # Different groupings may still be indistinguishable on the available records.
    pair_count = comb(len(names), 2)

    def children(s, k):
        return [tuple(sorted(s + ((k, y),))) for y in (0, 1)]

    @lru_cache(None)
    def state(s):
        if not s:
            w = prior
        else:
            k, y = s[-1]
            old, _, p = state(s[:-1])
            w = condition(old, k, p[k], y)
        rows = pilot + [(table[k]["x"], y) for k, y in s]
        left = task["budget"] - sum(table[k]["cost"] for k, y in s)
        used = dict(s)
        p = {
            k: predictions(table[k]["x"], rows)
            for k in sorted(table)
            if k not in used and table[k]["cost"] <= left
        }
        return w, left, p

    def mix(w, ps):
        return float(sum(wi * pi for wi, pi in zip(w, ps)))

    @lru_cache(None)
    def solve(s):
        w, left, options = state(s)
        best = entropy(w)
        selected = None
        rows = []
        separable = set()
        for k, ps in options.items():
            z, o = children(s, k)
            p = mix(w, ps)
            after = (1 - p) * entropy(state(z)[0]) + p * entropy(state(o)[0])
            a, b = solve(z), solve(o)
            end = (1 - p) * a[0] + p * b[0]
            separable.update((i, j) for i, j in pairs if ps[i] != ps[j])
            separable.update(a[3] | b[3])
            rows.append(
                dict(
                    id=k,
                    cost=table[k]["cost"],
                    predict_one=list(map(str, ps)),
                    immediate_bits=max(0.0, entropy(w) - after),
                    horizon_bits=max(0.0, entropy(w) - end),
                )
            )
            if end < best - 1e-12:
                best, selected = end, k
        return best, selected, rows, frozenset(separable)

    @lru_cache(None)
    def fixed(s, order):
        w, _, options = state(s)
        if not order:
            return entropy(w)
        k = order[0]
        p = mix(w, options[k])
        z, o = children(s, k)
        return (1 - p) * fixed(z, order[1:]) + p * fixed(o, order[1:])

    # Maximum total variation distance between full transcripts of a model pair.
    # Prefix masses are conditional on the pilot, independent of model prior odds.
    def separation(i, j):
        witness = None
        observed = dict(s)

        @lru_cache(None)
        def visit(prefix, mass_i, mass_j):
            nonlocal witness
            _, _, opts = state(prefix)
            best = abs(mass_i - mass_j) / 2
            for key, ps in opts.items():
                # A disagreement after a hypothetical history is a testable
                # prediction, never a record of observations already made.
                if ps[i] != ps[j]:
                    history = tuple((k, y) for k, y in prefix if k not in observed)
                    cost = table[key]["cost"] + sum(
                        table[k]["cost"] for k, y in history
                    )
                    item = (cost, len(history), history, key, str(ps[i]), str(ps[j]))
                    if witness is None or item < witness:
                        witness = item
                z, o = children(prefix, key)
                score = visit(z, mass_i * (1 - ps[i]), mass_j * (1 - ps[j])) + visit(
                    o, mass_i * ps[i], mass_j * ps[j]
                )
                best = max(best, score)
            return best

        tv = visit(s, F(1), F(1))
        require((tv > 0) == ((i, j) in sep), "pairwise checks disagree")
        contrast = None
        if witness is not None:
            cost, _, history, key, p, q = witness
            contrast = dict(
                cost=cost,
                if_observed=[dict(id=k, outcome=y) for k, y in history],
                query=key,
                predict_one=[p, q],
            )
        return dict(
            pair=[names[i], names[j]],
            max_tv=str(tv),
            min_equal_prior_error=str((1 - tv) / 2),
            cheapest_disagreement=contrast,
        )

    # Fail explicitly when exact enumeration is too expensive.
    depth = min(len(menu), task["budget"] // min((r["cost"] for r in menu), default=1))
    require(
        (1 + pair_count) * sum(comb(len(menu), i) * 2**i for i in range(depth + 1))
        <= 50000,
        "menu exceeds exact solver capacity",
    )
    pairs = set(combinations(range(len(names)), 2))
    s = ()
    events = []
    for k, y in observations:
        expected = solve(s)[1]
        require(
            expected is not None and k == expected, "unplanned or repeated observation"
        )
        require(type(y) is int and y in (0, 1), "invalid outcome")
        w, _, opts = state(s)
        events.append(
            dict(
                id=k,
                prior=list(map(str, w)),
                predict_one=list(map(str, opts[k])),
                outcome=y,
            )
        )
        s = children(s, k)[y]
    w, left, options = state(s)
    end, k, rows, sep = solve(s)
    baseline = (entropy(w), ())
    for n in range(1, min(depth, len(options)) + 1):
        for order in combinations(options, n):
            if sum(table[j]["cost"] for j in order) <= left:
                score = fixed(s, order)
                if score < baseline[0] - 1e-12:
                    baseline = score, order
    status = (
        "query"
        if k
        else (
            "no_affordable_record"
            if not options
            else "indistinguishable" if not sep else "below_numeric_precision"
        )
    )
    screen = []
    for i in range(len(references), len(names)):
        matches = [names[j] for j in range(len(references)) if (j, i) not in sep]
        screen.append(
            dict(
                candidate=names[i],
                equivalent_references=matches,
                distinct_from_each_reference=not matches,
            )
        )
    return dict(
        format="asdn.discovery.v1",
        screen=screen,
        task_sha256=digest(task),
        models_sha256=digest(proposals),
        code_sha256=source_hash(__file__),
        asdn_sha256=source_hash(asdn.__file__),
        models=names,
        events=events,
        weights=list(map(str, w)),
        remaining=left,
        options=rows,
        pair_limits=[separation(i, j) for i, j in sorted(pairs)],
        unseparated_pairs=[[names[i], names[j]] for i, j in sorted(pairs - sep)],
        status=status,
        next=k,
        adaptive_expected_bits=max(0.0, entropy(w) - end),
        fixed_menu=list(baseline[1]),
        fixed_expected_bits=max(0.0, entropy(w) - baseline[0]),
    )


def advance(task, models, plan, record_id, outcome):
    obs = [(r["id"], r["outcome"]) for r in plan["events"]]
    require(digest(plan) == digest(design(task, models, obs)), "plan or inputs changed")
    return design(task, models, obs + [(record_id, outcome)])


def main():
    cli = argparse.ArgumentParser()
    for name in ("task", "proposals", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--observe", nargs=3, metavar=("PRIOR_PLAN", "ID", "BIT"))
    args = cli.parse_args()

    def read(path):
        return json.loads(Path(path).read_bytes())

    try:
        task, models = read(args.task), read(args.proposals)
        if args.observe:
            path, key, y = args.observe
            result = advance(task, models, read(path), key, int(y))
        else:
            result = design(task, models)
        with args.output.open("x", encoding="utf8") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
        print(result["status"], result["next"], result["weights"])

    except (KeyError, ValueError, OSError, TypeError, AttributeError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
