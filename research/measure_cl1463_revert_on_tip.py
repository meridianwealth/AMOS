"""CL-1463 (F347) option X: does a fold's own code revert cleanly on the tip its close read?

Read-only on every working tree: each revert is a `git merge-tree --write-tree` (it writes objects only, never a
ref, an index or a file), chained with `git commit-tree` over dangling commits that no ref names (git's gc drops
them). For each finished NOT_CLOSED close since --since whose only failing check is T:
  * the fold's commits: first-parent commits from the hand date to the run's tip whose `Commit-Session` trailer is
    the submitting session (handoff_check.fold_commits' rule), newest first;
  * the tip: the `repinned` event's pin for the run, else the submitted `at_head`;
  * each fold commit is reverted on the running tree, newest first; the first conflict stops the chain.
Prints per close: fold commits, reverted cleanly or the first conflicting commit, and the totals.

Vault commits are NOT read here: the vault repository is separate and a revert there is measured apart.

Usage: py -3.14 research/measure_cl1463_revert_on_tip.py [--since 2026-12-14]
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

LIVE = Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
REPO = Path(__file__).resolve().parents[1]


def git(*a) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True, encoding="utf-8")


def bad_checks(lines):
    return {s.strip()[4:].split()[0] for s in lines or [] if s.strip().startswith("BAD ") and "NOT RUN" not in s}


def fold_commits(session: str, since: str, tip: str):
    out = git("log", f"--since={since} 00:00", "--first-parent",
              "--format=%H%x00%(trailers:key=Commit-Session,valueonly)", tip).stdout
    shas = []
    for rec in out.split("\n"):
        if "\x00" in rec:
            sha, who = rec.split("\x00", 1)
            if who.strip() == session:
                shas.append(sha)
    return shas


def revert_chain(tip: str, commits):
    """Revert each commit (newest first) onto the running commit; (n reverted, first conflicting sha or None)."""
    cur = tip
    for i, c in enumerate(commits):
        parent = git("rev-parse", f"{c}^").stdout.strip()
        r = git("merge-tree", "--write-tree", f"--merge-base={c}", cur, parent)
        if r.returncode != 0:
            return i, c
        tree = r.stdout.split("\n", 1)[0].strip()
        cur = git("commit-tree", tree, "-p", cur, "-m", "measure_cl1463 revert (dangling)").stdout.strip()
    return len(commits), None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-14")
    a = ap.parse_args(argv)
    rows = [json.loads(l) for l in (LIVE / "data/governance/close_queue.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    sub = {r["id"]: r for r in rows if r.get("event") == "submitted"}
    pins = {}
    for r in rows:
        if r.get("event") == "repinned" and r.get("at_head"):
            pins[r["id"]] = r["at_head"]
    hands = {}
    for r in (json.loads(l) for l in (LIVE / "data/governance/assignments/assignments.jsonl")
              .read_text(encoding="utf-8").splitlines() if l.strip()):
        if r.get("event") == "handed" and r.get("cluster"):
            hands.setdefault(r["cluster"], []).append(str(r.get("on", ""))[:10])
    tot = {"closes": 0, "no_fold_commit": 0, "clean": 0, "conflict": 0, "unreadable": 0}
    for r in rows:
        if not (r.get("event") == "finished" and str(r.get("t", "")) >= a.since
                and r.get("outcome") == "NOT_CLOSED" and bad_checks(r.get("lines")) == {"T"}):
            continue
        s = sub.get(r["id"], {})
        tip = pins.get(r["id"]) or s.get("at_head")
        st = str(s.get("t", ""))[:10]
        hd = sorted(d for d in hands.get(s.get("cluster"), []) if d and d <= st)
        tot["closes"] += 1
        if not tip or not hd or git("cat-file", "-e", f"{tip}^{{commit}}").returncode != 0:
            tot["unreadable"] += 1
            print(f"{r['id']}: UNREADABLE (tip {tip}, hand {hd[-1:] or None})")
            continue
        fc = fold_commits(s.get("session", ""), hd[-1], tip)
        if not fc:
            tot["no_fold_commit"] += 1
            print(f"{r['id']}: no fold commit by {s.get('session')} since {hd[-1]}")
            continue
        n, bad = revert_chain(tip, fc)
        if bad is None:
            tot["clean"] += 1
            print(f"{r['id']}: {len(fc)} fold commit(s) revert cleanly on tip {tip[:8]}")
        else:
            tot["conflict"] += 1
            print(f"{r['id']}: CONFLICT at {bad[:8]} after {n} of {len(fc)} on tip {tip[:8]}")
    print("totals:", tot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
