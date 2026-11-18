r"""WORKTREE — the estate's ONE way to add, move, sync, list and remove a
session's worktree (ARCH-06 §28.F (i), (iii), (iv) v1.7, ledger addendum 932;
F119 / CL-429). Never `git worktree remove` by hand in this estate: it deletes
the store behind any junction it finds, forced or not (R-GIT-4 E6, measured).

    py -3.14 tools/worktree.py add    SESSION --by WHO --why TEXT [--path P] [--on DATE]
    py -3.14 tools/worktree.py remove PATH    --by WHO --why TEXT [--on DATE]
    py -3.14 tools/worktree.py rebind SESSION NEWPATH --by WHO --why TEXT [--on DATE]
    py -3.14 tools/worktree.py sync   [PATH]          # fast-forward a tree to the working line
    py -3.14 tools/worktree.py list                   # every tree, who is bound to it, branches with no tree
    py -3.14 tools/worktree.py clear  SESSION [--park] [--on DATE]   # a session branch no tree holds (CL-594)
    py -3.14 tools/worktree.py gate   GATE [GATE ...] [--path TREE | --commit SHA] [--keep] [--on DATE]

`clear` (CL-594) deletes a session branch no tree has checked out once every
commit on it is on the working line; with `--park` an unlanded one is MOVED to
`refs/parked/s/<session>/...`, never deleted. `add` and `remove` do the same
for the branch they meet or leave behind, and take `--park` too.
`gate` (CL-605) runs one or more `scripts/` gates at a snapshot of the tree's
working state (or at `--commit`) in a fresh ESTATE COPY, through the close's
own harness, and prints each verdict; the copy is removed after unless
`--keep`. Nothing is landed, no ref moves, no verdict is recorded.

`add` makes a plain worktree beside the repository (`wt-<session>`, branch
`s/<session>`) at the working line's tip and binds the session to it on the
board; hand the session its cluster with `tools/assignments.py hand --tree`.
In the tree, land ONLY through `tools/safe_commit.py`: it lands onto the
working line, refuses a path the working line changed since the tree's base
(naming who changed it), and fast-forwards the tree behind the landing.
`remove` refuses a tree with a junction or link, uncommitted, untracked or
ignored work, or commits the working line lacks, and records `unbound`.
The date is read once, here at the edge, unless `--on` gives it.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root as LR           # noqa: E402
from adaptive_apex.governance import worktrees as WT           # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a_ = sub.add_parser("add")
    a_.add_argument("session"); a_.add_argument("--path")
    rm = sub.add_parser("remove")
    rm.add_argument("path")
    rb = sub.add_parser("rebind")
    rb.add_argument("session"); rb.add_argument("newpath")
    for p in (a_, rm, rb):
        p.add_argument("--by", required=True); p.add_argument("--why", required=True); p.add_argument("--on")
    for p in (a_, rm):
        p.add_argument("--park", action="store_true")
    sy = sub.add_parser("sync")
    sy.add_argument("path", nargs="?", default=None)
    sub.add_parser("list")
    cl = sub.add_parser("clear")
    cl.add_argument("session"); cl.add_argument("--park", action="store_true"); cl.add_argument("--on")
    gt = sub.add_parser("gate")
    gt.add_argument("gates", nargs="+")
    gt.add_argument("--path", default=None); gt.add_argument("--commit", default=None)
    gt.add_argument("--keep", action="store_true"); gt.add_argument("--on")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    main_tree = LR.live_root(REPO)
    on = getattr(a, "on", None) or _dt.date.today().isoformat()
    try:
        if a.cmd == "add":
            # F119 / CL-643: the session MAKING the tree must have a declared
            # name; --session names the session it is made for
            from adaptive_apex.governance import session_binding as _SB
            why_not = _SB.actor_refusal()
            if why_not:
                print(why_not)
                return 1
            notes: list = []
            p = WT.add(main_tree, a.session, by=a.by, on=on, why=a.why, path=a.path, park=a.park, notes=notes)
            for n in notes:
                print(f"  {n}")
            print(f"ADDED {p} for {a.session} on branch {WT.BRANCH_PREFIX}{a.session} at the working line's "
                  f"tip; bound on the board. Hand the cluster with tools/assignments.py hand --tree {p}")
        elif a.cmd == "remove":
            notes = []
            gone = WT.remove(main_tree, a.path, by=a.by, on=on, why=a.why, park=a.park, notes=notes)
            for n in notes:
                print(f"  {n}")
            print(f"REMOVED {a.path} (rmtree and git worktree prune); unbound: {', '.join(gone) or 'nobody'}")
        elif a.cmd == "clear":
            note = WT.clear(main_tree, a.session, on=on, park=a.park)
            print(note or f"nothing to clear: no branch {WT.BRANCH_PREFIX}{a.session}")
        elif a.cmd == "gate":
            from adaptive_apex.governance import gate_copy as GC
            try:
                if a.commit:
                    commit = a.commit
                else:
                    tree = a.path or os.getcwd()
                    commit = GC.snapshot(tree)
                    print(f"  snapshot of {tree}: {commit[:12]} (unreferenced; nothing landed)")
                res = GC.run(commit, a.gates, on=on, keep=a.keep)
            except GC.GateCopyRefused as exc:
                print(f"NOT RUN: {exc}")
                return 2
            for ln in GC.verdict_lines(res):
                print(ln)
            print(f"  copy {'removed' if res['removed'] else 'KEPT at ' + res['copy']}"
                  + (f" ({res['left']})" if res.get("left") and not a.keep else ""))
            return 0 if all(r.get("verdict") == "GREEN" for r in res["results"].values()) else 1
        elif a.cmd == "rebind":
            p = WT.rebind(main_tree, a.session, a.newpath, by=a.by, on=on, why=a.why)
            print(f"MOVED {a.session}'s tree to {p} and rebound it on the board")
        elif a.cmd == "sync":
            tree = a.path or os.getcwd()
            ok, words = WT.sync(main_tree, tree)
            print(("SYNCED " if ok else "NOT SYNCED ") + f"{tree}: {words}")
            return 0 if ok else 1
        elif a.cmd == "list":
            from adaptive_apex.governance import assignments as AS
            au = WT.audit(main_tree, AS._rows(AS.ledger_path()))
            for t in au.trees:
                print(f"  {t}")
            for f in au.findings:
                print(f"  FINDING: {f}")
            for b in au.branches:
                print(f"  BRANCH: {b}")
    except WT.WorktreeRefused as exc:
        print(str(exc) if str(exc).startswith("REFUSED") else WT.refusal(str(exc)))
        return 1
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
