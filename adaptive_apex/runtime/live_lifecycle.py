"""The live position lifecycle: FLAT -> ENTRY_SUBMITTED -> OPEN ->
EXIT_SUBMITTED -> CLOSED, with ERROR as the fail-closed state.

[Dated addition, 2026-10-07, `L12 CR-FORWARD-EXPOSURE` (fault CL-63;
addendum 447's F1, proposed there as `CP-RACE-STUCK` and never filed).
An entry the venue CANCELS, REJECTS or EXPIRES had no transition here, so
the position sat in ENTRY_SUBMITTED forever: `is_flat` False, every later
tick BLOCKED_BY_LIFECYCLE, and to every forward consumer a strategy that
had simply found no signal. 33,626 of 132,860 exhaustive event orderings
ended that way (`artifacts/mc_order_races.json`).

`on_entry_ended` is the transition, and three things it does are NOT
what a narrow fix would do, each from the research note
`research/R-F16-forward-exposure.md`:

* **It branches on the FILLED QUANTITY, never on the status word.** FIX
  OrdStatus 4 is "Canceled order with or without executions" (A, normative
  standard), and Kraken listed partially filled orders as canceled before
  March 2021 (B, venue support). A terminal status with a fill is a
  position the venue holds and this lifecycle does not support (the bot
  already refuses partial fills): ERROR, never FLAT.
* **It needs TWO consistent observations before it resets.** The venue is
  eventually consistent (the Kraken adapter's own PENDING_LOOKUP window,
  2026-09-03), so one report of "cancelled, zero filled" may be a lagged
  view of an order that filled. The first observation is recorded; the
  same (order, status, filled) on a later poll confirms it.
  CONFIRMATIONS_REQUIRED = 2, chosen a priori as the smallest number that
  can disagree with itself.
* **It halts, visibly, after repeated unfilled entries.** FIA (2024)
  recommends that a strategy repeating an automated failure be disabled
  "until an authorized person re-enables it"; Knight Capital (SEC, 2013)
  is the cost of reject messages nobody read. HALT_AFTER_UNFILLED = 3
  consecutive confirmed unfilled entries, chosen a priori (FIA says
  "repeated" and gives no number); the halt is ERROR with the reason in
  `last_error`, which the restart path and `is_flat` already respect.
  A fill resets the count.

Statuses outside TERMINAL_UNFILLED (PENDING_CANCEL, DONE_FOR_DAY, an
unknown word) are NOT terminal and are refused by name: FIX says
Pending Cancel "DOES NOT INDICATE THAT THE ORDER HAS BEEN CANCELED".]
"""

from __future__ import annotations

import time

from adaptive_apex.runtime.live_position_state import LivePositionState

#: The statuses that END an order without it being FILLED. Branch on the
#: filled quantity inside them, never on the word alone.
TERMINAL_UNFILLED = frozenset({"CANCELLED", "CANCELED", "REJECTED", "EXPIRED"})
CONFIRMATIONS_REQUIRED = 2
HALT_AFTER_UNFILLED = 3

#: `position.metadata` keys this module owns (persisted by the bot's
#: snapshot, so the count survives a restart).
_OBSERVED = "entry_end_observed"
_UNFILLED_RUN = "consecutive_unfilled_entries"
_LAST_OUTCOME = "last_entry_outcome"

ENDED_PENDING_CONFIRM = "PENDING_CONFIRM"
ENDED_FLAT = "FLAT"
ENDED_HALTED = "HALTED"
ENDED_ERROR = "ERROR"


class LiveLifecycleManager:
    def __init__(self, position: LivePositionState):
        self.position = position

    def on_entry_submitted(self, order_id: str) -> None:
        if not self.position.is_flat:
            raise RuntimeError(
                f"Cannot submit entry while state={self.position.state}"
            )

        self.position.entry_order_id = order_id
        self.position.set_state("ENTRY_SUBMITTED")

    def on_entry_filled(
        self,
        quantity: float,
        entry_price: float,
        entry_ts: float | None = None,
        stop_bps: float | None = None,
        target_bps: float | None = None,
        max_hold_seconds: float | None = None,
    ) -> None:
        if self.position.state != "ENTRY_SUBMITTED":
            raise RuntimeError(
                f"Cannot mark entry filled while state={self.position.state}"
            )

        if quantity <= 0:
            raise ValueError("Filled entry quantity must be positive")

        if entry_price <= 0:
            raise ValueError("Entry price must be positive")

        ts = entry_ts if entry_ts is not None else time.time()

        self.position.quantity = quantity
        self.position.entry_price = entry_price
        self.position.entry_ts = ts
        self.position.max_hold_seconds = max_hold_seconds

        if stop_bps is not None:
            self.position.stop_price = entry_price * (1.0 - stop_bps / 10_000.0)

        if target_bps is not None:
            self.position.target_price = entry_price * (1.0 + target_bps / 10_000.0)

        self.position.metadata.pop(_OBSERVED, None)
        self.position.metadata[_UNFILLED_RUN] = 0
        self.position.set_state("OPEN")

    def on_entry_ended(self, order_id: str, status: str,
                       filled_quantity: float) -> str:
        """The venue ENDED the entry order without filling it.

        Returns ENDED_PENDING_CONFIRM on a first observation (state
        unchanged), ENDED_FLAT once a second identical observation confirms
        it, ENDED_HALTED when that makes HALT_AFTER_UNFILLED in a row, and
        ENDED_ERROR when the order ended with a fill. Raises on a call that
        cannot be about this lifecycle's entry."""
        if self.position.state != "ENTRY_SUBMITTED":
            raise RuntimeError(
                f"Cannot end an entry while state={self.position.state}")
        if order_id != self.position.entry_order_id:
            raise RuntimeError(
                f"order {order_id!r} is not the entry in flight "
                f"({self.position.entry_order_id!r})")
        if status not in TERMINAL_UNFILLED:
            raise ValueError(
                f"{status!r} does not end an order unfilled; terminal-unfilled "
                f"is {sorted(TERMINAL_UNFILLED)} (FIX: Pending Cancel does not "
                "indicate that the order has been canceled)")
        filled = float(filled_quantity or 0.0)
        if filled < 0:
            raise ValueError("filled quantity cannot be negative")
        md = self.position.metadata
        if filled > 0:
            md.pop(_OBSERVED, None)
            md[_LAST_OUTCOME] = {"order_id": order_id, "status": status,
                                 "filled_quantity": filled}
            self.mark_error(
                f"entry {order_id} ended {status} with {filled} filled: the "
                "venue holds a partial position this lifecycle does not "
                "support (FIX OrdStatus 4: canceled with or without "
                "executions) - reconcile before trading")
            return ENDED_ERROR
        seen = [order_id, status, filled]
        if md.get(_OBSERVED) != seen:
            md[_OBSERVED] = seen
            return ENDED_PENDING_CONFIRM
        md.pop(_OBSERVED, None)
        run = int(md.get(_UNFILLED_RUN, 0) or 0) + 1
        md[_UNFILLED_RUN] = run
        md[_LAST_OUTCOME] = {"order_id": order_id, "status": status,
                             "filled_quantity": 0.0}
        self.position.entry_order_id = None
        if run >= HALT_AFTER_UNFILLED:
            self.mark_error(
                f"halted: {run} consecutive entries ended unfilled (the last "
                f"{order_id}, {status}) - disabled until an authorized person "
                "re-enables it (FIA 2024 automated-trading risk controls)")
            return ENDED_HALTED
        self.position.set_state("FLAT")
        return ENDED_FLAT

    def evaluate_exit(
        self,
        current_price: float,
        now_ts: float | None = None,
    ) -> dict | None:
        if self.position.state != "OPEN":
            return None

        if current_price <= 0:
            raise ValueError("Current price must be positive")

        now = now_ts if now_ts is not None else time.time()

        if (
            self.position.stop_price is not None
            and current_price <= self.position.stop_price
        ):
            return self._build_exit_intent("STOP_LOSS", current_price, now)

        if (
            self.position.target_price is not None
            and current_price >= self.position.target_price
        ):
            return self._build_exit_intent("TAKE_PROFIT", current_price, now)

        if (
            self.position.max_hold_seconds is not None
            and self.position.entry_ts is not None
            and now - self.position.entry_ts >= self.position.max_hold_seconds
        ):
            return self._build_exit_intent("TIME_EXIT", current_price, now)

        return None

    def on_exit_submitted(self, order_id: str) -> None:
        if self.position.state != "OPEN":
            raise RuntimeError(
                f"Cannot submit exit while state={self.position.state}"
            )

        self.position.exit_order_id = order_id
        self.position.set_state("EXIT_SUBMITTED")

    def on_exit_filled(self) -> None:
        if self.position.state != "EXIT_SUBMITTED":
            raise RuntimeError(
                f"Cannot close position while state={self.position.state}"
            )

        self.position.quantity = 0.0
        self.position.set_state("CLOSED")

    def mark_error(self, reason: str) -> None:
        self.position.last_error = reason
        self.position.set_state("ERROR")

    def _build_exit_intent(
        self,
        reason: str,
        current_price: float,
        now_ts: float,
    ) -> dict:
        return {
            "action": "EXIT",
            "symbol": self.position.symbol,
            "reason": reason,
            "quantity": self.position.quantity,
            "current_price": current_price,
            "ts": now_ts,
            "entry_price": self.position.entry_price,
            "entry_ts": self.position.entry_ts,
        }