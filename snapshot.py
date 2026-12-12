"""Create or verify an offline PVP receipt for one committed log."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from pvp import PROTOCOL_VERSION, compare_prefix, decode, read, replay, require


def git(*args, failure):
    result = subprocess.run(
        ["git", "--no-replace-objects", *args], capture_output=True,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
    )
    require(result.returncode == 0, failure)
    return result.stdout


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def snapshot(path, revision, creating):
    require(not git("rev-parse", "--show-prefix", failure="expected a Git checkout").strip(),
            "run from the repository root")
    require(not path.is_absolute() and ".." not in path.parts and not path.drive,
            "expected a repository-relative log path")
    # Windows may spell the checkout root with an 8.3 alias in TEMP.
    # Resolve it on both sides while still rejecting redirects below the root.
    require(path.resolve() == Path.cwd().resolve() / path, "log path must not traverse symlinks")
    head = git("rev-parse", "--verify", "HEAD", failure="no HEAD commit").decode("ascii").strip()
    if revision is None:
        revision = head
    require(re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision),
            "expected a full lowercase Git commit ID")
    require(len(revision) == len(head), "wrong commit ID length for this repository")
    require(git("cat-file", "-t", revision, failure="missing commit").strip() == b"commit",
            "expected a commit object")
    name = path.as_posix()
    source = git("cat-file", "blob", f"{revision}:{name}", failure="missing log blob")
    baseline = decode(source)
    trace = replay(baseline)
    records = read(path)
    compare_prefix(records, baseline)
    if creating:
        require(len(records) == len(baseline), "uncommitted events outside selected revision")
    return {
        "format": "pvp.snapshot.v1",
        "protocol_version": PROTOCOL_VERSION,
        "commit": revision,
        "path": name,
        "events": len(baseline),
        "source_sha256": sha256(source).hexdigest(),
        "trace_sha256": sha256(encoded(trace)).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=["create", "verify"])
    parser.add_argument("log", type=Path, help="log path relative to the Git root")
    parser.add_argument("receipt", type=Path, help="separate receipt file")
    parser.add_argument("--revision", help="trusted full local commit ID (default HEAD)")
    args = parser.parse_args()
    try:
        creating = args.operation == "create"
        expected = snapshot(args.log, args.revision, creating)
        if creating:
            try:
                with args.receipt.open("x", encoding="ascii", newline="\n") as out:
                    out.write(json.dumps(expected, sort_keys=True, indent=2) + "\n")
            except FileExistsError as exc:
                raise ValueError("receipt already exists") from exc
        else:
            # Only caller-supplied paths and revisions go to Git, never receipt fields.
            require(encoded(read(args.receipt)) == encoded(expected),
                    "receipt mismatch for selected revision and log")
        print(json.dumps(expected, sort_keys=True))
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"snapshot error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
