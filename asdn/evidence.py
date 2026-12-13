"""Construct an as-of view for a continuous forecast, before agent execution."""

from datetime import datetime

import hashlib
import json
import math
import re


def _require(check, reason):
    if not check:
        raise ValueError(reason)


def _utc(text):
    _require(
        type(text) is str
        and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", text
        ),
        "expected UTC time to the second",
    )
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")


def _fields(record, fields):
    _require(
        type(record) is dict and set(record) == set(fields.split()),
        "unexpected record shape",
    )


def _name(value):
    _require(
        type(value) is str and value and value.strip() == value, "invalid identifier"
    )


def _gap(start, end):
    delta = end - start
    return delta.days * 86400 + delta.seconds


def _digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def prepare(request, ledger, *, external):
    """Return a restricted model input and a separate private receipt.

    The caller supplies a trusted inventory of immutable versions. The input
    ledger contains only the requested variable in the declared unit.
    """
    _fields(request, "as_of target_start target_end unit local external")
    _require(type(external) is bool, "expected an explicit access arm")
    cutoff, first, last = (
        _utc(request[f]) for f in ("as_of", "target_start", "target_end")
    )
    _require(cutoff <= first < last, "target overlaps the information window")
    _name(request["unit"])
    _require(
        type(request["local"]) is list
        and request["local"]
        and type(request["external"]) is list,
        "expected nonempty local list and external list",
    )
    all_ids = request["local"] + request["external"]
    for key in all_ids:
        _name(key)
    _require(len(set(all_ids)) == len(all_ids), "duplicate series or overlapping arms")
    keys = all_ids if external else request["local"]
    aliases = {k: f"s{i}" for i, k in enumerate(keys)}
    selected = {}
    seen = set()
    for row in ledger:
        # Do not inspect measurement payloads for excluded series or late releases.
        _require(type(row) is dict and "series" in row, "missing series")
        key = row["series"]
        _name(key)
        if key not in aliases:
            continue
        _require("available" in row, "missing availability time")
        available = _utc(row["available"])
        if available > cutoff:
            continue
        _fields(row, "series start end available unit value source_sha256")
        start, end = _utc(row["start"]), _utc(row["end"])
        _require(start < end <= available, "inconsistent observation or release time")
        _require(row["unit"] == request["unit"], "unit mismatch")
        _require(
            type(row["source_sha256"]) is str
            and re.fullmatch("[a-f0-9]{64}", row["source_sha256"]),
            "expected lowercase SHA-256 for source snapshot",
        )
        value = row["value"]
        _require(
            value is None
            or type(value) is int
            or (type(value) is float and math.isfinite(value)),
            "expected a finite scalar or an explicit withdrawal",
        )
        window = (aliases[key], start, end)
        _require((window, available) not in seen, "ambiguous release")
        seen.add((window, available))
        if window not in selected or selected[window][0] < available:
            selected[window] = (available, row)
    public = dict(
        unit=request["unit"],
        target_offset_s=_gap(cutoff, first),
        target_duration_s=_gap(first, last),
        series={alias: [] for alias in aliases.values()},
    )
    audit = []
    for (alias, start, end), (_, row) in sorted(selected.items()):
        audit.append(
            dict(
                alias=alias,
                series=row["series"],
                available=row["available"],
                start=row["start"],
                end=row["end"],
                source_sha256=row["source_sha256"],
                withdrawn=row["value"] is None,
            )
        )
        if row["value"] is not None:
            public["series"][alias].append(
                dict(
                    end_age_s=_gap(end, cutoff),
                    duration_s=_gap(start, end),
                    value=row["value"],
                )
            )
    return public, dict(
        request_sha256=_digest(request),
        view_sha256=_digest(public),
        external=external,
        selected=audit,
    )
