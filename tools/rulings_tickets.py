r"""The session side of the rulings sitting — what Hussain ruled from his phone that no session has
turned into a ledger entry yet, and the act of writing the addendum number back onto the ticket.

    py -3.14 tools/rulings_tickets.py                       # open tickets, newest first, with his verbatim words
    py -3.14 tools/rulings_tickets.py --applied RT-7 --addendum 571 --by "session 2026-10-06"
    py -3.14 tools/rulings_tickets.py --reversed RT-7 --reason "he reversed it in session on ..."
    py -3.14 tools/rulings_tickets.py --all                 # every ticket with its state

Every listing ends with the CONDITIONAL rulings the sitting watches but does not ask (CL-132).

A ticket is the owner's word on the record (`data/alerts/rulings.jsonl`, written by the bot and nothing
else); the SESSION writes the ledger entry by the record's own route — an addendum, or a dated note under
the item's own addendum — quoting the ticket's formulation verbatim, then marks the ticket applied with
that addendum number. The bot tells him the number at his next /tickets. A ticket is never edited: a
reversal is its own row, and it moves the bot's authority ratchet down.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.alerts import rulings as RL  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--applied", metavar="RT-n")
    ap.add_argument("--addendum", type=int)
    ap.add_argument("--by", default="session")
    ap.add_argument("--reversed", metavar="RT-n")
    ap.add_argument("--reason", default="")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    now = time.time(); day = dt.date.fromtimestamp(now).isoformat()
    if a.applied:
        if a.addendum is None:
            print("--applied needs --addendum <n>"); return 2
        r = RL.mark_applied(ROOT, a.applied, addendum=a.addendum, by=a.by, now=now, day=day)
        print("no such ticket" if r is None else f"{a.applied} applied as addendum {a.addendum}")
        return 0 if r else 1
    if a.reversed:
        if not a.reason:
            print("--reversed needs --reason"); return 2
        RL.mark_reversed(ROOT, a.reversed, reason=a.reason, now=now, day=day)
        print(f"{a.reversed} marked reversed; authority ratchet: {RL.authority_rung(ROOT)[0]}")
        return 0
    rows = RL.tickets(ROOT)
    am = RL.applied_map(ROOT)
    sup = RL.superseded_tickets(ROOT)
    shown = [r for r in rows if r.get("kind") == "ticket" and (a.all or r["ticket"] in RL.open_tickets(ROOT) and False or
                                                              (a.all or (r["ticket"] not in am and r["ticket"] not in sup
                                                                         and r.get("disposition") in ("ACCEPT_DEFAULT", "OTHER", "ALREADY_RULED"))))]
    if not shown:
        print("no open tickets")
        _print_watch()
        return 0
    for r in shown:
        if r["ticket"] in sup:
            state = f"SUPERSEDED by {sup[r['ticket']]}" + (f" (had been applied as addendum {am[r['ticket']]}: append a dated note under it)" if r["ticket"] in am else "")
        else:
            state = f"applied → addendum {am[r['ticket']]}" if r["ticket"] in am else "OPEN — awaiting a session"
        if r.get("supersedes"):
            state += f"; supersedes {r['supersedes']}"
        print(f"{r['ticket']}  {r['item']}  [{r['disposition']}]  {state}  ({r['day']})")
        print(f"    item: {r['title'][:140]}")
        print(f"    waits on: {r['waits_on'][:160]}")
        print(f"    FORMULATION (verbatim): {r['formulation']}")
        if r.get("his_words") and r["his_words"] != r["formulation"]:
            print(f"    his words: {r['his_words'][:200]}")
    rung, why = RL.authority_rung(ROOT)
    print(f"\nauthority ratchet: {rung} — {why}")
    _print_watch()
    return 0


def _print_watch() -> None:
    """CL-132: the OPEN fault rows whose ruling is owed only when a trigger holds. The sitting does not ask
    them, so this listing — the first thing a resuming session runs — is where they stay visible."""
    try:
        rows = RL.conditional_watch()
    except Exception as exc:                       # a fault log that cannot be read is said, never silent
        print(f"\nconditional rulings: the fault log could not be read ({exc})")
        return
    print(f"\nconditional rulings WATCHED, not asked ({len(rows)}) — owed the moment the trigger holds:")
    for r in rows:
        print(f"  {r['id']}: {r['clause'][:150]}")
    _print_deferred()
    _print_audit()
    _print_record_gaps()


def _print_deferred() -> None:
    """CL-703: the OPEN rows he ruled while holding their question to a named later occasion. Not asked and
    not handed, so this listing is where they stay visible: the assistant raises each when its occasion comes."""
    try:
        rows = RL.deferred_watch()
    except Exception as exc:                       # a fault log that cannot be read is said, never silent
        print(f"\nrulings DEFERRED to an occasion: the fault log could not be read ({exc})")
        return
    print(f"\nrulings DEFERRED to an occasion ({len(rows)}) - ruled, not asked, not handed; raise each when its "
          f"occasion comes:")
    for r in rows:
        print(f"  {r['id']}: {r['occasion'][:180]}")
    _print_occasion_readings([r["id"] for r in rows])


def _occasion_root():
    """The tree whose stores an occasion is read from: the LIVE tree (`live_root`), never the tree this tool
    runs from. In a worktree the stores are absent by design, so a code-root read would say NOT_YET forever."""
    from adaptive_apex.governance.live_root import live_root
    return live_root(ROOT)


def _print_occasion_readings(deferred_ids) -> None:
    """F72 / CL-1017 (R-CL1017-1, ruled addendum 1549): under the DEFERRED list, each deferred row's occasion
    READING from the store that records it (`governance/occasion_readers.py`): ARRIVED (raise it now, with the
    count and the newest day), NOT_YET, UNREADABLE (said, never folded into NOT_YET) or NO_READER (a free-text
    occasion). A reader whose row is not on the list is printed too, so a reader that outlives its deferral,
    or a deferral recorded without its reader, is seen. It lifts nothing and hands nothing: lifting a
    deferral is his act, and the assistant raises it (CL-703)."""
    from adaptive_apex.governance import occasion_readers as OR
    try:
        root = _occasion_root()
    except Exception as exc:                       # an unresolved live tree is said, never silent
        print(f"  occasion readings could not be taken: the live tree could not be resolved "
              f"({type(exc).__name__}: {exc})")
        return
    ids = list(deferred_ids)
    print(f"  occasion readings, from {root}:")
    for rid in ids:
        print(f"    {OR.line(rid, OR.reading(rid, root=root), deferred=True)}")
    for rid in sorted(set(OR.READERS) - set(ids)):
        print(f"    {OR.line(rid, OR.reading(rid, root=root), deferred=False)}")


def _print_record_gaps() -> None:
    """CL-498 and CL-500: OPEN rows whose ruling cell and the ledger disagree in the two shapes the CL-307
    contradiction list cannot see. Report-only: a session records each by the record route."""
    try:
        rows = RL.record_gaps(ROOT)
    except Exception as exc:                       # an unreadable record is said, never silent
        print(f"\nRULING CELL AND LEDGER DISAGREE: the record could not be read ({exc})")
        return
    print(f"\nRULING CELL AND LEDGER DISAGREE ({len(rows)}) - STANDING_RULED: asked, though the ledger says it "
          f"stands ruled (an R2 re-ask: record it); DEFERRED_RECORDED_WHOLE: retired, though the ruling defers "
          f"part to him (record it with --still-open, or --deferred-to for a named later occasion):")
    for x in rows:
        print(f"  {x['id']} {x['kind']} cell {x['cell']} addendum {x['addendum']}: {x['sentence'][:150]}")


def _print_audit() -> None:
    """CL-242: decisions the record states are owed that NO queue carries — stated only in an addendum's
    prose, or left in the ruling cell of a fault row that was folded or fixed. They are never put to
    Hussain (a prose reading is too imprecise for his queue); a resuming SESSION routes each: raise it on a
    RULINGS line by a dated note, or dispose of it in the item form, quoting the record."""
    try:
        prose, closed = RL.prose_audit(ROOT), RL.closed_row_audit()
    except Exception as exc:                       # an unreadable record is said, never silent
        print(f"\nunrouted owed rulings: the record could not be read ({exc})")
        return
    owed = [x for x in prose if x["kind"] == RL.PROSE_OWED]
    cond = [x for x in prose if x["kind"] == RL.PROSE_CONDITIONAL]
    print(f"\nOWED IN PROSE, ON NO RULINGS LINE ({len(owed)}) — route each: a dated note whose RULINGS line "
          f"raises it, or *Dated note <date> (<who>) — <id> RULED / NOT OWED / CARRIED BY ADD-M: <quote>.*")
    for x in owed:
        print(f"  {x['id']}: {x['sentence'][:200]}")
    print(f"\nconditional in prose, WATCHED ({len(cond)}):")
    for x in cond:
        print(f"  {x['id']}: {x['sentence'][:200]}")
    print(f"\nFAULT ROWS CLOSED WITH THEIR RULING STILL OWED ({len(closed)}) — the sitting asks OPEN rows "
          f"only: note the answer in the ruling cell, or raise it on a RULINGS line:")
    for x in closed:
        print(f"  {x['id']} [{x['status'][:50]}]: {x['sentence'][:160]}")
    _print_ruled_builds()


def _print_ruled_builds() -> None:
    """CL-313: rulings GIVEN that name no owner. Not a decision owed, so never in the sitting; a
    resuming session anchors each by a dated note in the item form, or opens its row through the
    door with `tools/record_ruling.py --addendum N --open-row DRAFT.json`."""
    try:
        rows = RL.ruled_build_audit(ROOT)
    except Exception as exc:                       # an unreadable record is said, never silent
        print(f"\nRULED, OWNED BY NO ROW: the ledger could not be read ({exc})")
        return
    print(f"\nRULED, OWNED BY NO ROW ({len(rows)}) — a ruling given that no row, cluster, register row or "
          f"item carries: anchor it (*Dated note <date> (<who>) — ADD-N ANCHORED TO CL-n / ROW Lnn / "
          f"BUILT (addendum M)*) or open its row through the door:")
    for x in rows:
        tgt = f" [{', '.join(x['targets'])}]" if x["targets"] else ""
        print(f"  {x['id']} {x['kind']}{tgt}: {x['sentence'][:160]}")


if __name__ == "__main__":
    sys.exit(main())
