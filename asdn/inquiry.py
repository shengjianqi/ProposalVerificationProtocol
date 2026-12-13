"""Single-writer, fail-closed ledger for scalar, indexed archive tests."""

import json
import math
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .discovery import digest, require


def publish(path, value):
    data = json.dumps(value, sort_keys=True, allow_nan=False).encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    temporary = Path(f.name)
    try:
        os.link(temporary, path)
    finally:
        temporary.unlink()


VERSION = "indexed-1"
ZERO = "0" * 64


def strict(fields):
    require(len(fields) == len(dict(fields)), "duplicate field")
    return dict(fields)


def parse(blob):
    value = json.loads(
        blob.decode("utf8"),
        object_pairs_hook=strict,
        parse_constant=lambda v: (_ for _ in ()).throw(ValueError("nonfinite")),
    )
    digest(value)
    return value


def text(v):
    return (
        type(v) == str
        and v.strip() == v
        and bool(v)
        and all(c.isprintable() or c == "\n" for c in v)
    )


def number(v):
    return type(v) in [float, int] and math.isfinite(v)


def valid_hash(v):
    return type(v) == str and len(v) == 64 and all(x in "0123456789abcdef" for x in v)


def keys(v, names):
    require(
        isinstance(v, dict) and set(v) == set(names.split()),
        "unexpected or missing fields",
    )


def validate(cfg):
    keys(
        cfg,
        "version actor source parent scope pilot available budget per_test tests mode context",
    )
    require(
        cfg["version"] == VERSION and cfg["mode"] in ("historical", "live"), "protocol"
    )
    require(all(valid_hash(cfg[k]) for k in ("source", "parent")), "binding")
    require(all(text(cfg[k]) for k in ("actor", "scope")), "metadata")
    require(isinstance(cfg["context"], dict), "public context")
    require(
        all(
            type(cfg[k]) == int and cfg[k] > 0 for k in ("budget", "per_test", "tests")
        ),
        "budget",
    )
    require(type(cfg["pilot"]) == type(cfg["available"]) == list, "index lists")
    require(
        all(type(row) == list and len(row) == 2 for row in cfg["pilot"]), "pilot rows"
    )
    indices = cfg["available"] + [i for i, x in cfg["pilot"]]
    require(
        all(type(i) == int for i in indices) and len(set(indices)) == len(indices),
        "index collision",
    )
    require(
        all(number(x) for i, x in cfg["pilot"])
        and cfg["budget"] <= len(cfg["available"]),
        "coverage",
    )
    digest(cfg)


def classify(raw, s):
    try:
        v = parse(bytes.fromhex(raw))
        if s["task"] == "assess":
            keys(v, "claim evidence limits")
            require(all(text(x) for x in v.values()), "invalid assessment")
            return "complete", v
        if v.get("decision") == "stop":
            keys(v, "decision reason")
            require(text(v["reason"]), "stop reason")
            return "stopped", v
        keys(v, "decision reason question A B criterion rows")
        require(
            v["decision"] == "test" and all(text(v[k]) for k in v if k != "rows"),
            "proposal",
        )
        rows = v["rows"]
        require(type(rows) == list and 0 < len(rows) <= s["limit"], "query budget")
        seen = set()
        for i, a, b in rows:
            require(
                type(i) == int and i in s["available"] and i not in seen,
                "unavailable position",
            )
            require(number(a) and number(b), "nonfinite prediction")
            seen.add(i)
        require(any(a != b for i, a, b in rows), "indistinguishable predictions")
        digest(v)
        return "committed", v
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        RecursionError,
    ) as e:
        return "invalid", {"error": type(e).__name__}


def prompt(s):
    cfg = s["config"]
    msg = "Use only this public record. No tools, files, external sources, other agents or commentary. "
    if s["task"] == "assess":
        msg += "Apply the committed checks. No further queries. Return only JSON with text fields claim, evidence and limits."
    else:
        msg += "Investigate, challenge or stop. Return only JSON with text fields decision (test or stop), reason, question, A, B, criterion (exact rule), and rows of [available index,prediction A,prediction B]. For stop only decision and reason suffice."
    state = {
        "scope": cfg["scope"],
        "pilot": cfg["pilot"],
        "context": cfg["context"],
        "history": s["history"],
        "available": s["available"] if s["task"] == "test" else [],
        "max_queries_now": s["limit"],
        "remaining": s["remaining"],
        "tests_left": cfg["tests"] - len(s["history"]),
    }
    return (
        msg
        + "\n"
        + json.dumps(
            state,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    )


def next_task(s):
    c = s["config"]
    s["phase"] = "ready"
    s["task"] = (
        "assess" if len(s["history"]) == c["tests"] or not s["remaining"] else "test"
    )
    s["limit"] = min(c["per_test"], s["remaining"]) if s["task"] == "test" else 0


def advance(s, op, v):
    if op == "start":
        require(s["phase"] == "empty", "already started")
        validate(v)
        s.update(
            config=v,
            available=list(v["available"]),
            remaining=v["budget"],
            reserved=0,
            history=[],
            calls=0,
        )
        next_task(s)
    elif op == "dispatch":
        require(
            s["phase"] == "ready"
            and v == {"actor": s["config"]["actor"], "message": prompt(s)},
            "wrong dispatch",
        )
        s.update(phase="awaiting", calls=s["calls"] + 1)
    elif op == "reply":
        require(s["phase"] == "awaiting", "no pending dispatch")
        keys(v, "request raw_hex")
        require(v["request"] == s["head"] and type(v["raw_hex"]) == str, "stale reply")
        s.update(phase="received", raw_hex=v["raw_hex"])
    elif op == "decision":
        require(s["phase"] == "received", "missing reply")
        action, body = classify(s.pop("raw_hex"), s)
        require(
            digest(v) == digest({"status": action, "body": body}), "decision mismatch"
        )
        s.update(phase=action, decision=body)
        if action == "committed":
            s["reserved"] = len(body["rows"])
        else:
            s.update(task=None, limit=0)
    elif op == "release":
        require(s["phase"] == "committed", "no commitment")
        keys(v, "commitment observed")
        require(v["commitment"] == s["head"], "stale release")
        rows = s["decision"]["rows"]
        obs = v["observed"]
        require(type(obs) == list and len(obs) == len(rows), "incomplete evidence")
        for (i, x), (j, a, b) in zip(obs, rows):
            require(type(i) == int and i == j and number(x), "wrong observation")
            s["available"].remove(i)
        s["history"].append({"proposal": s.pop("decision"), "observed": obs})
        s["remaining"] -= s["reserved"]
        s["reserved"] = 0
        next_task(s)
    else:
        raise ValueError("unknown event")


class Journal:
    """One trusted writer per folder. Keep the latest accepted head separately.

    A source provider exposes a frozen source digest and read(index). Only
    the custodian should see the folder, configuration or provider.
    """

    def __init__(self, folder):
        self.folder = Path(folder)

    def replay(self, expected=None):
        s = {"phase": "empty", "head": ZERO, "count": 0}
        last = None
        for n, f in enumerate(sorted(self.folder.glob("*.json")), 1):
            require(f.name == f"{n:06d}.json", "event gap")
            obj = parse(f.read_bytes())
            keys(obj, "index previous op value utc hash")
            h = obj.pop("hash")
            require(
                type(obj["index"]) == int
                and n == obj["index"]
                and obj["previous"] == s["head"]
                and h == digest(obj),
                "broken chain",
            )
            when = datetime.fromisoformat(obj["utc"])
            require(when.tzinfo and (last is None or when >= last), "timestamp order")
            last = when
            advance(s, obj["op"], obj["value"])
            s.update(count=n, head=h)
        if expected is not None:
            require(s["head"] == expected, "head mismatch")
        return s

    def _append(self, s, op, value):
        obj = {
            "index": s["count"] + 1,
            "previous": s["head"],
            "op": op,
            "value": value,
            "utc": datetime.now(timezone.utc).isoformat(),
        }
        advance(s, op, value)
        obj["hash"] = digest(obj)
        publish(self.folder / f"{obj['index']:06d}.json", obj)
        return self.replay(obj["hash"])

    def handoff(self, head):
        """Project a closed assessment for review without reopening its budget."""
        require(valid_hash(head), "missing head")
        s = self.replay(head)
        require(s["phase"] == "complete", "assessment required")
        return {
            "scope": s["config"]["scope"],
            "pilot": s["config"]["pilot"],
            "history": s["history"],
            "assessment": s["decision"],
        }

    def verify_source(self, head, provider):
        require(valid_hash(head), "missing head")
        s = self.replay(head)
        require(s["config"]["source"] == provider.source, "wrong source")
        checks = list(s["config"]["pilot"])
        for turn in s["history"]:
            checks.extend(turn["observed"])
        for i, y in checks:
            value = provider.read(i)
            require(number(value) and value == y, "observation disagrees with archive")
        return s

    def start(self, cfg):
        self.folder.mkdir(parents=True, exist_ok=True)
        return self._append(self.replay(), "start", cfg)

    def dispatch(self, head):
        require(valid_hash(head), "missing head")
        s = self.replay(head)
        require(s["phase"] == "ready", "no new dispatch")
        msg = prompt(s)
        out = self._append(
            s, "dispatch", {"actor": s["config"]["actor"], "message": msg}
        )
        return out["head"], msg

    def receive(self, request, raw):
        require(valid_hash(request), "missing head")
        s = self.replay(request)
        return self._append(s, "reply", {"request": request, "raw_hex": raw.hex()})

    def decide(self, head):
        require(valid_hash(head), "missing head")
        s = self.replay(head)
        require(s["phase"] == "received", "no first reply")
        status, body = classify(s["raw_hex"], s)
        return self._append(s, "decision", {"status": status, "body": body})

    def release(self, head, provider):
        require(valid_hash(head), "missing head")
        s = self.replay(head)
        require(
            s["phase"] == "committed" and provider.source == s["config"]["source"],
            "unbound evidence",
        )
        obs = [[i, provider.read(i)] for i, a, b in s["decision"]["rows"]]
        return self._append(s, "release", {"commitment": head, "observed": obs})
