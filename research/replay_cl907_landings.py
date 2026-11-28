"""CL-907 pre-registered replay (research/R-CL865-CL907-route-targets.md,
"Pre-registration"): the landed-tree import check, OLD code against NEW code,
on the newest N commits of this repository that touched a .py under the code
roots, each replayed as the landing of its own diff onto its parent.

The OLD check is `landed_imports.py` read from COMMIT_OLD with `git show` and
loaded under another module name; the NEW check is the working copy's. Both are
run in this process against the same repository. Read-only: every tree is a
private index plus a temp export.

    py -3.14 research/replay_cl907_landings.py COMMIT_OLD [N]
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import landed_imports as NEW  # noqa: E402


def git(*a) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=git_env.scrubbed(),
                          check=True).stdout


def load_old(commit: str):
    src = git("show", f"{commit}:adaptive_apex/governance/landed_imports.py")
    f = Path(tempfile.mkdtemp(prefix="cl907_old_")) / "landed_imports_old.py"
    f.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("landed_imports_old", f)
    mod = importlib.util.module_from_spec(spec)
    # fixed after the first run crashed here (dataclasses reads sys.modules);
    # the harness only, no criterion changed
    sys.modules["landed_imports_old"] = mod
    spec.loader.exec_module(mod)
    return mod


def planned_of(commit: str) -> dict:
    out = {}
    for ln in git("diff-tree", "-r", "--no-commit-id", "--raw", "--no-renames", f"{commit}^", commit).splitlines():
        meta, path = ln.split("\t", 1)
        _o, mode, _a, blob, status = meta.split()
        out[path] = (mode, None if status == "D" else blob)
    return out


def summary(rd) -> dict:
    return {"state": rd.state, "checked": rd.checked, "seconds": round(rd.seconds, 1),
            "refused": [r for r, _ in rd.refused],
            "inherited": {r: w[:160] for r, w in rd.inherited},
            "unmeasured": {r: w[:160] for r, w in getattr(rd, "unmeasured", [])},
            "note": rd.note}


def main() -> int:
    old_commit = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    OLD = load_old(old_commit)
    commits = []
    for c in git("log", "--format=%H", "--no-merges", "-n", "400", old_commit).split():
        files = git("diff-tree", "-r", "--no-commit-id", "--name-only", f"{c}^", c).split()
        if any(NEW.in_code_roots(f) for f in files):
            commits.append(c)
        if len(commits) >= n:
            break
    rows = []
    for c in commits:
        planned = planned_of(c)
        parent = git("rev-parse", f"{c}^").strip()
        o, w = OLD.check(REPO, parent, planned), NEW.check(REPO, parent, planned)
        row = {"commit": c[:9], "old": summary(o), "new": summary(w)}
        rows.append(row)
        print(json.dumps(row), flush=True)
    moved_from_inherited = []
    r1_fail, r2_fail = [], []
    for row in rows:
        oi, ni = row["old"]["inherited"], row["new"]["inherited"]
        for mod, why in oi.items():
            if mod not in ni:
                moved_from_inherited.append((row["commit"], mod, why))
                if "FileNotFoundError" not in why and "No such file" not in why:
                    r1_fail.append((row["commit"], mod, why))
        if row["old"]["state"] != "REFUSED" and row["new"]["state"] == "REFUSED":
            for mod in row["new"]["refused"]:
                if mod not in oi:
                    r2_fail.append((row["commit"], mod))
    print(json.dumps({"N": len(rows), "moved_from_inherited": moved_from_inherited,
                      "R1": "PASS" if not r1_fail else r1_fail,
                      "R2": "PASS" if not r2_fail else r2_fail,
                      "R3_seconds": [(r["commit"], r["old"]["seconds"], r["new"]["seconds"]) for r in rows]},
                     indent=1))
    return 0 if not (r1_fail or r2_fail) else 1


if __name__ == "__main__":
    raise SystemExit(main())
