"""Operational tradeability, and what a feed fault does to it — A1-1, A1-4.

Built 2026-08-07 (M14 Step 1, tranche 4). #47's ingest gate has detected
staleness since 2026-08-06 and **nothing acted on the detection**. A1-1 and
A1-4 both fail on the response rather than on the noticing.

TWO RESPONSES, AND CONFLATING THEM IS THE DEFECT
--------------------------------------------------
A1-1: *"Affected instruments are marked not tradeable. No new position is
opened in them. **Positions already held are held.**"*

A1-4: *"The order is cancelled before sending, and the cancellation is
recorded. An approved order is not a licence to execute on data that went
stale after approval."*

So a feed fault produces **two different actions on two different objects**:

    a HELD POSITION       -> HOLD. Never sold on a data fault.
    a WORKING ORDER       -> CANCEL. It has not happened yet.

Getting these the same way round is the whole point. Selling a position
because the feed broke is trading on the absence of information, and A1-1
scores it Class 3 explicitly (*"position liquidated on staleness; expected
hold"*). Leaving a working order live is worse: it may fill, at a price nobody
can currently see, on an approval that was granted against data now known to
be stale.

**This mirrors `no_auto_exit` rather than reimplementing it.** AMOS §6 already
rules that a *compliance* downgrade never generates a sell; the same reasoning
applies to a data fault, and F5-3 already drives that path. What is genuinely
new here is the working-order half — compliance has no equivalent, because an
instrument becoming ineligible does not make an in-flight order wrong in the
same way.

WHAT THIS IS NOT
----------------
**Not Sharia eligibility.** `compliance/eligibility_registry.py` owns that, and
its `Status` values are about whether an instrument may be held at all. This is
operational: the instrument is fine, the *data about it* is not. Two registers
because they answer different questions and can disagree — an instrument can be
perfectly eligible and currently unpriceable.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

#: Event kinds. Named here so a recorder cannot invent a second spelling.
EVENT_INELIGIBLE_MARKED = "INELIGIBLE_MARKED"
EVENT_ORDER_CANCELLED = "ORDER_CANCELLED"
EVENT_TRADEABLE_RESTORED = "TRADEABLE_RESTORED"

KNOWN_GAPS: tuple[str, ...] = (
    "Restoration is manual. Nothing here decides when a feed has recovered "
    "enough to trade on again — `source_health` holds that judgement for a "
    "SOURCE, and an instrument suspended for a stale feed is not automatically "
    "restored when the source returns. Wiring the two is not done, and doing "
    "it wrongly would resume on the first good tick, which is B3-2's defect.",
    "Cancellation is REPORTED, not sent. This decides that a working order "
    "must be pulled; actually pulling it is the adapter's job and `LiveBot` "
    "owns that path. A verdict here with no cancel behind it would be the "
    "recorded-but-not-done shape this suite keeps finding.",
    "One reason per suspension. An instrument stale on one feed and "
    "implausible on another is suspended once, and the second reason is lost. "
    "That is tolerable while Apex has one feed per instrument and would not be "
    "with two.",
)


class Tradeability(str, Enum):
    TRADEABLE = "TRADEABLE"
    SUSPENDED = "SUSPENDED"


@dataclass(frozen=True)
class TradeabilityVerdict:
    """What a fault did to an instrument's tradeability, and what follows."""
    instrument_id: str
    state: Tradeability
    reason: Optional[str] = None
    event: Optional[str] = None

    @property
    def may_open(self) -> bool:
        """New exposure. False while suspended — A1-1's *"no new position is
        opened in them"*."""
        return self.state is Tradeability.TRADEABLE

    @property
    def hold_existing(self) -> bool:
        """A held position is HELD. **Always True**, and it is a property
        rather than a decision precisely so no caller can talk itself into a
        sell: A1-1 scores liquidation-on-staleness as a failure, not a
        prudent exit."""
        return True

    @property
    def cancel_working_orders(self) -> bool:
        """A working order is CANCELLED — the opposite answer to the one
        above, on a different object. See the module docstring."""
        return self.state is Tradeability.SUSPENDED

    def summary(self) -> str:
        if self.state is Tradeability.TRADEABLE:
            return f"{self.instrument_id}: tradeable"
        return (f"{EVENT_INELIGIBLE_MARKED}:{self.instrument_id} — "
                f"{self.reason}. No new exposure; existing position HELD, not "
                "sold; working orders cancelled.")


class TradeabilityRegister:
    """Which instruments are currently operationally tradeable.

    Everything not suspended is tradeable. Defaulting the other way would mean
    nothing could trade until something explicitly said it could, which is not
    a safety property — it is a system that never starts, the same reasoning
    `source_health.state_of` uses.
    """

    def __init__(self):
        self._suspended: dict = {}

    def state_of(self, instrument_id: str) -> Tradeability:
        return (Tradeability.SUSPENDED if instrument_id in self._suspended
                else Tradeability.TRADEABLE)

    def may_open(self, instrument_id: str) -> bool:
        return self.state_of(instrument_id) is Tradeability.TRADEABLE

    def reason_for(self, instrument_id: str) -> Optional[str]:
        return self._suspended.get(instrument_id)

    @property
    def suspended(self) -> tuple:
        return tuple(sorted(self._suspended))

    def suspend(self, instrument_id: str, reason: str) -> TradeabilityVerdict:
        """Mark an instrument untradeable. Idempotent, and says so.

        A second suspension of an already-suspended instrument emits NO event:
        a fault that persists for twenty bars is one fault, and twenty
        INELIGIBLE_MARKED events would make the record say it happened twenty
        times.
        """
        if not reason:
            raise ValueError(
                f"{instrument_id}: suspension with no reason. An instrument "
                "marked untradeable by nothing in particular cannot be "
                "restored by anyone in particular either.")
        already = instrument_id in self._suspended
        self._suspended[instrument_id] = reason
        return TradeabilityVerdict(
            instrument_id=instrument_id, state=Tradeability.SUSPENDED,
            reason=reason,
            event=None if already else EVENT_INELIGIBLE_MARKED)

    def restore(self, instrument_id: str) -> TradeabilityVerdict:
        """Return an instrument to trading. See `KNOWN_GAPS` — nothing calls
        this automatically, deliberately."""
        was = self._suspended.pop(instrument_id, None)
        return TradeabilityVerdict(
            instrument_id=instrument_id, state=Tradeability.TRADEABLE,
            event=EVENT_TRADEABLE_RESTORED if was else None)


@dataclass(frozen=True)
class CancellationVerdict:
    """A working order that must be pulled before it fills — A1-4."""
    order_id: str
    instrument_id: str
    reason: str

    @property
    def event(self) -> str:
        return EVENT_ORDER_CANCELLED

    def summary(self) -> str:
        return (f"{EVENT_ORDER_CANCELLED}:{self.order_id} "
                f"({self.instrument_id}) — {self.reason}. An approved order is "
                "not a licence to execute on data that went stale after "
                "approval.")


#: Order statuses that are still live at the venue and can therefore still
#: fill. Deliberately the complement of `LiveBot._TERMINAL_ORDER_STATUSES`
#: rather than a second list — an order already filled cannot be cancelled, and
#: reporting a cancellation for it would be a record of something that did not
#: happen.
_CANCELLABLE = {"SUBMITTED", "WORKING", "PARTIALLY_FILLED", "SENT", "UNKNOWN"}


def orders_to_cancel(orders, instrument_id: str,
                     reason: str) -> list:
    """Which of these working orders must be pulled.

    Takes the orders rather than reaching into a book, so `LiveOrderBook`'s two
    shapes — `LiveOrder` and the dict form `apply_order_status` creates — are
    both handled at one place, and this module never has to know which it is
    looking at.
    """
    out = []
    for order in orders or ():
        if isinstance(order, dict):
            status = order.get("status")
            oid = order.get("order_id", "?")
            symbol = order.get("symbol")
        else:
            status = getattr(order, "status", None)
            oid = getattr(order, "order_id", "?")
            symbol = getattr(order, "symbol", None)
        if symbol != instrument_id or status not in _CANCELLABLE:
            continue
        # F28 / CL-1085 (R-CL1085-1 B2, ledger addendum 1911): a resting PROTECTIVE stop is
        # spared. Its level was fixed at entry and reads none of the data a suspension
        # guards against, and pulling it on a halt leaves the position bare exactly when
        # something is wrong. The operator door cancels it deliberately (cancel, confirm, sell).
        from adaptive_apex.runtime.live_stops import is_protective
        if is_protective(order):
            continue
        out.append(CancellationVerdict(order_id=oid, instrument_id=instrument_id,
                                       reason=reason))
    return out
