"""Test a reviewed local HEAD in a disposable checkout. Never publish or tag."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile


VERSION = "0.1.0"
# Committed source and replay of the original phase example.
PHASE_SOURCE = "1a9d5812cb38ca500cdce0aa5f61d65ab1e8b73a59760b2b97f0c68f33962811"
PHASE_TRACE = "36a22a244c3dc20a2c95ceadf54ffe3f456bfbd1c2d45e376a047f28c502e733"
# Full synthetic workflow summary at 1bd3e59, including all nine content hashes.
WORKFLOW_DIGEST = "bf6fe64a664ad80c2e31953e19507a07a73c2411e80323685c88fd61a1622fd9"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(root, *args):
    result = subprocess.run(args, cwd=root, capture_output=True, text=True,
                            encoding="utf8", errors="replace",
                            env={**os.environ, "GIT_ALLOW_PROTOCOL": "file",
                                 "GIT_NO_LAZY_FETCH": "1", "PYTHONUTF8": "1",
                                 "PYTHONDONTWRITEBYTECODE": "1"})
    if result.returncode:
        raise ValueError(f"command failed {args[1:]}\n{result.stderr[-2000:]}")
    return result


def git(root, *args):
    return run(root, "git", "--no-replace-objects", *args).stdout.strip()


def clean_head(root):
    require(not git(root, "rev-parse", "--show-prefix"), "expected repository root")
    require(not git(root, "status", "--porcelain", "--untracked-files=all"),
            "expected clean checkout, including untracked files")
    return git(root, "rev-parse", "--verify", "HEAD")


def suite(root, *args):
    result = run(root, sys.executable, *args)
    counts = re.findall(r"^Ran (\d+) tests? in ", result.stderr, re.MULTILINE)
    skipped = re.findall(r"^(\S+) .* \.\.\. skipped ", result.stderr, re.MULTILINE)
    require(len(counts) == 1 and int(counts[0]) > len(skipped), "no tests reported")
    sys.stderr.write(result.stderr)
    return dict(ran=int(counts[0]), skipped=skipped)


def validate_phase(receipt, commit):
    require(receipt.get("commit") == commit and receipt.get("protocol_version") == VERSION,
            "wrong snapshot revision or version")
    require(receipt.get("source_sha256") == PHASE_SOURCE and
            receipt.get("trace_sha256") == PHASE_TRACE,
            "phase example or replay changed, review compatibility")


def validate_workflow(summary, folder):
    def digest(value):
        data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False).encode("ascii")
        return hashlib.sha256(data).hexdigest()

    require(digest(summary) == WORKFLOW_DIGEST,
            "workflow summary changed, review compatibility")
    # Read only the names covered by the pinned summary.
    for name, expected in summary["sha256"].items():
        path = folder / name
        require(path.is_file() and not path.is_symlink() and
                digest(json.loads(path.read_text(encoding="utf8"))) == expected,
                f"workflow snapshot changed: {name}")


def exercise(root, temp, commit, schema):
    def cli(*args):
        return json.loads(run(root, sys.executable, *args).stdout)

    version = run(root, sys.executable, "pvp.py", "--version").stdout.strip()
    require(version == "PVP " + VERSION, "unexpected reader version")
    require((root / "schemas" / f"pvp-{VERSION}.schema.json").is_file(), "missing schema")
    tests = suite(root, "-m", "unittest", "-v")
    contract = suite(root, "check_schema.py", "-v") if schema else None
    phase = "examples/phase.json"
    trace = cli("pvp.py", phase, "--extends", "examples/phase-start.json")
    require(trace[-1]["gain"] == "18/25" and trace[-1]["state"] == "challenged",
            "unexpected phase result")
    require(cli("pvp.py", "template/log.json")[-1]["reported_only"] is True,
            "template report lost its evidence label")
    receipts = []
    for name in (phase, "examples/phase-start.json", "template/log.json"):
        output = temp / (Path(name).name + ".receipt")
        receipt = cli("snapshot.py", "create", name, output, "--revision", commit)
        verified = cli("snapshot.py", "verify", name, output, "--revision", commit)
        require(receipt == verified, "receipt changed during verification")
        receipts.append(receipt)
    validate_phase(receipts[0], commit)
    demo = cli("-m", "asdn.demo")
    require(demo["rounds"][-1]["posterior"] == ["3/13", "9/13", "1/13"],
            "unexpected demo posterior")
    scores = cli("-m", "asdn.compare", "--budget", "6")["policies"]
    require(scores["greedy"]["detection"] == "0" and scores["guarded"]["detection"] == "5/9",
            "unexpected control comparison")
    folder = temp / "recorded"
    created = cli("-m", "asdn.workflow", "create", folder, "--pvp")
    checked = cli("-m", "asdn.workflow", "check", folder, "--pvp")
    validate_workflow(checked, folder)
    require(created == checked and checked["cost"] == 5
            and checked["experiments"] == list("XYZZY")
            and checked["pvp"]["state"] == "challenged"
            and checked["pvp"]["reported_only"] is True, "unexpected ASDN workflow")
    require(clean_head(root) == commit, "checkout changed during verification")
    return dict(format="pvp.candidate.v1", protocol_version=VERSION, commit=commit,
                tree=git(root, "rev-parse", "HEAD^{tree}"), python=platform.python_version(),
                platform=sys.platform, tests=tests, schema_tests=contract,
                snapshots=receipts, synthetic_scores=scores)


@contextmanager
def candidate(source, revision=None):
    """Use only the reviewed local HEAD, optionally pinned by the caller."""
    commit = clean_head(source)
    if revision is not None:
        require(commit == revision, "expected the full commit ID of the reviewed HEAD")
    with tempfile.TemporaryDirectory() as name:
        temp = Path(name).resolve()
        root = temp / "candidate"
        git(temp, "clone", "--no-checkout", "--no-hardlinks", "--no-tags",
            "--", str(source), str(root))
        git(root, "checkout", "--detach", commit)
        require(clean_head(root) == commit, "candidate revision mismatch")
        yield root, temp, commit
        require(clean_head(root) == commit, "candidate changed during verification")
    require(clean_head(source) == commit, "source changed during verification")


def check(source, schema, revision=None):
    with candidate(source, revision) as (root, temp, commit):
        return exercise(root, temp, commit, schema)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", action="store_true",
                        help="also run the schema suite with preinstalled jsonschema")
    parser.add_argument("--revision", help="require this independently reviewed full HEAD ID")
    args = parser.parse_args()
    try:
        source = Path(__file__).resolve().parent
        require(Path.cwd().resolve() == source, "run from the repository root")
        result = check(source, args.schema, args.revision)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, OSError, KeyError, IndexError, TypeError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
