"""Resolving a T2 order whose existence is UNKNOWN (F135 / CL-536).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
Since CL-524 the T2 order path writes SUBMIT_INTENT, fsynced, before every
send, and an intent nobody answered (a lost submit answer, or a death between
the intent and the send) HOLDS that strategy's next order. Nothing in T2 ever
asked the venue whether that order exists. The live bot does
(`live_bot._resolve_pending_unknown` over `submit_resolution.resolve`); T2
never received it, so the hold could only be lifted by a person, no alert
names it, and an order that DID reach the venue (a position at the venue)
stays out of T2's book and its cost reader for as long as nobody looks.

WHAT THIS DOES
--------------
For every unanswered intent T2 wrote, it asks the venue BY CLIENT ID, once per
T2 run, and journals what it found (a LOOKUP row, so the empty answers that
`submit_resolution` counts survive the process: T2 exits every cycle, the live
bot keeps them in memory). The verdict is `submit_resolution.resolve`'s, never
restated here:

  ADOPT    the venue holds it. If the venue already ended it with nothing
           filled, it is RESOLVED_ABSENT with the venue order id (the live
           bot's `_adopt_unknown` rule); otherwise RESOLVED_ADOPTED, and the
           caller books it so settlement reads its fill and its cost.
  ABSENT   proven (the engine deadline passed on a verified clock) or taken
           (`ABSENT_CONFIRMATIONS` empty lookups, each in a DIFFERENT T2 run):
           RESOLVED_ABSENT, and the hold lifts.
  UNKNOWN  the hold stays, with the reason on the outcome.

**A resend is never this module's output** (submit_resolution's counter-source,
NautilusTrader #4215). ABSENT only lifts the hold; T2's next order is a new
decision with a new client id.

A venue with no lookup by client id, and a lookup the venue cannot answer
(`LookupUndecidable`, IBKR's session list when a row carries no reference),
are UNKNOWN by name. "Could not ask" is never "absent".

PROVENANCE (R1)
---------------
No figure is new here. The deadline, the grace and the confirmation count are
`submit_resolution`'s, chosen a priori and recorded there. "One lookup per T2
run counts once" is that module's own "empty lookups on separate ticks": a T2
run is T2's tick. Research, the break test and the simulation are in
`research/R-CL536-t2-unknown-order.md`; the gate is
`scripts/mc_cl536_t2_unknown_order.py`.

Pure of the clock and of the venue: `now`, `clock_verified` and the finder are
given by the caller at its edge.
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Callable, Optional

from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime import submit_resolution as sr

#: The sender T2 writes on every journal row (`scripts/t2_live_run.py`).
SENDER = "t2_live_run"

#: The venue's words for an order ended with nothing filled. The same set as
#: the live bot's `TERMINAL_UNFILLED` and T2's `_ENDED_UNFILLED`, restated
#: because importing the live bot brings its pipeline into the tester's
#: import closure (`scripts/t2_live_run.py` `_epoch`'s note).
ENDED_UNFILLED = frozenset({"CANCELLED", "CANCELED", "INACTIVE", "REJECTED",
                            "EXPIRED", "NOT_FOUND"})

FOUND, EMPTY, FAILED = "found", "empty", "failed"


class LookupUndecidable(Exception):
    """The venue answered, but its answer cannot say whether the order exists
    (an order of the same instrument that carries no client reference). Read
    as a failed lookup: never absent."""


@dataclass(frozen=True)
class Outcome:
    client_order_id: str
    strategy_id: Optional[str]
    venue: Optional[str]
    verdict: str                     # sr.ADOPT / sr.ABSENT / sr.UNKNOWN
    basis: str
    lookup: str                      # FOUND / EMPTY / FAILED / "not asked"
    venue_order_id: Optional[str] = None
    found: Optional[dict] = None
    intent: dict = field(default_factory=dict)
    journaled: bool = True

    @property
    def holds(self) -> bool:
        """Whether the strategy's next order must still wait on this one."""
        return self.verdict == sr.UNKNOWN or not self.journaled

    @property
    def adopted(self) -> bool:
        """Whether a live order now exists that the caller must book."""
        return self.verdict == sr.ADOPT and self.journaled


def pending(rows: list, *, sender: str = SENDER, strategy_id=None,
            venue=None) -> list:
    """The unanswered intents `sender` wrote, oldest first, each with
    `_empty_runs`: the distinct run ids whose LOOKUP row for that client id
    read empty. Filtered by strategy and venue when given."""
    empties: dict = {}
    for r in rows:
        if r.get("kind") == oel.LOOKUP and r.get("outcome") == EMPTY:
            empties.setdefault(r.get("client_order_id"), set()).add(r.get("run_id"))
    out = []
    for r in oel.unanswered_intents(rows):
        if r.get("sender") != sender:
            continue
        if strategy_id is not None and r.get("strategy_id") != strategy_id:
            continue
        if venue is not None and r.get("venue") != venue:
            continue
        row = dict(r)
        row["_empty_runs"] = set(empties.get(r.get("client_order_id"), set()))
        out.append(row)
    return out


def _ask(finder: Callable, client_id: str, symbol) -> tuple:
    """(found, lookup word, reason). A finder that takes the instrument is
    given it, so a venue that cannot filter by client id can at least rule
    out other instruments' orders."""
    try:
        takes_symbol = "symbol" in inspect.signature(finder).parameters
    except (TypeError, ValueError):
        takes_symbol = False
    try:
        found = finder(client_id, symbol=symbol) if takes_symbol else finder(client_id)
    except LookupUndecidable as exc:
        return None, FAILED, f"the venue's answer cannot decide: {str(exc)[:160]}"
    except Exception as exc:                               # noqa: BLE001
        return None, FAILED, f"the lookup failed: {type(exc).__name__}: {str(exc)[:120]}"
    if found is None:
        return None, EMPTY, "the venue holds no order with this client id"
    return found, FOUND, "the venue holds an order with this client id"


def resolve_one(intent: dict, *, finder: Optional[Callable], journal, run_id: str,
                now: Optional[float], clock_verified: bool,
                sender: str = SENDER) -> Outcome:
    """One lookup and one verdict for one unanswered intent. Every lookup is
    journaled; the RESOLVED row is fsynced, and a verdict whose row did not
    land is returned with `journaled` False, which still HOLDS.

    `sender` is the sender whose intent this is, written on every row
    (F268 / CL-1497: the bar loop resolves its own intents here, as
    `bar_orders.reconcile_pending`; T2's default is unchanged)."""
    cid = str(intent.get("client_order_id"))
    base = dict(client_order_id=cid, strategy_id=intent.get("strategy_id"),
                venue=intent.get("venue"), intent=intent)
    keys = dict(client_order_id=cid, tag=intent.get("tag"),
                decision_id=intent.get("decision_id"), symbol=intent.get("symbol"),
                venue=intent.get("venue"), strategy_id=intent.get("strategy_id"),
                sender=sender)
    if finder is None:
        return Outcome(verdict=sr.UNKNOWN, lookup="not asked",
                       basis="this venue's adapter has no lookup by client id, so "
                             "the order cannot be resolved here", **base)
    found, word, why = _ask(finder, cid, intent.get("symbol"))
    empty_runs = set(intent.get("_empty_runs") or set())
    if word == EMPTY:
        empty_runs.add(run_id)
    try:
        journal.append(oel.LOOKUP, durable=False, outcome=word, reason=why,
                       empty_runs=len(empty_runs),
                       venue_order_id=(str(found.get("order_id"))
                                       if found and found.get("order_id") else None),
                       **keys)
    except Exception:                                      # noqa: BLE001
        pass   # the count then misses this run: slower to ABSENT, never faster
    res = sr.resolve(found=found, lookup_failed=(word == FAILED),
                     empty_lookups=len(empty_runs), now=now,
                     deadline=intent.get("deadline"), clock_verified=clock_verified)
    if res.verdict == sr.UNKNOWN:
        return Outcome(verdict=sr.UNKNOWN, basis=(why if word == FAILED else res.basis),
                       lookup=word, **base)
    oid = str(found.get("order_id")) if found and found.get("order_id") else None
    verdict, kind, basis = res.verdict, oel.RESOLVED_ABSENT, res.basis
    if res.verdict == sr.ADOPT:
        status = str(found.get("status") or "").upper()
        if status in ENDED_UNFILLED and not float(found.get("filled_quantity") or 0.0):
            verdict = sr.ABSENT
            basis = f"venue order {oid} found by client id, ended {status} with no fill"
        else:
            kind = oel.RESOLVED_ADOPTED
            basis = f"adopted venue order {oid} found by client id ({status or 'no status'})"
    try:
        journal.append(kind, durable=True, reason=basis, venue_order_id=oid, **keys)
        journaled = True
    except Exception as exc:                               # noqa: BLE001
        journaled = False
        basis = (f"{basis}; NOT journaled ({type(exc).__name__}), so the hold "
                 "stays until a run can record it")
    return Outcome(verdict=verdict, basis=basis, lookup=word, venue_order_id=oid,
                   found=found, journaled=journaled, **base)


def resolve_all(rows: list, *, finder: Optional[Callable], journal, run_id: str,
                now: Optional[float], clock_verified: bool, strategy_id=None,
                venue=None, sender: str = SENDER) -> list:
    """`resolve_one` for every unanswered intent of `sender` (T2's by
    default) the filters select."""
    return [resolve_one(p, finder=finder, journal=journal, run_id=run_id, now=now,
                        clock_verified=clock_verified, sender=sender)
            for p in pending(rows, sender=sender, strategy_id=strategy_id, venue=venue)]
