"""F257 / CL-946 -- the gate for R-CL946-5's batched close in SHADOW (research/R-CL946-close-queue-backlog.md
section 35, the pre-registration committed at 52ccee96 before this file).

It runs the batch's own functions (`adaptive_apex/governance/batch_close.py`) on a PLANTED repository of 16 commits,
each carrying a `Commit-Session` trailer, with the gate a small script run at each probed commit in a fresh checkout.
Each seed draws the planted commit k and the sessions' assignment to four clusters.

Plants, each RED on a naive reader (one that blames the window's NEWEST commit for every new failure), each to be
read right by the batch:
  P1 a planted culprit at k: the bisection names k, and only k's cluster is BLOCKED
  P2 ENV: red at both ends with no change: never attributed
  P3 LOAD: non-GREEN in the lane, GREEN alone: never attributed, never bisected
  P4 an empty window: a new failure with zero commits: no attribution
  P5 an impact miss: the first bad commit touches no path in the gate's closure: UNATTRIBUTED
  P6 a commit outside any cluster: NAMED, and no cluster BLOCKED
  TWIN an all-GREEN window: every enrolled cluster CLOSABLE
VOID (exit 1) if any plant reads wrong or the twin reads red; repaired under a new pre-registration, never in place.

Synthetic only: reads no store, writes only temporary planted repositories (removed after) and the record named by
--out, never the wall clock. Run after this file's own commit.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import batch_close as BC         # noqa: E402
from adaptive_apex.governance import git_env                   # noqa: E402

R24 = {
    "red": ["P1 planted culprit at k (the naive reader names commit 16)",
            "P2 ENV: red at both ends, no change", "P3 LOAD: GREEN alone", "P4 empty window",
            "P5 impact miss", "P6 a commit outside any cluster"],
    "green": ["TWIN: an all-GREEN window, every enrolled cluster CLOSABLE"],
    "same_path": "every plant and the twin run batch_close.attribute / verdicts on the same planted repository "
                 "builder, the gate run at each probe in a fresh checkout; only the planted change differs",
    "seeds": {"fixed": [946, 20261204], "fresh": "the run day as YYYYMMDD, passed with --run-on, reported and judged"},
    "PREREG": "52ccee96", "COMMITS": 16, "SESSIONS": ["S0", "S1", "S2", "S3"], "OUTSIDER": "amos-assistant",
    "K_RANGE": (2, 15),
}
GATE = "scripts/mc_planted.py"
CORE = "adaptive_apex/planted/core.py"
DOC = "docs/planted.md"
DATA = "data/planted.txt"
CLOSURE = {CORE}
GATE_SRC = ("import pathlib, sys\n"
            "red = 'BROKEN' in pathlib.Path('adaptive_apex/planted/core.py').read_text()\n"
            "red = red or 'BROKEN' in pathlib.Path('data/planted.txt').read_text()\n"
            "red = red or pathlib.Path('ENV_RED').exists()\n"
            "sys.exit(1 if red else 0)\n")


def _git(repo, *args, env=None):
    e = dict(git_env.scrubbed(), **(env or {}))
    r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=plant", "-c", "user.email=plant@invalid",
                        "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, env=e)
    if r.returncode:
        raise RuntimeError(f"git {args[0]}: {r.stderr.strip()}")
    return r.stdout


def _write(root: Path, rel: str, text: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def build(root: Path, *, n: int, k: int, sessions, breaks: str):
    """A repository: a base commit (state 0), then n commits; commit k (1-based) plants `breaks`."""
    _git(root, "init", "-q", "-b", "main")
    _write(root, GATE, GATE_SRC)
    _write(root, CORE, "VALUE = 0\n")
    _write(root, DOC, "doc 0\n")
    _write(root, DATA, "ok\n")
    _git(root, "add", "-A")
    t0 = 1_764_800_000
    _git(root, "commit", "-q", "-m", "base", env={"GIT_COMMITTER_DATE": f"{t0} +0000", "GIT_AUTHOR_DATE": f"{t0} +0000"})
    for i in range(1, n + 1):
        if i == k and breaks == "core":
            _write(root, CORE, f"VALUE = {i}  # BROKEN\n")
        elif i == k and breaks == "data":
            _write(root, DATA, "BROKEN\n")
        else:
            _write(root, DOC, f"doc {i}\n")
        _git(root, "add", "-A")
        who = sessions[i - 1]
        msg = f"commit {i}" + (f"\n\nCommit-Session: {who}" if who else "")
        _git(root, "commit", "-q", "-m", msg, env={"GIT_COMMITTER_DATE": f"{t0 + i} +0000",
                                                    "GIT_AUTHOR_DATE": f"{t0 + i} +0000"})
    base = _git(root, "rev-list", "--max-parents=0", "HEAD").strip()
    shas = _git(root, "rev-list", "--reverse", "--first-parent", f"{base}..HEAD").split()
    return base, [BC.Commit(s, t0 + i + 1, sessions[i], "2026-12-05") for i, s in enumerate(shas)]


def run_gate(root: Path, sha: str, env_red: bool) -> bool:
    """Red (True) or green (False): the gate in a fresh checkout of `sha`."""
    d = Path(tempfile.mkdtemp(prefix="mc946-probe-"))
    try:
        for rel in _git(root, "ls-tree", "-r", "--name-only", sha).split():
            _write(d, rel, _git(root, "show", f"{sha}:{rel}"))
        if env_red:
            (d / "ENV_RED").write_text("x", encoding="utf-8")
        return subprocess.run([sys.executable, "-I", GATE], cwd=str(d)).returncode != 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


def claims():
    return [{"verb": "claim", "session": s, "cluster": f"F{j}-PLANT", "on": "2026-12-04"}
            for j, s in enumerate(R24["SESSIONS"])]


def plant(seed: int, name: str, tmp: Path) -> dict:
    rng = random.Random(f"{seed}:{name}")
    n = 0 if name == "P4" else R24["COMMITS"]
    k = rng.randint(*R24["K_RANGE"])
    sessions = [rng.choice(R24["SESSIONS"]) for _ in range(n)]
    if name == "P6":
        sessions[k - 1] = R24["OUTSIDER"] if rng.random() < 0.5 else None
    breaks = {"P1": "core", "P5": "data", "P6": "core"}.get(name, "none")
    root = tmp / name
    root.mkdir()
    base, window = build(root, n=n, k=k, sessions=sessions, breaks=breaks)
    env_red = name in ("P2", "P4")             # P4: the new failure reproduces at a tip with no commit before it
    states = [base] + [c.sha for c in window]

    def red_at(i):
        return run_gate(root, states[i], env_red)
    solo = "GREEN" if name in ("P3", "TWIN") else ("RED" if red_at(len(window)) else "GREEN")
    f = BC.attribute(GATE, solo, window, red_at=red_at,
                     changed_of=lambda s: _git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", s).split(),
                     closure=CLOSURE, claims=claims())
    queued = [{"id": f"F{j}-job", "cluster": f"F{j}-PLANT"} for j in range(4)]
    ok_all = {q["cluster"]: {c: True for c in BC.CHEAP} for q in queued}
    findings = [] if name == "TWIN" else [f]
    closes = BC.verdicts(queued, findings, owned_baseline={}, cheap=ok_all)
    blocked = sorted(c["cluster"] for c in closes if c["verdict"] == BC.BLOCKED)
    naive = window[-1].sha if window else None
    culprit = window[k - 1].sha if window and breaks != "none" else None
    want_cluster = (f"F{R24['SESSIONS'].index(sessions[k - 1])}-PLANT"
                    if name == "P1" else None)
    if name == "P1":
        right = f.outcome == BC.CULPRIT and f.commit == culprit and blocked == [want_cluster]
        naive_wrong = naive != culprit
    elif name == "P2":
        right = f.outcome == BC.ENV and f.cluster is None and not blocked
        naive_wrong = True                     # the naive reader blames the newest commit for an ENV red
    elif name == "P3":
        right = f.outcome == BC.LOAD and not blocked
        naive_wrong = True
    elif name == "P4":
        right = f.outcome in (BC.UNKNOWN, BC.ENV) and f.commit is None and not blocked
        naive_wrong = True                     # no commit to blame: the naive reader cannot answer
    elif name == "P5":
        right = f.outcome == BC.UNATTRIBUTED and f.commit == culprit and not blocked
        naive_wrong = True
    elif name == "P6":
        right = f.outcome == BC.NAMED and f.commit == culprit and f.cluster is None and not blocked
        naive_wrong = True
    else:
        right = not blocked
        naive_wrong = False
    return {"plant": name, "k": k, "outcome": f.outcome, "commit_index": (
        [c.sha for c in window].index(f.commit) + 1 if f.commit else None), "blocked": blocked,
        "probes": len(f.probes), "right": right, "naive_wrong": naive_wrong}


def run_seed(seed: int) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix=f"mc946-{seed}-"))
    try:
        rows = [plant(seed, p, tmp) for p in ("P1", "P2", "P3", "P4", "P5", "P6", "TWIN")]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    plants_ok = all(r["right"] and r["naive_wrong"] for r in rows if r["plant"] != "TWIN")
    twin_ok = all(r["right"] for r in rows if r["plant"] == "TWIN")
    return {"seed": seed, "rows": rows, "verdict": "PASS" if plants_ok and twin_ok else "VOID"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-on", help="YYYY-MM-DD: the fresh seed is this day as YYYYMMDD")
    ap.add_argument("--seed", type=int, action="append", help="run only these seeds")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or list(R24["seeds"]["fixed"]) + ([int(a.run_on.replace("-", ""))] if a.run_on else [])
    res = {"R24": {k: v for k, v in R24.items() if k in ("PREREG", "COMMITS", "K_RANGE")},
           "seeds": [run_seed(s) for s in seeds]}
    res["verdict"] = "GREEN" if all(s["verdict"] == "PASS" for s in res["seeds"]) else "RED"
    for s in res["seeds"]:
        print(f"seed {s['seed']}: {s['verdict']}")
        for r in s["rows"]:
            print(f"  {r['plant']}: k={r['k']} {r['outcome']} at {r['commit_index']} blocked={r['blocked']} "
                  f"probes={r['probes']} right={r['right']} naive_wrong={r['naive_wrong']}")
    print(f"VERDICT {res['verdict']}")
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(res, indent=1), a.out)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
