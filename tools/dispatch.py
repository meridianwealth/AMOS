r"""The live dispatcher (F160 / CL-658): the next approved cluster for a free
session, and the hand in one act.

    py -3.14 tools/dispatch.py next --session A3                 # read-only: what it WOULD hand, and would its claim wait
    py -3.14 tools/dispatch.py hand --session A3 --by amos-assistant [--on DATE]   # worktree + hand with tree, one act
    py -3.14 tools/dispatch.py batch show
    py -3.14 tools/dispatch.py batch propose                      # read-only: a DRAFT batch, exclusions named (CL-1001)
    py -3.14 tools/dispatch.py batch approve --id B-2026-11-11 --on 2026-11-11 --by amos-assistant \
        --quote "<Hussain's word, verbatim>" F14-VENDOR-FETCH-AND-TIME F135-T2-UNKNOWN-ORDER ...
    py -3.14 tools/dispatch.py batch withdraw --id B-2026-11-11 --by amos-assistant --why TEXT

`next` writes nothing. `hand` hands ONLY the cluster `next` names, ONLY from
the current approved batch, ONLY to a free session (every open hand of it has
a submitted close). A batch is written by amos-assistant alone (R-CL658-1,
PROVISIONAL); after the hand, the session is cleared and its start hook
prints "YOUR NEXT CLUSTER" (R-CL658-2, RULED option (b): the hook runs on
/clear); /build-method's tool prints the same line. Module:
`adaptive_apex/governance/dispatcher.py`. The date is read once, here at the
edge, unless `--on` gives it.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import dispatcher as D           # noqa: E402


def _actor():
    """(refusal words or None, the observed Claude Code session's name or None)."""
    from adaptive_apex.governance import session_identity as SI
    r = SI.live_reading(None)
    return r.refusal, (r.observed.name if r.observed is not None else None)


def _line(live) -> dict:
    from adaptive_apex.governance import promotion as P
    return P.read_line(live, live)


def _provisional(live):
    """F247 / CL-947: the provisional-build admission the pick reads (`provisional_build.dispatch_reader`). A
    failure to build it is raised at the first admission, inside `read_world`, which names it in COULD NOT READ."""
    try:
        from adaptive_apex.governance import provisional_build as PB
        return PB.dispatch_reader(str(live))
    except Exception as exc:                    # noqa: BLE001 - named by read_world
        def _unread(*_a, exc=exc, **_k):
            raise exc
        return _unread


def _notes(live):
    """CL-751: the research record the pick reads (`fix_loop.recorded_notes(`). A failure to read it is raised at
    the first lookup, inside `read_world`, which names it in COULD NOT READ."""
    try:
        from adaptive_apex.health import fix_loop as FL
        return FL.recorded_notes(live)
    except Exception as exc:                    # noqa: BLE001 - named by read_world
        def _unread(_key, exc=exc):
            raise exc
        return _unread


def _noted():
    """F265 / CL-1019: check R's reading of the rows a committed fold note disposes (`handoff_check.noted_reader`),
    so a finished cluster's hand reads CLOSING, not REOPENED. None when it cannot be made: rows read as before."""
    try:
        from adaptive_apex.governance import handoff_check as HC
        return HC.noted_reader()
    except Exception:                           # noqa: BLE001 - the reading of before
        return None


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("next", help="read-only: the next approved cluster for a session")
    n.add_argument("--session", required=True)
    h = sub.add_parser("hand", help="the one-act hand: tree, then hand with tree")
    h.add_argument("--session", required=True); h.add_argument("--by", required=True)
    h.add_argument("--on")
    b = sub.add_parser("batch")
    bs = b.add_subparsers(dest="bcmd", required=True)
    bs.add_parser("show")
    bs.add_parser("propose", help="read-only (F265 / CL-1001): a DRAFT batch from the register and the waves, "
                                  "every excluded cluster named with its reason")
    ba = bs.add_parser("approve")
    ba.add_argument("--id", required=True); ba.add_argument("--on", required=True)
    ba.add_argument("--by", required=True); ba.add_argument("--quote", required=True)
    ba.add_argument("--why", default=""); ba.add_argument("clusters", nargs="+")
    bw = bs.add_parser("withdraw")
    bw.add_argument("--id", required=True); bw.add_argument("--by", required=True)
    bw.add_argument("--why", required=True); bw.add_argument("--on")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from adaptive_apex.governance import live_root as LR
    live = Path(LR.live_root(REPO))
    path = D.batch_path(live)
    try:
        if a.cmd == "next":
            for line in D.render(D.read_world(a.session, live=live, notes=_notes(live), provisional=_provisional(live),
                                              noted=_noted())):
                print(line)
            return 0
        if a.cmd == "hand":
            why_not, _name = _actor()
            if why_not:
                print(why_not)
                return 1
            on = a.on or _dt.date.today().isoformat()
            with D.hand_lock(live):      # CL-667: the read and the hand are one act
                r = D.read_world(a.session, live=live, notes=_notes(live), provisional=_provisional(live),
                                 noted=_noted())
                for line in D.render(r):
                    print(line)
                done = D.dispatch(a.session, by=a.by, on=on, main=live, live=live,
                                  line=_line(live), reading=r)
            for line in done["done"]:
                print(line)
            from adaptive_apex.governance.close_queue import ROUTE_LINE
            print(ROUTE_LINE)
            print(f"NEXT FOR {a.session}: {D.NEXT_STEP}; its start hook prints YOUR NEXT CLUSTER "
                  "(R-CL658-2, ruled option (b))")
            return 0
        if a.bcmd == "show":
            rows = D.read_rows(path)
            cur = D.current_batch(rows)
            for bid, bb in D.batches(rows).items():
                mark = "CURRENT " if cur and cur.batch_id == bid else "        "
                print(f'{mark}{bid} ({bb.on}, by {bb.by}): {", ".join(bb.clusters)}; Hussain: "{bb.quote}"')
            if cur is None:
                print("no approved batch stands: the dispatcher hands nothing")
            return 0
        if a.bcmd == "propose":                                 # F265 / CL-1001: writes nothing
            r = D.read_world(D.BATCH_WRITER, live=live, notes=_notes(live), propose=True, noted=_noted())
            for line in D.proposal_lines(r.proposal):
                print(line)
            for u in r.unread:
                print(f"COULD NOT READ: {u}")
            return 0
        why_not, name = _actor()
        if why_not:
            print(why_not)
            return 1
        if a.bcmd == "approve":
            from adaptive_apex.governance import handoff_check as H
            row = D.write_batch(path, batch_id=a.id, on=a.on, clusters=a.clusters, quote=a.quote,
                                by=a.by, actor=name, known=H.cluster_table(), why=a.why)
            print(f"APPROVED {row['batch_id']} ({row['on']}): {len(row['clusters'])} cluster(s) - "
                  "the dispatcher hands in --waves order inside it only")
        else:
            D.withdraw_batch(path, batch_id=a.id, on=a.on or _dt.date.today().isoformat(),
                             by=a.by, why=a.why, actor=name)
            print(f"WITHDRAWN {a.id}")
    except D.DispatchRefused as exc:
        print(f"REFUSED: {exc}")
        return 1
    except Exception as exc:                                   # noqa: BLE001 - board refusals
        from adaptive_apex.governance import assignments as AS
        if isinstance(exc, AS.AssignmentRefused):
            print(f"REFUSED: {exc}")
            return 1
        raise
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
