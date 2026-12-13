"""Recompute the two local comparisons from a user-supplied SILSO monthly file."""

import argparse
import csv
import hashlib
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .discovery import require

CENTERS = (20, 32)
OFFSETS = (-2, -1, 1, 2)
PILOTS = range(0, 96, 4)
USED = set(PILOTS) | {c + k for c in CENTERS for k in OFFSETS}
EXPECTED = "255dbfdbbc5aca6ef517020deaccff30eee3b0ebd8446284c3a13f400502edc1"


def extract(stream):
    """Keep only the 24 pilots and eight released observations."""
    values = {}
    for row in csv.reader(stream, delimiter=";"):
        if not row:
            continue
        year, month = int(row[0]), int(row[1])
        require(1 <= month <= 12, "invalid month")
        i = (year - 2000) * 12 + month - 1
        if i not in USED:
            continue
        require(i not in values and len(row) == 7, "duplicate month or wrong format")
        require(
            row[6].strip() == "1" and int(row[5]) > 0, "provisional or missing data"
        )
        value, spread = Decimal(row[3]), Decimal(row[4])
        require(
            all(x.is_finite() and x >= 0 for x in (value, spread)),
            "invalid measurement",
        )
        require(value == value.quantize(Decimal("0.1")), "unexpected precision")
        values[i] = value
    require(set(values) == USED, "missing required months")
    return values


def compare(values, center):
    """Return error sums, strict wins, decision and smallest signed midpoint margin."""
    left, peak, right = (values[center + k] for k in (-4, 0, 4))
    sums = [Decimal(0), Decimal(0)]
    wins = [0, 0]
    margins = []
    for k in OFFSETS:
        side = left if k < 0 else right
        a = peak + (side - peak) * abs(k) / 4
        b = left + (right - left) * (k + 4) / 8
        y = values[center + k]
        margins.append((a + b) / 2 - y)
        errors = [abs(a - y), abs(b - y)]
        for j in (0, 1):
            sums[j] += errors[j]
            wins[j] += int(errors[j] < errors[1 - j])
    decision = "inconclusive"
    for j in (0, 1):
        if wins[j] >= 3 and 5 * sums[j] <= 4 * sums[1 - j]:
            decision = "AB"[j]
    return sums, wins, decision, min(margins)


def audit(values):
    data = "".join(f"{i},{values[i]:.1f}\n" for i in sorted(USED))
    require(
        hashlib.sha256(data.encode("ascii")).hexdigest() == EXPECTED,
        "selected monthly means differ from this study",
    )
    require(max(PILOTS, key=values.get) == 20, "first selection differs")
    remaining = [i for i in range(4, 92, 4) if i != 20]

    def excess(i):
        return values[i] - (values[i - 4] + values[i + 4]) / 2

    require(max(remaining, key=excess) == 32, "second selection differs")
    for center in CENTERS:
        sums, wins, decision, margin = compare(values, center)
        print(
            f"September {2000 + center // 12}  A={sums[0]}  B={sums[1]}  "
            f"wins={wins}  decision={decision}  minimum margin={margin}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="local SN_m_tot_V2.0.csv")
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as source:
            audit(extract(source))
    except (OSError, csv.Error, ValueError, InvalidOperation, IndexError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
