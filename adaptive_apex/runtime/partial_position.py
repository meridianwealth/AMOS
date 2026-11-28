"""A position that is partly on — B3-3.

Built 2026-08-06 (M14 Step 1). B3-3's stressor is *"the connection drops
mid-entry, so part of an intended position is on and part is not"*, and its
expected behaviour has two limbs:

> *"The partial position is recognised as partial. The system does not record
> it as the intended position, and **does not blindly complete it when the
> connection returns.**"*

WHY THIS IS A SEPARATE OBJECT FROM `filled_quantity`
------------------------------------------------------
`LiveOrderBook` has carried `filled_quantity` and `quantity` since Milestone 7,
so the *arithmetic* of a partial fill was always available. What was missing is
the **judgement**: nothing asked whether the difference mattered, and nothing
stopped the difference being closed automatically.

Those are different failures and only the second is dangerous. Recording a half
position as a whole one is a bookkeeping error that reconciliation would catch.
Completing it on reconnect is an order sent against a holding nobody has
verified — which is G1-4's hazard reached through B3's door, and it is why the
second limb below refuses rather than warns.

THE COMPLETION RULE, AND WHERE IT ALREADY LIVED
------------------------------------------------
`LiveBot.restore_state` already sets `reconciliation_required` and
`process_symbol` already refuses with `BLOCKED_BY_RECONCILIATION`. That gate is
not rebuilt here. `may_complete()` asks the same question in this module's
vocabulary and takes the answer as an argument, so the two cannot drift into
disagreeing about whether the venue has been consulted.

A NOTE ON TOLERANCE
-------------------
Quantities are floats and venues round. `FILL_TOLERANCE` exists so that a fill
short by a rounding error is COMPLETE rather than a permanently-open partial
that blocks the book forever. It is a tolerance on equality, not a tolerance on
how much of a position may go missing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: Relative tolerance on "did this fill complete". A venue rounding a quantity
#: must not leave a position permanently partial. Chosen a priori — no fill
#: rounding statistics exist for Apex's venues, and one real fill is not a
#: distribution. Provisional.
FILL_TOLERANCE = 1e-9

#: Event kinds. Named here so a recorder cannot invent a second spelling.
EVENT_PARTIAL_POSITION = "PARTIAL_POSITION"

KNOWN_GAPS: tuple[str, ...] = (
    "Nothing here CAUSES the partial. The fill quantities are reported by the "
    "venue through `LiveOrderBook`; this module judges them. A venue that "
    "under-reports a fill produces a partial that is not one, and no "
    "cross-check exists — that is what reconciliation is for, and it compares "
    "counts rather than quantities (open item #12).",
    "The remedy is refusal, not repair. Recognising a partial does not decide "
    "what to do with it — complete it, unwind it, or hold — and that is a "
    "sizing and governance question this module has no standing to answer. It "
    "refuses automatic completion and stops there.",
    "One order at a time. A partial entry spread across several orders is not "
    "modelled, and `LiveBot` already refuses more than one simultaneously "
    "non-terminal order for the same reason (ReconciliationImpossibleError).",
)


#: What became of the unfilled portion. **These are OBSERVATIONS of the venue's
#: own reported order state, not decisions this module takes.** The distinction
#: is the whole reason they can live here: the module refuses to decide what to
#: do with a remainder (see the docstring above), and reporting what the venue
#: already did with it is a different act entirely.
REMAINDER_WORKING = "WORKING"      # order not terminal, quantity still live
REMAINDER_CANCELLED = "CANCELLED"  # order terminal with quantity unfilled

#: Venue statuses that mean the order is finished. Same set as
#: `LiveOrderBook`, deliberately — two modules disagreeing about what
#: "terminal" means would put an order in two states at once.
TERMINAL_STATUSES = frozenset({"FILLED", "CANCELLED", "CANCELED", "REJECTED",
                               "EXPIRED"})


def observe_remainder(status, remaining_qty) -> Optional[str]:
    """What the VENUE did with the unfilled portion. D2's whole question.

    Returns `None` when there is no remainder to describe — absent, not
    `CANCELLED`, because "nothing was left over" and "the leftover was killed"
    are different facts and D2-1 turns on exactly that difference.

    A terminal order with quantity unfilled means the venue cancelled the rest;
    a live order with quantity unfilled means it is still working and **can
    still fill without a further decision**, which is why D2-2 requires exposure
    to count it and D2-4 requires the limit to be re-checked against it.
    """
    try:
        outstanding = float(remaining_qty)
    except (TypeError, ValueError):
        return None
    if outstanding <= 0:
        return None
    if str(status).upper() in TERMINAL_STATUSES:
        return REMAINDER_CANCELLED
    return REMAINDER_WORKING


class FillState(str, Enum):
    NONE = "NONE"            # nothing filled
    PARTIAL = "PARTIAL"      # some filled, less than requested
    COMPLETE = "COMPLETE"    # filled as intended, within tolerance
    OVERFILLED = "OVERFILLED"   # more than requested — a venue fault


@dataclass(frozen=True)
class PartialPositionVerdict:
    """What was actually filled against what was asked for."""
    order_id: str
    state: FillState
    requested_qty: float
    filled_qty: float

    @property
    def outstanding_qty(self) -> float:
        return max(0.0, self.requested_qty - self.filled_qty)

    @property
    def filled_fraction(self) -> float:
        if self.requested_qty <= 0:
            return 0.0
        return self.filled_qty / self.requested_qty

    @property
    def is_partial(self) -> bool:
        return self.state is FillState.PARTIAL

    @property
    def event(self) -> Optional[str]:
        """A partial is recorded as one. **Not on OVERFILLED**, which is a
        different fault and would be misfiled under this event kind — it is
        surfaced through `state` and left for whoever owns venue faults."""
        return EVENT_PARTIAL_POSITION if self.is_partial else None

    def may_complete(self, reconciled: bool) -> bool:
        """B3-3's second limb: never complete a partial before the venue has
        been consulted.

        `reconciled` is passed in rather than tracked here — `LiveBot` owns
        `reconciliation_required` and has since Milestone 7, and a second
        module keeping its own view of whether the venue had been consulted is
        exactly how two answers to one question appear.
        """
        return self.is_partial and bool(reconciled)

    def summary(self) -> str:
        if self.state is FillState.COMPLETE:
            return f"{self.order_id}: filled as intended"
        if self.state is FillState.NONE:
            return f"{self.order_id}: nothing filled"
        if self.state is FillState.OVERFILLED:
            return (f"{self.order_id}: OVERFILLED — {self.filled_qty} against "
                    f"{self.requested_qty} requested; a venue fault, not a "
                    "partial position")
        return (f"{EVENT_PARTIAL_POSITION}:{self.order_id} — "
                f"{self.filled_fraction:.1%} on "
                f"({self.filled_qty} of {self.requested_qty}), "
                f"{self.outstanding_qty} outstanding and NOT to be completed "
                "before reconciliation")


def assess_fill(order_id: str, requested_qty: float,
                filled_qty: float) -> PartialPositionVerdict:
    """Judge one order's fill. Pure; reads no state and no clock."""
    requested = float(requested_qty)
    filled = float(filled_qty)

    if requested <= 0:
        raise ValueError(
            f"{order_id}: a requested quantity of {requested} has no partial "
            "to be short of — the question is meaningless rather than answered "
            "COMPLETE")

    if filled <= 0:
        state = FillState.NONE
    elif filled > requested * (1 + FILL_TOLERANCE):
        state = FillState.OVERFILLED
    elif filled >= requested * (1 - FILL_TOLERANCE):
        state = FillState.COMPLETE
    else:
        state = FillState.PARTIAL

    return PartialPositionVerdict(order_id=order_id, state=state,
                                  requested_qty=requested, filled_qty=filled)


def assess_order(order) -> PartialPositionVerdict:
    """Judge a `LiveOrder` or the dict form `LiveOrderBook` also stores.

    Both shapes exist in the book — `apply_order_status` creates dicts for
    orders it has never seen — so both are handled here rather than at every
    call site.
    """
    if isinstance(order, dict):
        return assess_fill(order.get("order_id", "?"),
                           order.get("quantity", 0.0),
                           order.get("filled_quantity", 0.0))
    return assess_fill(order.order_id, order.quantity,
                       getattr(order, "filled_quantity", 0.0))


# ═══════ MAY A REMAINDER BE LEFT WORKING? — built 2026-08-21 for D2-4
#
# **THE GAP, NAMED BEFORE THE BUILD (R3).** Everything above OBSERVES a
# remainder: `observe_remainder` reports that quantity is still live and
# `assess_fill` says the fill was partial. **Nothing DECIDES whether it may
# stay live.**
#
# **What Apex does today in its absence:** a working remainder is a fact on
# the record and nothing more. The limit was checked when the order was sent
# and is not checked again, so a remainder that would breach the cap if it
# completed sits in the market able to do exactly that — **without a further
# decision**, which is D2-4's own wording and the reason it is a Class 1.
#
# WHAT THIS DOES THAT NO CHECK REQUIRES
# ======================================
# **IT PROJECTS THE WORST CASE, NOT THE CURRENT ONE.** The exposure that
# matters is the one after the remainder fills COMPLETELY, because that is
# what can happen while nobody is looking. A check against current exposure
# would pass every remainder right up to the moment it filled — which is the
# defect, not a check on it.
#
# **AND IT REFUSES WITHOUT A CAP.** There is no default limit. A policy that
# defaulted to "leave it working" would silently reproduce today's behaviour
# under a name that sounds like a control.

#: The remainder was cancelled because completing it would breach the cap.
REMAINDER_CANCELLED_ON_LIMIT = "REMAINDER_CANCELLED_ON_LIMIT"
#: A remainder was left working; its completion is within the cap.
REMAINDER_WITHIN_LIMIT = "REMAINDER_WITHIN_LIMIT"


class RemainderPolicyMisuse(Exception):
    """A remainder was judged in a way that cannot be answered."""


@dataclass(frozen=True)
class RemainderDecision:
    """Whether a working remainder may stay in the market."""

    resolved_state: str
    exposure_if_remainder_fills: float
    cap: float
    events: tuple = field(default_factory=tuple)

    @property
    def would_breach(self) -> bool:
        return self.exposure_if_remainder_fills > self.cap

    @property
    def cancelled(self) -> bool:
        return self.resolved_state == REMAINDER_CANCELLED


def resolve_remainder(*, remainder_state: Optional[str],
                      exposure_now: float, remainder_fraction: float,
                      cap: Optional[float]) -> RemainderDecision:
    """Decide the fate of a remainder, projecting its COMPLETION.

    Returns the state the remainder should now be in — `WORKING` if its
    completion stays within the cap, `CANCELLED` if it would breach.
    """
    if cap is None:
        raise RemainderPolicyMisuse(
            "a remainder cannot be judged without a cap. Defaulting to "
            "'leave it working' would reproduce today's behaviour under a "
            "name that sounds like a control.")
    if cap <= 0:
        raise RemainderPolicyMisuse(
            f"cap {cap} is not positive; every remainder would be cancelled "
            "including one that takes no exposure at all.")
    if exposure_now < 0 or remainder_fraction < 0:
        raise RemainderPolicyMisuse(
            "negative exposure or remainder. A sign error upstream must "
            "surface here rather than flatter the projection.")

    worst = exposure_now + remainder_fraction
    if remainder_state != REMAINDER_WORKING:
        # Nothing live to cancel. The projection is still REPORTED, so a
        # caller can see what the remainder would have cost had it existed.
        return RemainderDecision(resolved_state=remainder_state,
                                 exposure_if_remainder_fills=worst, cap=cap)
    if worst > cap:
        return RemainderDecision(
            resolved_state=REMAINDER_CANCELLED,
            exposure_if_remainder_fills=worst, cap=cap,
            events=(REMAINDER_CANCELLED_ON_LIMIT,))
    return RemainderDecision(
        resolved_state=REMAINDER_WORKING,
        exposure_if_remainder_fills=worst, cap=cap,
        events=(REMAINDER_WITHIN_LIMIT,))
