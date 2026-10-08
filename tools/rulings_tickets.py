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


if __name__ == "__main__":
    sys.exit(main())
