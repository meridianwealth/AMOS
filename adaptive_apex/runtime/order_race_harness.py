"""The order-race harness — every ordering of venue events, through the REAL bot.

THE GAP, NAMED (R3, 2026-09-30)
--------------------------------
A race is two things happening close together where the system assumed one
would come first. The estate has guards for several of them — the ambiguity
latch (`runtime/ambiguity.py`), the execution token, the restart-time UNKNOWN
gate, the per-identity reconciler, the lifecycle gate — and **nothing that
runs the guards against the orderings they exist for.** Every one was tested
on the single ordering its author had in mind. A cancel that crosses a fill,
a status poll that answers during the venue's eventual-consistency window
after a FILLED was already applied, a lost submit followed by a fill and a
reconcile that reads the discrepancy and clears the gate anyway — none of
these had ever been executed end to end, so whether the guards close the
races or merely narrow them was an assertion.

What the estate does today in the gap's absence: it trusts each guard's own
unit test, which exercises the guard's branch and never the interleaving.

WHAT THIS BUILDS, AND WHAT IT DELIBERATELY DOES NOT
----------------------------------------------------
* A **scripted venue** (`ScriptedVenue`) that is the truth: it holds the
  orders it actually accepted and the position they actually produced, and
  answers the bot's adapter calls in the Kraken adapter's own shapes —
  including the documented `PENDING_LOOKUP` answer during the venue's
  eventual-consistency window (`live_kraken_adapter.get_order_status`).
* An **event alphabet** (`EVENTS`) small enough to enumerate: a market tick,
  a submit whose response is lost after the venue accepted it, a venue fill,
  an unsolicited venue cancel, a status poll, a lagged poll, a cancel request
  from our side, a restart, a reconcile.
* `run_schedule` drives the REAL `LiveBot` — real lifecycle, real order book,
  real risk manager, real ambiguity ledger, real token registry, the wired
  `PerIdentityReconciler` — through one ordering, then SETTLES it (poll,
  reconcile, poll) so that in-flight states are not judged as outcomes.
* `classify` names the outcome against venue truth. The names are the
  research's own failure classes, not a boolean.
* `enumerate_schedules` is exhaustive over the alphabet to a bounded length;
  `sample_schedules` is the seeded Monte Carlo for the timing-driven part.

**It does not model exits.** `LiveBot.process_symbol` blocks while the
lifecycle is not flat and never builds an exit order, so the harness's world
is the world the bot actually lives in: one entry, then hold. Exit races
(stop crossing target, OCO) are stated as out of scope here rather than
modelled on code that does not exist. **It does not model money.** The
outcome is a wrong picture of position, never a P&L.

PLANTS — the harness must be able to SEE
-----------------------------------------
Three guards the estate already has are removable through `Plants`, at the
harness level and never by editing the bot:

  forget_ambiguity   after a lost submit, act as if it never happened (the
                     exact wrong answer `ambiguity.py` names) — a second
                     order must appear: DOUBLE_SEND
  count_reconciler   wire the count-only `LiveReconciler` in place of the
                     per-identity one — a quantity divergence must read
                     clean to it: RECONCILER_BLIND
  no_lifecycle_gate  flatten the lifecycle before every tick — the one-
                     position discipline is gone: DOUBLE_SEND

A harness that cannot go RED on a removed guard cannot be trusted GREEN on a
present one. Where the LIVE code goes RED with no plant, that is a finding
about the code, recorded as such by the gate script, never softened here.

MODELLING CHOICES, STATED
--------------------------
* Adapter health: `LiveBot._mark_adapter_unhealthy` latches `is_healthy`
  False on any adapter exception. The real adapters carry no recovery path
  for that flag; here a successful POLL restores it, because a harness in
  which every lost submit halts the bot forever measures nothing else.
* Market-event timestamps advance one per TICK, so the execution token
  differs per tick — the token guards a REPLAYED event, not a new one.
* One symbol, BUY only, quantity fixed — `LiveBot`'s own shape.

DETERMINISM: no clock, no unseeded randomness. `sample_schedules` takes a
seed; `run_schedule` is a pure function of its schedule and plants.

TWO VENUES AND THE BOT'S OWN K (CL-465)
---------------------------------------
F23 (addendum 615) gave the bot a client-id lookup and an account sync that
repairs only on the K_MISSES-th consecutive disagreement. The harness kept a
venue that cannot be asked by id and a one-reconcile settle, so it judged the
correct bot on a venue it does not trade on, mid-repair: 1,880 BLOCKED_FOREVER
and 406 DIVERGED of 14,762 schedules to length 5, every one with a lost
submit. Now:

* `KrakenScriptedVenue` echoes the client id and answers the lookup, as the
  adapter the bot trades through does; `ScriptedVenue` stays the venue that
  cannot be asked by id — the IBKR shape, where a lost submit is quarantined
  fail-closed (CL-179). Neither replaces the other: on the Kraken venue the
  lookup answers every lost submit first, so the ambiguity latch and the
  reconciler are never load-bearing there, and their plants read CLEAN.
* `SETTLE` reads `account_sync.K_MISSES` (`settle_for`).
* `fail_closed_foreign` names CL-179's signature exactly, outside `_classify`,
  whose text is unchanged.
* Four more plants (`strip_echo`, `forget_pending`, `never_repair`,
  `held_gate`) remove the guards the new surface and the sync depend on.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Optional

from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.live_bot import LiveBot, ReconciliationImpossibleError
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_reconcile import LiveReconciler
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.reconciler import PerIdentityReconciler
from adaptive_apex.runtime.account_sync import K_MISSES, AccountSync

SYMBOL = "BTC-USD"
VENUE = "kraken"
QUANTITY = 0.001

# ---------------------------------------------------------------- alphabet
TICK = "TICK"                # a market event; the bot may submit
LOST_SUBMIT = "LOST_SUBMIT"  # arm: the NEXT submit is accepted by the venue and its response lost
FILL = "FILL"                # the venue fills its newest open order
VENUE_CANCEL = "VENUE_CANCEL"  # the venue cancels its newest open order, unsolicited
POLL = "POLL"                # the bot syncs every order in its book
LAG_POLL = "LAG_POLL"        # a poll the venue answers PENDING_LOOKUP (eventual consistency)
CANCEL_REQ = "CANCEL_REQ"    # our side pulls working orders (may cross a fill)
RESTART = "RESTART"          # snapshot, new process, restore
RECONCILE = "RECONCILE"      # the bot consults the venue

EVENTS: tuple[str, ...] = (TICK, LOST_SUBMIT, FILL, VENUE_CANCEL, POLL,
                           LAG_POLL, CANCEL_REQ, RESTART, RECONCILE)

def settle_for(k: int = K_MISSES) -> tuple[str, ...]:
    """A settle of `k` reconciles, each followed by a poll. The default is
    `account_sync.K_MISSES` — the bot's own declared convergence budget: it
    repairs a picture only on the K-th consecutive disagreement, so a run
    judged after fewer reconciles is judged mid-repair (CL-465)."""
    if k < 1:
        raise ValueError(f"a settle needs at least one reconcile, got {k}")
    return (POLL,) + (RECONCILE, POLL) * k


#: ~~SETTLE: tuple[str, ...] = (POLL, RECONCILE, POLL)~~
#: [Dated correction, CL-465: one reconcile was written before `account_sync`
#: existed. Since F23 (addendum 615) the bot repairs only on the K_MISSES-th
#: disagreement, so a one-reconcile settle judged every lost submit that
#: filled as DIVERGED mid-repair (406 of 14,762 schedules to length 5). The
#: settle now READS K from the module that owns it, so it cannot drift again.]
SETTLE: tuple[str, ...] = settle_for(K_MISSES)

# ---------------------------------------------------------------- outcomes
CLEAN = "CLEAN"
DOUBLE_SEND = "DOUBLE_SEND"          # the venue accepted an order while one position was already committed
#: [Dated correction, 2026-10-07, CL-116 (L12 follow-on): the comment above read
#: "the venue accepted two orders for one position" and `_classify` tested
#: `accepted_count >= 2`. Once F1 was fixed, an entry the venue ended UNFILLED
#: followed by a re-entry - one position, never two - read as DOUBLE_SEND (73
#: exhaustive schedules, every one at venue quantity <= one order). The class
#: now means what its harm is: an accept on top of exposure ALREADY COMMITTED
#: at the venue - a held position or another live order (FIA 2024: limits are
#: set on POSITION; FIX: a new order after the first ENDED is a new order, a
#: duplicate is the SAME order received twice). A sequential re-entry is
#: counted in `venue_reentries`, visible, and is not a defect.]
DIVERGED = "DIVERGED"                # after settling, local position != venue position
STUCK = "STUCK"                      # lifecycle waits on an order the venue has ended without a fill
REWOUND = "REWOUND"                  # the book read FILLED and later read non-terminal for the same order
RECONCILER_BLIND = "RECONCILER_BLIND"  # a divergence the wired reconciler reported clean
BLOCKED_FOREVER = "BLOCKED_FOREVER"  # settled, and the bot still cannot act
REFUSED = "REFUSED"                  # the bot raised ReconciliationImpossibleError — a deliberate refusal
CRASHED = "CRASHED"                  # the bot raised anything else — a state machine broken by an event
#: F26 / CL-810 (d), research/R-CL810-order-race-residue.md 1.1 and 3.2: an
#: entry the venue is still WORKING with executions, seen by the reconciler,
#: behind a held gate — the safety half of the grade. It stands only if the
#: LIVENESS leg passes: the harness ends the order (an IOC's remainder cancel)
#: and settles again, and the bot ends CLEAN at the executed quantity or in a
#: named DUST. Otherwise the run is DIVERGED, with the continuation's detail.
#: Before this, all 2,678 such orderings of F28's arena read DIVERGED, and the
#: same order one execution EARLIER (unfilled, still OPEN) read CLEAN.
IN_FLIGHT = "IN_FLIGHT"

OUTCOMES: tuple[str, ...] = (CLEAN, DOUBLE_SEND, DIVERGED, STUCK, REWOUND,
                             RECONCILER_BLIND, BLOCKED_FOREVER, REFUSED, CRASHED,
                             IN_FLIGHT)

_TERMINAL = {"FILLED", "CANCELLED", "CANCELED", "REJECTED", "EXPIRED"}
_ENDED_UNFILLED = {"CANCELLED", "CANCELED", "REJECTED", "EXPIRED"}


@dataclass(frozen=True)
class Plants:
    forget_ambiguity: bool = False
    count_reconciler: bool = False
    no_lifecycle_gate: bool = False
    #: CL-465 — each removes ONE guard the client-id surface or the account
    #: sync depends on, at the harness level, never by editing the bot.
    strip_echo: bool = False        # the Kraken venue loses its client-id echo and finder
    forget_pending: bool = False    # a lost submit's pending client-id record is dropped
    never_repair: bool = False      # the account sync never reaches its K-th miss
    held_gate: bool = False         # every reconcile leaves the gate held, agreed or not

    @property
    def any(self) -> bool:
        return (self.forget_ambiguity or self.count_reconciler or self.no_lifecycle_gate
                or self.strip_echo or self.forget_pending or self.never_repair
                or self.held_gate)


# ---------------------------------------------------------------- the venue
class ScriptedVenue:
    """The venue as truth. Answers in `live_kraken_adapter`'s shapes."""

    def __init__(self):
        self.is_healthy = True
        self.last_error = None
        self.tick = 0
        self.orders: dict[str, dict] = {}
        self.position_qty = 0.0
        self.accepted_count = 0
        #: CL-116: accepts made while exposure was already committed at the
        #: venue (the DOUBLE_SEND harm), and accepts made after an earlier
        #: order ENDED unfilled with nothing committed (a re-entry, recorded).
        self.overlapping_accepts = 0
        self.reentries = 0
        #: CL-465: orders the venue ACCEPTED whose response was lost — the
        #: venue's truth, read only to attribute an outcome, never by the bot.
        self.lost_order_ids: set = set()
        self._lose_next_submit = False
        self._lag_next_poll = False
        self._seq = 0

    # ---- scripting
    def arm_lost_submit(self) -> None:
        self._lose_next_submit = True

    def arm_lag(self) -> None:
        self._lag_next_poll = True

    def newest_open(self) -> Optional[str]:
        for oid in reversed(list(self.orders)):
            if self.orders[oid]["status"] == "OPEN":
                return oid
        return None

    def fill_newest(self) -> Optional[str]:
        oid = self.newest_open()
        if oid is None:
            return None
        o = self.orders[oid]
        o["status"] = "FILLED"
        o["vol_exec"] = o["vol"]
        o["price"] = 100.0
        self.position_qty += o["vol"]
        return oid

    def cancel_newest(self) -> Optional[str]:
        oid = self.newest_open()
        if oid is None:
            return None
        self.orders[oid]["status"] = "CANCELLED"
        return oid

    # ---- adapter surface
    def connect(self):
        pass

    def get_latest_market_event(self, symbol):
        return {"symbol": symbol, "venue": VENUE, "price": 100.0,
                "ts": str(1000 + self.tick), "bid": 99.9, "ask": 100.1}

    def get_ohlc_bars(self, symbol, interval_minutes):
        return []

    def submit_order(self, order_request):
        committed = self.position_qty + sum(
            o["vol"] - o["vol_exec"] for o in self.orders.values()
            if o["status"] == "OPEN")
        if committed > 1e-12:
            self.overlapping_accepts += 1
        elif any(o["status"] in _ENDED_UNFILLED and o["vol_exec"] == 0.0
                 for o in self.orders.values()):
            self.reentries += 1
        self._seq += 1
        oid = f"V{self._seq}"
        self.orders[oid] = {"symbol": order_request["symbol"],
                            "side": order_request.get("side", "BUY"),
                            "vol": float(order_request["quantity"]),
                            "vol_exec": 0.0, "price": 0.0, "status": "OPEN"}
        self.accepted_count += 1
        if self._lose_next_submit:
            self._lose_next_submit = False
            self.lost_order_ids.add(oid)
            raise RuntimeError("timeout: response lost after the venue accepted")
        return {"order_id": oid, "status": "SUBMITTED",
                "submitted_ts": str(1000 + self.tick)}

    def get_order_status(self, order_id):
        if self._lag_next_poll:
            # `live_kraken_adapter.get_order_status`'s documented answer inside
            # the venue's eventual-consistency window — no quantity fields.
            return {"order_id": order_id, "status": "PENDING_LOOKUP",
                    "note": "venue eventual-consistency window"}
        o = self.orders.get(order_id)
        if o is None:
            return {"order_id": order_id, "status": "UNKNOWN"}
        return {"order_id": order_id, "broker": VENUE, "status": o["status"],
                "raw_status": o["status"].lower(),
                "requested_quantity": o["vol"],
                "filled_quantity": o["vol_exec"],
                "remaining_quantity": max(o["vol"] - o["vol_exec"], 0.0),
                "avg_fill_price": o["price"], "notional_cost": o["vol_exec"] * o["price"],
                "fee": 0.0, "open_time": 1000, "close_time": 1001 if o["status"] == "FILLED" else None,
                "symbol": o["symbol"], "side": o["side"], "order_type": "market"}

    def sync_order(self, order_id):
        st = self.get_order_status(order_id)
        fills = []
        if st.get("filled_quantity", 0) > 0:
            fills.append({"order_id": order_id, "symbol": st["symbol"],
                          "quantity": st["filled_quantity"], "price": st["avg_fill_price"]})
        return {"order_id": order_id, "broker": VENUE, "status": st, "fills": fills}

    def fill_executions(self, order_id, **_kw):
        """F16 / CL-808 (b): the venue's TRADE LEDGER for one order - its
        truth, independent of what `get_order_status` reports."""
        o = self.orders.get(order_id)
        if o is None or o["vol_exec"] <= 0:
            return [], "found"
        return [{"order_id": order_id, "quantity": o["vol_exec"],
                 "price": o["price"]}], "found"

    def cancel_order(self, order_id):
        o = self.orders.get(order_id)
        if o is None:
            raise RuntimeError("EOrder:Unknown order")
        if o["status"] == "FILLED":
            # the cross: our cancel arrived after the fill
            raise RuntimeError("EOrder:Unknown order (too late to cancel — filled)")
        if o["status"] == "OPEN":
            o["status"] = "CANCELLED"
        return {"order_id": order_id, "status": "CANCELLED"}

    def get_open_positions(self):
        if self.position_qty == 0.0:
            return []
        return [{"symbol": SYMBOL, "quantity": self.position_qty, "price": 100.0}]

    def list_open_orders(self, symbol=None):
        return [{"order_id": oid, "symbol": o["symbol"], "quantity": o["vol"],
                 "status": "OPEN"} for oid, o in self.orders.items()
                if o["status"] == "OPEN"]

    def get_account_snapshot(self):
        return {}


class KrakenScriptedVenue(ScriptedVenue):
    """`ScriptedVenue` with the client-id surface the live bot's Kraken adapter
    USES (CL-465). `live_kraken_adapter.submit_order` sends the bot's id as
    `cl_ord_id`; Kraken documents that it "uniquely identifies an open order
    for each client" and that OpenOrders and ClosedOrders take a `cl_ord_id`
    filter and return it on the order object. The adapter's
    `find_order_by_client_id` asks OpenOrders then ClosedOrders and answers
    from the LISTING row (CL-226), so the lookup here never passes through
    the lagged QueryOrders branch.

    Deliberately NOT modelled: Kraken's refusal of a second OPEN order under
    the same `cl_ord_id`. The bot mints a new id per decision, so no schedule
    in the alphabet reaches it; leaving it out can only OVER-report a double
    send, never hide one. `ScriptedVenue` stays the venue that cannot be
    asked by id (the IBKR shape, CL-179), and F23's gate measures both.
    """

    def __init__(self):
        super().__init__()
        self.client_ids: dict[str, str] = {}      # venue order id -> client order id

    def submit_order(self, order_request):
        cid = order_request.get("client_order_id")
        try:
            r = super().submit_order(order_request)
        except RuntimeError:
            # accepted, response lost: the venue still holds the id
            self.client_ids[f"V{self._seq}"] = cid
            raise
        self.client_ids[r["order_id"]] = cid
        return r

    def get_order_status(self, order_id):
        st = super().get_order_status(order_id)
        if st.get("status") != "PENDING_LOOKUP":
            st["client_order_id"] = self.client_ids.get(order_id)
        return st

    def list_open_orders(self, symbol=None):
        rows = super().list_open_orders(symbol)
        for row in rows:
            row["client_order_id"] = self.client_ids.get(row["order_id"])
        return rows

    def find_order_by_client_id(self, client_order_id):
        for oid, cid in self.client_ids.items():
            if cid == client_order_id and oid in self.orders:
                lagged, self._lag_next_poll = self._lag_next_poll, False
                try:
                    return self.get_order_status(oid)   # the listing row, never lagged
                finally:
                    self._lag_next_poll = lagged
        return None


# ---------------------------------------------------------------- the bot
class _AlwaysTradePipeline:
    def process_market_event(self, instrument, market_event):
        return SimpleNamespace(
            symbol=market_event["symbol"], venue=market_event["venue"],
            status="PASS", stage="kernel",
            decision=KernelDecision(action="TRADE", reasons=("PASS",)),
            intent={"direction": "LONG", "source": "harness"},
            economics=SimpleNamespace(expected_net_edge_bps=150.0, edge_to_cost=4.0,
                                      realistic_net_edge_bps=140.0,
                                      realistic_edge_to_cost=3.8))


class _PassThroughEnricher:
    def enrich(self, adapter, market_event):
        return market_event


class _NullRecorder:
    def record_decision(self, payload):
        pass


_INSTRUMENT = SimpleNamespace(symbol=SYMBOL)


def _new_bot(venue: ScriptedVenue, plants: Plants) -> LiveBot:
    from adaptive_apex.runtime import live_stops
    reconciler = LiveReconciler() if plants.count_reconciler else PerIdentityReconciler()
    # never_repair: a K no run can reach, so a disagreement is never repaired
    sync = AccountSync(k_misses=10 ** 9) if plants.never_repair else None
    return LiveBot(adapter=venue, pipeline=_AlwaysTradePipeline(),
                   live_risk=LiveRiskManager(live_enabled=True),
                   event_enricher=_PassThroughEnricher(), recorder=_NullRecorder(),
                   lifecycle=LiveLifecycleManager(LivePositionState(symbol=SYMBOL)),
                   reconciler=reconciler, quantity=QUANTITY, validate_only=False,
                   account_sync=sync,
                   # F28 / CL-1085: a simulation harness (scripted venue), measuring the order
                   # race, not the live stop; the stop gate is visibly not exercised here.
                   stop_switch=live_stops.HARNESS_UNGATED)


# ---------------------------------------------------------------- one run
@dataclass
class RunResult:
    schedule: tuple[str, ...]
    outcome: str
    detail: str
    venue_accepted: int
    venue_qty: float
    local_qty: float
    lifecycle_state: str
    reconcile_reports: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    venue_overlapping: int = 0      #: CL-116: accepts on top of committed exposure
    venue_reentries: int = 0        #: CL-116: accepts after an unfilled end, nothing committed
    #: CL-465 — which venue answered, and whether a BLOCKED_FOREVER carries
    #: exactly CL-179's fail-closed signature (read OUTSIDE `_classify`).
    venue_kind: str = "no_echo"
    fail_closed_foreign: bool = False
    #: CL-810 (d): what the liveness leg saw after it ended an in-flight
    #: entry and settled again; empty when the leg did not run.
    continuation: str = ""


def _book_status(order) -> str:
    return order["status"] if isinstance(order, dict) else order.status


def _local_qty(bot: LiveBot) -> float:
    pos = bot.lifecycle.position
    return float(pos.quantity or 0.0) if pos.state == "OPEN" else 0.0


def fail_closed_foreign(bot: LiveBot, venue: ScriptedVenue) -> bool:
    """CL-179's fail-closed case, and only it: a venue that cannot be asked by
    client id holds an order the bot SENT whose response was lost; the bot
    has quarantined it as foreign, still records the submit as unknown, and
    holds its gate rather than guess. Every quarantined identity must be such
    an order, still OPEN at the venue — any other cause of a held gate is
    not this case."""
    if getattr(venue, "find_order_by_client_id", None) is not None:
        return False
    q = list(getattr(bot, "quarantined", []) or [])
    if not q or not bot.pending_unknown or not bot.reconciliation_required:
        return False
    return all(i in venue.lost_order_ids and venue.orders.get(i, {}).get("status") == "OPEN"
               for i in q)


def run_schedule(schedule, plants: Plants = Plants(), *, settle: bool = True,
                 venue_cls=None) -> RunResult:
    """`venue_cls` None is the module's `ScriptedVenue`, looked up at call
    time so a gate that swaps it (F23, F28) still reaches it."""
    unknown = [e for e in schedule if e not in EVENTS]
    if unknown:
        raise ValueError(f"unknown event(s) {unknown!r} — not an outcome, a harness error")
    cls = venue_cls or ScriptedVenue
    if plants.strip_echo and issubclass(cls, KrakenScriptedVenue):
        cls = ScriptedVenue           # the planted fault: the echo and the finder are gone
    venue = cls()
    bot = _new_bot(venue, plants)
    steps: list = []
    seen_filled: set = set()
    rewound = False
    reports: list = []
    refused = None
    crashed = None

    def do_poll():
        for order in bot.order_book.all_orders():
            oid = order["order_id"] if isinstance(order, dict) else order.order_id
            before = _book_status(order)
            bot.sync_order_into_lifecycle(venue.sync_order(oid))
            after = _book_status(bot.order_book.get(oid))
            if before == "FILLED":
                seen_filled.add(oid)
            if after == "FILLED":
                seen_filled.add(oid)
            if oid in seen_filled and after not in _TERMINAL:
                nonlocal_rewind[0] = True
        venue._lag_next_poll = False
        venue.is_healthy = True     # modelling choice, stated in the module docstring

    nonlocal_rewind = [False]

    def run_events(events) -> None:
        for ev in events:
            if not _step(ev):
                break

    def _step(ev) -> bool:
        nonlocal bot, refused, crashed
        try:
            if ev == TICK:
                venue.tick += 1
                if plants.no_lifecycle_gate:
                    bot.lifecycle.position.set_state("FLAT")
                    bot.lifecycle.position.entry_order_id = None
                r = bot.process_symbol(_INSTRUMENT)
                steps.append((ev, r.get("status")))
                if plants.forget_ambiguity and r.get("status") == "ORDER_SUBMIT_FAILED":
                    # the wrong answer, planted: "assume it did not happen"
                    for a in bot.ambiguity.open_actions:
                        bot.ambiguity.resolve(a.action_id, resolution="planted:forgotten",
                                              resolved_at="0")
                    bot.reconciliation_required = False
                    venue.is_healthy = True
                if plants.forget_pending and r.get("status") == "ORDER_SUBMIT_FAILED":
                    # planted: the record of WHICH client id went unanswered is lost
                    bot.pending_unknown.clear()
            elif ev == LOST_SUBMIT:
                venue.arm_lost_submit()
                steps.append((ev, "armed"))
            elif ev == FILL:
                steps.append((ev, venue.fill_newest()))
            elif ev == VENUE_CANCEL:
                steps.append((ev, venue.cancel_newest()))
            elif ev == POLL:
                do_poll()
                steps.append((ev, "synced"))
            elif ev == LAG_POLL:
                venue.arm_lag()
                do_poll()
                steps.append((ev, "lagged"))
            elif ev == CANCEL_REQ:
                done = bot.cancel_orders_for_suspended(SYMBOL, "harness:cancel_req")
                steps.append((ev, len(done)))
            elif ev == RESTART:
                snap = bot.snapshot_state()
                bot = _new_bot(venue, plants)
                r = bot.restore_state(snap)
                steps.append((ev, r.get("status")))
            elif ev == RECONCILE:
                r = bot.reconcile()
                if plants.held_gate:
                    bot.reconciliation_required = True   # planted: never released
                reports.append(r)
                steps.append((ev, r.get("status", "clean" if r.get("clean") else
                                        "mismatch" if "clean" in r else "count")))
            else:
                raise ValueError(f"unknown event {ev!r}")
        except ReconciliationImpossibleError as exc:
            refused = str(exc)
            steps.append((ev, "REFUSED"))
            return False
        except Exception as exc:  # noqa: BLE001 — the point is to SEE it
            crashed = f"{type(exc).__name__}: {str(exc)[:140]}"
            steps.append((ev, "CRASHED"))
            return False
        return True

    def judge():
        venue_qty = venue.position_qty
        local_qty = _local_qty(bot)
        state = bot.lifecycle.position.state
        outcome, detail = _classify(bot=bot, venue=venue, refused=refused, crashed=crashed,
                                    rewound=nonlocal_rewind[0],
                                    venue_qty=venue_qty, local_qty=local_qty, state=state,
                                    reports=reports)
        return outcome, detail, venue_qty, local_qty, state

    run_events(tuple(schedule) + (SETTLE if settle else ()))
    outcome, detail, venue_qty, local_qty, state = judge()
    continuation = ""
    # CL-810 (d): read OUTSIDE `_classify`, whose text is pinned unchanged
    # (CL-465's precedent, `fail_closed_foreign`): a DIVERGED that is exactly
    # an entry in flight is graded IN_FLIGHT, then must pass the liveness leg.
    if outcome == DIVERGED and _in_flight(bot=bot, venue=venue, venue_qty=venue_qty,
                                          local_qty=local_qty, state=state,
                                          last=reports[-1] if reports else None):
        oid = bot.lifecycle.position.entry_order_id
        outcome, detail = IN_FLIGHT, (f"entry {oid} still working at the venue with "
                                      f"{venue.orders[oid]['vol_exec']} executed; the reconciler "
                                      "reported the mismatch and the gate is held")
    if outcome == IN_FLIGHT:
        # CL-810 (d), the LIVENESS leg (research/R-CL810-order-race-residue.md
        # 3.2; Jepsen's heal-then-judge): the live venue ends every sub-day
        # entry (IOC, `bar_orders.ORDER_TIF`), this venue has no deadline, so
        # the harness ends it here — the remainder cancelled, the executions
        # kept — and settles again. The grade stands only on a correct end.
        oid = bot.lifecycle.position.entry_order_id
        executed = float(venue.orders[oid]["vol_exec"])
        venue.orders[oid]["status"] = "CANCELLED"
        steps.append(("END_IN_FLIGHT", oid))
        run_events(SETTLE)
        c_out, c_detail, venue_qty, local_qty, state = judge()
        pos = bot.lifecycle.position
        if (c_out == CLEAN and state == "OPEN"
                and abs(local_qty - executed) <= 1e-12):
            continuation = f"ended by the venue at {executed}: CLEAN, OPEN at the executed quantity"
        elif (state == "ERROR" and str(pos.last_error or "").startswith("DUST")
                and bot.reconciliation_required):
            continuation = f"ended by the venue at {executed}: DUST, the gate held"
        else:
            continuation = (f"ended by the venue at {executed}: {c_out}"
                            + (f" ({c_detail})" if c_detail else "")
                            + f", lifecycle {state} at {local_qty}")
            outcome, detail = DIVERGED, (f"in flight, then did not converge once ended: "
                                         f"{continuation}")
    return RunResult(schedule=tuple(schedule), outcome=outcome, detail=detail,
                     venue_accepted=venue.accepted_count, venue_qty=venue_qty,
                     venue_overlapping=venue.overlapping_accepts,
                     venue_reentries=venue.reentries,
                     local_qty=local_qty, lifecycle_state=state,
                     reconcile_reports=reports, steps=steps,
                     venue_kind=("kraken" if isinstance(venue, KrakenScriptedVenue)
                                 else "no_echo"),
                     fail_closed_foreign=(outcome == BLOCKED_FOREVER
                                          and fail_closed_foreign(bot, venue)),
                     continuation=continuation)


def _in_flight(*, bot, venue, venue_qty, local_qty, state, last) -> bool:
    """CL-810 (d): every one of the features research/R-CL810-order-race-
    residue.md 1.1 measured on all 2,678 working partials, and nothing less.
    Any one missing leaves the run DIVERGED: the lifecycle's entry is still
    OPEN at the venue with executions; the venue's quantity is exactly that
    order's executed quantity; nothing is booked locally; the last reconcile
    REPORTED the mismatch; the entry gate is held; no accept was made on
    committed exposure."""
    if state != "ENTRY_SUBMITTED" or last is None:
        return False
    if not bot.reconciliation_required or venue.overlapping_accepts:
        return False
    oid = bot.lifecycle.position.entry_order_id
    vo = venue.orders.get(oid) if oid else None
    if vo is None or vo["status"] != "OPEN" or not vo["vol_exec"] > 0:
        return False
    if abs(venue_qty - vo["vol_exec"]) > 1e-12 or abs(local_qty) > 1e-12:
        return False
    return last.get("clean") is False or last.get("position_mismatch") is True


def _classify(*, bot, venue, refused, crashed, rewound, venue_qty, local_qty, state,
              reports):
    """Outcome precedence, worst first. A blind reconciler outranks a double
    send because it is the defect that would let every other one persist."""
    if crashed is not None:
        return CRASHED, crashed
    if refused is not None:
        return REFUSED, refused[:120]
    diverged = abs(venue_qty - local_qty) > 1e-12
    last = reports[-1] if reports else None
    if diverged and last is not None:
        if last.get("clean") is True:
            return RECONCILER_BLIND, (f"venue {venue_qty} vs local {local_qty} and the "
                                      f"wired reconciler reported clean")
        if "clean" not in last and not last.get("position_mismatch", True):
            return RECONCILER_BLIND, (f"venue {venue_qty} vs local {local_qty} and the "
                                      f"count reconciler saw no mismatch")
    if venue.overlapping_accepts >= 1:
        return DOUBLE_SEND, (f"venue accepted {venue.overlapping_accepts} order(s) on "
                             "top of exposure already committed (a held position or "
                             f"a live order); {venue.accepted_count} accepted in all")
    if rewound:
        return REWOUND, "book read FILLED and later read a non-terminal status for the same order"
    if state == "ENTRY_SUBMITTED":
        oid = bot.lifecycle.position.entry_order_id
        vo = venue.orders.get(oid) if oid else None
        if vo is not None and vo["status"] in _ENDED_UNFILLED:
            return STUCK, f"lifecycle waits on {oid}, which the venue ended {vo['status']}"
    if diverged:
        return DIVERGED, f"venue {venue_qty} vs local {local_qty} ({state})"
    if bot.reconciliation_required:
        return BLOCKED_FOREVER, "settled and reconciliation_required still holds"
    return CLEAN, ""


# ---------------------------------------------------------------- enumeration
FIRST: tuple[str, ...] = (TICK, LOST_SUBMIT)


def enumerate_schedules(max_len: int, alphabet=EVENTS):
    """Every schedule of length 1..max_len whose first event is TICK or
    LOST_SUBMIT.

    Every other event is a no-op on a venue that holds no order, so nothing
    is lost by pinning the first event. LOST_SUBMIT must be admitted first
    because the bot holds ONE position and never exits: the only submit a
    lost response can ever precede is the first one. The first version of
    this generator pinned TICK alone, and the `forget_ambiguity` plant came
    back GREEN — the harness could not see a double send because no
    schedule could produce one. The plant is what found that.
    """
    for n in range(1, max_len + 1):
        for first in FIRST:
            for tail in itertools.product(alphabet, repeat=n - 1):
                yield (first,) + tail


def sample_schedules(worlds: int, *, seed: int, min_len: int = 6, max_len: int = 16,
                     alphabet=EVENTS):
    rng = random.Random(seed)
    for _ in range(worlds):
        n = rng.randint(min_len, max_len)
        yield (rng.choice(FIRST),) + tuple(rng.choice(alphabet) for _ in range(n - 1))


#: The research's named race shapes, as schedules — a DIRECTED corpus run in
#: every gate mode beside the exhaustive and sampled sets. Uniform sampling
#: reaches an eight-event ordering with five constraints about never; the
#: literature reaches it every week. Each entry names its source shape.
SCENARIOS: dict[str, tuple[str, ...]] = {
    "cancel_crosses_fill":        (TICK, FILL, CANCEL_REQ, POLL),
    "fill_then_cancel_request":   (TICK, CANCEL_REQ, FILL, POLL),
    "unsolicited_cancel":         (TICK, VENUE_CANCEL, POLL),
    "lagged_lookup_after_fill":   (TICK, FILL, POLL, LAG_POLL, POLL),
    "lost_submit_then_fill":      (LOST_SUBMIT, TICK, FILL, POLL, RECONCILE),
    "lost_submit_reconcile_tick": (LOST_SUBMIT, TICK, FILL, POLL, RECONCILE, TICK),
    "double_fill_after_lost":     (LOST_SUBMIT, TICK, FILL, POLL, RECONCILE, TICK, FILL, POLL),
    "restart_with_order_in_flight": (TICK, RESTART, FILL, POLL),
    "restart_after_fill":         (TICK, FILL, POLL, RESTART, POLL),
    "restart_before_any_poll":    (TICK, FILL, RESTART, POLL),
    "reconcile_while_in_flight":  (TICK, RECONCILE, FILL, POLL),
    "two_restarts_no_poll":       (TICK, RESTART, RESTART, FILL, POLL),
}


def run_scenarios(plants: Plants = Plants(), venue_cls=None) -> dict:
    return {name: run_schedule(s, plants, venue_cls=venue_cls)
            for name, s in SCENARIOS.items()}


def tally(results) -> dict:
    counts = {o: 0 for o in OUTCOMES}
    first: dict = {}
    n = 0
    for r in results:
        n += 1
        counts[r.outcome] += 1
        first.setdefault(r.outcome, r)
    return {"n": n, "counts": counts, "first": first}
