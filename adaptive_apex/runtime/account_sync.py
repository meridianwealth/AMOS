"""Account and position sync — who owns the picture, and how it is repaired (CL-71).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
`LiveBot.reconcile()` asked the venue (IBKR only — Kraken had no methods to
ask with), handed both sides to the per-identity reconciler, and then set
`reconciliation_required = False` on ANY completed pass, reading nothing it
was told (addendum 447 F3: "Consulted is not agreed"). So a divergence — a
lost submit the venue filled, a venue adjustment, our own fill applied twice —
lasted until restart: measured 42.7% (Kraken) / 44.5% (IBKR) of ticks with a
wrong picture, a median 61–64 ticks per episode, 0 of our own bookkeeping
errors caught (addendum 451, `scripts/mc_position_sync.py`).

WHAT THIS DECIDES (pure — the bot applies it)
---------------------------------------------
`AccountSync.assess(report, ...)` reads the reconciler's verdicts and returns:

* `agrees` — whether the PICTURE agrees (positions and orders). Cash that is
  unobserved on one side is NAMED in the result but cannot be agreement or
  disagreement; the reconciler's own `clean` requires a matched cash leg and
  so could never be true while nothing tracks cash — gating on it would block
  forever, gating on nothing is 447 F3. The gate is this subset.
* a per-identity run of CONSECUTIVE disagreements; at `K_MISSES` the identity
  is QUARANTINED and a picture REPAIR is proposed. Below it the gate holds and
  nothing is repaired: one disagreement may be the venue's own lag.
* repairs move the PICTURE toward the venue, never an order toward the
  picture: adopt a venue position, take the venue's quantity, mark a local
  order the venue does not list for a status lookup. A venue order that is
  not ours stays quarantined — whether a quarantined book may be traded out
  of by hand is Hussain's (CL-71's own ruling cell), not this module's.
* `book_invariant(...)` — our OWN bookkeeping, checked without the venue: the
  lifecycle's held quantity must equal the filled quantity of the order that
  opened it. A fill applied twice breaks it before any reconcile can.

PROVENANCE (R1)
---------------
* `K_MISSES = 2` — addendum 451's MEASURED policy (K=2 held the wrong-picture
  share at 1.6% against 43–45%); the research's counter-sources shape it:
  Kraken's own reconnection guide says a snapshot can miss in-flight
  transitions ("call `QueryOrders` via REST to cross-check"), NautilusTrader
  (B — sells Nautilus Cloud) skips orders inside an `open_check_threshold`
  window "to prevent false positives from race conditions", and Kraken's
  2026-09-17 incident ("deposits ... not being credited") shows a venue
  snapshot can itself be wrong — so a single disagreement never repairs.
* the tolerance is the venue's own dust floor (`ordermin`) when the adapter
  can say it, else exact; addendum 451's plant measured zero tolerance at 19.6
  false alarms a world on fee-in-base residue.
* "repair the picture, never by order" — NautilusTrader issue #3176 (C: an
  AI-written report, stated so in the issue) of duplicate orders created by a
  repair on restart. Graded C, so it shapes nothing alone; the same rule
  follows from the A-graded lost-submit analysis (447 F3/F4).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from adaptive_apex.runtime.reconciler import (
    CASH_MISMATCH, MISSING_AT_VENUE, MISSING_LOCALLY, QTY_MISMATCH,
    UNIDENTIFIABLE,
)

K_MISSES = 2

#: Verdict kinds that mean the picture DISAGREES with the venue.
DISAGREE = frozenset({MISSING_AT_VENUE, MISSING_LOCALLY, QTY_MISMATCH,
                      UNIDENTIFIABLE, CASH_MISMATCH})

ADOPT_POSITION = "ADOPT_POSITION"          # venue holds it, we hold nothing
TAKE_VENUE_QTY = "TAKE_VENUE_QTY"          # both hold it, quantities differ
DROP_LOCAL_POSITION = "DROP_LOCAL_POSITION"  # we hold it, the venue does not
LOOK_UP_ORDER = "LOOK_UP_ORDER"            # our order is not on the venue's open list
FOREIGN_ORDER = "FOREIGN_ORDER"            # the venue holds an order we did not send


@dataclass(frozen=True)
class Repair:
    action: str
    identity: str
    detail: str


@dataclass
class SyncResult:
    agrees: bool
    disagreements: List[dict]
    quarantined: List[str]
    repairs: List[Repair]
    cash_observed: bool
    runs: Dict[str, int]


@dataclass
class AccountSync:
    k_misses: int = K_MISSES
    runs: Dict[str, int] = field(default_factory=dict)

    def assess(self, report: dict, *, venue_positions: list, local_positions: list,
               venue_orders: list, local_order_ids: set) -> SyncResult:
        verdicts = list(report.get("verdicts") or [])
        bad = [v for v in verdicts if v.get("kind") in DISAGREE]
        seen = {v["identity"] for v in bad}
        # a run is CONSECUTIVE: an identity that agreed this pass restarts at 0
        self.runs = {i: self.runs.get(i, 0) + 1 for i in seen}
        quarantined = sorted(i for i, n in self.runs.items() if n >= self.k_misses)
        vpos = {str(p.get("symbol")): float(p.get("quantity", 0.0)) for p in venue_positions}
        lpos = {str(p.get("symbol")): float(p.get("quantity", 0.0)) for p in local_positions}
        vord = {str(o.get("order_id")): o for o in venue_orders if o.get("order_id")}
        repairs: List[Repair] = []
        for v in bad:
            ident = v["identity"]
            if ident not in quarantined:
                continue
            kind = v["kind"]
            if kind == MISSING_LOCALLY and ident in vpos:
                repairs.append(Repair(ADOPT_POSITION, ident, f"venue qty {vpos[ident]}"))
            elif kind == QTY_MISMATCH and ident in vpos:
                repairs.append(Repair(TAKE_VENUE_QTY, ident,
                                      f"venue {vpos[ident]} vs local {lpos.get(ident)}"))
            elif kind == MISSING_AT_VENUE and ident in lpos:
                repairs.append(Repair(DROP_LOCAL_POSITION, ident,
                                      f"local qty {lpos[ident]}, venue none"))
            elif kind == MISSING_AT_VENUE and ident in local_order_ids:
                repairs.append(Repair(LOOK_UP_ORDER, ident, "ours, not on the venue's open list"))
            elif kind == MISSING_LOCALLY and ident in vord:
                repairs.append(Repair(FOREIGN_ORDER, ident,
                                      "a venue order we hold no record of — quarantined, never cancelled by us"))
        cash = [v for v in verdicts if v.get("identity") == "cash"]
        return SyncResult(
            agrees=not bad, disagreements=bad, quarantined=quarantined,
            repairs=repairs,
            cash_observed=bool(cash) and cash[0].get("kind") != "CASH_UNOBSERVED",
            runs=dict(self.runs))


def book_invariant(*, lifecycle_state: str, lifecycle_qty: float,
                   entry_order: Optional[dict], tolerance: float = 1e-12) -> Optional[str]:
    """Our own book, checked without the venue. None when it holds; else the
    reason. An OPEN position must equal the fills of the order that opened it."""
    if lifecycle_state != "OPEN":
        return None
    if entry_order is None:
        return "OPEN with no entry order in the book"
    filled = float(entry_order.get("filled_quantity") or 0.0)
    if abs(float(lifecycle_qty or 0.0) - filled) > tolerance:
        return (f"lifecycle holds {lifecycle_qty} but its entry order filled "
                f"{filled} — a fill applied twice, or not at all")
    return None
