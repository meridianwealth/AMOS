"""THE EXIT PLAN for a live position (F268 / CL-809, R-CL809-1; CL-174's exit design). PROVISIONAL.

THE GAP, NAMED (R3). `LiveBot` submits no exit of any kind (`live_bot.py`: "it cannot arise while
LiveBot submits no exit (447's OCO)"; `live_lifecycle.evaluate_exit` has no live caller). A filled
live position is held with nothing at the venue to protect it and no path out of it. What the
system does today in the gap's absence: holds the position until a person acts.

WHAT THIS DECIDES (pure: it returns actions and never sends one). Recommendation E3 SEQUENCED of
`research/R-F268-live-order-path-four-steps.md` (results 683db9e5, pre-registration 0bc6bfed):
  * `entry_permitted` — NO STOP RULE, NO LIVE ENTRY. The stop level comes only from the
    strategy's own declared stop rule; none is ever invented here (drill step 6: a new number in
    a decision path), so a strategy without one is refused an entry, fail-closed.
  * `plan_after_entry_fill` — BOOK the stop, then SEND it. A stop the order book does not carry
    reads as a FOREIGN order to `account_sync` and quarantines our own bot (the gate's P-book
    plant: 176,057-309,051 self-quarantine reconciles).
  * `plan_strategy_exit` — CANCEL the stop, wait for the venue's CONFIRMATION, then SELL. Kraken:
    "Open orders may prevent more orders from being placed." / "Cancel open orders (even stop
    orders) and try again." (K7, grade B, Kraken sells exchange services); a sell sent over a
    resting stop is refused (the gate's P-unseq plant: 430-931 refusals a cell).
  * `deadman_timeout` — the dead-man switch is NEVER armed while a stop rests. Kraken's switch
    cancels "*all* client orders" (K1, grade B), so armed over a stop it removes the stop at the
    worst moment (the gate's P-deadman plant: p95 beyond stop 55-136 bps against E3's 25-31).
  * `violations` — the ratchet's reader: names every rule above that a sequence of actions
    breaks. A healthy sequence from this module reads empty; each planted fault reads its name.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The gate scored a policy in simulation; this module
is that policy as code with its own reader, so the wiring (when ruled) carries the rules rather
than re-deriving them, and any future exit path can be read against `violations`.

~~PROVISIONAL, AND NOT ENABLED.~~ Built under Hussain's word, ledger addendum 1612 item 5 ("build it
provisionally as well but make sure it goes through the two way ratchet and the four step method.
unpool it"). ~~Nothing in `LiveBot`, `run_live_loop` or any adapter imports this module;
`ENABLED_ON_LIVE_BOT` is False and enabling it is his ruling on R-CL809-1.~~

*Dated note, 2026-12-23 (F28 / CL-1085, session A9): RULED and WIRED.* R-CL1085-1 (ledger addendum 1911,
"okay accepted") wires this planner into `LiveBot` (book then send the stop, cancel-confirm-sell, the
dead-man rule) and the operator door (`scripts/operator_flatten.py`), behind one switch PER SENDER in
`config/live_stops.yaml`, read by `runtime/live_stops.py`, OFF until Hussain turns it on.
`ENABLED_ON_LIVE_BOT` stays False and is still read by nothing: the switch file is the permission. Kept breaks: the cascade
tail (GDAX 2017, grade C) is not modelled; no stop executes in Kraken maintenance (K9); whether
Kraken's switch spares a trigger order is untested (an experiment would be a live order).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Tuple

from adaptive_apex.runtime.venue_guard import DEADMAN_TIMEOUT_S

#: Enabling this on the live bot is Hussain's ruling on R-CL809-1 (addendum 1612). Nothing reads
#: it as permission; it states the fact for a reader.
ENABLED_ON_LIVE_BOT = False

BOOK_STOP = "BOOK_STOP"
SEND_STOP = "SEND_STOP"
CANCEL_STOP = "CANCEL_STOP"
SELL = "SELL"
ENTRY = "ENTRY"
ARM_DEADMAN = "ARM_DEADMAN"

#: Stop states, as the venue's answers move them.
NONE, RESTING, CANCEL_SENT, CANCEL_CONFIRMED, FILLED = (
    "NONE", "RESTING", "CANCEL_SENT", "CANCEL_CONFIRMED", "FILLED")
_LIVE_STOP = (RESTING, CANCEL_SENT)

#: The names `violations` returns.
V_NO_STOP_RULE = "ENTRY_WITHOUT_STOP_RULE"
V_SENT_UNBOOKED = "STOP_SENT_BEFORE_BOOKED"
V_SELL_OVER_STOP = "SELL_WHILE_STOP_RESTS"
V_DEADMAN_OVER_STOP = "DEADMAN_ARMED_OVER_STOP"


@dataclass(frozen=True)
class Action:
    kind: str
    client_order_id: str = ""
    quantity: float = 0.0
    level: Optional[float] = None
    detail: dict = field(default_factory=dict)


def entry_permitted(stop_level: Optional[float]) -> Tuple[bool, str]:
    """An entry is permitted only when the strategy's own stop rule gives a level."""
    if stop_level is None:
        return False, "no stop rule, no live entry (R-CL809-1; the level is never invented here)"
    if not (stop_level > 0):
        return False, f"the stop rule's level {stop_level!r} is not a positive price"
    return True, "the strategy's own stop rule gives the level"


def plan_after_entry_fill(*, quantity: float, stop_level: float,
                          client_order_id: str) -> List[Action]:
    """The protective stop for a filled entry: booked first, then sent."""
    if not (quantity > 0):
        raise ValueError(f"no stop for a non-positive quantity {quantity!r}")
    ok, why = entry_permitted(stop_level)
    if not ok:
        raise ValueError(why)
    if not client_order_id:
        raise ValueError("a stop carries our client order id, so the book can know it")
    return [Action(BOOK_STOP, client_order_id, quantity, stop_level),
            Action(SEND_STOP, client_order_id, quantity, stop_level)]


def plan_strategy_exit(*, stop_state: str, quantity: float,
                       stop_client_order_id: str = "") -> List[Action]:
    """The strategy's own exit: cancel, confirm, then sell. One step per call."""
    if stop_state == RESTING:
        return [Action(CANCEL_STOP, stop_client_order_id)]
    if stop_state == CANCEL_SENT:
        return []                       # wait for the venue's confirmation: never sell over it
    if stop_state == FILLED:
        return []                       # the stop closed the position
    if stop_state in (CANCEL_CONFIRMED, NONE):
        if not (quantity > 0):
            return []
        return [Action(SELL, quantity=quantity)]
    raise ValueError(f"unknown stop state {stop_state!r}")


def deadman_timeout(*, entry_resting: bool, stop_resting: bool, armed: bool,
                    timeout_s: int = DEADMAN_TIMEOUT_S) -> Optional[int]:
    """`venue_guard.DeadMan.plan`'s rule, with the stop added: never armed while a stop rests.
    Returns the timeout to send this cycle, 0 to disarm, or None when nothing needs sending."""
    if stop_resting:
        return 0 if armed else None
    if entry_resting:
        return timeout_s
    return 0 if armed else None


def violations(events: Iterable[Tuple[Action, str]]) -> List[str]:
    """Read a sequence of (action, stop state when it was taken) and name every rule it breaks.

    `ENTRY` carries the stop rule's level in `level` (None when the strategy has none)."""
    out: List[str] = []
    booked = set()
    for action, stop_state in events:
        if action.kind == ENTRY and not entry_permitted(action.level)[0]:
            out.append(V_NO_STOP_RULE)
        elif action.kind == BOOK_STOP:
            booked.add(action.client_order_id)
        elif action.kind == SEND_STOP and action.client_order_id not in booked:
            out.append(V_SENT_UNBOOKED)
        elif action.kind == SELL and stop_state in _LIVE_STOP:
            out.append(V_SELL_OVER_STOP)
        elif action.kind == ARM_DEADMAN and stop_state in _LIVE_STOP:
            out.append(V_DEADMAN_OVER_STOP)
    return out
