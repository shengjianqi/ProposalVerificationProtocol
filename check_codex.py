"""Optional project skill discovery check using a trusted local Codex CLI."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time

from manage_skill import SKILLS, manage, require


def environment(home):
    scratch = home / "scratch"
    state = home / ".codex"
    scratch.mkdir()
    state.mkdir()
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "COMSPEC", "WINDIR")
           if key in os.environ}
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME",
                "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME"):
        env[key] = str(home)
    env.update(TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch),
               CODEX_HOME=str(state), GIT_CONFIG_NOSYSTEM="1")
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        env[key] = "http://127.0.0.1:1"
    return env


def rpc(server, method, params, number=None):
    request = dict(method=method, params=params)
    if number is not None:
        request["id"] = number
    server.stdin.write((json.dumps(request) + "\n").encode())
    server.stdin.flush()
    if number is None:
        return
    for line in server.stdout:
        reply = json.loads(line)
        if reply.get("id") == number and "method" not in reply:
            require("result" in reply and "error" not in reply, f"{method} failed")
            return reply["result"]
    raise ValueError(f"server closed before {method} completed")


def validate(project, result, present):
    rows = result["data"]
    require(len(rows) == 1 and Path(rows[0]["cwd"]) == project, "wrong project")
    require(rows[0]["errors"] == [], "skill discovery reported errors")
    found = [s for s in rows[0]["skills"] if s["name"] in SKILLS]
    expected = sorted(SKILLS) if present else []
    require(sorted(s["name"] for s in found) == expected, "unexpected PVP skills")
    for item in found:
        path = project / ".agents" / "skills" / item["name"] / "SKILL.md"
        require(item["scope"] == "repo" and item["enabled"] is True
                and Path(item["path"]) == path and item["description"].strip(),
                "unexpected skill metadata")
    return expected


def lifecycle(server, project):
    rpc(server, "initialize", {"clientInfo": {"name": "pvp", "version": "1"}}, 1)
    rpc(server, "initialized", {})
    results = {}
    for number, stage in enumerate(("baseline", "install", "update", "remove"), 2):
        if stage != "baseline":
            for name in SKILLS:
                manage(stage, "codex", name, project)
        data = rpc(server, "skills/list", {"cwds": [str(project)], "forceReload": True},
                   number)
        results[stage] = validate(project, data, stage in ("install", "update"))
    return results


def check(executable):
    tmp = tempfile.TemporaryDirectory()
    try:
        home = Path(tmp.name).resolve()
        project = home / "project"
        project.mkdir()
        env = environment(home)
        subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True, timeout=10)
        version = subprocess.check_output([executable, "--version"], cwd=project,
                                          env=env, timeout=10, text=True).strip()
        with subprocess.Popen([executable, "app-server"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              cwd=project, env=env) as server:
            timer = threading.Timer(30, server.kill)
            timer.start()
            try:
                stages = lifecycle(server, project)
            finally:
                server.stdin.close()
                server.wait()
                timer.cancel()
            require(server.returncode == 0, "server failed or timed out")
        return {"version": version, "discovery": stages}
    finally:
        # Windows helpers can briefly hold handles after the server exits.
        for attempt in range(21):
            try:
                tmp.cleanup()
                break
            except PermissionError as exc:
                if getattr(exc, "winerror", None) != 32 or attempt == 20:
                    raise
                time.sleep(0.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        cli = shutil.which("codex.exe" if os.name == "nt" else "codex")
        require(cli is not None, "Codex CLI is required")
        print(json.dumps(check(cli)))
    except (ValueError, OSError, KeyError, TypeError, AttributeError,
            subprocess.SubprocessError) as exc:
        parser.error(str(exc))
