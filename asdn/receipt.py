"""Reproduce the synthetic workflow at a caller-pinned, reviewed PVP checkout."""
import argparse
import json
from pathlib import Path
import sys

from .session import read, require


def reproduce(source, revision, folder=None):
    from check_release import candidate, git, run

    with candidate(source, revision) as (root, temp, commit):
        def workflow(action, path):
            result = run(root, sys.executable, "-E", "-B", "-S", "-m", "asdn.workflow",
                         action, path, "--pvp")
            return json.loads(result.stdout)

        example = temp / "example"
        generated = workflow("create", example)
        checked = workflow("check", example)
        require(checked == generated and checked["synthetic"] is True
                and checked["pvp"]["reported_only"] is True, "workflow did not replay")
        if folder is not None:
            require(workflow("check", folder.absolute()) == checked, "different example")
        return dict(format="asdn.receipt.v1", commit=commit,
                    tree=git(root, "rev-parse", "HEAD^{tree}"), workflow=checked)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=("create", "verify"))
    parser.add_argument("receipt", type=Path, help="JSON file outside the checkout")
    parser.add_argument("--revision", required=True, help="independently reviewed full HEAD ID")
    parser.add_argument("--folder", type=Path, help="also check an existing --pvp example")
    args = parser.parse_args()
    try:
        source = Path(__file__).resolve().parents[1]
        require(Path.cwd().resolve() == source and (source/"check_release.py").is_file(),
                "run from the full PVP checkout")
        destination = args.receipt.resolve()
        require(source not in destination.parents and destination != source,
                "keep the receipt outside the checkout")
        if args.folder is not None:
            require(args.folder.resolve() not in destination.parents,
                    "keep the receipt outside the example")
        expected = reproduce(source, args.revision, args.folder)
        encoded = json.dumps(expected, sort_keys=True, allow_nan=False)
        if args.operation == "create":
            with args.receipt.open("x", encoding="ascii", newline="\n") as stream:
                stream.write(encoded + "\n")
        else:
            # Never take a revision, command or path from the supplied receipt.
            supplied = read(args.receipt)
            require(json.dumps(supplied, sort_keys=True, allow_nan=False) == encoded,
                    "receipt differs from the pinned workflow")
        print(encoded)
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
