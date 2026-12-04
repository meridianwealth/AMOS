r"""THE ADDENDUM NUMBER ISSUER's door (F192 / CL-1069, session A5, 2026-12-04).

    py -3.14 tools/addendum_number.py take --session ID [--purpose TEXT]
    py -3.14 tools/addendum_number.py release N --session ID --why TEXT
    py -3.14 tools/addendum_number.py status [--open]

`take` prints ONE number: write `## Addendum N` with it, and cite it anywhere,
before or after the ledger lands. It is one more than the highest number the
working line's ledger carries or the store ever issued, issued under one lock,
so no two sessions are ever given the same one. A number is never reissued,
even when released, because it may already be cited: a released or abandoned
number is a gap, and `status` lists it.

`tools/safe_commit.py` refuses a landing whose NEW addendum carries a number
another session was issued, and rebases a ledger built on an older line onto
the line as it stands. The mechanism and its proof are in
`adaptive_apex/governance/addendum_number.py`; the research note is
`research/R-CL1069-addendum-number-race.md`.

The store is `<git common dir>/amos-addendum-numbers/numbers.jsonl`, one for
the repository and every worktree of it. Exit 0 done, 1 refused.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import addendum_number as AN  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402


def line_ledger(repo: str) -> str:
    """The ledger as the WORKING LINE carries it: the main tree's branch, which a
    worktree's own branch only fast-forwards behind."""
    main = SC.working_tree_main(repo)
    head = SC.rev(repo, SC.branch_ref(str(main)) if main is not None else SC.branch_ref(repo))
    return SC.show(repo, head, AN.LEDGER) or ""


def main(argv=None, repo: str = None, now: str = None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    t = sub.add_parser("take")
    t.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    t.add_argument("--purpose", default="")
    r = sub.add_parser("release")
    r.add_argument("n", type=int)
    r.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    r.add_argument("--why", required=True)
    s = sub.add_parser("status")
    s.add_argument("--open", action="store_true", help="only numbers issued and not landed")
    a = ap.parse_args(argv)
    repo = str(repo or REPO)
    # S8: the clock is read here, at the door, and threaded into the issuer
    at = now or _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        store = AN.store_path(repo)
        if a.verb == "take":
            n = AN.take(store, line_ledger(repo), a.session, at=at, purpose=a.purpose)
            print(n)
            print(f"  issued to {a.session}: write `## Addendum {n} — ...` and cite {n}; "
                  f"never reissued (release it with `release {n}` if abandoned)", file=sys.stderr)
            return 0
        if a.verb == "release":
            AN.release(store, a.n, a.session, at=at, why=a.why)
            print(f"addendum {a.n} RELEASED by {a.session}: a gap, never reissued")
            return 0
        rows = AN.status(AN.read_rows(store), line_ledger(repo))
        shown = [x for x in rows if not a.open or x["state"] == AN.OPEN]
        for x in shown:
            print(f"{x['n']:>6}  {x['state']:<8}  {x.get('session', '?'):<8}  {x.get('at', '')}  "
                  f"{x.get('purpose', '')}")
        print(f"{len(shown)} number(s); store {store}")
        return 0
    except AN.Refused as exc:
        print(f"REFUSED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
