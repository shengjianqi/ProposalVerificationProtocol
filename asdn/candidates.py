"""Enumerate a small, auditable class of competing binary forecasts before observation."""

import argparse
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path

from . import discovery
from .discovery import design, digest, require, source_hash


def compare(task, submission, chosen):
    """The rule must select before accessing any submitted grouping."""
    plan = design(task, submission)
    rows = []
    for row, model in zip(plan["screen"], submission["models"]):
        if chosen is None:
            rows.append(dict(**row, rule_status="abstained", vs_rule_tv=None))
            continue
        baseline = chosen["models"][0]
        if set(baseline["group_by"]) == set(model["group_by"]):
            tv = "0"
        else:
            # Use separate internal IDs to avoid collisions with the submitted names.
            pair_task = dict(task, references=[dict(baseline, id="fixed")])
            trial = dict(
                author=submission["author"], models=[dict(model, id="submitted")]
            )
            tv = design(pair_task, trial)["pair_limits"][0]["max_tv"]
        rows.append(
            dict(
                **row,
                rule_status="equivalent" if tv == "0" else "separable",
                vs_rule_tv=tv,
            )
        )
    return dict(submission_sha256=digest(submission), comparisons=rows)


def generate(task, submission=None):
    """Compare each unused single feature or pair with the same frozen references."""
    features = task["features"]
    refs = task["references"]
    require(
        isinstance(features, list) and 1 <= len(features) <= 8,
        "expected 1 to 8 features",
    )
    require(isinstance(refs, list) and refs, "missing references")
    used = {frozenset(m["group_by"]) for m in refs}
    reserved = {m["id"] for m in refs}
    trials = []
    for size in (1, 2):
        for indices in combinations(range(len(features)), size):
            group = [features[i] for i in indices]
            if frozenset(group) in used:
                continue
            label = "group-" + "-".join(str(i) for i in indices)
            while label in reserved:
                label += "_"
            name = ", ".join(group)
            model = dict(
                id=label,
                group_by=group,
                claim=f"Records sharing ({name}) share one binary response rate.",
                challenge=f"Systematically different rates within the same ({name}) group would weaken this model.",
            )
            proposal = dict(author="ASDN fixed grouping rule v1", models=[model])
            plan = design(task, proposal)
            limits = [r for r in plan["pair_limits"] if r["pair"][1] == label]
            # Pairwise best experiments may differ. This score does not guarantee
            # simultaneous identification under one common design.
            score = min(Fraction(r["max_tv"]) for r in limits)
            trials.append(
                dict(
                    proposal=proposal,
                    min_pair_tv=str(score),
                    equivalent_references=plan["screen"][0]["equivalent_references"],
                    contrasts=limits,
                )
            )
    # Stable tie break by subset size and task feature order. Keep all failed attempts.
    best = max(trials, key=lambda row: Fraction(row["min_pair_tv"]), default=None)
    chosen = best["proposal"] if best and Fraction(best["min_pair_tv"]) > 0 else None
    return dict(
        format="asdn.candidates.v1",
        task_sha256=digest(task),
        code_sha256=source_hash(__file__),
        discovery_sha256=source_hash(discovery.__file__),
        update_sha256=source_hash(discovery.asdn.__file__),
        audit=compare(task, submission, chosen) if submission is not None else None,
        trials=trials,
        selected=chosen,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--compare", type=Path)
    args = cli.parse_args()
    try:
        report = generate(
            json.loads(args.task.read_bytes()),
            json.loads(args.compare.read_bytes()) if args.compare else None,
        )
        with args.output.open("x", encoding="utf8") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write("\n")
        print(json.dumps(report["selected"]))
    except (KeyError, ValueError, OSError, TypeError, AttributeError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
