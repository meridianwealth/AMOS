"""The in-flight order poll — the live lifecycle learns of a fill when the venue
answers, not when two reconciles have disagreed (CL-226, F28-LIVE-PATH-RESIDUE).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
After a submit nothing asked the venue about the order again. A non-flat
lifecycle returns from `LiveBot.process_symbol` without a read, and
`sync_order_into_lifecycle` was reached only from two REPAIR paths —
`_adopt_unknown` and the reconcile's LOOK_UP_ORDER, which `account_sync`
proposes after `K_MISSES = 2` disagreeing reconciles at
`run_live_loop.RECONCILE_EVERY_CYCLES = 12` five-second cycles. So every fill
first appeared as a reconcile discrepancy and a QUARANTINE row, and the
lifecycle sat in ENTRY_SUBMITTED while the account held the position —
measured through the real bot at the runner's cadence in
`scripts/mc_cl226_inflight_poll.py` (research note
`research/R-CL226-inflight-order-poll.md` §4). The test harnesses never saw it:
the order-race harness and F23's arenas call `sync_order_into_lifecycle`
themselves on every tick, a poller production does not have.

WHAT THIS DOES
--------------
`InFlightPoller.poll(bot)` asks the venue, BY ORDER ID, for each order of ours
still in flight (`in_flight`), oldest first, and hands each ANSWER to the
bot's one transition (`LiveBot.sync_order_into_lifecycle`) — the code every
repair path already uses, so no second reading of a venue answer exists.

* **It spends only the headroom the rest of the loop leaves.** The venue's
  call counter is modelled ONCE, charged at the adapter's private-call choke
  point (`execution/venue_call_counter.py`); the poll asks only when a read
  plus `RESERVE_AFTER_POLL` fits under the ceiling. A fixed partition of the
  counter was built first and REFUTED by its own break test (research §4).
* **No yield to a pending-unknown lookup was needed.** Pre-registered as the
  favoured design and MEASURED unnecessary once the lookup normalizes the
  listing's row instead of reading the order again (1, or 1+4, where it cost
  up to 10): with and without the yield the gate's numbers are identical, so
  the simpler design was adopted (research §5).
* **A non-answer is not an answer.** Inside the venue's eventual-consistency
  window Kraken's adapter returns `PENDING_LOOKUP` with no quantities; it is
  counted and asked again next tick, never applied.
* **A failed read is not an absence.** It stops this tick's poll and is
  journaled by the bot; it latches nothing, and the reconcile stays the
  backstop.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE (R3): it follows EVERY order in
flight, not only the entry — an exit order, once one is built (447's OCO), is
followed by the same loop; it keeps asking about the lifecycle's own order
after the book already holds it terminal, which is what a SHORT end needs to
be confirmed; and the counter it reads meters every private call, so the poll
can be held to the venue's limit rather than to an estimate.

WHAT IT DOES NOT DO: push. Kraken's WebSocket v2 `executions` channel streams
order status and fills (research §2); the peer-reviewed comparison of push
and pull (Bhide et al. 2002) finds pull the RESILIENT half of a hybrid, and
this is that half — a stream added later keeps it as its fallback.

DETERMINISM: no clock is read here. The counter decays on the clock threaded
into it; with no counter the poll asks at most `NO_COUNTER_POLLS_PER_TICK`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

#: Kraken's adapter answers this inside the venue's eventual-consistency
#: window ("QueryOrders does not list the txid yet; poll again" —
#: `live_kraken_adapter.get_order_status`). Not an answer.
NOT_AN_ANSWER = frozenset({"PENDING_LOOKUP"})

#: A book entry that never reached a venue (validate-only AddOrder,
#: `live_kraken_adapter.submit_order`). Nothing rests there to ask about.
NEVER_SENT = frozenset({"VALIDATED_NOT_SUBMITTED"})

#: The endpoint one poll read costs (`live_kraken_adapter.poll_order`:
#: QueryOrders alone, no ClosedOrders fallback — the next tick is the retry).
POLL_ENDPOINT = "QueryOrders"

#: What the rest of ONE cycle may still charge after the poll has run,
#: derived from the code that runs after it (2026-10-14): the dead-man's
#: re-arm (`LiveBot.venue_heartbeat`, CancelAllOrdersAfter 1), a reconcile
#: (`LiveBot.reconcile`: BalanceEx 1 + OpenOrders 1) and one LOOK_UP_ORDER
#: repair (`sync_order`: QueryOrders 1 + its ClosedOrders fallback 4).
RESERVE_AFTER_POLL = 1.0 + 2.0 + 5.0

#: With no counter to read, one order a tick — the runner's own rate. Chosen
#: a priori; no production entry point runs a poll without a counter.
NO_COUNTER_POLLS_PER_TICK = 1

#: Lifecycle states whose order the LIFECYCLE has not yet settled.
_UNSETTLED = {"ENTRY_SUBMITTED": "entry_order_id", "EXIT_SUBMITTED": "exit_order_id"}


def is_answer(status: Optional[dict]) -> bool:
    """True when a status read carries the venue's state: a dict that is not
    the eventual-consistency non-answer and that has a filled quantity."""
    if not isinstance(status, dict):
        return False
    if str(status.get("status")) in NOT_AN_ANSWER:
        return False
    return "filled_quantity" in status


def _field(o, name):
    return o[name] if isinstance(o, dict) else getattr(o, name)


def in_flight(bot) -> list:
    """The orders to ask about, oldest first: every order the book holds as
    not terminal (never one that was never sent), and the order the
    LIFECYCLE is still waiting on even when the book already holds it
    terminal — a SHORT or unfilled end is confirmed by
    `live_lifecycle.on_entry_ended` only on a SECOND identical read, and the
    first read makes the book's copy terminal (`--plant book_only` in the
    gate)."""
    out = []
    for o in bot.order_book.open_orders():
        if str(_field(o, "status")) in NEVER_SENT:
            continue
        out.append(str(_field(o, "order_id")))
    pos = bot.lifecycle.position
    attr = _UNSETTLED.get(pos.state)
    oid = getattr(pos, attr, None) if attr else None
    if oid and str(oid) not in out:
        held = bot.order_book.get(str(oid))
        if held is None or str(_field(held, "status")) not in NEVER_SENT:
            out.append(str(oid))
    return out


@dataclass
class PollResult:
    asked: list = field(default_factory=list)
    applied: dict = field(default_factory=dict)
    not_answers: list = field(default_factory=list)
    deferred: list = field(default_factory=list)
    failed: Optional[str] = None


@dataclass
class InFlightPoller:
    """Follows every order of ours in flight, within the counter's headroom.

    `counter` is the adapter's own `VenueCallCounter` (the same object its
    private calls charge). `trust_one_read` exists ONLY as the gate's plant (a
    non-answer applied as an answer); production never sets it."""
    counter: object = None
    reserve: float = RESERVE_AFTER_POLL
    trust_one_read: bool = False
    not_answers: int = 0
    failures: int = 0
    deferrals: int = 0

    def _read_fn(self, bot):
        return getattr(bot.adapter, "poll_order", None) or \
            getattr(bot.adapter, "sync_order", None)

    def poll(self, bot) -> PollResult:
        out = PollResult()
        if getattr(bot, "validate_only", False):
            return out                       # nothing was sent, nothing rests
        read = self._read_fn(bot)
        if read is None:
            return out
        orders = in_flight(bot)
        if not orders:
            return out
        for i, oid in enumerate(orders):
            if self.counter is not None:
                cost = self.counter.cost_of(POLL_ENDPOINT)
                if not self.counter.affordable(cost, self.reserve):
                    out.deferred.extend(orders[i:])
                    self.deferrals += 1
                    break
            elif i >= NO_COUNTER_POLLS_PER_TICK:
                out.deferred.extend(orders[i:])
                break
            out.asked.append(oid)
            try:
                synced = read(oid)
            except Exception as exc:  # noqa: BLE001 — a failed read is not absent
                self.failures += 1
                out.failed = f"{oid}: {type(exc).__name__}: {str(exc)[:120]}"
                out.deferred.extend(orders[i + 1:])
                break
            if not self.trust_one_read and not is_answer((synced or {}).get("status")):
                self.not_answers += 1
                out.not_answers.append(oid)
                continue
            out.applied[oid] = bot.sync_order_into_lifecycle(synced).get("status")
        return out
