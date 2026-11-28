"""R-CL830 own measurement: replay git_env.landing_regressions over this repository's history.

For every non-merge commit in the range that changes a .py file in the census population, read each changed
file at the parent and at the commit, and record the findings the commit ADDS. Read-only: git show / log
only, with a scrubbed env. Usage: py -3.14 research/data/R-CL830/replay_landing.py REV_RANGE OUT.jsonl
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import git_env  # noqa: E402

ENV = git_env.scrubbed()


def git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, env=ENV).stdout.decode("utf-8", "replace")


def show(spec: str):
    r = subprocess.run(["git", "show", spec], cwd=REPO, capture_output=True, env=ENV)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def main(rng: str, out: str) -> None:
    commits = git("rev-list", "--no-merges", rng).split()
    n_read = n_named = 0
    with open(out, "w", encoding="utf-8") as fh:
        for c in commits:
            paths = [p for p in git("diff-tree", "--no-commit-id", "-r", "--name-only", f"{c}^", c).split("\n")
                     if p and git_env._in_census(p)]
            if not paths:
                continue
            n_read += 1
            before = {p: show(f"{c}^:{p}") for p in paths}
            after = {p: show(f"{c}:{p}") for p in paths}
            # each side read with ITS OWN tree's setter declarations, as the route reads the commit's
            before[git_env.PLANTED_REL] = show(f"{c}^:{git_env.PLANTED_REL}") or "{}"
            after[git_env.PLANTED_REL] = show(f"{c}:{git_env.PLANTED_REL}") or "{}"
            got = git_env.landing_regressions(before, after)
            if got:
                n_named += 1
                fh.write(json.dumps({"commit": c[:8], "findings": got}) + "\n")
    print(json.dumps({"range": rng, "commits_in_range": len(commits), "commits_read": n_read,
                      "commits_named": n_named}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
