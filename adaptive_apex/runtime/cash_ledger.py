"""The local side of the reconciler's cash leg (F268 / CL-809 (b); CL-176).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
`Reconciler.reconcile_cash(venue_cash, ledger_cash)` existed, and nothing gave
it either side: `LiveBot.reconcile` passed no venue cash although
`live_kraken_adapter.get_cash` reads it, and no local cash figure existed
anywhere. So every reconcile reported CASH_UNOBSERVED and `account_sync`'s
`cash_observed` was False by construction. A fee charged differently from what
we booked, a fill we never booked, or a transfer, could not be seen, because
only one side of the comparison existed (CL-176's cell).

WHAT THIS DOES (pure; `LiveBot` does the I/O)
--------------------------------------------
A cash figure in ONE quote currency, moved by every fill the bot books:
a buy subtracts its cost and any fee taken in quote, a sell adds its cost and
subtracts any fee taken in quote. It is SEEDED from the venue's own cash, and
only at a quiet, agreed moment (the caller's condition: the picture agrees, no
order open, pending or in flight), so a fill in flight is never counted twice.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE
--------------------------------------------
* It knows when it CANNOT know. A fill whose fee has no stated currency
  (Kraken's `oflags` carries neither `fciq` nor `fcib`), whose fee the adapter
  withheld (IBKR's `fee_why`), a picture repair that moved a position without a
  priced fill, or a fill re-read after booking, makes it UNPRICED with the
  reason. `ledger_cash()` is then None, and the reconciler reads
  CASH_UNOBSERVED: unchecked, never matched and never mismatched.
* It re-seeds only from UNSEEDED or UNPRICED, never over a number. A real
  mismatch therefore PERSISTS, and `reconcile_ledger`'s `persisted_since` ages
  it, instead of being erased at the next quiet moment.
* It gates nothing. `account_sync`'s rule stands: the cash verdict is reported
  and recorded, the gate is the picture (positions and orders).

LIMITS, STATED
--------------
* An account shared with another writer (the T2 station on the same Kraken
  account) moves venue cash by fills this ledger never sees: that reads
  CASH_MISMATCH. It is a true statement about the two figures, not a fault in
  either; it is why the leg gates nothing.
* Not persisted: a restart re-seeds at the next quiet, agreed reconcile.
* A fill-based mirror of the venue's sequenced ledger (Kraken WS v2
  `balances`), not that ledger: no WebSocket exists in the estate.

PROVENANCE (R1)
---------------
* `ROUNDING_PER_EVENT = 0.0001` quote units, per booked fill plus one for the
  balance itself: chosen a priori. Our own two real Kraken sells
  (`data/tester/probe_sell_leg.json`, `probe2_sell_leg.json`) carry `cost` and
  `fee` to 5 places; a balance shown to 4 places (UNVERIFIED for every asset)
  rounds each of a fill's two legs by at most 0.00005. Report path only.
* Fee currency on Kraken from `oflags`: `fciq` fee in quote, `fcib` fee in base
  (ledger addendum 451: Kraken `oflags`, grade A). Neither flag: UNPRICED, the
  default is not guessed.
* IBKR's `fee` is already in the listing's price units
  (`live_ibkr_adapter`, CL-277), i.e. the quote; None means withheld.

DETERMINISM: no clock, no randomness.
"""
from __future__ import annotations

from typing import Mapping, Optional

UNSEEDED = "UNSEEDED"
PRICED = "PRICED"
UNPRICED = "UNPRICED"

ROUNDING_PER_EVENT = 0.0001


def _flags(status: Mapping) -> set:
    raw = status.get("raw") if isinstance(status.get("raw"), Mapping) else {}
    text = status.get("oflags", raw.get("oflags", "")) or ""
    return {f.strip().lower() for f in str(text).split(",") if f.strip()}


def fee_in_quote(status: Mapping) -> tuple:
    """(fee charged in the quote currency, None) or (None, why it is unknown).
    A fee taken in BASE charges the quote leg nothing: (0.0, None)."""
    fee = status.get("fee")
    broker = str(status.get("broker") or "").lower()
    if fee is None:
        return None, str(status.get("fee_why") or "the venue's answer carries no fee")
    try:
        fee = float(fee)
    except (TypeError, ValueError):
        return None, f"fee {fee!r} is not a number"
    if broker == "kraken":
        flags = _flags(status)
        if "fciq" in flags:
            return fee, None
        if "fcib" in flags:
            return 0.0, None
        return None, ("Kraken's oflags name neither fciq nor fcib, so the fee's "
                      "currency is not stated")
    if broker == "ibkr":
        return fee, None
    return None, f"no fee-currency rule for broker {broker!r}"


class CashLedger:
    """One quote currency's cash, as the bot's own bookings move it."""

    def __init__(self, rounding_per_event: float = ROUNDING_PER_EVENT):
        self.state = UNSEEDED
        self.currency: Optional[str] = None
        self.cash: Optional[float] = None
        self.events = 0
        self.reason = "not yet seeded from the venue"
        self.rounding_per_event = float(rounding_per_event)

    # ---------------------------------------------------------------- seeding
    @property
    def wants_seed(self) -> bool:
        return self.state in (UNSEEDED, UNPRICED)

    def seed(self, venue_cash: float, *, currency: str) -> dict:
        """Take the venue's figure. Refused over a PRICED figure: a mismatch
        must persist, not be overwritten."""
        if not self.wants_seed:
            return {"seeded": False, "reason": "already PRICED; a seed would erase a mismatch"}
        prior = (self.state, self.reason)
        self.state, self.currency = PRICED, str(currency)
        self.cash, self.events, self.reason = float(venue_cash), 0, "seeded from the venue"
        return {"seeded": True, "cash": self.cash, "currency": self.currency,
                "prior_state": prior[0], "prior_reason": prior[1]}

    def mark_unpriced(self, reason: str) -> None:
        self.state, self.cash, self.reason = UNPRICED, None, str(reason)

    # ---------------------------------------------------------------- fills
    def book_fill(self, *, side: str, quantity: float, price: float,
                  status: Mapping) -> dict:
        """Move the figure by one booked fill; an unpriceable fill makes the
        ledger UNPRICED, with the reason."""
        if self.state != PRICED:
            return {"booked": False, "state": self.state, "reason": self.reason}
        s = str(side or "").lower()
        if s not in ("buy", "sell"):
            self.mark_unpriced(f"fill side {side!r} is neither buy nor sell")
            return {"booked": False, "state": self.state, "reason": self.reason}
        cost = status.get("notional_cost")
        try:
            cost = float(cost)
        except (TypeError, ValueError):
            cost = 0.0
        if cost <= 0:
            cost = float(quantity or 0.0) * float(price or 0.0)
        if cost <= 0:
            self.mark_unpriced("a fill with no cost and no quantity x price")
            return {"booked": False, "state": self.state, "reason": self.reason}
        fee, why = fee_in_quote(status)
        if fee is None:
            self.mark_unpriced(f"fill of order {status.get('order_id')}: {why}")
            return {"booked": False, "state": self.state, "reason": self.reason}
        delta = (-cost - fee) if s == "buy" else (cost - fee)
        self.cash += delta
        self.events += 1
        return {"booked": True, "delta": delta, "cash": self.cash}

    # ---------------------------------------------------------------- reading
    def ledger_cash(self) -> Optional[float]:
        return self.cash if self.state == PRICED else None

    def tolerance(self) -> float:
        return self.rounding_per_event * (self.events + 1)

    def summary(self) -> dict:
        return {"state": self.state, "currency": self.currency, "cash": self.cash,
                "events": self.events, "reason": self.reason,
                "tolerance": self.tolerance()}
