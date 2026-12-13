"""Single-writer succession over finite, index-labelled, possibly vector observations."""

from copy import deepcopy
import json
from pathlib import Path
from .inquiry import parse, digest, require, keys, text, valid_hash, publish


def indices(ids, allowed, limit):
    require(type(ids) == list and 0 < len(ids) <= limit, "allocation")
    require(
        all(type(i) == int and i in allowed for i in ids) and len(set(ids)) == len(ids),
        "indices",
    )
    return ids


def validate_rows(rows):
    require(type(rows) == list and rows, "no readings")
    require(
        all(type(x) == list and len(x) == 2 and type(x[0]) == int for x in rows),
        "bad reading",
    )
    require(len(dict(rows)) == len(rows), "duplicate observation")
    digest(rows)


def origin(cfg):
    """Build custodian state. Source, pilot and parent must already be cleared for release."""
    require(
        parse(json.dumps(cfg, allow_nan=False).encode()) == cfg,
        "JSON configuration required",
    )
    # The custodian builds this input. Never interpret a participant answer as a grant.
    keys(cfg, "source pilot menu parent observed cap actors early proof")
    require(text(cfg["source"]) and valid_hash(cfg["proof"]), "source binding")
    validate_rows(cfg["pilot"])
    validate_rows(cfg["observed"])
    require(type(cfg["parent"]) == dict and cfg["parent"], "parent question")
    cap = cfg["cap"]
    require(type(cap) == int and cap > 0, "cap")
    require(type(cfg["menu"]) == list, "menu")
    menu = indices(cfg["menu"], cfg["menu"], len(cfg["menu"]))
    p = set(dict(cfg["pilot"]))
    o = set(dict(cfg["observed"]))
    require(
        not (p & o or p & set(menu) or o & set(menu)) and cap <= len(menu), "partition"
    )
    actors = cfg["actors"]
    require(
        type(actors) == list
        and len(actors) == 2
        and all(map(text, actors))
        and len(set(actors)) == 2
        and cfg["early"] in actors,
        "roles",
    )
    return dict(
        config=deepcopy(cfg),
        head=digest(cfg),
        replies={},
        stopped={},
        requests={},
        issued={},
        closed=False,
        count=0,
    )


def stage(s):
    if s["closed"]:
        return "closed"
    live = [k for k in s["config"]["actors"] if k not in s["stopped"]]
    if not live:
        return "finish"
    for phase in ("prospect", "commit", "decision"):
        if phase == "decision" and not s["issued"]:
            return "release"
        if any(k not in s["replies"].get(phase, {}) for k in live):
            return phase
    return "finish"


def view(s, who):
    """Return a recipient projection only. Never send the full state to a participant."""
    phase = stage(s)
    c = s["config"]
    require(
        phase in ("prospect", "commit", "decision")
        and who in c["actors"]
        and who not in s["stopped"]
        and who not in s["replies"].get(phase, {}),
        "no open turn",
    )
    visible = phase == "decision" or (phase == "commit" and who == c["early"])
    obs = dict(c["observed"])

    out = dict(
        stage=phase,
        source=c["source"],
        pilot=c["pilot"],
        parent=c["parent"],
        measured=list(obs),
        available=c["menu"] if phase != "decision" else [],
        remaining=c["cap"] - len(s["requests"].get(who, [])),
    )
    if visible:
        out["parent_values"] = c["observed"]
    if phase == "decision":
        out["own_values"] = [[i, s["issued"][i]] for i in s["requests"][who]]
        out["remaining"] = 0
    # Same actor retains earlier messages. Never copy any other actor's replies.
    return deepcopy(out)


def pending(s):
    require(stage(s) == "release", "wait for commitments")
    return sorted(
        {i for a, v in s["requests"].items() if a not in s["stopped"] for i in v}
    )


def summary(s):
    require(stage(s) in ("finish", "closed"), "not terminal")
    charged = sum(map(len, s["requests"].values()))
    return dict(
        charged=charged,
        distinct=len(s["issued"]),
        unused=2 * s["config"]["cap"] - charged,
        stopped=deepcopy(s["stopped"]),
        returned=sorted(
            actor
            for actor, reply in s["replies"].get("decision", {}).items()
            if reply["status"] == "ok"
        ),
    )


def apply(s, event):
    """Validate and apply one transition to the in-memory replay state."""
    require(event["previous"] == s["head"], "stale head")
    phase = stage(s)
    require(event["phase"] == phase and phase != "closed", "wrong phase")
    if phase == "finish":
        keys(event, "phase previous report")
        require(digest(event["report"]) == digest(summary(s)), "accounting")
        s["closed"] = True
    elif phase == "release":
        keys(event, "phase previous rows")
        validate_rows(event["rows"])
        require(
            sorted(dict(event["rows"])) == pending(s),
            "uncommitted or incomplete release",
        )
        s["issued"] = dict(deepcopy(event["rows"]))
    else:
        keys(event, "phase previous actor payload raw result query")
        a = event["actor"]
        require(event["payload"] == digest(view(s, a)), "wrong disclosure")
        raw = bytes.fromhex(event["raw"])
        require(raw.hex() == event["raw"], "encoding")
        status = event["result"]
        require(
            status in ("ok", "stop", "invalid", "timeout", "unsafe", "unexecutable"),
            "unknown disposition",
        )
        if status == "ok":
            try:
                obj = parse(raw)
                require(type(obj) == dict and bool(obj), "answer")
                if "stop" in obj:
                    require(set(obj) == {"stop"} and text(obj["stop"]), "stop format")
                    status = "stop"
                elif phase != "decision":
                    require(
                        event["query"] in ("days", "request"), "missing request key"
                    )
                    ids = indices(
                        obj.get(event["query"]), s["config"]["menu"], s["config"]["cap"]
                    )
                    if phase == "commit":
                        s["requests"][a] = ids
            except (ValueError, TypeError, OverflowError, RecursionError):
                status = "invalid"
        if status != "ok":
            s["stopped"][a] = dict(stage=phase, reason=status)
        s["replies"].setdefault(phase, {})[a] = dict(
            status=status, raw_digest=digest(event["raw"])
        )
    s["head"] = digest(event)
    s["count"] += 1
    return s


class Session:
    """Local replay requires an independently retained expected head."""

    def __init__(self, directory):
        self.path = Path(directory)

    def start(self, cfg):
        s = origin(cfg)
        self.path.mkdir(parents=True, exist_ok=False)
        publish(self.path / "origin.json", cfg)
        return s["head"]

    def load(self, head):
        s = origin(parse((self.path / "origin.json").read_bytes()))
        for i, f in enumerate(sorted(self.path.glob("step-*.json")), 1):
            require(f.name == f"step-{i:02d}.json", "event gap")
            apply(s, parse(f.read_bytes()))
        require(s["head"] == head, "untrusted head")
        return s

    def put(self, head, **fields):
        s = self.load(head)
        event = dict(previous=head, phase=stage(s), **fields)
        require(
            parse(json.dumps(event, allow_nan=False).encode()) == event,
            "non-JSON fields",
        )
        apply(s, event)
        publish(self.path / f"step-{s['count']:02d}.json", event)
        return s["head"]

    def answer(self, head, actor, payload, raw, query="request", result="ok"):
        """Record first bytes supplied by a custodian. Never infer scientific correctness."""
        require(type(raw) == bytes, "reply bytes required")
        return self.put(
            head,
            actor=actor,
            payload=digest(payload),
            raw=raw.hex(),
            query=query,
            result=result,
        )
