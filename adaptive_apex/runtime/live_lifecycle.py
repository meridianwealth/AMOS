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

[Dated addition, 2026-10-07, `L23 CR-LIVE-PATH-RESIDUE` (fault CL-121,
logged by F23's triangle, addendum 615). An entry that ended SHORT — a
terminal status with a fill below the request — went to ERROR at TWO call
sites: here (a cancel with executions) and in `LiveBot.sync_order_into_lifecycle`
(a FILLED report below the request, `partial_fill_not_supported_yet`).
Measured on F23's Kraken-faithful venue, production K=2 settle, every
ordering to length 5 containing a short fill: 4,749 of 17,448 latched ERROR
holding the venue's quantity as 0 (`scripts/mc_f28_live_path.py`).
Kraken produces short fills routinely: a market buy "will be partially
filled, and any remaining quantity will be canceled" past its 5% spend
limit (B, venue support), and whether it then reads `closed` or `canceled`
is not documented, so both sites route to ONE transition, `on_entry_short`.

What it does, from `research/R-F28-live-path-residue.md`:
* **The position is what FILLED, at its average price** — FIX CumQty(14)
  "Total quantity ... filled" and AvgPx(6) "average price of all fills" (A,
  normative standard); every open engine read does the same (B).
* **Two identical reads first**, as for an unfilled end: a lagged read can
  understate the executed volume.
* **Below the venue's minimum order size it stays ERROR.** Kraken: "There is
  no way for us to make exceptions to the minimums" (B); such a residue has
  no automated exit, so it is a person's, named DUST. Hummingbot's quiet
  abandonment of the same residue is the counter-example read and refused.
* **A partial is a fill**: it resets the unfilled run, as a full fill does.
* The contrary leg, RTS 6 Art. 16 and the SEC's Knight order (A), demands
  that venue-reported exposure be reconciled and alerted, never left
  unwatched; ERROR recorded the held quantity as zero and watched nothing,
  so adopting it is the reconciled reading, and every adoption is recorded
  in `last_entry_outcome`.

**R-F28-1 — SELF-RESOLVED PROVISIONALLY** (amends the fill clause of the
RATIFIED `R-F16-2`, addendum 625, for Hussain's confirm): a confirmed short
entry at or above the dust floor OPENS at its filled quantity.
`PARTIAL_ENTRY_POLICY = "ERROR"` restores `R-F16-2`'s fill clause exactly;
nothing trades meanwhile (`live.enabled: false`, `validate_only=True`).
Without an average price there is nothing to open at, and the call is ERROR
under either policy. The adopted position is managed exactly as far as a
full fill is — no further: `LiveBot` submits no exit today (447's OCO), and
the exit half of "any short fill" is that build's to inherit.]
"""

from __future__ import annotations

import time

from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.partial_position import assess_fill

#: The statuses that END an order without it being FILLED. Branch on the
#: filled quantity inside them, never on the word alone.
#: INACTIVE added 2026-11-02 (CL-492, ruled in ledger addendum 1028,
#: R-CL479-2 item ii): the IBKR adapter maps the venue's `inactive` to
#: INACTIVE and lists it as final (`live_ibkr_adapter._TERMINAL_WORDS`), and
#: IBKR describes it as an order "received by the system but no longer
#: active because it was rejected or canceled" (TWS API orderStatus, A). Read
#: here without it, an entry the broker ended INACTIVE (a halted or delayed
#: open, a dropped market-on-open order) stayed ENTRY_SUBMITTED and refused
#: every later entry. The two identical reads still apply.
TERMINAL_UNFILLED = frozenset({"CANCELLED", "CANCELED", "REJECTED", "EXPIRED",
                               "INACTIVE"})
CONFIRMATIONS_REQUIRED = 2
HALT_AFTER_UNFILLED = 3
#: R-F28-1, SELF-RESOLVED PROVISIONALLY (see the module docstring): "ADOPT"
#: opens a confirmed short entry at its filled quantity; "ERROR" is the
#: ratified R-F16-2 fill clause, restored by changing this one word.
PARTIAL_ENTRY_POLICY = "ADOPT"

#: `position.metadata` keys this module owns (persisted by the bot's
#: snapshot, so the count survives a restart).
_OBSERVED = "entry_end_observed"
_UNFILLED_RUN = "consecutive_unfilled_entries"
_LAST_OUTCOME = "last_entry_outcome"
#: F16 / CL-808 (b): why the confirming read could not be corroborated yet.
_UNCORROBORATED = "entry_end_uncorroborated"

#: F16 / CL-808 (b), register L12 (b). A zero fill is confirmed FLAT only when
#: an INDEPENDENT execution record agrees: the venue's trade ledger asked by
#: order id (the drop-copy principle; ESMA RTS 6 Art 17, FIA 2024, grade B,
#: research/R-CL808-corroborated-flat-and-halt-page.md). The lifecycle stays
#: pure: the BOT reads the ledger and passes `executions` in, one of
#:   a number  - the quantity the ledger holds for this order (0 = none)
#:   None      - asked, not answered (a failed read): the confirmation HOLDS
#:               and the next identical read asks again
#:   NO_LEDGER - the venue adapter has no ledger read: FLAT cannot be
#:               confirmed, so the lifecycle ERRORs (and CL-808 (c) pages)
#: A caller that passes nothing keeps the two-read rule, and the outcome
#: records `corroborated_by: None` so a reader can tell it was not asked.
#: An EMPTY ledger is not proof (a ledger can lag its order record), so the
#: ledger can only ever STOP a FLAT, never cause one the two reads did not.
NO_LEDGER = "NO_LEDGER"
_NOT_SUPPLIED = object()

ENDED_PENDING_CONFIRM = "PENDING_CONFIRM"
ENDED_FLAT = "FLAT"
ENDED_HALTED = "HALTED"
ENDED_ERROR = "ERROR"
ENDED_PARTIAL_OPEN = "PARTIAL_OPEN"   # L23 / CL-121: a short entry, adopted
ENDED_DUST = "DUST"                   # L23 / CL-121: a short entry below ordermin
REREAD_STALE = "REREAD_STALE"         # L23 / CL-121: a lower read of the applied entry
REREAD_RAISED = "REREAD_RAISED"       # L23 / CL-121: a higher read, applied forward-only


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
        self.position.metadata.pop(_UNCORROBORATED, None)
        self.position.metadata[_UNFILLED_RUN] = 0
        self.position.set_state("OPEN")

    def on_entry_ended(self, order_id: str, status: str,
                       filled_quantity: float,
                       avg_fill_price: float | None = None,
                       *, dust_floor: float | None = None,
                       entry_ts: float | None = None,
                       executions=_NOT_SUPPLIED) -> str:
        """The venue ENDED the entry order without filling it.

        `executions` (F16 / CL-808 (b)): the independent trade-ledger read
        for this order, read only on the CONFIRMING observation (see
        `NO_LEDGER` above for its values)."""
        return self._on_entry_ended(order_id, status, filled_quantity,
                                    avg_fill_price, dust_floor=dust_floor,
                                    entry_ts=entry_ts, executions=executions)

    def would_confirm(self, order_id: str, status: str,
                      filled_quantity: float) -> bool:
        """True when this zero-fill observation is the SECOND identical one,
        the read that would confirm FLAT. The bot asks the trade ledger only
        then, so the first read costs the venue's counter nothing."""
        return (self.position.state == "ENTRY_SUBMITTED"
                and order_id == self.position.entry_order_id
                and float(filled_quantity or 0.0) == 0.0
                and self.position.metadata.get(_OBSERVED)
                == [order_id, status, float(filled_quantity or 0.0)])

    def _on_entry_ended(self, order_id: str, status: str,
                        filled_quantity: float,
                        avg_fill_price: float | None = None,
                        *, dust_floor: float | None = None,
                        entry_ts: float | None = None,
                        executions=_NOT_SUPPLIED) -> str:
        """The venue ENDED the entry order without filling it.

        Returns ENDED_PENDING_CONFIRM on a first observation (state
        unchanged), ENDED_FLAT once a second identical observation confirms
        it, ENDED_HALTED when that makes HALT_AFTER_UNFILLED in a row, and
        ENDED_ERROR when the order ended with a fill and no average price.
        With a fill AND its average price the end is a SHORT entry and goes
        to `on_entry_short` (L23, CL-121). Raises on a call that cannot be
        about this lifecycle's entry."""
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
        if filled > 0 and avg_fill_price is not None:
            return self.on_entry_short(order_id, status, filled,
                                       avg_fill_price, dust_floor=dust_floor,
                                       entry_ts=entry_ts)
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
            md.pop(_UNCORROBORATED, None)
            return ENDED_PENDING_CONFIRM
        # F16 / CL-808 (b): the confirming read, checked against the venue's
        # trade ledger before anything is declared FLAT.
        corroborated_by = None
        if executions is not _NOT_SUPPLIED:
            if executions is None:
                md[_UNCORROBORATED] = (
                    f"trade ledger read for {order_id} not answered "
                    "(lookup_failed); the confirmation holds and is asked again")
                return ENDED_PENDING_CONFIRM
            if executions == NO_LEDGER:
                md.pop(_OBSERVED, None)
                md.pop(_UNCORROBORATED, None)
                md[_LAST_OUTCOME] = {"order_id": order_id, "status": status,
                                     "filled_quantity": 0.0,
                                     "corroborated_by": None}
                self.mark_error(
                    f"entry {order_id} ended {status} with 0 filled, and the venue "
                    "adapter has no trade-ledger read to corroborate it: FLAT "
                    "cannot be confirmed (F16 / CL-808) - reconcile before trading")
                return ENDED_ERROR
            found = float(executions)
            if found > 0:
                md.pop(_OBSERVED, None)
                md.pop(_UNCORROBORATED, None)
                md[_LAST_OUTCOME] = {"order_id": order_id, "status": status,
                                     "filled_quantity": 0.0,
                                     "ledger_quantity": found,
                                     "corroborated_by": None}
                self.mark_error(
                    f"entry {order_id}: the order record says {status} with 0 "
                    f"filled, the venue's trade ledger holds {found} executed for "
                    "it - two venue records disagree, the position is unknown "
                    "(F16 / CL-808) - reconcile before trading")
                return ENDED_ERROR
            corroborated_by = "trade_ledger: no execution for this order"
        md.pop(_OBSERVED, None)
        md.pop(_UNCORROBORATED, None)
        run = int(md.get(_UNFILLED_RUN, 0) or 0) + 1
        md[_UNFILLED_RUN] = run
        md[_LAST_OUTCOME] = {"order_id": order_id, "status": status,
                             "filled_quantity": 0.0,
                             "corroborated_by": corroborated_by}
        self.position.entry_order_id = None
        if run >= HALT_AFTER_UNFILLED:
            self.mark_error(
                f"halted: {run} consecutive entries ended unfilled (the last "
                f"{order_id}, {status}) - disabled until an authorized person "
                "re-enables it (FIA 2024 automated-trading risk controls)")
            return ENDED_HALTED
        self.position.set_state("FLAT")
        return ENDED_FLAT

    def on_entry_short(self, order_id: str, status: str,
                       filled_quantity: float, avg_fill_price: float,
                       *, requested_quantity: float | None = None,
                       dust_floor: float | None = None,
                       entry_ts: float | None = None) -> str:
        """The venue ENDED the entry with a fill BELOW the request (L23,
        CL-121): a terminal-unfilled status with executions, or a FILLED
        report short of `requested_quantity`.

        ENDED_PENDING_CONFIRM on a first observation; on a second identical
        one, ENDED_PARTIAL_OPEN (state OPEN at the filled quantity and its
        average price), ENDED_DUST (ERROR: below `dust_floor`, the venue's
        minimum order size, so nothing automated can exit it), or
        ENDED_ERROR under PARTIAL_ENTRY_POLICY "ERROR" or without a usable
        price. An unknown `dust_floor` (None) is RECORDED as unknown and
        does not refuse: the exit's refusal at the venue is then the classed
        PERMANENT path that halts visibly (F23)."""
        if self.position.state != "ENTRY_SUBMITTED":
            raise RuntimeError(
                f"Cannot end an entry while state={self.position.state}")
        if order_id != self.position.entry_order_id:
            raise RuntimeError(
                f"order {order_id!r} is not the entry in flight "
                f"({self.position.entry_order_id!r})")
        filled = float(filled_quantity or 0.0)
        if filled <= 0:
            raise ValueError("a short entry has a fill; an unfilled end is "
                             "on_entry_ended's")
        if status == "FILLED":
            # "short" is `partial_position.assess_fill`'s PARTIAL (B3-3), the
            # estate's one judgement of a partial fill and its tolerance
            req = float(requested_quantity or 0.0)
            if not (req > 0 and assess_fill(order_id, req, filled).is_partial):
                raise ValueError(
                    f"FILLED {filled} of {requested_quantity!r} is not short")
        elif status not in TERMINAL_UNFILLED:
            raise ValueError(f"{status!r} does not END an order (FIX: Pending "
                             "Cancel does not indicate that the order has "
                             "been canceled)")
        md = self.position.metadata
        price = float(avg_fill_price or 0.0)
        outcome = {"order_id": order_id, "status": status,
                   "filled_quantity": filled,
                   "requested_quantity": requested_quantity,
                   "avg_fill_price": price,
                   "dust_floor": dust_floor if dust_floor is not None else "UNKNOWN"}
        if PARTIAL_ENTRY_POLICY != "ADOPT" or price <= 0:
            md.pop(_OBSERVED, None)
            md[_LAST_OUTCOME] = {**outcome, "adopted": False}
            self.mark_error(
                f"entry {order_id} ended {status} with {filled} filled: the "
                "venue holds a partial position "
                + ("this lifecycle does not adopt (PARTIAL_ENTRY_POLICY)"
                   if price > 0 else "and reported no average price")
                + " (FIX OrdStatus 4: canceled with or without executions)"
                " - reconcile before trading")
            return ENDED_ERROR
        seen = [order_id, status, filled, price]
        if md.get(_OBSERVED) != seen:
            md[_OBSERVED] = seen
            return ENDED_PENDING_CONFIRM
        md.pop(_OBSERVED, None)
        if dust_floor is not None and filled < float(dust_floor):
            md[_LAST_OUTCOME] = {**outcome, "adopted": False, "dust": True}
            self.mark_error(
                f"DUST: entry {order_id} ended {status} with {filled} filled, "
                f"below the venue's minimum order size {dust_floor}: no order "
                "can exit it, so it is a person's to clear - reconcile before "
                "trading (Kraken: no exceptions to the minimums)")
            return ENDED_DUST
        self.on_entry_filled(quantity=filled, entry_price=price,
                             entry_ts=entry_ts)
        md[_LAST_OUTCOME] = {**outcome, "adopted": True}
        return ENDED_PARTIAL_OPEN

    def on_entry_reread(self, order_id: str, filled_quantity: float,
                        avg_fill_price: float) -> str:
        """A later read of the order this OPEN position was entered from
        (L23, CL-121). Executed volume only grows — FIX CumQty(14) is the
        "Total quantity ... filled", and `live_order_state` already refuses
        to let a filled quantity shrink (447 F2) — so a LOWER read is a
        lagged one and changes nothing (REREAD_STALE), and a HIGHER read is
        the newer truth and raises the position to it (REREAD_RAISED). It
        found the third latch: a full fill applied, then a stale read
        reporting it short, went to ERROR over a correct position."""
        if self.position.state != "OPEN":
            raise RuntimeError(
                f"Cannot re-read an entry while state={self.position.state}")
        if order_id != self.position.entry_order_id:
            raise RuntimeError(
                f"order {order_id!r} is not the entry this position came from "
                f"({self.position.entry_order_id!r})")
        filled = float(filled_quantity or 0.0)
        held = float(self.position.quantity or 0.0)
        price = float(avg_fill_price or 0.0)
        if filled <= held + 1e-12 or price <= 0:
            return REREAD_STALE
        self.position.metadata["entry_reread_raised"] = {
            "order_id": order_id, "from": held, "to": filled}
        self.position.quantity = filled
        self.position.entry_price = price
        return REREAD_RAISED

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