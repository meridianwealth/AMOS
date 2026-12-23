r"""Is a handed cluster DONE? Verify it, and close it if it is (F91 / CL-305).

    py -3.14 tools/handoff_check.py F91-SESSION-ACCOUNTABILITY            # verify, write nothing
    py -3.14 tools/handoff_check.py F91-SESSION-ACCOUNTABILITY --close --session ID
    py -3.14 tools/handoff_check.py --closed                              # re-verify every CLOSED one, write nothing
    py -3.14 tools/handoff_check.py F91-... --no-tests                    # the five cheap checks only

Addendum 773: a build handed to a session is FINISHED by that session, and
the session may close its own assignment. This runs the six checks of
`adaptive_apex/governance/handoff_check.py`: rows (R), board (B), tests at
HEAD (T), addendum (A), LEFTOVERS (L) and the hand-off report (H).

`--close` writes `closed` only on PASS, and only for the session that owns the
assignment. A FAIL leaves the assignment OPEN and prints what is missing. The
nightly re-verifies CLOSED assignments and reopens any that no longer hold
(`adaptive_apex/health/assignment_health.py`).

The date is read once, here at the edge; nothing downstream reads a clock.
Exit 0 PASS (and closed when asked), 1 FAIL, 2 misuse.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS        # noqa: E402
from adaptive_apex.governance import handoff_check as HC      # noqa: E402


def print_causes(v: dict, cur) -> None:
    """F140 / CL-599: one RED CAUSE line per red (OWN, PEER, ENV or UNKNOWN), BEFORE the verdict line, so the
    queue's record carries it. It never changes the verdict, and a failure to locate is printed, never raised."""
    import time
    phase("red cause started")
    try:
        from adaptive_apex.governance import red_cause as RC
        from adaptive_apex.governance import red_cause_probe as RP
        # F233 / CL-878: the clock is read here, at the edge, and threaded in (S8); it only times, never decides
        for c in RP.close_causes(v, closer=cur.session, handed_on=cur.handed_on, repo=HC.REPO, clock=time.monotonic):
            print(RC.line(c))
    except Exception as exc:                                    # noqa: BLE001 - attribution never decides a close
        print(f"  red cause: not located ({type(exc).__name__}: {exc})")
    phase("red cause finished")


def phase(word: str) -> None:
    """F233 / CL-878: one UTC stamp per phase of a close (verify, red cause), so the record shows where its hours
    went. A plain indented line; the queue's readers (`close_queue.read_outcome`) ignore it.

    F237 / CL-891: `verify` is told to call this for checks T and G apart and for the long parts inside them, and
    the line is built by `close_phases.stamp_line`, the same function its reader is tested against. `word` is
    "<phase name> started" or "<phase name> finished". The clock is read here, at the edge (S8)."""
    from adaptive_apex.governance import close_phases as CP
    name, _, edge = word.rpartition(" ")
    print(CP.stamp_line(name, edge, _dt.datetime.now(_dt.timezone.utc)), flush=True)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cluster", nargs="?")
    ap.add_argument("--close", action="store_true")
    ap.add_argument("--session")
    ap.add_argument("--closed", action="store_true",
                    help="re-verify every CLOSED assignment (read-only)")
    ap.add_argument("--no-tests", action="store_true")
    ap.add_argument("--gates-at", help="F140: the commit check G reads as the fold's head; the close queue "
                                       "fixes it at submission (ignored and said so if the fold has moved past it)")
    ap.add_argument("--submitted-at", help="F347 / CL-1463 (W3): the commit the session SUBMITTED; T re-reads an "
                                           "unexcused red there and at the fold's base. The close queue passes it")
    ap.add_argument("--submitted-t", help="F347 / CL-1463: the submit's instant (ISO), for the vault at the submit")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    # F118 / CL-535: line-buffered, so a close redirected to a file shows its lines as they happen
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    on = _dt.date.today().isoformat()
    if a.close:         # F140: told, never stopped, so a close still works if the queue does not
        from adaptive_apex.governance import close_queue as CQ
        if not os.environ.get(CQ.RUNNER_ENV):
            print(f"NOTE: this close is off the queue, holds this session and competes for gate slots. {CQ.ROUTE_LINE}",
                  flush=True)
    state = AS.load()
    if a.closed:
        bad = 0
        for c, hist in sorted(state.items()):
            if hist[-1].state != "CLOSED":
                continue
            v = HC.verify(c, state=state, run_tests=not a.no_tests)
            bad += not v["passed"]
            print("\n".join(HC.render(v)))
        return 1 if bad else 0
    if not a.cluster:
        ap.error("name a cluster, or --closed")
    # CL-421 (addendum 937): the fold's gates are rerun at --close only
    if a.close and not a.json:
        phase("verify started")
    v = HC.verify(a.cluster, state=state, run_tests=not a.no_tests,
                  run_gates=bool(a.close) and not a.no_tests, gates_at=a.gates_at,
                  submitted_at=a.submitted_at, submitted_t=a.submitted_t,
                  phase_f=phase if (a.close and not a.json) else None)     # CL-891: T and G stamped apart
    if a.close and not a.json:
        phase("verify finished")
    print(json.dumps(v, indent=1, default=str) if a.json else "\n".join(HC.render(v)))
    if not a.json:      # F347 / CL-1463 (W3): each named red, one line the queue keeps for CL-1457's drafter
        from adaptive_apex.governance import t_three_point as TP
        for n, d in (v.get("named_reds") or {}).items():
            print(TP.line(n, d["reading"], d["detail"]), flush=True)
    if not a.json:      # F231 / CL-881 (R-CL881-1, PROVISIONAL): told, never refused, while provisional
        try:
            from tools.breaktest_register import status_line, store_path
            from adaptive_apex.research import breaktest_record as BR
            print(status_line(BR._read(store_path()), a.cluster))
        except Exception as exc:                               # an advisory never fails the check
            print(f"BREAK TEST (R-CL881-1, advisory): unread ({type(exc).__name__}: {str(exc)[:120]})")
    if a.close:
        cur = AS.current(a.cluster, state=state)
        if not a.session:
            print("REFUSED: --close needs --session (the owning session closes its own assignment)")
            return 2
        if cur is None or cur.session != a.session:
            print(f"REFUSED: {a.cluster} is owned by {cur.session if cur else 'nobody'}, "
                  f"not {a.session}")
            return 2
        if a.no_tests:
            print("REFUSED: --close runs the tests; drop --no-tests")
            return 2
        if cur.state != "OPEN":
            # CL-355 (logged by prod-e0): a re-verify of a closed assignment is
            # a normal act; it reports the verdict and writes nothing
            print(f"ALREADY {cur.state}: {a.cluster} ({cur.session}, closed {cur.closed_on}); "
                  + ("this re-verify PASSES; nothing written" if v["passed"] else
                     "this re-verify no longer verifies - the nightly reopens it; nothing written"))
            return 0 if v["passed"] else 1
        if not v["passed"]:
            print_causes(v, cur)
            print(f"NOT CLOSED: {a.cluster} stays OPEN to {cur.session} — finish what is listed above")
            return 1
        AS.close(a.cluster, by=a.session, on=on, verdict=v)
        print(f"CLOSED {a.cluster} ({cur.session}, {on}); the nightly re-verifies it")
    return 0 if v["passed"] else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
