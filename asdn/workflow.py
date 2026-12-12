"""Create or check the complete five-observation synthetic example."""
import argparse
import json
from pathlib import Path

from . import revise, session
from .session import require


HERE = Path(__file__).resolve().parent


def workflow(folder, *, create, pvp=False):
    """Regenerate every expected snapshot from the packaged table and fixed bits."""
    if pvp:
        require(all((HERE.parent / name).is_file() for name in ("pvp.py", "record.py")),
                "--pvp requires the PVP checkout")
        from . import bridge

    if create:
        folder.mkdir()
    require(folder.is_dir() and not folder.is_symlink(), "expected example directory")
    files = {}

    def snapshot(name, expected):
        path = folder / name
        if create:
            with path.open("x", encoding="utf8", newline="\n") as stream:
                json.dump(expected, stream, indent=2)
                stream.write("\n")
        require(path.is_file() and not path.is_symlink(), f"missing or redirected {name}")
        saved = session.read(path)
        require(session.digest(saved) == session.digest(expected), f"unexpected {name}")
        files[name] = session.digest(saved)
        return saved

    # Supply a bit only after the selected action has been saved and checked.
    responses = {"X": iter([0]), "Y": iter([1, 1]), "Z": iter([1, 0])}

    def observe(run, index):
        require(run["status"] == "pending", "missing forecast")
        action = run["pending"]["experiment"]
        require(action in responses, "unexpected experiment")
        bit = next(responses[action], None)
        require(bit is not None, "no synthetic reading available")
        return dict(id=f"s{index}", experiment=action, bit=bit)

    table = session.read(HERE / "examples" / "menu.json")
    parent = snapshot("run0.json", session.build(table))
    for i in (1, 2, 3):
        if i == 3 and pvp:
            before = parent
            prior = snapshot("prior.json", [bridge.proposal(before, "control")])
        observations = session.observations(parent) + [observe(parent, i)]
        new = snapshot(f"run{i}.json", session.build(table, observations))
        parent = session.replay(new, parent)
    require(parent["status"] == "model_conflict", "expected a conflict")
    evidence = None
    if pvp:
        report = bridge.match(before, parent, prior, "control", checking=False)
        log = snapshot("checked.json", prior + [report])
        evidence = bridge.match(before, parent, log, "control", checking=True)

    revision = snapshot("rev0.json", revise.build(parent, 2))
    for i in (1, 2):
        child = revision["run"]
        observations = session.observations(child) + [observe(child, i+3)]
        new = snapshot(f"rev{i}.json", revise.build(parent, 2, observations))
        revision = revise.replay(parent, new, revision)
    child = revision["run"]
    require(child["status"] == "budget_exhausted", "unexpected revision status")
    require(set(files) == {path.name for path in folder.iterdir()}, "unexpected extra files")
    rounds = parent["rounds"] + child["rounds"]
    return dict(synthetic=True, experiments=[r["plan"]["experiment"] for r in rounds],
                cost=sum(r["plan"]["cost"] for r in rounds), parent=parent["status"],
                revision=child["status"], posterior=rounds[-1]["posterior"],
                pvp=evidence, sha256=files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "check"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--pvp", action="store_true", help="include the optional PVP logs")
    args = parser.parse_args()
    try:
        result = workflow(args.folder, create=args.action == "create", pvp=args.pvp)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
