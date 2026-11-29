r"""Break test for ruling 3 under ledger addendum 665: how is every session brought
onto `tools/safe_commit.py` — and which means is cleanest, safest, smoothest?

    py -3.14 scripts/mc_commit_route.py [--worlds 8] [--seeds 20261009 11] [--live]
                                        [--artifact artifacts/mc_commit_route.json]

THE THREE OPTIONS, each run in THROWAWAY git repositories with the REAL tools:
  (a) DOCS     the kickoff text, FIX_DRILL, `--protocol` and CLAUDE.md say "use the route";
               nothing reads the branch.
  (b) SEEN     (a) plus the route TRAILER `Commit-Route: safe_commit` and the nightly
               reader `adaptive_apex/health/commit_route.py` (shadow).
  (c) HOOK     (a) plus a `pre-commit` hook refusing any commit without an env marker
               that the route would set.

THE WORLD. A world is six commits by sessions drawn (seeded) from the routes the
estate's reflog shows in use (`--live` measures them): SAFE (`tools/safe_commit.py`),
PLAIN (`git commit` after `git add`), HANDREF (a private index + `commit-tree` +
`update-ref`, which runs no hook), and LEDGER (the ledger stager's route today:
`tools/stage_ledger.py` stages, then a plain `git commit`). Per option it records, for
the non-SAFE commits, whether the bypass was BLOCKED or SEEN afterwards, and for the
commits that are LEGITIMATE today (SAFE, LEDGER) whether the option BROKE them.

PLANTS that must go RED, each with its GREEN twin on the same path:
  plain_seen      under (b) a PLAIN commit reads AMBER on its day   | twin: SAFE-only day reads GREEN
  handref_seen    under (b) a HANDREF commit reads AMBER           | twin: the same tree landed by the route
  handref_hook    under (c) a HANDREF commit is NOT blocked (the hook's hole) | twin: a PLAIN commit IS blocked
  ledger_broken   under (c) the ledger stager's route is refused   | twin: the ledger through the route lands
  ledger_drop     the route refuses a ledger that loses a HEAD line | twin: the same ledger with the line kept
DETERMINISM: seeded; two runs with the same seeds are byte-identical.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import random
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from adaptive_apex.health import commit_route as CR  # noqa: E402
from tools import safe_commit as TSC  # noqa: E402

R24 = {
    "red": ["plain_seen: a plain git commit after adoption reads AMBER",
            "handref_seen: a commit-tree + update-ref commit reads AMBER",
            "handref_hook: the hook does NOT block an update-ref commit (its hole)",
            "ledger_broken: the hook refuses today's ledger route",
            "ledger_drop: the route refuses a ledger losing a HEAD line"],
    "green": ["a day of route-only commits reads GREEN",
              "the same change landed through the route reads SAFE",
              "a plain commit under the hook is blocked (the hook works where it runs)",
              "the ledger through the route lands with the stager's proof",
              "the ledger keeping every HEAD line lands"],
    "same_path": "each plant and twin run the same real tool (safe_commit, git, the reader) in one throwaway repo, differing only by route or by the one line",
    "seeds": {"fixed": [20261009, 11], "fresh": "--seeds with any new value"},
}

ROUTES = ("SAFE", "PLAIN", "HANDREF", "LEDGER")
DAY = "2026-10-09"
HOOK = "#!/bin/sh\n[ \"$AMOS_COMMIT_ROUTE\" = safe_commit ] && exit 0\necho 'commit through tools/safe_commit.py' >&2\nexit 1\n"
LEDGER0 = "# ledger\n\n## Addendum 900 — first (2026-10-09)\n\nbody\n\nRULINGS: none.\nFILES: none.\n"


def _rm(d):
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    shutil.rmtree(d, onerror=onerr)


class Repo:
    def __init__(self, hook: bool):
        self.d = tempfile.mkdtemp(prefix="mc_commit_route_")
        self.env = {"GIT_COMMITTER_DATE": f"{DAY}T12:00:00", "GIT_AUTHOR_DATE": f"{DAY}T12:00:00"}
        for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
                  ("config", "core.autocrlf", "false"), ("config", "commit.gpgsign", "false")):
            self.g(*a)
        self.write("MILESTONE_LEDGER.md", LEDGER0)
        self.g("add", "MILESTONE_LEDGER.md")
        self.g("commit", "-q", "-m", "base")
        if hook:
            hp = Path(self.d, ".git", "hooks", "pre-commit")
            hp.write_text(HOOK, encoding="utf-8", newline="\n")
            os.chmod(hp, 0o755)
        self.n = 0
        self.next_add = 901

    def g(self, *a, env=None, check=True):
        e = git_env.scrubbed()
        e.update(self.env)
        e.update(env or {})
        return subprocess.run(["git", *a], cwd=self.d, capture_output=True, text=True, env=e, check=check)

    def write(self, name, text):
        Path(self.d, name).write_text(text, encoding="utf-8", newline="\n")

    def change(self):
        self.n += 1
        self.write(f"f{self.n}.txt", f"{self.n}\n")
        return f"f{self.n}.txt"

    def commit(self, route: str, hook_marker: bool) -> str:
        """Returns LANDED, BLOCKED or REFUSED (the tool refused for its own reason)."""
        head = self.g("rev-parse", "HEAD").stdout.strip()
        if route == "SAFE":
            name = self.change()
            old = dict(os.environ)
            os.environ.update(self.env)
            if hook_marker:
                os.environ["AMOS_COMMIT_ROUTE"] = "safe_commit"
            try:
                SC.land(self.d, SC.plan(self.d, [name]), f"safe {self.n}")
                SC.sync_index(self.d, [name])
            except SC.Refused:
                return "BLOCKED"
            finally:
                os.environ.clear()
                os.environ.update(old)
            return "LANDED"
        if route == "PLAIN":
            name = self.change()
            self.g("add", name)
            r = self.g("commit", "-q", "-m", f"plain {self.n}", check=False)
            if r.returncode:
                self.g("reset", "-q", "--", name)
                return "BLOCKED"
            return "LANDED"
        if route == "HANDREF":
            name = self.change()
            idx = os.path.join(self.d, ".git", "hand_index")
            env = {"GIT_INDEX_FILE": idx}
            self.g("read-tree", head, env=env)
            sha = self.g("hash-object", "-w", name).stdout.strip()
            self.g("update-index", "--add", "--cacheinfo", f"100644,{sha},{name}", env=env)
            tree = self.g("write-tree", env=env).stdout.strip()
            new = self.g("commit-tree", tree, "-p", head, "-m", f"handref {self.n}").stdout.strip()
            self.g("update-ref", "refs/heads/main", new, head)
            os.remove(idx)
            return "LANDED"
        # LEDGER: today's route — append an addendum, stage whole, plain commit
        text = Path(self.d, "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
        n = self.next_add
        self.next_add += 1
        self.write("MILESTONE_LEDGER.md", text + f"\n## Addendum {n} — x ({DAY})\n\nbody\n\nRULINGS: none.\nFILES: none.\n")
        self.g("add", "MILESTONE_LEDGER.md")
        r = self.g("commit", "-q", "-m", f"ledger {n}", check=False)
        if r.returncode:
            self.g("reset", "-q", "--", "MILESTONE_LEDGER.md")
            self.write("MILESTONE_LEDGER.md", text)
            self.next_add -= 1
            return "BLOCKED"
        return "LANDED"

    def close(self):
        _rm(self.d)


def world(rng: random.Random, option: str) -> dict:
    routes = [rng.choice(ROUTES) for _ in range(6)]
    r = Repo(hook=(option == "c"))
    out = {"routes": routes, "landed": [], "blocked": 0, "seen": 0, "bypass": 0, "legit": 0, "legit_broken": 0}
    try:
        # the adoption point: one routed commit first, as on the real branch
        r.commit("SAFE", hook_marker=(option == "c"))
        for route in routes:
            res = r.commit(route, hook_marker=(option == "c"))
            if route in ("SAFE", "LEDGER"):
                out["legit"] += 1
                out["legit_broken"] += int(res == "BLOCKED")
            if route != "SAFE":
                out["bypass"] += 1
                out["blocked"] += int(res == "BLOCKED")
            out["landed"].append(res)
        adoption, graded = CR.classify(CR.read_commits(r.d))
        if option == "b":
            out["seen"] = sum(1 for c in graded if c.route == CR.BYPASS)
    finally:
        r.close()
    return out


def _quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def plants() -> dict:
    res = {}
    # plain_seen / its twin
    r = Repo(hook=False)
    try:
        r.commit("SAFE", False)
        r.commit("SAFE", False)
        a, gr = CR.classify(CR.read_commits(r.d))
        twin = CR.receipt_from(DAY, a, gr).outcome
        r.commit("PLAIN", False)
        a, gr = CR.classify(CR.read_commits(r.d))
        res["plain_seen"] = {"plant": CR.receipt_from(DAY, a, gr).outcome, "twin": twin}
    finally:
        r.close()
    r = Repo(hook=False)
    try:
        r.commit("SAFE", False)
        r.commit("HANDREF", False)
        a, gr = CR.classify(CR.read_commits(r.d))
        res["handref_seen"] = {"plant": gr[0].route, "twin": None}
        r.commit("SAFE", False)
        a, gr = CR.classify(CR.read_commits(r.d))
        res["handref_seen"]["twin"] = gr[0].route
    finally:
        r.close()
    r = Repo(hook=True)
    try:
        res["handref_hook"] = {"plant": r.commit("HANDREF", True), "twin": r.commit("PLAIN", True)}
        res["ledger_broken"] = {"plant": r.commit("LEDGER", True), "twin": None}
        text = Path(r.d, "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
        r.write("MILESTONE_LEDGER.md", text + f"\n## Addendum 950 — y ({DAY})\n\nbody\n\nRULINGS: none.\nFILES: none.\n")
        old = dict(os.environ)
        os.environ.update(r.env)
        os.environ["AMOS_COMMIT_ROUTE"] = "safe_commit"
        try:
            code = _quiet(TSC.main, ["-m", "ledger 950", "--claims", os.path.join(r.d, ".git", "c.jsonl"),
                             "--mine", "950", "MILESTONE_LEDGER.md"], repo=r.d)
        finally:
            os.environ.clear()
            os.environ.update(old)
        res["ledger_broken"]["twin"] = "LANDED" if code == 0 else "REFUSED"
    finally:
        r.close()
    r = Repo(hook=False)
    try:
        r.write("MILESTONE_LEDGER.md", LEDGER0.replace("body\n", "") + f"\n## Addendum 951 — z ({DAY})\n\nb\n\nRULINGS: none.\nFILES: none.\n")
        drop = _quiet(TSC.main, ["-m", "drop", "--claims", os.path.join(r.d, ".git", "c.jsonl"), "--mine", "951",
                         "MILESTONE_LEDGER.md"], repo=r.d)
        r.write("MILESTONE_LEDGER.md", LEDGER0 + f"\n## Addendum 951 — z ({DAY})\n\nb\n\nRULINGS: none.\nFILES: none.\n")
        keep = _quiet(TSC.main, ["-m", "keep", "--claims", os.path.join(r.d, ".git", "c.jsonl"), "--mine", "951",
                         "MILESTONE_LEDGER.md"], repo=r.d)
        res["ledger_drop"] = {"plant": "REFUSED" if drop else "LANDED", "twin": "LANDED" if keep == 0 else "REFUSED"}
    finally:
        r.close()
    want = {"plain_seen": ("AMBER", "GREEN"), "handref_seen": (CR.BYPASS, CR.SAFE),
            "handref_hook": ("LANDED", "BLOCKED"), "ledger_broken": ("BLOCKED", "LANDED"),
            "ledger_drop": ("REFUSED", "LANDED")}
    for k, (p, t) in want.items():
        res[k]["result"] = "RED" if (res[k]["plant"] == p and res[k]["twin"] == t) else "NOT CAUGHT"
    return res


def live_routes(repo: str = ROOT) -> dict:
    """The branch's reflog, by route and day (READ-ONLY; the reflog is local and expires)."""
    br = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=repo, capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip()
    r = subprocess.run(["git", "reflog", "--date=short", "--format=%gd|%gs", br], cwd=repo,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=git_env.scrubbed())
    out: dict = {}
    for ln in r.stdout.splitlines():
        sel, _, msg = ln.partition("|")
        day = sel[sel.find("{") + 1:sel.find("}")]
        route = ("safe_commit" if msg.startswith("safe_commit:") else "git commit" if msg.startswith("commit")
                 else "update-ref, no message" if not msg.strip() else "other")
        out.setdefault(day, {}).setdefault(route, 0)
        out[day][route] += 1
    return dict(sorted(out.items(), reverse=True)[:7])


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=8)
    ap.add_argument("--seeds", type=int, nargs="+", default=list(R24["seeds"]["fixed"]))
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    out = {"options": {}, "plants": {}, "seeds": a.seeds, "worlds": a.worlds}
    print(f"COMMIT ROUTE — {a.worlds} worlds x {len(a.seeds)} seeds, six commits each, real git")
    print(f"{'option':8s}{'bypasses':>10s}{'blocked':>9s}{'seen':>7s}{'unnoticed':>11s}{'legit':>7s}{'legit broken':>14s}")
    for opt in ("a", "b", "c"):
        tot = {"bypass": 0, "blocked": 0, "seen": 0, "legit": 0, "legit_broken": 0}
        for seed in a.seeds:
            rng = random.Random(seed)
            for _ in range(a.worlds):
                w = world(rng, opt)
                for k in tot:
                    tot[k] += w[k]
        tot["unnoticed"] = tot["bypass"] - tot["blocked"] - tot["seen"]
        out["options"][opt] = tot
        print(f"({opt})     {tot['bypass']:10d}{tot['blocked']:9d}{tot['seen']:7d}{tot['unnoticed']:11d}"
              f"{tot['legit']:7d}{tot['legit_broken']:14d}")
    out["plants"] = plants()
    print()
    for k, v in out["plants"].items():
        print(f"PLANT {k:14s} -> {v['result']}   plant={v['plant']} twin={v['twin']}")
    if a.live:
        out["live_reflog"] = live_routes()
        print("\nLIVE reflog of this branch, newest seven days (read-only):")
        for day, c in out["live_reflog"].items():
            print(f"  {day}: " + ", ".join(f"{k} {n}" for k, n in sorted(c.items())))
    ok = all(v["result"] == "RED" for v in out["plants"].values())
    print("\nALL PLANTS RED" if ok else "\nA PLANT WAS NOT CAUGHT")
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
