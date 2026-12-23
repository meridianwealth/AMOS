"""THE OPERATOR DOOR out of a quarantined book (F268 / CL-809, R-CL809-3; CL-71's ruling cell).
PROVISIONAL.

THE GAP, NAMED (R3). When the bot's picture disagrees with the venue's it quarantines: it blocks
entries and sends no order (`live_bot._apply_repairs`: "Never sends an order"). A quarantine that
never self-resolves (the BLOCKED_FOREVER class: 17,849 scripted schedules on a venue without a
client-id echo, `artifacts/mc_f23_testing_engine.json`) leaves a position frozen with no route out
but a person trading at the venue's website, unrecorded and racing a running bot. What the system
does today in the gap's absence: nothing; a hand trade arrives later as an unattributed fill.

WHAT THIS DECIDES (pure: it returns a plan and never sends an order). Recommendation H3 of
`research/R-F268-live-order-path-four-steps.md` (results 683db9e5):
  * `plan_operator_flatten` — refuses unless the bot is HALTED (kill switch engaged), an OPERATOR
    is named and a REASON given; the plan JOURNALS first, then SELLS; the quantity is sized from
    the VENUE's own position, never the bot's picture (the picture is what the quarantine says is
    suspect), and never more than the venue holds. Sell only: a risk-reducing order (FIA 2024 §1.5,
    grade C: "may allow for risk-reducing orders while preventing risk-increasing orders"); a named,
    authorised person (RTS 6 Art 15(6): "authorisation by a designated individual").
  * `unattributed_fills` — a hand trade at the venue's website cannot be prevented; it is named
    UNATTRIBUTED (no journal row carries its order id), never adopted silently (RTS 6 Art 12(3):
    every order attributable).
  * `violations` — the ratchet's reader over a plan: names a sell larger than the venue's position,
    a sell without a journal row before it, a plan made while the bot runs, and a buy.

REFUSED, by the gate's arm H (seeds 20261204, 20261205, 739954): H1 (frozen, 1,487-1,515 a seed),
H4 (auto-flatten: 2,501-2,524 sells on false alarms). Bainbridge 1983 argues against any hand
takeover; the answer is a narrow scripted door, not none, because a frozen position with no exit
is the worse case.

~~PROVISIONAL, AND NOT ENABLED.~~ Hussain's word, addendum 1612 item 5. ~~No order path imports this
module and no command exposes it; `ENABLED_ON_LIVE_BOT` is False. Enabling it is his ruling on
R-CL809-3.~~

*Dated note, 2026-12-23 (F28 / CL-1085, session A9): RULED and EXPOSED.* R-CL1085-1 part E, E1 (ledger
addendum 1911): the separate command `scripts/operator_flatten.py` plans through this module, run with no live
loop alive under the account lock, dry-run unless `--execute`. `ENABLED_ON_LIVE_BOT` stays False and is read by
nothing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional

ENABLED_ON_LIVE_BOT = False

JOURNAL = "JOURNAL"
SELL = "SELL"
BUY = "BUY"

R_NOT_HALTED = "the bot is not halted: engage the kill switch first"
R_NO_OPERATOR = "no operator named"
R_NO_REASON = "no reason given"
R_NO_VENUE_POSITION = "the venue holds no position in this symbol"
R_OVER_VENUE = "the request is larger than the venue's own position"

V_OVERSELL = "SELL_LARGER_THAN_VENUE"
V_UNJOURNALED = "SELL_WITHOUT_JOURNAL_FIRST"
V_NOT_HALTED = "PLAN_WHILE_BOT_RUNS"
V_BUY = "BUY_THROUGH_OPERATOR_DOOR"


@dataclass(frozen=True)
class Step:
    kind: str
    symbol: str
    quantity: float = 0.0
    detail: dict = field(default_factory=dict)


@dataclass(frozen=True)
class FlattenPlan:
    refused: List[str]
    steps: List[Step]

    @property
    def ok(self) -> bool:
        return not self.refused


def plan_operator_flatten(*, kill_engaged: bool, operator: str, reason: str, symbol: str,
                          venue_positions: Mapping[str, float],
                          requested_quantity: Optional[float] = None) -> FlattenPlan:
    """A reduce-only sell out of a quarantined book, sized from the venue, journaled first."""
    refused: List[str] = []
    if not kill_engaged:
        refused.append(R_NOT_HALTED)
    if not (operator or "").strip():
        refused.append(R_NO_OPERATOR)
    if not (reason or "").strip():
        refused.append(R_NO_REASON)
    held = float(venue_positions.get(symbol, 0.0) or 0.0)
    if not (held > 0):
        refused.append(R_NO_VENUE_POSITION)
    qty = held if requested_quantity is None else float(requested_quantity)
    if held > 0 and not (0 < qty <= held):
        refused.append(R_OVER_VENUE)
    if refused:
        return FlattenPlan(refused, [])
    detail = {"operator": operator.strip(), "reason": reason.strip(), "venue_quantity": held}
    return FlattenPlan([], [Step(JOURNAL, symbol, qty, detail), Step(SELL, symbol, qty, detail)])


def unattributed_fills(venue_fills: Iterable[Mapping], journaled_order_ids: Iterable[str]) -> List[Dict]:
    """Venue fills whose order id no journal row carries: a hand trade, named, not adopted."""
    known = {str(x) for x in journaled_order_ids}
    out = []
    for f in venue_fills:
        oid = str(f.get("order_id") or f.get("client_order_id") or "")
        if oid not in known:
            out.append({**dict(f), "attribution": "UNATTRIBUTED"})
    return out


def violations(steps: Iterable[Step], *, venue_positions: Mapping[str, float],
               kill_engaged: bool) -> List[str]:
    """Name every rule of the door a sequence of steps breaks."""
    out: List[str] = []
    journaled = set()
    steps = list(steps)
    if steps and not kill_engaged:
        out.append(V_NOT_HALTED)
    for s in steps:
        if s.kind == JOURNAL:
            journaled.add(s.symbol)
        elif s.kind == BUY:
            out.append(V_BUY)
        elif s.kind == SELL:
            if s.symbol not in journaled:
                out.append(V_UNJOURNALED)
            if s.quantity > float(venue_positions.get(s.symbol, 0.0) or 0.0):
                out.append(V_OVERSELL)
    return out
