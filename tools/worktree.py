r"""WORKTREE — the estate's ONE way to add, move, sync, list and remove a
session's worktree (ARCH-06 §28.F (i), (iii), (iv) v1.7, ledger addendum 932;
F119 / CL-429). Never `git worktree remove` by hand in this estate: it deletes
the store behind any junction it finds, forced or not (R-GIT-4 E6, measured).

    py -3.14 tools/worktree.py add    SESSION --by WHO --why TEXT [--path P] [--on DATE]
    py -3.14 tools/worktree.py remove PATH    --by WHO --why TEXT [--on DATE]
    py -3.14 tools/worktree.py rebind SESSION NEWPATH --by WHO --why TEXT [--on DATE]
    py -3.14 tools/worktree.py sync   [PATH]          # fast-forward a tree to the working line
    py -3.14 tools/worktree.py list                   # every tree, and who is bound to it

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
    sy = sub.add_parser("sync")
    sy.add_argument("path", nargs="?", default=None)
    sub.add_parser("list")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    main_tree = LR.live_root(REPO)
    on = getattr(a, "on", None) or _dt.date.today().isoformat()
    try:
        if a.cmd == "add":
            p = WT.add(main_tree, a.session, by=a.by, on=on, why=a.why, path=a.path)
            print(f"ADDED {p} for {a.session} on branch {WT.BRANCH_PREFIX}{a.session} at the working line's "
                  f"tip; bound on the board. Hand the cluster with tools/assignments.py hand --tree {p}")
        elif a.cmd == "remove":
            gone = WT.remove(main_tree, a.path, by=a.by, on=on, why=a.why)
            print(f"REMOVED {a.path} (rmtree and git worktree prune); unbound: {', '.join(gone) or 'nobody'}")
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
    except WT.WorktreeRefused as exc:
        print(str(exc) if str(exc).startswith("REFUSED") else WT.refusal(str(exc)))
        return 1
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
