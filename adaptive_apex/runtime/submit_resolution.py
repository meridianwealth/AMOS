"""Turning an order whose existence is UNKNOWN into a known one (CL-67).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
`LiveBot.process_symbol` recorded an ambiguity on ANY submit exception and
latched `reconciliation_required`; the only thing that cleared it was a
reconcile that (447 F3) cleared the gate "whatever the report says" — and on
Kraken never ran at all (CL-71). Nothing ever ASKED THE VENUE "does the order
I sent exist?", although the venue answers exactly that question by client id.

WHAT THIS DECIDES (pure — no I/O, no clock read)
------------------------------------------------
Given what a lookup by client order id returned, how many lookups have come
back empty, the deadline the order was sent with, and the time NOW as the
caller measured it:

  ADOPT    the venue holds it — put it in the book, the lifecycle follows;
  ABSENT   proven not to exist — clear the ambiguity, nothing to undo;
  UNKNOWN  keep the latch and ask again.

**The deadline is the proof** (Kraken AddOrder `deadline`: "after which the
matching engine should reject the new order request"). Once the caller's
clock is past the deadline plus a grace, and the clock is known to agree with
the venue's within tolerance, an empty lookup means the engine will never
accept it. Without a deadline (or with an unverified clock) absence is never
PROVEN; `ABSENT_CONFIRMATIONS` empty lookups on separate ticks are taken as
the conservative substitute, and say so in the verdict.

PROVENANCE (R1)
---------------
* the deadline semantics and the lookup filter — Kraken's own AddOrder and
  Open/ClosedOrders specifications (grade A for Kraken's behaviour);
* `DEADLINE_SECONDS = 10` — chosen a priori inside Kraken's permitted 2..60 s:
  long enough for a 10 s HTTP timeout to elapse first (the adapter's own
  `timeout_s`), short enough that an unknown order is settled within two
  5-second polls;
* `GRACE_SECONDS = 2` — chosen a priori: Kraken's own minimum deadline, so a
  skew inside the guard's 1 s tolerance cannot make a live order read dead;
* `ABSENT_CONFIRMATIONS = 3` — chosen a priori, deliberately MORE than the 2
  consecutive misses `account_sync` uses for a picture repair, because a false
  ABSENT here licenses a second order (the double send) while a false repair
  only re-reads the venue.

Counter-source carried: NautilusTrader issue #4215 (B/E) — a retry fired
"even though `OrderAccepted` arrives for the same `client_order_id` before the
retry fires". That is why a resend is NEVER this module's output: ABSENT only
clears the latch, and the next market event is a new decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

ADOPT = "ADOPT"
ABSENT = "ABSENT"
UNKNOWN = "UNKNOWN"

DEADLINE_SECONDS = 10.0
GRACE_SECONDS = 2.0
ABSENT_CONFIRMATIONS = 3


@dataclass(frozen=True)
class Resolution:
    verdict: str
    basis: str
    venue_status: Optional[dict] = None


def resolve(*, found: Optional[dict], lookup_failed: bool, empty_lookups: int,
            now: Optional[float], deadline: Optional[float],
            clock_verified: bool) -> Resolution:
    """One step of resolving an unknown order. `empty_lookups` counts the
    empty answers INCLUDING this one when `found` is None."""
    if lookup_failed:
        return Resolution(UNKNOWN, "the lookup itself failed: could not ask is not absent")
    if found is not None:
        return Resolution(ADOPT, "the venue holds an order with this client id",
                          venue_status=found)
    if (deadline is not None and now is not None and clock_verified
            and now > deadline + GRACE_SECONDS):
        return Resolution(ABSENT, (f"proven: past the engine deadline by "
                                   f"{now - deadline:.1f}s and the lookup is empty"))
    if empty_lookups >= ABSENT_CONFIRMATIONS:
        return Resolution(ABSENT, (f"taken, not proven: {empty_lookups} empty lookups "
                                   f"and no verified deadline"))
    return Resolution(UNKNOWN, f"{empty_lookups} empty lookup(s); waiting for the proof")
