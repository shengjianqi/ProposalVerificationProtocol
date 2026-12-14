"""Offline synthetic handoff and a separate conditional count from aggregate data."""

import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from .succession import Session, digest, pending, require, stage, summary, view


def geomagnetic_counts():
    """Enumerate the April 2019 null using counts and boundary conditions only."""
    # Index 0 is the first bin on April 8. April 10 occupies bins 16..23
    # and cannot supply focal bins. Only its first bin can affect this tally:
    # April 11 supplied no elevated bins. No observation arrays are required.
    histogram = Counter()
    for day8 in combinations(range(8), 3):
        for day9 in range(8, 16):
            high = set(day8) | {day9, 16}
            eligible = high.intersection(range(1, 16))
            paired = sum(i - 1 in high or i + 1 in high for i in eligible)
            if len(eligible) >= 3:
                histogram[paired, len(eligible)] += 1
    denominator = sum(histogram.values())
    tail = sum(count for (hits, n), count in histogram.items() if 2 * hits >= n)
    # Separate April 5-7 forward test. Either a consecutive pair within
    # April 5 or an elevated pair across midnight suffices. One overlap.
    forward_total = len(list(combinations(range(8), 2))) * 8
    forward_tail = 7 * 8 + 7 - 1
    return {
        "parent": {
            "histogram": {f"{h}/{n}": v for (h, n), v in sorted(histogram.items())},
            "tail": tail,
            "total": denominator,
            "probability": str(Fraction(tail, denominator)),
        },
        "forward": {
            "tail": forward_tail,
            "total": forward_total,
            "probability": str(Fraction(forward_tail, forward_total)),
        },
    }


def window_comparison():
    """Apply the same forward rule to both archived April windows.

    The third day is quiet. Every elevated interval therefore has a
    successor in the window. Both observed windows had one forward hit.
    """
    result = {}
    for name, first, second in (("apr05_07", 2, 1), ("apr12_14", 1, 2)):
        counts = Counter()
        for left in combinations(range(8), first):
            for right in combinations(range(8, 16), second):
                high = set(left + right)
                counts[sum(i + 1 in high for i in high)] += 1
        result[name] = {
            "daily_counts": [first, second, 0],
            "placements_by_hits": [counts[i] for i in range(3)],
            "at_least_one": sum(v for k, v in counts.items() if k >= 1),
            "total": sum(counts.values()),
        }
    return result


def synthetic(directory):
    """Play a scripted example. It makes no inference about agent behavior."""
    db = Session(directory)
    head = db.start(
        dict(
            source="Synthetic paired sensor readings in arbitrary units",
            proof=digest(["synthetic", 1]),
            pilot=[[0, [1, 1]]],
            parent={"question": "Do both readings agree at index 1?"},
            observed=[[1, [3, 5]]],
            actors=["first", "second"],
            early="first",
            menu=[2, 3, 4, 5],
            cap=2,
        )
    )
    choices = {
        "prospect": {"first": [2, 3], "second": [2, 3]},
        "commit": {"first": [3, 4], "second": [2, 3]},
    }
    trace = []
    for phase in ("prospect", "commit", "decision"):
        for actor in ("first", "second"):
            state = db.load(head)
            require(stage(state) == phase, "phase")
            packet = view(state, actor)
            if phase == "decision":
                rows = packet["own_values"]
                reply = {"agreement": [i for i, (x, y) in rows if x == y]}
            else:
                reply = {"request": choices[phase][actor]}
            trace.append(
                dict(
                    stage=phase,
                    actor=actor,
                    parent_visible="parent_values" in packet,
                    own_indices=[i for i, _ in packet.get("own_values", [])],
                    reply=reply,
                )
            )
            head = db.answer(
                head, actor, packet, json.dumps(reply, sort_keys=True).encode()
            )
        if phase == "commit":
            requested = pending(db.load(head))
            # Mock provider called after both commitments.
            head = db.put(head, rows=[[i, [i, i + i % 2]] for i in requested])
    head = db.put(head, report=summary(db.load(head)))
    final = Session(directory).load(head)
    require(stage(final) == "closed", "incomplete")
    return dict(trace=trace, summary=summary(final), head=head)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--save", type=Path, help="New directory for the synthetic journal"
    )
    args = parser.parse_args()
    if args.save is None:
        with TemporaryDirectory() as tmp:
            example = synthetic(Path(tmp) / "example")
    else:
        example = synthetic(args.save)
    print(
        json.dumps(
            dict(
                synthetic=example,
                conditional_counts=geomagnetic_counts(),
                retrospective_windows=window_comparison(),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
