from __future__ import annotations

import inspect

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.execution.live_order_router import LiveOrderRouter
from adaptive_apex.execution import auction_capacity, order_session
from adaptive_apex.runtime.ambiguity import (
    UNKNOWN as AMBIGUITY_UNKNOWN,
    ActionKind,
    AmbiguityLedger,
    AmbiguityReason,
)
from adaptive_apex.runtime.capital_state import CapitalState
from adaptive_apex.runtime.pause_state import PauseLedger
from adaptive_apex.runtime.source_health import SourceHealth
from adaptive_apex.runtime.execution_token import (
    ExecutionTokenRegistry,
    TokenAlreadyUsedError,
    compute_execution_token,
)
from adaptive_apex.runtime.live_event_enricher import LiveEventEnricher
from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_lifecycle import (
    TERMINAL_UNFILLED, LiveLifecycleManager, ENDED_ERROR, NO_LEDGER)
from adaptive_apex.runtime.live_reconcile import LiveReconciler
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.open_positions import OpenPositionBook
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.trade_recorder import TradeRecorder

# F23 (2026-10-07; CL-67, CL-70, CL-71, CL-73) — see the dated block at the
# end of `__init__` for what each wires and why.
from datetime import datetime, timezone

from adaptive_apex.contracts.order_tagging import (
    OrderTagMisuse, make_client_order_id)
from adaptive_apex.execution.venue_errors import (
    refusal_of, venue_client_order_id)
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime.account_sync import (
    ADOPT_POSITION, DISAGREE, DROP_LOCAL_POSITION, LOOK_UP_ORDER,
    TAKE_VENUE_QTY, AccountSync, book_invariant)
from adaptive_apex.runtime.order_rejection import RejectionClass, RejectionLedger
from adaptive_apex.runtime import submit_resolution as sr
from adaptive_apex.runtime.t2_unknown_orders import LookupUndecidable
from adaptive_apex.runtime.inflight_poll import is_answer
# L23 (CL-121): the one judgement of a partial fill (B3-3) and its tolerance
from adaptive_apex.runtime.partial_position import (
    FILL_TOLERANCE as _FILL_TOLERANCE, FillState, assess_fill)
from adaptive_apex.runtime.venue_guard import ClockCheck, DeadMan, mode_permits
from adaptive_apex.runtime import exit_plan, live_stops
from adaptive_apex.runtime.venue_guard import HOLDS_FOR_RECONCILE, classify_outage
from adaptive_apex.runtime.cash_ledger import CashLedger
# F63 (CL-197, 2026-10-09): the venue round trip HANDED to the latency
# monitor, which judged latencies nothing handed it. SHADOW: it gates nothing.
from adaptive_apex.runtime.latency_monitor import LatencyMonitor, LatencyPath

#: Consecutive PERMANENT refusals before the bot stops submitting until an
#: authorised person re-enables it. Chosen a priori to equal
#: `live_lifecycle.HALT_AFTER_UNFILLED` (3) so the estate's two
#: repeated-failure halts agree; FIA's "repeated automated failure" is the
#: shape both answer.
REFUSAL_HALT_AFTER = 3
#: Consecutive TRANSIENT refusals that open the breaker — addendum 449's
#: measured policy (k = 3).
BREAKER_AFTER = 3
#: Ticks an open breaker waits before its half-open probe. Chosen a priori:
#: 15 s at the runner's 5 s poll, inside Kraken's own "start at 1s, cap at
#: 60s" backoff.
BREAKER_COOLDOWN_TICKS = 3


class ReconciliationImpossibleError(RuntimeError):
    pass


class LiveBot:
    def __init__(
        self,
        adapter: LiveAdapterBase,
        pipeline: RuntimePipeline | None = None,
        order_router: LiveOrderRouter | None = None,
        live_risk: LiveRiskManager | None = None,
        order_book: LiveOrderBook | None = None,
        position_book: OpenPositionBook | None = None,
        reconciler: LiveReconciler | None = None,
        recorder: TradeRecorder | None = None,
        event_enricher: LiveEventEnricher | None = None,
        lifecycle: LiveLifecycleManager | None = None,   # ✅ ADD THIS
        quantity: float = 0.0001,
        validate_only: bool = True,                      # ✅ ADD THIS
        exposure_ladder=None,
        cost_divergence=None,
        execution_quality_monitor=None,
        current_exposure: float = 0.0,
        source_health=None,
        ambiguity=None,
        capital_state=None,
        pause_ledger=None,
        event_log=None,
        clock=None,
        strategy_id: str = "APEX",
        account_sync=None,
        order_poll=None,
        execution_record=None,
        neutral_probe=None,
        cash_ledger=None,
        stop_switch=None,
    ):
        self.adapter = adapter
        # F28 / CL-1085 (R-CL1085-1, ledger addendum 1911): the live stop switch for this sender
        # (A3 + A1). None reads `config/live_stops.yaml` at each live entry decision, where OFF
        # refuses the entry; a test or harness may pass a `live_stops.Switch`.
        self.stop_switch = stop_switch
        # F268 / CL-809 (d), CL-175, 2026-12-04: the neutral endpoint
        # `classify_outage` needs (`venue_guard.tcp_neutral_probe`), passed by
        # the entry points that run. None by default, so no test or harness
        # touches the network; with none, an outage is UNDETERMINED, stated.
        self.neutral_probe = neutral_probe
        # F268 / CL-809 (b), CL-176: the local side of the reconciler's cash
        # leg (`runtime/cash_ledger.py`). Reported and recorded; gates nothing.
        self.cash_ledger = cash_ledger if cash_ledger is not None else CashLedger()
        # F72 / CL-992, 2026-11-29: the store of executions WITH their quote
        # (`runtime/execution_record.py`, the one E2-4 reads). Each journaled
        # fill is appended there with the quote its order was placed against.
        # Optional and None by default, as the order journal is (CL-70), so
        # no test or harness writes a live store; `run_live_loop` wires it.
        self.execution_record = execution_record

        # Family B1, 2026-08-13. Both are OWNED HERE and injected into the
        # pipeline, not defaulted inside it — the owner is whoever owns the
        # process lifetime, the same reasoning `decision_journal` records.
        #
        # `source_health` in particular must not be defaulted pipeline-side:
        # an unfed `SourceHealth` reports UP for a source nobody has observed,
        # which is a default that reads as a measurement. A pipeline nobody
        # feeds keeps reporting `None`, which is true. See `pipeline.py`.
        self.source_health = source_health or SourceHealth()
        self.ambiguity = ambiguity or AmbiguityLedger()
        # Family C6, 2026-08-13. Owned here for the reason the journal and
        # the ambiguity ledger record: the owner is whoever owns the process
        # lifetime, and a pause that dies with the process is lifted by a
        # crash — the failure it exists to prevent.
        self.capital_state = capital_state or CapitalState()
        self.pause_ledger = pause_ledger or PauseLedger()

        # F345 / CL-1580: the bot's own threaded clock reaches the default
        # pipeline's integrity gate, so a future-stamped live bar is refused
        # rather than becoming the stream position. A pipeline passed in is
        # its owner's, and is left alone.
        self.pipeline = pipeline or RuntimePipeline(
            source_health=self.source_health, ambiguity=self.ambiguity,
            capital_state=self.capital_state,
            pause_ledger=self.pause_ledger,
            clock=clock)
        self.order_router = order_router or LiveOrderRouter()
        self.live_risk = live_risk or LiveRiskManager()
        self.order_book = order_book or LiveOrderBook()
        self.position_book = position_book or OpenPositionBook()
        self.reconciler = reconciler or LiveReconciler()
        self.recorder = recorder or TradeRecorder(output_dir="artifacts/live")
        self.event_enricher = event_enricher or LiveEventEnricher()
        self.quantity = float(quantity)
        self.validate_only = bool(validate_only)

        # Wired 2026-08-07. The three Step-1 modules that could not go in
        # `RuntimePipeline`, because each needs state the pipeline never sees:
        # the book's current exposure, realised fills, and order state.
        #
        # All optional and None by default, so every existing caller is
        # unchanged. `current_exposure` is SUPPLIED rather than computed:
        # §21 v1.6 measures concentration on EFFECTIVE exposure, and this bot
        # has no view of a portfolio to compute that from — inventing a
        # denominator here would be a number nobody could check.
        self.exposure_ladder = exposure_ladder
        self.cost_divergence = cost_divergence
        self.execution_quality_monitor = execution_quality_monitor
        self.current_exposure = float(current_exposure)

        self.lifecycle = lifecycle or LiveLifecycleManager(
            LivePositionState(symbol="UNKNOWN")
        )

        if self.quantity <= 0.0:
            raise ValueError("LiveBot quantity must be positive.")

        # Defense in depth, not the primary mechanism (see
        # _mark_non_terminal_orders_unknown for that): fail fast at
        # construction rather than let a config that outruns the wired
        # reconciler's ability to resolve it go unnoticed until a restart
        # actually hits it. max_open_orders isn't frozen after this point
        # and a test harness can bypass normal wiring entirely, so this
        # check alone is not sufficient on its own — same reasoning the
        # Milestone 6 addendum used for keeping the kernel and the pipeline
        # both resolving authority independently rather than relying on one.
        if self.live_risk.max_open_orders > 1 and not getattr(
            self.reconciler, "resolves_individual_orders", False
        ):
            raise ValueError(
                "live_risk.max_open_orders > 1 requires a reconciler that "
                "declares resolves_individual_orders = True; the wired "
                f"{type(self.reconciler).__name__} only compares counts and "
                "cannot say which of several ambiguous orders is which. "
                "See open item #12."
            )

        self.validate_only = bool(validate_only)

        self.lifecycle = lifecycle or LiveLifecycleManager(
            LivePositionState(symbol="UNKNOWN")
        )

        self.token_registry = ExecutionTokenRegistry()
        # §30: an order in-flight at restart is UNKNOWN until reconciled —
        # never assumed unfilled and resent. Set by restore_state() when a
        # restored order isn't in a terminal state; cleared by reconcile().
        self.reconciliation_required = False

        # ---- F23, 2026-10-07 -------------------------------------------
        # CL-70: the durable order-event journal. Optional and None by
        # default, so no test or harness writes a live store; the runner
        # wires `data/live/order_events.jsonl`.
        self.event_log = event_log
        # The clock is THREADED, never read here unasked (determinism): it
        # stamps a journal row's observed time and an order's engine
        # deadline. With no clock there is no deadline and no deadline
        # proof — `submit_resolution` then needs its confirmations.
        self.clock = clock
        # ~~`make_client_order_id` refuses a hyphen in the id.~~ (Struck
        # 2026-11-12, CL-538: stripping it tagged S-BG-0238 as SBG0238, a
        # strategy that does not exist. The tag now carries the id verbatim.)
        self.strategy_id = str(strategy_id)
        # CL-67: the classifier existed (`order_rejection`) and only a
        # scenario harness called it. Counts per venue client id.
        self.rejections = RejectionLedger()
        self.consecutive_refusals = 0
        self.consecutive_transients = 0
        self.refusal_halt: str | None = None
        self._unhealthy_ticks = 0
        # Orders whose existence is UNKNOWN, by venue client id: the tag,
        # the deadline sent, the empty lookups so far, the ambiguity id.
        self.pending_unknown: dict[str, dict] = {}
        # CL-71: the picture's owner. CL-73: the venue's mode, our clock
        # against the venue's, and the dead-man's switch.
        self.account_sync = account_sync or AccountSync()
        self.quarantined: list[str] = []
        self.clock_check = ClockCheck()
        self.dead_man = DeadMan()
        self.last_venue_mode: str | None = None
        # F268 / CL-809 (d): the last outage class `classify_outage` gave, and
        # the reason the bot is held for a reconcile after a THEIRS outage.
        self.last_outage_class: str | None = None
        self.outage_hold: str | None = None
        # ---- F63, 2026-10-09 (CL-197) ----------------------------------
        # How long the estate takes to trade, put on the journal so that
        # `runtime/execution_delay.py` can read it: the intent names the bar
        # its decision acted on and the skew measured before the send; the
        # acknowledgement carries the round trip; the fill carries the VENUE'S
        # fill time. The round trip is judged by the monitor in SHADOW — its
        # verdict is journaled and gates nothing. D4-2's "no order while a
        # spike stands" is NOT wired: the 250 ms alarm was derived from
        # Kraken's own co-located figures and no retail link has been
        # measured against it.
        self.latency = LatencyMonitor()
        self._fills_journaled: set = set()
        # ---- CL-226, 2026-10-14 (F28-LIVE-PATH-RESIDUE) ----------------
        # The in-flight poll (`runtime/inflight_poll.py`): each order of ours
        # still in flight is asked for BY ID on every `process_symbol`,
        # within the venue counter's headroom, and its answer goes to the one
        # transition, `sync_order_into_lifecycle`. None by default, so every
        # harness and test that drives its own poll is unchanged; the
        # continuous runner wires it (`run_live_loop.py`).
        self.order_poll = order_poll
        self.last_poll = None

    def connect(self) -> dict:
        try:
            self.adapter.connect()
        except Exception as exc:
            self._mark_adapter_unhealthy(str(exc))
            return {"status": "ADAPTER_CONNECT_FAILED", "reason": str(exc)}

        if self._adapter_is_unhealthy():
            return {"status": "ADAPTER_UNHEALTHY", "reason": self._adapter_last_error()}

        return {"status": "CONNECTED"}

    def process_symbol(self, instrument: InstrumentSpec) -> dict:
        # F23 (CL-67): an order whose existence is unknown is RESOLVED by
        # asking the venue for it by client id, every tick, before anything
        # else — instead of waiting on a reconcile that cleared the gate
        # whatever it read (447 F3) or, on Kraken, could not run (CL-71).
        if self.pending_unknown:
            self._resolve_pending_unknown()

        # CL-226 (2026-10-14): follow every order of ours in flight BEFORE any
        # gate — a blocked bot still learns what the venue did. Not while the
        # adapter is latched unhealthy: the breaker owns that state, and its
        # half-open probe is the one call allowed through a dead link.
        if self.order_poll is not None and not self._adapter_is_unhealthy():
            self._poll_in_flight()

        if self.reconciliation_required:
            return {
                "status": "BLOCKED_BY_RECONCILIATION",
                "reason": ("unknown order(s) pending venue lookup: "
                           f"{sorted(self.pending_unknown)}"
                           if self.pending_unknown else
                           self.outage_hold if self.outage_hold else
                           "in_flight_order_marked_unknown_at_restart_pending_reconciliation"),
                "symbol": instrument.symbol,
            }

        if self.refusal_halt:
            return {
                "status": "BLOCKED_BY_REPEATED_REFUSAL",
                "reason": self.refusal_halt,
                "symbol": instrument.symbol,
            }

        if self._adapter_is_unhealthy():
            # The breaker's HALF-OPEN probe (CL-67). The real adapters now
            # carry `is_healthy`, so the latch is real — and a latch nothing
            # lifts is the stall 449 measured at 58% of ticks.
            self._unhealthy_ticks += 1
            if not (self._unhealthy_ticks >= BREAKER_COOLDOWN_TICKS
                    and self._probe_adapter()):
                return {
                    "status": "BLOCKED_BY_ADAPTER",
                    "reason": self._adapter_last_error(),
                    "symbol": instrument.symbol,
                }

        try:
            raw_market_event = self.adapter.get_latest_market_event(instrument.symbol)
            market_event = self.event_enricher.enrich(
                adapter=self.adapter,
                market_event=raw_market_event,
            )
        except Exception as exc:
            # FEEDING SOURCE HEALTH (family B1, 2026-08-13). `SourceHealth` was
            # built 2026-08-06 and never fed by anything in production — its
            # own docstring says "Nothing here DETECTS an outage. Availability
            # is reported by the caller." Nobody was the caller, so
            # `SOURCE_NOT_TRUSTED` was unreachable outside the harness.
            #
            # The bot is the honest reporter because it is what polls. The
            # pipeline deliberately does NOT do this: a pipeline that marked a
            # source up because a bar reached it would be asserting the very
            # thing it is meant to be told.
            self.source_health.observe(instrument.symbol, available=False)
            self._mark_adapter_unhealthy(str(exc))
            return {
                "status": "MARKET_EVENT_FETCH_FAILED",
                "symbol": instrument.symbol,
                "reason": str(exc),
                "source_state": self.source_health.state_of(
                    instrument.symbol).value,
            }

        # The fetch succeeded, so the source answered. Reported for the same
        # reason the failure is: the recovery half of `SourceHealth`'s state
        # machine needs successes to count, and its five-observation stability
        # hold is what stops a flapping source being trusted on one good bar.
        self.source_health.observe(instrument.symbol, available=True)
        # CL-73: the dead-man's heartbeat rides every tick on which the venue
        # answered — while an entry rests, the switch is re-armed; otherwise
        # it is disarmed once.
        self.venue_heartbeat()

        # F28 / CL-1085 (R-CL1085-1): a held position's venue stop is tended every answered tick
        # (placed when missing, its state read from the venue after a restart, C2), and the
        # strategy's own exit runs as E3 sequenced: cancel the stop, confirm, then sell.
        tended = self._tend_protective_stop(market_event)
        if tended is not None:
            return tended
        exited = self._strategy_exit_step(market_event)
        if exited is not None:
            return exited

        symbol = str(market_event["symbol"])
        venue = str(market_event["venue"])

        if self.lifecycle.position.symbol == "UNKNOWN":
            self.lifecycle.position.symbol = symbol

        try:
            result = self.pipeline.process_market_event(
                instrument=instrument,
                market_event=market_event,
            )
        except Exception as exc:
            return {
                "status": "PIPELINE_FAILED",
                "symbol": symbol,
                "venue": venue,
                "reason": str(exc),
            }

        # THE SECOND HALF OF THE TRADEABILITY RESPONSE, connected 2026-08-13
        # (family B1-3). `pipeline.py` has stated the design since 2026-08-07:
        # "Two halves, and only the first is here: the pipeline suspends the
        # instrument and refuses new exposure, and LiveBot cancels the working
        # orders." `cancel_orders_for_suspended` was written for it and had no
        # production caller — its only callers were three tests. Registered as
        # a findings-register entry; this is the wire.
        #
        # Driven off the pipeline's own `stage`, not off a second reading of
        # the tradeability register: two places deciding whether an instrument
        # is suspended is R-002's shape, and the pipeline already decided.
        if result.stage == "TRADEABILITY":
            self._cancelled_on_suspension = self.cancel_orders_for_suspended(
                symbol, "|".join(result.decision.reasons or ())[:160])

        # CL-70: the decision row gets an id and its ORIGIN time (the market
        # event's own clock) — open item #30's two missing fields.
        decision_id = f"{symbol}@{market_event.get('ts')}"
        self.recorder.record_decision(
            {
                "decision_id": decision_id,
                "ts_origin": market_event.get("ts"),
                "symbol": result.symbol,
                "venue": result.venue,
                "status": result.status,
                "stage": result.stage,
                "decision": result.decision,
                "intent": result.intent,
                "expected_net_edge_bps": None
                if result.economics is None
                else result.economics.expected_net_edge_bps,
                "expected_edge_to_cost": None
                if result.economics is None
                else result.economics.edge_to_cost,
                "realistic_net_edge_bps": None
                if result.economics is None
                else result.economics.realistic_net_edge_bps,
                "realistic_edge_to_cost": None
                if result.economics is None
                else result.economics.realistic_edge_to_cost,
            }
        )

        if result.decision.action != "TRADE" or result.intent is None:
            return {
                "status": "NO_TRADE",
                "symbol": symbol,
                "venue": venue,
                "decision": result.decision,
                "lifecycle_state": self.lifecycle.position.state,
            }

        if not self.lifecycle.position.is_flat:
            return {
                "status": "BLOCKED_BY_LIFECYCLE",
                "symbol": symbol,
                "venue": venue,
                "reason": f"position_state={self.lifecycle.position.state}",
            }

        # F28 / CL-1085 (R-CL1085-1 A3 + A1, F1; ledger addendum 1911): a LIVE entry needs this
        # sender's stop switch ON and the strategy's own stop rule. Either missing refuses the
        # entry, journaled once per change. A validate-only run sends nothing and is not gated.
        stop_plan = None
        entry_quantity = self.quantity
        if not self.validate_only and self.stop_switch is not live_stops.HARNESS_UNGATED:
            alpha = getattr(result, "alpha", None)
            strategy_stop = getattr(alpha, "stop_bps", None)
            ok, why = live_stops.entry_gate(live_stops.LIVE_BOT, strategy_stop,
                                            switch=self.stop_switch)
            if ok:
                try:
                    stop_plan = live_stops.plan_stop(live_stops.class_of(symbol, venue),
                                                     strategy_stop)
                except ValueError as exc:
                    ok, why = False, f"no stop plan: {exc}"
            if not ok:
                if getattr(self, "_last_stop_refusal", None) != (symbol, why):
                    self._last_stop_refusal = (symbol, why)
                    self._journal(oel.DECISION, ts_origin=market_event.get("ts"),
                                  event="live_stop_refused", symbol=symbol, venue=venue,
                                  reason=why[:240])
                return {"status": "BLOCKED_BY_STOP_RULE", "symbol": symbol,
                        "venue": venue, "reason": why}
            entry_quantity = self.quantity * stop_plan.size_factor

        risk = self.live_risk.pre_submit_check(
            requested_quantity=self.quantity,
            open_order_count=len(self.order_book.open_orders()),
            daily_realized_pnl_quote=self._realised_daily_pnl_quote(),
            has_open_position=self.position_book.has_open_position(symbol),
        )

        if not risk.allowed:
            return {
                "status": "BLOCKED_BY_LIVE_RISK",
                "symbol": symbol,
                "venue": venue,
                "reason": risk.reason,
                "lifecycle_state": self.lifecycle.position.state,
            }

        # EXPOSURE. After the quantity check and before the token, because a
        # token is a commitment: issuing one for an order the ladder will
        # refuse would burn a single-use value on a decision never taken.
        #
        # `LiveRiskManager` above checked the ORDER; this checks the BOOK.
        # A small order on top of a large position still crosses the line, and
        # a quantity cap cannot express that (family F2-1).
        if self.exposure_ladder is not None:
            proposed = self._proposed_exposure_fraction()
            verdict = self.exposure_ladder.check(
                action_level=self._action_level(),
                current_exposure=self.current_exposure,
                proposed_exposure=proposed)
            if not verdict.permitted:
                return {
                    "status": "BLOCKED_BY_EXPOSURE_LIMIT",
                    "symbol": symbol,
                    "venue": venue,
                    "reason": verdict.summary(),
                    "exposure_after": verdict.exposure_after,
                    "lifecycle_state": self.lifecycle.position.state,
                }

        # CL-479: the SESSION this order belongs to, read from the venue's
        # calendar at the send time (our clock, threaded; else the event's own
        # time). Resolved BEFORE the token is consumed, so a refused session
        # never burns a single-use value on a decision never taken.
        # R-CL479-2 (addendum 1028): an auction order is sized against the
        # expected opening auction (`execution/auction_capacity.py`) and is
        # refused over the cap, or when its GBP notional cannot be read from
        # the event's price. A refusal is journaled and the entry is decided
        # again at the next tick.
        price = next((market_event.get(k) for k in ("last", "close", "price")
                      if market_event.get(k)), None)
        session = auction_capacity.resolve(
            symbol, venue, self._send_time(market_event),
            auction_capacity.notional_gbp(symbol, self.quantity, price))
        if session.session == order_session.REFUSED:
            # One row per refusal that CHANGES, so a bot polling through a
            # closed weekend journals the refusal once, not every tick.
            if getattr(self, "_last_session_refusal", None) != (symbol, session.reason):
                self._last_session_refusal = (symbol, session.reason)
                self._journal(oel.DECISION, ts_origin=market_event.get("ts"),
                              event="order_session_refused", symbol=symbol,
                              venue=venue, quantity=self.quantity,
                              reason=session.reason)
            return {"status": "BLOCKED_BY_ORDER_SESSION", "symbol": symbol,
                    "venue": venue, "reason": session.reason}

        execution_token = compute_execution_token(
            symbol=symbol,
            venue=venue,
            ts=str(market_event.get("ts", "")),
            side="BUY",
            quantity=entry_quantity,
        )
        try:
            self.token_registry.consume(execution_token)
        except TokenAlreadyUsedError as exc:
            # §30 restart discipline: a token issued before a restart (or a
            # duplicate/replayed market event) is void, never reused.
            return {
                "status": "BLOCKED_BY_EXECUTION_TOKEN_REUSE",
                "symbol": symbol,
                "venue": venue,
                "reason": str(exc),
            }

        order_request = self.order_router.build_entry_order(
            symbol=symbol,
            venue=venue,
            quantity=entry_quantity,
            intent=result.intent,
            session=session,
        )

        if self.validate_only:
            order_request["validate"] = True

        if self.validate_only and order_request.get("validate") is not True:
            return {
                "status": "FAIL_CLOSED",
                "symbol": symbol,
                "venue": venue,
                "reason": "validate_only_enabled_but_validate_flag_missing",
            }

        # CL-73: the venue's MODE, read before every submit where the adapter
        # can say it. A closed venue refuses the order with NO latch — the
        # refusal is the venue's known state, not an unknown outcome.
        mode_block = self._venue_mode_blocks(order_request)
        if mode_block is not None:
            return {"status": "BLOCKED_BY_VENUE_MODE", "symbol": symbol,
                    "venue": venue, "reason": mode_block}

        # CL-67 / CL-70: the order's identity, before it exists. The AMOS1 tag
        # names the strategy and the signal time; the venue gets the 32-hex
        # id derived from it (Kraken's free-text limit is 18 characters).
        tag, client_id = self._order_identity(market_event)
        order_request["client_order_id"] = client_id
        deadline = None
        if self.clock is not None and not self.validate_only:
            deadline = float(self.clock()) + sr.DEADLINE_SECONDS
            order_request["deadline_epoch"] = deadline
        written = self._journal(oel.SUBMIT_INTENT, ts_origin=market_event.get("ts"),
                                decision_id=decision_id, tag=tag,
                                client_order_id=client_id, symbol=symbol,
                                quantity=entry_quantity, deadline=deadline,
                                # F63: the bar the decision acted on, where the
                                # caller's event names one (the tick path today
                                # names none, and None is recorded as none)
                                venue=venue, path="ENTRY", side="BUY",
                                # CL-479: which session the order was sent into
                                session=session.session,
                                bar_close=self._epoch(market_event.get("bar_close")),
                                decision_price=market_event.get("price"),
                                clock_skew_s=self.clock_check.last_skew_s)
        if self.event_log is not None and not written:
            # Write-ahead or not at all: an order sent with no intent on disk
            # is the half-decision a crash loses without a trace (CL-70).
            return {"status": "FAIL_CLOSED", "symbol": symbol, "venue": venue,
                    "reason": "order intent could not be journaled: "
                              f"{getattr(self, 'journal_error', '')}"}

        sent_at = self._now()
        try:
            order_response = self.adapter.submit_order(order_request)
        except Exception as exc:
            refusal = refusal_of(exc)
            if refusal.rejection_class is RejectionClass.PERMANENT:
                # The venue DECIDED. No order exists, nothing to reconcile,
                # nothing to latch: the lifecycle never left FLAT (the submit
                # raised before `on_entry_submitted`).
                return self._refused(symbol, venue, decision_id, tag, client_id,
                                     refusal, market_event)
            if refusal.rejection_class is RejectionClass.TRANSIENT:
                # Refused before the engine (rate limit, nonce, venue mode):
                # nothing exists. The next market event is a NEW decision; a
                # run of these opens the breaker.
                return self._refused(symbol, venue, decision_id, tag, client_id,
                                     refusal, market_event)
            # AMBIGUOUS or UNCLASSIFIED: the order MAY exist. Register it for
            # lookup by client id, then latch exactly as before.
            self.pending_unknown[client_id] = {
                "tag": tag, "deadline": deadline, "empty": 0,
                "action_id": f"{symbol}@{market_event.get('ts')}:submit",
                "decision_id": decision_id, "symbol": symbol,
                "class": refusal.rejection_class.value}
            self._journal(oel.SUBMIT_UNKNOWN, ts_origin=market_event.get("ts"),
                          decision_id=decision_id, tag=tag,
                          client_order_id=client_id, symbol=symbol,
                          rejection_class=refusal.rejection_class.value,
                          reason=refusal.detail)
            if refusal.rejection_class is RejectionClass.UNCLASSIFIED:
                self.rejections.observe_rejection(client_id, refusal.codes[0])
            # THE GAP THIS CLOSES (family B1, 2026-08-13). This handler used to
            # return here and nothing else. `LiveOrder(...)` below was never
            # reached, so a request that the venue ACCEPTED before the response
            # was lost, and a request that never left the process, produced
            # byte-identical outcomes: no order record, no state, no latch.
            # Apex could not distinguish "it did not happen" from "I do not
            # know whether it happened", and the next tick would resend.
            #
            # **Recorded HERE, at the moment the outcome became unknown**, and
            # not at the next restart. That placement is the mechanism, not an
            # implementation detail: `_mark_non_terminal_orders_unknown`
            # iterates `order_book.orders`, so an order lost at this point is
            # not in the book and even a restart cannot find it.
            self.ambiguity.record(
                action_id=f"{symbol}@{market_event.get('ts')}:submit",
                instrument=symbol,
                kind=ActionKind.ORDER_SUBMIT,
                reason=AmbiguityReason.AMBIGUOUS_RESPONSE,
                opened_at=str(market_event.get("ts")),
                detail=f"{type(exc).__name__}:{str(exc)[:160]}",
            )
            self.reconciliation_required = True
            # Only an UNRECOGNISED failure marks the adapter unhealthy (the
            # prior behaviour, kept for what nobody has named). A typed
            # AMBIGUOUS answer is the venue's known vocabulary: the latch and
            # the lookup are the response, not a dead link.
            if refusal.rejection_class is RejectionClass.UNCLASSIFIED:
                self._mark_adapter_unhealthy(str(exc))
            return {
                "status": "ORDER_SUBMIT_FAILED",
                "symbol": symbol,
                "venue": venue,
                "reason": str(exc),
                # The two facts that were missing. `order_state` is exactly
                # UNKNOWN — D3-3 compares it exactly, and B1-4 and G1-4 are
                # satisfied a fortiori by it.
                "order_state": AMBIGUITY_UNKNOWN,
                "ambiguity_recorded": True,
                "rejection_class": refusal.rejection_class.value,
                "client_order_id": client_id,
            }

        self.consecutive_refusals = 0
        self.consecutive_transients = 0
        self._journal(oel.SUBMIT_ACK, ts_origin=market_event.get("ts"),
                      decision_id=decision_id, tag=tag,
                      client_order_id=client_id, symbol=symbol,
                      venue_order_id=str(order_response.get("order_id")),
                      status=str(order_response.get("status")),
                      **self._observe_round_trip(sent_at, LatencyPath.ENTRY))

        live_order = LiveOrder(
            order_id=str(order_response["order_id"]),
            symbol=symbol,
            venue=venue,
            side="BUY",
            quantity=entry_quantity,
            status=str(order_response.get("status", "SUBMITTED")),
            submitted_ts=str(order_response.get("submitted_ts", market_event.get("ts", ""))),
            # The quote this order was placed against — family E2-4, added
            # 2026-08-07. Captured from the market event that produced the
            # decision, so it is contemporaneous with the submission by
            # construction rather than by luck.
            #
            # `.get` and not `[]`: a feed that carries no two-sided quote must
            # not break order submission. The execution is then reported as
            # UNMEASURABLE, which is honest, rather than as clean.
            quote_bid=market_event.get("bid"),
            quote_ask=market_event.get("ask"),
            quote_ts=str(market_event.get("ts", "")) or None,
        )
        self.order_book.upsert(live_order)

        if self.validate_only:
            return {
                "status": "ORDER_VALIDATED_NOT_SUBMITTED",
                "symbol": symbol,
                "venue": venue,
                "order_id": live_order.order_id,
                "lifecycle_state": self.lifecycle.position.state,
            }

        self.lifecycle.on_entry_submitted(live_order.order_id)
        if stop_plan is not None:
            # F28 / CL-1085: the plan the fill's stop is placed from, persisted with the position.
            alpha = getattr(result, "alpha", None)
            self.lifecycle.position.metadata["stop_plan"] = {
                "asset_class": stop_plan.asset_class, "venue": venue, "symbol": symbol,
                "strategy_stop_bps": stop_plan.strategy_stop_bps,
                "stop_bps": stop_plan.stop_bps, "size_factor": stop_plan.size_factor,
                "sizing": stop_plan.sizing, "basis": stop_plan.basis,
                "target_bps": getattr(alpha, "target_bps", None),
                "horizon_days": getattr(alpha, "horizon_days", None),
                "entry_client_order_id": client_id, "version": live_stops.VERSION}
            self.lifecycle.position.metadata.pop("stop", None)
            self.lifecycle.position.metadata.pop("exit_reason", None)
        # CL-73: an entry now rests — the venue cancels it if we go dark.
        self.venue_heartbeat()

        return {
            "status": "ORDER_SUBMITTED",
            "symbol": symbol,
            "venue": venue,
            "order_id": live_order.order_id,
            "lifecycle_state": self.lifecycle.position.state,
        }

    # ------------------------------------------- Step-1 modules, wired 2026-08-07

    def _action_level(self):
        """The action level the exposure ceiling is read against.

        Taken from the pipeline's declared governance position, so the bot and
        the pipeline cannot disagree about which rung of §21's ladder is in
        force. Falls back to the most restrictive level rather than the most
        permissive: a bot that could not determine its own action level must
        not assume the generous answer.
        """
        from adaptive_apex.governance.authority import ActionLevel

        declared = getattr(self.pipeline, "declared_position", None)
        level = getattr(declared, "action_level", None)
        return level if level is not None else ActionLevel.OBSERVE

    def _proposed_exposure_fraction(self) -> float:
        """What fraction this order would add.

        **Deliberately crude, and it says so.** `quantity` is an instrument
        quantity, not a fraction of anything, and this bot has no portfolio
        value to divide by — §21 v1.6 measures concentration on EFFECTIVE
        exposure and nothing here can compute that. So a caller that wants the
        ladder enforced supplies `current_exposure` and accepts that the
        proposed increment is treated as the whole remaining headroom, which
        is the conservative reading.

        Returning a number this could not justify would be worse than
        returning the conservative one: the ladder would then refuse and
        permit on a figure nobody could check.
        """
        return 1.0 - self.current_exposure

    def cancel_orders_for_suspended(self, instrument_id: str,
                                    reason: str) -> list:
        """Pull every working order for a suspended instrument — A1-4.

        **The other half of the tradeability response**, and the opposite
        answer to the held position the pipeline protects. An approved order is
        not a licence to execute on data that went stale after approval, and a
        working order is the one object where the fault has not yet cost
        anything — so it is cancelled while the position is held.

        Cancellation is ATTEMPTED against the adapter where one supports it,
        and the local status is only updated when it succeeds. Marking an
        order cancelled locally while it is still live at the venue would be
        the recorded-but-not-done shape this suite keeps finding.
        """
        from adaptive_apex.runtime.tradeability import orders_to_cancel

        done = []
        for verdict in orders_to_cancel(self.order_book.open_orders(),
                                        instrument_id, reason):
            cancel = getattr(self.adapter, "cancel_order", None)
            self._journal(oel.CANCEL_REQUEST, venue_order_id=verdict.order_id,
                          symbol=instrument_id, reason=reason)
            if cancel is None:
                # F23 (CL-71, 2026-10-07): this branch used to fall through
                # and mark the order CANCELLED locally — on Kraken, which had
                # no `cancel_order`, every time — while it stayed live at the
                # venue: "the recorded-but-not-done shape" this docstring
                # names. An adapter that cannot cancel leaves the order as
                # the venue holds it.
                self._journal(oel.CANCEL_RESULT, venue_order_id=verdict.order_id,
                              outcome="NOT_ATTEMPTED",
                              reason="adapter has no cancel_order")
                continue
            try:
                cancel(verdict.order_id)
            except Exception as exc:
                # A refused cancel (e.g. the order filled first — the cross
                # 447 measured CLEAN) leaves the order to the next poll.
                self._journal(oel.CANCEL_RESULT, venue_order_id=verdict.order_id,
                              outcome="REFUSED", reason=str(exc)[:160])
                if refusal_of(exc).rejection_class is not RejectionClass.PERMANENT:
                    self._mark_adapter_unhealthy(str(exc))
                continue
            self._journal(oel.CANCEL_RESULT, venue_order_id=verdict.order_id,
                          outcome="CANCELLED")
            order = self.order_book.get(verdict.order_id)
            if isinstance(order, dict):
                order["status"] = "CANCELLED"
            elif order is not None:
                order.status = "CANCELLED"
            done.append(verdict)
        return done

    def execution_quality(self, symbol: str):
        """Effective spread against quoted, over this instrument's fills.

        **The measurement Apex could not make until the quote was captured.**
        Reads the order book rather than taking observations, because the book
        is where fills and their quotes now both live.

        Returns None when no monitor is wired — distinguishable from a clean
        verdict, which is the distinction that matters when a detector is
        silent.
        """
        from adaptive_apex.runtime.execution_quality import Execution, Quote

        if self.execution_quality_monitor is None:
            return None
        for order in self.order_book.all_orders():
            if isinstance(order, dict):
                continue          # dict-form orders carry no quote fields
            if order.symbol != symbol or not order.filled_quantity:
                continue
            quote = None
            if order.quote_bid is not None and order.quote_ask is not None:
                quote = Quote(bid=order.quote_bid, ask=order.quote_ask,
                              ts=order.quote_ts or "")
            self.execution_quality_monitor.observe(Execution(
                order_id=order.order_id, symbol=order.symbol,
                venue=order.venue, side=order.side,
                price=order.avg_fill_price or 0.0,
                quantity=order.filled_quantity, ts=order.fill_ts or "",
                quote=quote,
                # The fill and the quote are contemporaneous only if the
                # timestamps agree. A fill seconds after its quote is a
                # perfectly ordinary execution and an approximate midpoint,
                # and the verdict says which it had.
                contemporaneous=bool(
                    quote and order.fill_ts and order.quote_ts
                    and order.fill_ts == order.quote_ts)))
        return self.execution_quality_monitor.check(symbol)

    def observe_fill_cost(self, *, instrument_id: str, venue: str,
                          realised_cost_bps: float, notional_usd: float,
                          resolved_cost_bps: float, source: str = "") -> dict:
        """Report a realised fill's cost and compare it to the schedule.

        **The pipeline could never do this** — it returns before anything is
        sent, so it never sees a fill. This is the whole reason
        `cost_divergence` belongs to the bot.

        Returns the verdict; records nothing and adjusts nothing. Deciding
        which of the two figures governs is a governance act over a dated
        registered object, and the monitor's own KNOWN_GAPS says so.
        """
        from adaptive_apex.runtime.cost_divergence import CostObservation

        if self.cost_divergence is None:
            return {"status": "NO_COST_MONITOR"}
        self.cost_divergence.observe(CostObservation(
            instrument_id=instrument_id, venue=venue,
            realised_cost_bps=realised_cost_bps, notional_usd=notional_usd,
            source=source))
        verdict = self.cost_divergence.check(instrument_id, resolved_cost_bps)
        return {
            "status": ("COST_DIVERGENCE" if verdict.diverged
                       else "COST_WITHIN_TOLERANCE"),
            "evaluated": verdict.evaluated,
            "diverged": verdict.diverged,
            "flat_fee_dominant": verdict.flat_fee_dominant,
            "summary": verdict.summary(),
        }

    def partial_positions(self) -> list:
        """Every working order that filled short of its request.

        Reads the real order book through `partial_position.assess_order`, so
        both shapes the book stores are handled in one place. **Recognising a
        partial does not complete it** — `may_complete` requires the venue to
        have been consulted, and `reconciliation_required` is where that answer
        lives.
        """
        from adaptive_apex.runtime.partial_position import assess_order

        out = []
        for order in self.order_book.open_orders():
            try:
                verdict = assess_order(order)
            except ValueError:
                # A zero-quantity order has no partial to be short of. Skipped
                # rather than reported, because the question is meaningless
                # rather than answered.
                continue
            if verdict.is_partial:
                out.append(verdict)
        return out

    def may_complete_partial(self, verdict) -> bool:
        """Whether a recognised partial may be topped up.

        Threads `reconciliation_required` in rather than letting
        `partial_position` keep its own view, so the two cannot disagree about
        whether the venue has been consulted — the same reason
        `RecoverySession.reconciled()` takes the answer from `LiveBot`.
        """
        return verdict.may_complete(reconciled=not self.reconciliation_required)

    def reconcile(self) -> dict:
        if self._adapter_is_unhealthy():
            return {
                "status": "RECONCILE_BLOCKED_BY_ADAPTER",
                "reason": self._adapter_last_error(),
            }

        # F23 (CL-67): a reconcile asks about unknown orders BY ID first —
        # the precise answer — before comparing whole pictures.
        if self.pending_unknown:
            self._resolve_pending_unknown()

        try:
            venue_positions = self.adapter.get_open_positions()
            venue_orders = self.adapter.list_open_orders()
        except Exception as exc:
            self._mark_adapter_unhealthy(str(exc))
            return {"status": "RECONCILE_FAILED", "reason": str(exc)}

        # F23 (CL-67): a venue open order carrying the client id of one of OUR
        # unknown submits is that submit — adopted here, never quarantined as
        # foreign. A venue that does not echo client ids leaves it foreign:
        # fail-closed, and named in the report.
        for vo in venue_orders or []:
            cid = vo.get("client_order_id")
            if cid and cid in self.pending_unknown:
                self._adopt_unknown(cid, self.pending_unknown[cid],
                                    {"order_id": vo.get("order_id"),
                                     "status": vo.get("status", "OPEN"),
                                     "broker": getattr(self.adapter, "venue", "")})

        # OPEN orders on both sides (2026-09-30, same harness run): the venue
        # answers `list_open_orders`, and this passed `all_orders()` — so the
        # moment any order filled, the reconciler read it MISSING_AT_VENUE
        # and no reconciliation after a fill could ever report clean.
        local_orders = [
            vars(o) if not isinstance(o, dict) else o
            for o in self.order_book.open_orders()
        ]
        # THE LOCAL SIDE IS THE LIFECYCLE, NOT THE POSITION BOOK (2026-09-30,
        # found by the order-race harness on its first reconcile). Nothing in
        # this class writes `position_book` — `on_entry_filled` records the
        # held position on `lifecycle.position` — so a reconciler fed the
        # book alone compared the venue against a store that is empty by
        # construction and reported every held position MISSING_LOCALLY.
        local_positions = [vars(p) for p in self.position_book.all_positions()]
        pos = self.lifecycle.position
        if pos.state == "OPEN" and float(pos.quantity or 0.0) != 0.0:
            local_positions.append({"symbol": pos.symbol,
                                    "quantity": float(pos.quantity),
                                    "price": pos.entry_price})

        # Dispatch on the reconciler's DECLARED capability — the same flag
        # `__init__` already reads — because the two reconcilers take
        # different keywords. Before 2026-09-30 this call used the count
        # reconciler's `local_open_positions=` for both, so the per-identity
        # reconciler wired at every production entry point (H01 CP-RECON)
        # raised TypeError on the first reconcile it was ever asked for.
        if getattr(self.reconciler, "resolves_individual_orders", False):
            # F268 / CL-809 (b), CL-176: BOTH sides of the cash leg. Before
            # this neither was passed, so every reconcile read CASH_UNOBSERVED.
            cash_kw = self._cash_sides()
            result = self.reconciler.reconcile(
                venue_positions=venue_positions,
                local_positions=local_positions,
                venue_orders=venue_orders,
                local_orders=local_orders,
                **cash_kw["kw"],
            )
        else:
            result = self.reconciler.reconcile(
                venue_positions=venue_positions,
                venue_orders=venue_orders,
                local_open_positions=local_positions,
                local_orders=local_orders,
            )

        # ~~A completed reconciliation pass is what clears the restart-time
        # UNKNOWN gate — the venue has now been consulted, so it's no longer
        # a guess.~~
        # STRUCK 2026-10-07 (F23, CL-71; addendum 447 F3): "Consulted is not
        # agreed." The gate was cleared on ANY completed pass, reading
        # nothing the reconciler said, and the next tick sent a second order
        # over the one the venue kept. The gate now clears only when the
        # PICTURE agrees (`account_sync`), no order's existence is still
        # unknown, and nothing is quarantined; a disagreement repeated
        # K_MISSES times repairs the PICTURE toward the venue — never an
        # order toward the picture.
        if getattr(self.reconciler, "resolves_individual_orders", False) \
                and isinstance(result, dict) and "verdicts" in result:
            self._last_venue_positions = list(venue_positions or [])
            # F268 / CL-809 (b): the cash verdict is REPORTED, not gated:
            # `account_sync.DISAGREE` holds the picture's kinds only (CL-1075).
            sync = self.account_sync.assess(
                result, venue_positions=venue_positions,
                local_positions=local_positions, venue_orders=venue_orders,
                local_order_ids={str(o.get("order_id")) for o in local_orders})
            repaired = self._apply_repairs(sync.repairs)
            picture_agrees = sync.agrees
            if repaired:
                # The repair moved the picture to the venue's: compare again
                # against the SAME venue answer (no second request), so a
                # repaired book is not held for one more cycle for nothing.
                local_positions = [vars(p) for p in self.position_book.all_positions()]
                pos = self.lifecycle.position
                if pos.state == "OPEN" and float(pos.quantity or 0.0) != 0.0:
                    local_positions.append({"symbol": pos.symbol,
                                            "quantity": float(pos.quantity),
                                            "price": pos.entry_price})
                again = self.reconciler.reconcile(
                    venue_positions=venue_positions, local_positions=local_positions,
                    venue_orders=venue_orders,
                    local_orders=[vars(o) if not isinstance(o, dict) else o
                                  for o in self.order_book.open_orders()],
                    **cash_kw["kw"])
                picture_agrees = not any(v.get("kind") in DISAGREE
                                         for v in again.get("verdicts", []))
                if picture_agrees:
                    self.account_sync.runs.clear()
            self.quarantined = [] if picture_agrees else [
                q for q in sync.quarantined
                if q not in {r.identity for r in repaired}]
            book_error = self._book_error()
            agrees = picture_agrees and book_error is None
            if agrees and self.pending_unknown and (getattr(
                    self.adapter, "find_order_by_client_id", None) is None
                    or all(p.get("undecidable") for p in self.pending_unknown.values())):
                # A venue that cannot be asked BY ID (or, F135 / CL-536, whose
                # lookup by id could not decide for every unknown order) is
                # answered by its whole
                # picture: every position and every open order it holds now
                # agrees with ours, so an unknown order either filled into a
                # position we have adopted or does not exist. Named as such.
                adopted = any(r.action == ADOPT_POSITION for r in repaired)
                for cid in list(self.pending_unknown):
                    self._close_pending(
                        cid, self.pending_unknown[cid],
                        oel.RESOLVED_ADOPTED if adopted else oel.RESOLVED_ABSENT,
                        "answered by reconcile: the venue's full picture agrees "
                        "with ours" + (" after adopting its position" if adopted else ""))
            if agrees and not self.pending_unknown:
                self._resolve_open_ambiguities("venue consulted and the picture agrees")
            self.reconciliation_required = not (
                agrees and not self.pending_unknown and not self.ambiguity.blocking)
            if not self.reconciliation_required:
                self.outage_hold = None
            cash_report = self._settle_cash_ledger(
                cash_kw, repaired=repaired, agrees=agrees)
            result = dict(result)
            result.update({"picture_agrees": sync.agrees,
                           "cash": cash_report,
                           "quarantined": list(self.quarantined),
                           "repairs": [vars(r) for r in repaired],
                           "book_error": book_error,
                           "cash_observed": any(
                               v.get("identity") == "cash" and v.get("kind") != "CASH_UNOBSERVED"
                               for v in result.get("verdicts") or []),
                           "gate_held": self.reconciliation_required})
        else:
            # The count-only reconciler is LEFT AS IT WAS, deliberately: it
            # cannot say WHICH order disagrees, so it can neither repair nor
            # prove agreement, and its own flag already confines it to one
            # open order (open item #12). Production wires the per-identity
            # reconciler at both entry points (H01 CP-RECON); this branch is
            # the default-construction path and the harness's
            # `count_reconciler` plant, whose blindness must stay visible.
            self.reconciliation_required = False
        self._journal(oel.RECONCILE, agrees=not self.reconciliation_required,
                      detail=str({k: result.get(k) for k in ("counts", "quarantined",
                                                               "repairs", "book_error",
                                                               "cash")}
                                 if isinstance(result, dict) else result)[:400])
        return result

    # ------------------------------------------------------- F23, 2026-10-07

    def _journal(self, kind: str, **fields) -> bool:
        """One row on the order-event journal (CL-70). False when no journal
        is wired or the write failed; the caller decides whether a missing
        row may proceed — a SUBMIT_INTENT may not."""
        if self.event_log is None:
            return False
        try:
            self.event_log.append(kind, durable=(kind == oel.SUBMIT_INTENT),
                                  **fields)
            return True
        except Exception as exc:  # noqa: BLE001 — recorded, never silent
            self.journal_error = f"{kind}: {type(exc).__name__}: {str(exc)[:120]}"
            return False

    @staticmethod
    def _compact(ts) -> str:
        """The signal time as the tag carries it (UTC, YYYYMMDDTHHMMSS),
        from the market event's OWN clock — never the wall clock."""
        try:
            dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
        except (TypeError, ValueError, OverflowError, OSError):
            try:
                dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            except ValueError:
                dt = datetime(1970, 1, 1, tzinfo=timezone.utc)
        return dt.strftime("%Y%m%dT%H%M%S")

    def _order_identity(self, market_event: dict) -> tuple:
        """(AMOS1 tag, venue client id). The venue id digests the tag AND the
        event's full timestamp, so two decisions inside one second cannot
        share an id; the journal carries the pair, so a fill joins back."""
        ts = market_event.get("ts")
        try:
            tag = make_client_order_id(strategy_id=self.strategy_id or "APEX",
                                       signal_at_compact=self._compact(ts))
        except OrderTagMisuse:
            tag = f"AMOS1-APEX-{self._compact(ts)}-1"
        return tag, venue_client_order_id(f"{tag}|{ts}")

    def _refused(self, symbol, venue, decision_id, tag, client_id, refusal,
                 market_event) -> dict:
        """A submit the venue refused, PERMANENT or TRANSIENT: nothing exists
        at the venue, so nothing is latched (CL-67)."""
        verdict = self.rejections.observe_rejection(client_id, refusal.codes[0])
        permanent = refusal.rejection_class is RejectionClass.PERMANENT
        if permanent:
            self.consecutive_refusals += 1
            self.consecutive_transients = 0
            if self.consecutive_refusals >= REFUSAL_HALT_AFTER:
                self.refusal_halt = (
                    f"{self.consecutive_refusals} consecutive permanent refusals "
                    f"(last {list(refusal.codes)}); submitting stops until an "
                    "authorised person re-enables it (reset_refusal_halt)")
        else:
            self.consecutive_transients += 1
            if self.consecutive_transients >= BREAKER_AFTER:
                self._mark_adapter_unhealthy(
                    f"breaker open: {self.consecutive_transients} consecutive "
                    f"transient refusals (last {list(refusal.codes)})")
                self._unhealthy_ticks = 0
                self.consecutive_transients = 0
        self._journal(oel.SUBMIT_REFUSED, ts_origin=market_event.get("ts"),
                      decision_id=decision_id, tag=tag,
                      client_order_id=client_id, symbol=symbol,
                      rejection_class=refusal.rejection_class.value,
                      codes=list(refusal.codes), reason=refusal.detail,
                      retry_count=verdict.retry_count)
        return {
            "status": "ORDER_REJECTED" if permanent else "ORDER_REFUSED_TRANSIENT",
            "symbol": symbol, "venue": venue,
            "reason": refusal.detail,
            "rejection_class": refusal.rejection_class.value,
            "codes": list(refusal.codes),
            "client_order_id": client_id,
            "lifecycle_state": self.lifecycle.position.state,
            "halted": bool(self.refusal_halt),
        }

    def reset_refusal_halt(self, *, authorised_by: str) -> None:
        """The re-enable an authorised person performs. Named, journaled."""
        if not str(authorised_by or "").strip():
            raise ValueError("a re-enable must name who authorised it")
        self._journal(oel.VENUE_GUARD, event="refusal_halt_reset",
                      reason=self.refusal_halt, authorised_by=authorised_by)
        self.refusal_halt = None
        self.consecutive_refusals = 0

    def _now(self):
        return float(self.clock()) if self.clock is not None else None

    def _send_time(self, market_event: dict):
        """The order's send time as an aware UTC datetime (CL-479): our clock
        where one is wired, else the event's own time, else None."""
        epoch = self._now()
        if epoch is None:
            epoch = self._epoch(market_event.get("ts"))
        if epoch is None:
            return None
        return datetime.fromtimestamp(float(epoch), tz=timezone.utc)

    # ------------------------------------------------- F63, 2026-10-09 (CL-197)

    @staticmethod
    def _epoch(value):
        """A venue or bar time as epoch SECONDS, or None. Kraken sends float
        seconds; IBKR's `_r` fields are epoch MILLISECONDS; an ISO string is
        read as UTC. Anything else is None, recorded as unknown — never a
        guess."""
        if value is None or value == "":
            return None
        try:
            v = float(value)
            return v / 1000.0 if v > 1e11 else v
        except (TypeError, ValueError):
            pass
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except ValueError:
            return None

    def _observe_round_trip(self, sent_at, path) -> dict:
        """The submit's round trip on OUR clock, judged by the monitor in
        shadow. {} with no clock: an unmeasured trip is not a zero one."""
        now = self._now()
        if sent_at is None or now is None or now < sent_at:
            return {}
        ms = 1000.0 * (now - sent_at)
        verdict = self.latency.observe(ms, path)
        return {"round_trip_ms": round(ms, 3),
                "latency_events": list(verdict.events)}

    def _journal_fill(self, order_id, path, status: dict, filled_quantity,
                      avg_fill_price) -> None:
        """One FILL row per (order, leg), the venue's own fill time as its
        origin; an order that ended with nothing filled is an ORDER_STATUS
        row instead, which `execution_delay` reads as right-censored."""
        key = (str(order_id), path)
        if key in self._fills_journaled:
            return
        self._fills_journaled.add(key)
        order = self.order_book.get(str(order_id))
        # F72 / CL-992: a restored order is a dict (`_restore_orders`), a live
        # one a LiveOrder; both are read the same way.
        def _of(field):
            if isinstance(order, dict):
                return order.get(field)
            return getattr(order, field, None) if order is not None else None
        venue = _of("venue")
        # CL-228 (F63, 2026-10-15): the fill's origin is the venue's FILL time
        # — `close_time` (Kraken's `closetm`; IBKR's last execution, set by
        # `live_ibkr_adapter.normalize_ibkr_order`) or `fill_ts` — or NOTHING.
        # ~~or status.get("open_time")~~: the submission time is earlier than
        # any fill, so stamping an untimed fill there could only ever flatter
        # FAST; `execution_delay` already reads a None origin as a fill that
        # is FILLED and UNTIMED, which is the honest reading.
        when = self._epoch(status.get("close_time") or status.get("fill_ts"))
        basis = status.get("fill_time_basis") or ("close_time" if when is not None else "absent")
        if float(filled_quantity or 0.0) > 0:
            # F72 / CL-992: the quote the order was placed against rides on
            # the FILL row, so the journal alone can measure the execution.
            q_bid, q_ask, q_ts = _of("quote_bid"), _of("quote_ask"), _of("quote_ts")
            self._journal(oel.FILL, ts_origin=when, venue_order_id=str(order_id),
                          venue=venue, path=path, quantity=filled_quantity,
                          price=avg_fill_price, fill_clock="venue",
                          fill_time_basis=basis,
                          fill_time_why=status.get("fill_time_why"),
                          status=str(status.get("status")),
                          quote_bid=q_bid, quote_ask=q_ask, quote_ts=q_ts)
            self._record_execution(order_id, _of, filled_quantity,
                                   avg_fill_price, when, q_bid, q_ask, q_ts)
            # F268 / CL-809 (b): the same once-per-(order, leg) booking moves
            # the local cash figure; an unpriceable fill makes it UNPRICED.
            self.cash_ledger.book_fill(
                side=status.get("side") or _of("side"), quantity=filled_quantity,
                price=avg_fill_price, status=dict(status, order_id=str(order_id)))
        else:
            self._journal(oel.ORDER_STATUS, ts_origin=when,
                          venue_order_id=str(order_id), venue=venue, path=path,
                          status=str(status.get("status")), filled_quantity=0.0)

    def _record_execution(self, order_id, _of, filled_quantity, avg_fill_price,
                          when, q_bid, q_ask, q_ts) -> None:
        """F72 / CL-992: append this fill to the execution record, with the
        quote its order was placed against, so E2-4 can read it.

        The convention is `execution_quality`'s, unchanged: no quote means an
        UNMEASURABLE execution, recorded as such; the quote and the fill are
        contemporaneous only when their stamps agree. The day it was recorded
        comes from the threaded clock, else the fill's own venue time; with
        neither there is no honest day, and nothing is written (the FILL row
        in the journal still carries the quote). A failed write is journaled
        and never stops the fill's handling: the record is evidence, not
        control."""
        if self.execution_record is None:
            return
        from adaptive_apex.runtime import execution_record as er
        from adaptive_apex.runtime.execution_quality import Execution, Quote
        epoch = self._now()
        if epoch is None:
            epoch = when
        if epoch is None:
            return
        day = datetime.fromtimestamp(float(epoch), timezone.utc).date().isoformat()
        price = avg_fill_price if avg_fill_price is not None else _of("avg_fill_price")
        fill_ts = _of("fill_ts") or ""
        quote = (Quote(bid=float(q_bid), ask=float(q_ask), ts=str(q_ts or ""))
                 if q_bid is not None and q_ask is not None else None)
        try:
            er.append_executions(self.execution_record, [Execution(
                order_id=str(order_id), symbol=str(_of("symbol") or ""),
                venue=str(_of("venue") or ""), side=str(_of("side") or ""),
                price=float(price or 0.0), quantity=float(filled_quantity),
                ts=str(fill_ts), quote=quote,
                contemporaneous=bool(quote and fill_ts and q_ts and fill_ts == q_ts))],
                source="live", recorded_on=day)
        except Exception as exc:                            # noqa: BLE001
            self._journal(oel.VENUE_GUARD, event="execution_record_write_failed",
                          venue_order_id=str(order_id),
                          reason=f"{type(exc).__name__}: {exc}"[:240])

    def _resolve_pending_unknown(self) -> None:
        """Ask the venue, by client id, for every order whose existence is
        unknown; adopt what it holds, clear what it proves absent."""
        finder = getattr(self.adapter, "find_order_by_client_id", None)
        if finder is None:
            return                      # only a reconcile can answer, as before
        for cid in list(self.pending_unknown):
            p = self.pending_unknown[cid]
            found, failed = None, False
            try:
                # F135 / CL-536: a finder that takes the instrument is given
                # it (IBKR's, which can only rule out OTHER instruments'
                # unreferenced orders); one that cannot decide raises
                # `LookupUndecidable`, remembered so the full picture can
                # still answer at reconcile, as it did before IBKR had one.
                if "symbol" in inspect.signature(finder).parameters:
                    found = finder(cid, symbol=p.get("symbol"))
                else:
                    found = finder(cid)
                p["undecidable"] = False
            except LookupUndecidable:
                failed = True
                p["undecidable"] = True
            except Exception:  # noqa: BLE001 — could not ask is not absent
                failed = True
            if found is None and not failed:
                p["empty"] += 1
            res = sr.resolve(found=found, lookup_failed=failed,
                             empty_lookups=p["empty"], now=self._now(),
                             deadline=p.get("deadline"),
                             clock_verified=self.clock_check.verified)
            if res.verdict == sr.ADOPT:
                self._adopt_unknown(cid, p, found)
            elif res.verdict == sr.ABSENT:
                self._close_pending(cid, p, oel.RESOLVED_ABSENT,
                                    f"confirmed absent at venue — {res.basis}")
        self._release_gate_if_answered()

    def _poll_in_flight(self) -> None:
        """CL-226: one in-flight poll. A failed read is journaled and left to
        the next tick and the reconcile; it latches nothing."""
        try:
            self.last_poll = self.order_poll.poll(self)
        except Exception as exc:  # noqa: BLE001 — the poll never stops a tick
            self.last_poll = None
            self._journal(oel.VENUE_GUARD, event="poll_crashed",
                          reason=f"{type(exc).__name__}: {str(exc)[:160]}")
            return
        if self.last_poll.failed:
            self._journal(oel.VENUE_GUARD, event="poll_failed",
                          reason=self.last_poll.failed)

    def _adopt_unknown(self, cid: str, p: dict, found: dict) -> None:
        oid = str(found.get("order_id"))
        status = str(found.get("status") or "UNKNOWN")
        if status in TERMINAL_UNFILLED and not float(found.get("filled_quantity") or 0.0):
            # The venue accepted it and has already ENDED it unfilled: there
            # is nothing to hold and nothing to enter into the lifecycle.
            # F16 / CL-808 (b): "no fill" is the ORDER RECORD's word; it is
            # proven only when the venue's trade ledger agrees (found by the
            # CL-808 gate's lost-submit worlds, the same defect on this path).
            if p.get("contradicted"):
                return                    # already ERROR, waiting on a person
            executions = self._ledger_executions(oid, found)
            if executions is None:
                return                    # unanswered: the next reconcile asks again
            if executions == NO_LEDGER or float(executions) > 0:
                p["contradicted"] = True
                self.reconciliation_required = True
                self.lifecycle.mark_error(
                    f"lost submit {cid}: venue order {oid} reads {status} with 0 "
                    + ("filled and the venue adapter has no trade-ledger read to "
                       "corroborate it" if executions == NO_LEDGER else
                       f"filled, the venue's trade ledger holds {float(executions)} "
                       "executed for it - two venue records disagree")
                    + "; the position is unknown (F16 / CL-808) - reconcile before trading")
                return
            self._close_pending(cid, p, oel.RESOLVED_ABSENT,
                                f"venue order {oid} found by client id, ended "
                                f"{status} with no fill (trade ledger: no execution)",
                                venue_order_id=oid)
            return
        if self.order_book.get(oid) is None:
            self.order_book.upsert(LiveOrder(
                order_id=oid, symbol=p["symbol"], venue=str(found.get("broker") or ""),
                side="BUY", quantity=self.quantity,
                status=str(found.get("status") or "UNKNOWN"),
                submitted_ts=str(found.get("open_time") or "")))
        if self.lifecycle.position.is_flat:
            self.lifecycle.on_entry_submitted(oid)
        sync = getattr(self.adapter, "sync_order", None)
        if is_answer(found):
            # CL-226 (2026-10-14): the lookup's own answer IS the venue's
            # state of this order; reading it again spent the call counter
            # (measured: the refused call on the lost profile was this read)
            # and, inside the consistency window, answered PENDING_LOOKUP.
            self.sync_order_into_lifecycle(
                {"order_id": oid, "status": found, "fills": []})
        elif sync is not None:
            try:
                synced = sync(oid)
                # CL-226: a non-answer is not booked; the in-flight poll
                # asks again next tick.
                if is_answer((synced or {}).get("status")):
                    self.sync_order_into_lifecycle(synced)
            except Exception as exc:  # noqa: BLE001 — the next poll retries
                self.journal_error = f"adopt sync {oid}: {str(exc)[:120]}"
        self._close_pending(cid, p, oel.RESOLVED_ADOPTED,
                            f"adopted venue order {oid} found by client id",
                            venue_order_id=oid)

    def _close_pending(self, cid, p, kind, resolution, **extra) -> None:
        self._journal(kind, client_order_id=cid, tag=p.get("tag"),
                      decision_id=p.get("decision_id"), symbol=p.get("symbol"),
                      reason=resolution, **extra)
        aid = p.get("action_id")
        if aid and any(a.action_id == aid for a in self.ambiguity.open_actions):
            self.ambiguity.resolve(aid, resolution=resolution,
                                   resolved_at=str(self._now() or "lookup"))
        self.pending_unknown.pop(cid, None)

    def _release_gate_if_answered(self) -> None:
        if (not self.pending_unknown and not self.ambiguity.blocking
                and not self.quarantined
                and not getattr(self, "_restart_reconcile_due", False)):
            self.reconciliation_required = False

    def _resolve_open_ambiguities(self, reason: str) -> None:
        for a in list(self.ambiguity.open_actions):
            self.ambiguity.resolve(a.action_id, resolution=reason,
                                   resolved_at=str(self._now() or "reconcile"))
        self._restart_reconcile_due = False

    def _apply_repairs(self, repairs) -> list:
        """Move the PICTURE toward the venue (CL-71). Never sends an order."""
        applied = []
        pos = self.lifecycle.position
        venue_qty = {str(p.get("symbol")): float(p.get("quantity", 0.0))
                     for p in getattr(self, "_last_venue_positions", [])}
        for r in repairs:
            done = False
            if r.action == ADOPT_POSITION and pos.is_flat:
                pos.symbol = r.identity
                pos.set_state("OPEN")
                pos.quantity = venue_qty.get(r.identity, 0.0)
                pos.entry_price = None
                pos.metadata["adopted_from_venue"] = r.detail
                done = True
            elif r.action == TAKE_VENUE_QTY and pos.state == "OPEN":
                pos.metadata["qty_repaired_from"] = pos.quantity
                pos.quantity = venue_qty.get(r.identity, pos.quantity)
                pos.metadata["adopted_from_venue"] = r.detail
                done = True
            elif r.action == DROP_LOCAL_POSITION and pos.state == "OPEN":
                pos.metadata["dropped_local_qty"] = pos.quantity
                pos.set_state("FLAT")
                pos.quantity = 0.0
                pos.entry_order_id = None
                done = True
            elif r.action == LOOK_UP_ORDER:
                sync = getattr(self.adapter, "sync_order", None)
                if sync is not None:
                    try:
                        synced = sync(r.identity)
                        # CL-226 (2026-10-14): a non-answer (PENDING_LOOKUP,
                        # the venue's consistency window) repairs nothing.
                        # HEAD's Kraken sync raised KeyError on it; once that
                        # is fixed it would be written into the book and
                        # recorded APPLIED, so the guard lands with the fix.
                        if is_answer((synced or {}).get("status")):
                            self.sync_order_into_lifecycle(synced)
                            done = True
                    except Exception:  # noqa: BLE001 — stays quarantined
                        done = False
            self._journal(oel.QUARANTINE, action=r.action, identity=r.identity,
                          reason=r.detail, applied=done)
            if done:
                applied.append(r)
        return applied

    def _book_error(self):
        pos = self.lifecycle.position
        if pos.metadata.get("adopted_from_venue"):
            return None                 # its entry is the venue's, not ours
        o = self.order_book.get(pos.entry_order_id) if pos.entry_order_id else None
        if o is not None and not isinstance(o, dict):
            o = vars(o)
        return book_invariant(lifecycle_state=pos.state, lifecycle_qty=pos.quantity,
                              entry_order=o)

    def _probe_adapter(self) -> bool:
        """The breaker's half-open probe: one public call. Success closes it."""
        try:
            self.adapter.connect()
        except Exception as exc:  # noqa: BLE001
            self._unhealthy_ticks = 0
            self._journal(oel.VENUE_GUARD, event="probe_failed", reason=str(exc)[:160])
            self._classify_outage(public_ok=False)
            return False
        if self._classify_outage(public_ok=True) in HOLDS_FOR_RECONCILE:
            # The venue answers and says it is not online: the breaker stays
            # open, and the THEIRS hold waits for a reconcile that agrees.
            self._unhealthy_ticks = 0
            return False
        if hasattr(self.adapter, "is_healthy"):
            setattr(self.adapter, "is_healthy", True)
        if hasattr(self.adapter, "last_error"):
            setattr(self.adapter, "last_error", None)
        self._unhealthy_ticks = 0
        self._journal(oel.VENUE_GUARD, event="probe_ok")
        return True

    def _classify_outage(self, *, public_ok: bool) -> str:
        """F268 / CL-809 (d), CL-175: the caller `classify_outage` never had.
        Reads the venue's status (when it answers) and the neutral probe (when
        one is wired), journals the class when it changes, and after a THEIRS
        outage holds the bot for a reconcile: the venue cancels every order when
        its engine returns from downtime (Kraken SystemStatus, A), so our order
        picture is stale until a reconcile agrees. Sends no order."""
        status = None
        status_of = getattr(self.adapter, "system_status", None)
        if public_ok and status_of is not None:
            try:
                status = (status_of() or {}).get("status")
            except Exception:  # noqa: BLE001 - an unread status is not "online"
                status = None
        neutral_ok = None
        if not public_ok and self.neutral_probe is not None:
            try:
                neutral_ok = bool(self.neutral_probe())
            except Exception:  # noqa: BLE001 - a probe that raised did not answer
                neutral_ok = None
        cls = classify_outage(public_ok=public_ok, private_ok=None,
                              status=status, neutral_ok=neutral_ok)
        if cls != self.last_outage_class:
            self._journal(oel.VENUE_GUARD, event="outage", side=cls, mode=status,
                          neutral_ok=neutral_ok, public_ok=public_ok)
            self.last_outage_class = cls
        if cls in HOLDS_FOR_RECONCILE:
            self.outage_hold = (f"outage classified {cls} (venue mode {status!r}): "
                                "the venue cancels orders when its engine returns, "
                                "so the order picture waits for a reconcile that agrees")
            self.reconciliation_required = True
        return cls

    def _cash_sides(self) -> dict:
        """F268 / CL-809 (b): the venue's cash in ONE quote currency and the
        ledger's, as reconcile keywords; the reason when a side is unobserved."""
        led = self.cash_ledger
        fn = getattr(self.adapter, "get_cash", None)
        venue_cash, currency, why = None, None, None
        if not callable(fn):
            why = "the adapter reads no cash"
        else:
            try:
                cash = fn() or {}
            except Exception as exc:  # noqa: BLE001 - an unread side is unobserved
                cash, why = {}, f"cash read failed: {type(exc).__name__}: {exc}"[:200]
            if why is None:
                if len(cash) == 1:
                    currency, venue_cash = next(iter(cash.items()))
                    venue_cash = float(venue_cash)
                else:
                    why = (f"{len(cash)} quote currencies answered; the ledger "
                           "tracks one")
        ledger_cash = led.ledger_cash()
        if ledger_cash is not None and currency is not None and led.currency != currency:
            ledger_cash, why = None, f"ledger in {led.currency}, venue in {currency}"
        return {"venue_cash": venue_cash, "currency": currency, "why": why,
                "kw": {"venue_cash": venue_cash, "ledger_cash": ledger_cash,
                       "cash_tolerance": led.tolerance()}}

    def _settle_cash_ledger(self, cash_kw: dict, *, repaired, agrees: bool) -> dict:
        """After the verdicts: a repair moved the picture without a priced
        fill, so the ledger cannot follow it; at a quiet, agreed moment an
        unseeded or unpriced ledger takes the venue's figure. Never over a
        PRICED figure: a mismatch persists."""
        led = self.cash_ledger
        if repaired:
            led.mark_unpriced("the picture was repaired toward the venue "
                              f"({len(repaired)} repair(s)) without a priced fill")
        seed = None
        quiet = (agrees and not self.pending_unknown
                 and not self.order_book.open_orders()
                 and self.lifecycle.position.state not in ("ENTRY_SUBMITTED",
                                                           "EXIT_SUBMITTED"))
        if led.wants_seed and quiet and cash_kw["venue_cash"] is not None:
            seed = led.seed(cash_kw["venue_cash"], currency=cash_kw["currency"])
        return dict(led.summary(), venue_cash=cash_kw["venue_cash"],
                    unobserved_why=cash_kw["why"], seed=seed)

    def _venue_mode_blocks(self, order_request: dict):
        """None when the venue's mode permits this order; else the reason.
        Also measures our clock against the venue's where both exist."""
        if self.clock is not None and hasattr(self.adapter, "server_time"):
            try:
                self.clock_check.observe(self.adapter.server_time(), self._now())
            except Exception:  # noqa: BLE001 — unmeasured, so unverified
                self.clock_check.observe(None, None)
        status_of = getattr(self.adapter, "system_status", None)
        if status_of is None:
            return None
        try:
            status = (status_of() or {}).get("status")
        except Exception as exc:  # noqa: BLE001
            status = None
            self._journal(oel.VENUE_GUARD, event="mode_unreadable", reason=str(exc)[:160])
        permitted, reason = mode_permits(status, order_request.get("order_type", "MKT"))
        if status != self.last_venue_mode:
            self._journal(oel.VENUE_GUARD, event="mode", mode=status, reason=reason)
            self.last_venue_mode = status
        return None if permitted else reason

    def venue_heartbeat(self) -> None:
        """The dead-man's switch (CL-73): re-armed every answered tick while
        an entry rests, disarmed once when none does. Never in validate-only
        mode (no order rests there), and a failed call latches nothing."""
        send = getattr(self.adapter, "cancel_all_orders_after", None)
        if send is None or self.validate_only:
            return
        # F28 / CL-1085 (R-CL1085-1 B2; exit_plan.deadman_timeout, R-CL809-1): the switch is
        # never armed while a protective stop rests, since Kraken's switch cancels "*all*
        # client orders" (K1) and would remove the stop at the worst moment.
        opens = self.order_book.open_orders()
        stop_resting = any(live_stops.is_protective(o) for o in opens)
        resting = (any(not live_stops.is_protective(o) for o in opens)
                   or bool(self.pending_unknown))
        timeout = exit_plan.deadman_timeout(entry_resting=resting, stop_resting=stop_resting,
                                            armed=self.dead_man.armed,
                                            timeout_s=self.dead_man.timeout_s)
        if timeout is None:
            return
        try:
            send(timeout)
            self.dead_man.sent(timeout)
            self._journal(oel.VENUE_GUARD, event="deadman", timeout_s=timeout)
        except Exception as exc:  # noqa: BLE001
            self._journal(oel.VENUE_GUARD, event="deadman_failed",
                          reason=str(exc)[:160])

    def halt_and_cancel(self, reason: str) -> list:
        """The kill switch's other half (triangle candidate, CL-64): stopping
        new orders leaves a WORKING order working. Cancel every one, through
        the same honest path the tradeability response uses."""
        done = []
        for sym in sorted({(o["symbol"] if isinstance(o, dict) else o.symbol)
                           for o in self.order_book.open_orders()}):
            done.extend(self.cancel_orders_for_suspended(sym, f"halt:{reason}"))
        return done

    def _realised_daily_pnl_quote(self) -> float:
        """Realised P&L for the day, in quote currency.

        GAP 3, wired 2026-08-13. This was hard-coded `0.0`, so
        `LiveRiskManager`'s daily-loss limb could never fire in production —
        the one loss control Apex had was fed a constant.

        **This is wiring, not mechanism**, and the units question it exposes
        is settled elsewhere: `max_daily_loss_quote` is a flat quote amount
        while C6-2's threshold is a FRACTION, so the two are not comparable
        quantities. Ruled 2026-08-13: `PauseLedger` owns the fractional
        threshold and the latch; this stays a per-order quote backstop, now
        fed a real number. Different granularity, both fail closed, neither
        overrides the other.
        """
        return float(self.lifecycle.position.metadata.get(
            "realised_pnl_quote", 0.0) or 0.0)

    def _adapter_is_unhealthy(self) -> bool:
        if hasattr(self.adapter, "is_healthy"):
            return not bool(getattr(self.adapter, "is_healthy"))
        return False

    def _adapter_last_error(self) -> str:
        if hasattr(self.adapter, "last_error"):
            return str(getattr(self.adapter, "last_error"))
        return "ADAPTER_UNHEALTHY"

    def _mark_adapter_unhealthy(self, reason: str) -> None:
        if hasattr(self.adapter, "is_healthy"):
            setattr(self.adapter, "is_healthy", False)
        if hasattr(self.adapter, "last_error"):
            setattr(self.adapter, "last_error", reason)
    def _dust_floor(self, status: dict) -> float | None:
        """The venue's minimum order size for this order's symbol (L23,
        CL-121), or None when the adapter cannot say — recorded by the
        lifecycle as UNKNOWN, never read as zero."""
        fn = getattr(self.adapter, "dust_floor", None)
        if not callable(fn):
            return None
        symbol = status.get("symbol") or self.lifecycle.position.symbol
        try:
            v = fn(symbol)
        except Exception:  # noqa: BLE001 - an unanswered read is UNKNOWN
            return None
        return float(v) if v is not None else None

    def _ledger_executions(self, order_id: str, status: dict):
        """F16 / CL-808 (b): the quantity the venue's TRADE LEDGER holds for
        this order, through the adapter's `fill_executions(order_id)` ->
        (rows, outcome) (`live_ibkr_adapter`, `live_kraken_adapter`). None when
        the read was not answered; NO_LEDGER when the adapter has no such
        read. A row whose quantity cannot be read still counts as an
        execution: its presence alone contradicts "nothing filled"."""
        fn = getattr(self.adapter, "fill_executions", None)
        if not callable(fn):
            return NO_LEDGER
        since = status.get("open_time")
        try:
            try:
                rows, outcome = fn(order_id, since=float(since)) if since is not None \
                    else fn(order_id)
            except TypeError:                     # an adapter without `since`
                rows, outcome = fn(order_id)
        except Exception:  # noqa: BLE001 - an unanswered read is not "none"
            return None
        if outcome != "found":
            return None
        total = 0.0
        for r in rows or []:
            q = None
            for k in ("quantity", "vol", "size"):
                try:
                    q = float(r.get(k))
                    break
                except (TypeError, ValueError):
                    continue
            total += q if q and q > 0 else 1e-12
        return total

    def _hold_on_overfill(self, order_id, path: str, requested_quantity: float,
                          filled_quantity: float) -> dict | None:
        """F26 / CL-810 (f), research/R-CL810-order-race-residue.md 1.3 and
        3.4: a fill ABOVE the request (`partial_position.FillState.OVERFILLED`,
        "a venue fault, not a partial position") was booked at the venue's
        quantity and forgotten: no event, no journal kind, no gate, while every
        size the risk path computed was computed on the request.

        The venue's executed quantity stays BOOKED (it is the venue's truth;
        booking less is CL-180's stated harm). This journals the anomaly,
        keeps it on the position's metadata for a person to read, and holds the
        entry gate, so no new order is sent until a reconcile finds the book
        and the venue agree. It sends no order and moves no money.

        `FILL_TOLERANCE` (1e-9, relative) against Kraken's 8 lot decimals:
        both quantities are the venue's own (`vol`, `vol_exec`) on one grid,
        so a benign rounding cannot read OVERFILLED, and one lot (1e-8) above
        the request is caught at any size above 10 units."""
        if requested_quantity <= 0:
            return None
        verdict = assess_fill(str(order_id), requested_quantity, filled_quantity)
        if verdict.state is not FillState.OVERFILLED:
            return None
        anomaly = {"kind": "OVERFILLED", "order_id": str(order_id), "path": path,
                   "requested": float(requested_quantity),
                   "executed": float(filled_quantity)}
        self.lifecycle.position.metadata["fill_anomaly"] = dict(anomaly)
        self.reconciliation_required = True
        self._journal(oel.VENUE_GUARD, event="fill_overfilled",
                      venue_order_id=str(order_id), path=path,
                      requested=float(requested_quantity),
                      executed=float(filled_quantity),
                      reason=verdict.summary()[:200])
        return anomaly

    def sync_order_into_lifecycle(self, synced_order: dict) -> dict:
        order_id = synced_order["order_id"]
        status = synced_order["status"]
        fills = synced_order.get("fills", [])

        self.order_book.apply_order_status(synced_order)

        # F28 / CL-1085: an answer about OUR protective stop moves the stop's own state (and, on
        # its fill, closes the position); it is never read as an entry or an exit.
        stop_answer = self._sync_protective_stop(order_id, status)
        if stop_answer is not None:
            return stop_answer

        broker_status = status.get("status")
        filled_quantity = float(status.get("filled_quantity", 0.0) or 0.0)
        requested_quantity = float(status.get("requested_quantity", 0.0) or 0.0)
        avg_fill_price = float(status.get("avg_fill_price", 0.0) or 0.0)

        # `L12 CR-FORWARD-EXPOSURE` (2026-10-07, CL-63 / addendum 447 F1): an
        # entry the venue ended unfilled used to fall through to
        # NO_LIFECYCLE_CHANGE below and sit in ENTRY_SUBMITTED forever. Only
        # the entry IN FLIGHT is ended here; the lifecycle confirms on a
        # second identical poll, branches on the filled quantity, and halts
        # after repeated unfilled entries (`live_lifecycle.on_entry_ended`).
        position = self.lifecycle.position
        if (broker_status in TERMINAL_UNFILLED
                and position.state == "ENTRY_SUBMITTED"
                and position.entry_order_id == order_id):
            # L23 (CL-121, 2026-10-07): a cancel WITH executions carries its
            # average price and the venue's minimum, so the lifecycle can
            # adopt what filled (`on_entry_short`) instead of latching ERROR.
            short = filled_quantity > 0
            # F16 / CL-808 (b): on the read that would confirm FLAT, ask the
            # venue's trade ledger for this order (an independent record).
            kw = {}
            if not short and self.lifecycle.would_confirm(
                    order_id, broker_status, filled_quantity):
                kw["executions"] = self._ledger_executions(order_id, status)
            ended = self.lifecycle.on_entry_ended(
                order_id, broker_status, filled_quantity,
                avg_fill_price if short else None,
                dust_floor=self._dust_floor(status) if short else None,
                entry_ts=status.get("close_time") or status.get("open_time"),
                **kw)
            if ended == ENDED_ERROR:
                self.reconciliation_required = True
            self._journal_fill(order_id, "ENTRY", status, filled_quantity,
                               avg_fill_price if short else None)
            return {
                "status": f"ENTRY_ENDED_{ended}",
                "reason": f"broker_status={broker_status}, "
                          f"filled_quantity={filled_quantity}",
                "lifecycle_state": position.state,
            }

        # L23 (CL-121, 2026-10-07): a terminal read of the order this OPEN
        # position was entered from, DISAGREEING with what is held. Executed
        # volume only grows, so lower is a lagged read and higher is the
        # newer truth (`live_lifecycle.on_entry_reread`). Before this, a
        # stale read reporting an applied full fill short latched ERROR over
        # a correct position (found by the F28 gate's STALE_POLL worlds).
        if (position.state == "OPEN" and position.entry_order_id == order_id
                and (broker_status == "FILLED"
                     or broker_status in TERMINAL_UNFILLED)
                and filled_quantity > 0
                and (abs(filled_quantity - float(position.quantity or 0.0)) > 1e-12
                     # an EQUAL re-read of an adopted short entry is still
                     # short of its request, and would fall to the refusal
                     or (requested_quantity > 0 and filled_quantity
                         < requested_quantity * (1 - _FILL_TOLERANCE)))):
            if (str(order_id), "ENTRY") in self._fills_journaled:
                # F268 / CL-809 (b): the quantity booked once has moved; the
                # journal books a fill once, so the cash figure cannot follow.
                self.cash_ledger.mark_unpriced(
                    f"entry {order_id} re-read after its fill was booked "
                    f"({filled_quantity}): the booked cash no longer matches it")
            reread = self.lifecycle.on_entry_reread(
                order_id, filled_quantity, avg_fill_price)
            if requested_quantity > 0:
                self._hold_on_overfill(order_id, "ENTRY", requested_quantity,
                                       filled_quantity)
            return {
                "status": ("ENTRY_REREAD_RAISED"
                           if reread == "REREAD_RAISED" else "NO_LIFECYCLE_CHANGE"),
                "reason": (f"entry_reread: venue reports {filled_quantity}, "
                           f"held {position.quantity} ({reread})"),
                "lifecycle_state": position.state,
            }

        if broker_status != "FILLED":
            return {
                "status": "NO_LIFECYCLE_CHANGE",
                "reason": f"broker_status={broker_status}",
                "lifecycle_state": self.lifecycle.position.state,
            }

        if requested_quantity <= 0:
            self.lifecycle.mark_error("invalid_requested_quantity_from_broker_sync")
            return {
                "status": "LIFECYCLE_ERROR",
                "reason": "invalid_requested_quantity",
                "lifecycle_state": self.lifecycle.position.state,
            }

        # L23 (CL-121): "short" is `partial_position.assess_fill`'s PARTIAL —
        # the ONE judgement of a partial fill (B3-3), whose FILL_TOLERANCE
        # makes a rounding shortfall COMPLETE rather than a latch. Before this
        # the bare `filled < requested` here disagreed with it.
        if assess_fill(order_id, requested_quantity, filled_quantity).is_partial:
            # L23 CR-LIVE-PATH-RESIDUE (CL-121, 2026-10-07). A FILLED report
            # below the request is the venue's SHORT end (Kraken: a market
            # buy past its spend limit "will be partially filled, and any
            # remaining quantity will be canceled"; whether it reads closed
            # or canceled is undocumented), so the entry in flight goes to
            # the SAME transition a cancel-with-executions does. A re-read of
            # the order an OPEN position came from was answered above. Any
            # other short report keeps the original refusal, unchanged: it
            # cannot arise while LiveBot submits no exit (447's OCO).
            if (position.state == "ENTRY_SUBMITTED"
                    and position.entry_order_id == order_id
                    and filled_quantity > 0):
                ended = self.lifecycle.on_entry_short(
                    order_id, "FILLED", filled_quantity, avg_fill_price,
                    requested_quantity=requested_quantity,
                    dust_floor=self._dust_floor(status),
                    entry_ts=status.get("close_time") or status.get("open_time"))
                self._journal_fill(order_id, "ENTRY", status, filled_quantity,
                                   avg_fill_price)
                # F28 / CL-1085: an adopted short entry is a held position: it gets its stop.
                self._place_protective_stop()
                return {
                    "status": f"ENTRY_SHORT_{ended}",
                    "reason": f"FILLED {filled_quantity} of {requested_quantity}",
                    "lifecycle_state": position.state,
                }
            # [Dated note, 2026-10-07, L23: reached now only by a short report
            # for an order that is not the entry in flight. An ERROR already
            # standing keeps ITS reason — before this, a re-read overwrote a
            # named DUST with this generic one (found by the F28 gate).]
            if position.state == "ERROR":
                return {
                    "status": "NO_LIFECYCLE_CHANGE",
                    "reason": f"state=ERROR ({position.last_error})",
                    "lifecycle_state": position.state,
                }
            self.lifecycle.mark_error("partial_fill_not_supported_yet")
            return {
                "status": "LIFECYCLE_ERROR",
                "reason": "partial_fill_not_supported_yet",
                "lifecycle_state": self.lifecycle.position.state,
            }

        if avg_fill_price <= 0:
            self.lifecycle.mark_error("invalid_avg_fill_price_from_broker_sync")
            return {
                "status": "LIFECYCLE_ERROR",
                "reason": "invalid_avg_fill_price",
                "lifecycle_state": self.lifecycle.position.state,
            }

        if self.lifecycle.position.state == "ENTRY_SUBMITTED":
            if self.lifecycle.position.entry_order_id != order_id:
                return {
                    "status": "NO_LIFECYCLE_CHANGE",
                    "reason": "filled_order_is_not_current_entry_order",
                    "lifecycle_state": self.lifecycle.position.state,
                }

            self.lifecycle.on_entry_filled(
                quantity=filled_quantity,
                entry_price=avg_fill_price,
                entry_ts=status.get("close_time") or status.get("open_time"),
                **self._stop_plan_exit_terms(),
            )
            self._journal_fill(order_id, "ENTRY", status, filled_quantity,
                               avg_fill_price)
            # F28 / CL-1085 (E3, R-CL809-1): BOOK the protective stop, then SEND it.
            self._place_protective_stop()
            overfilled = self._hold_on_overfill(order_id, "ENTRY", requested_quantity,
                                                filled_quantity)

            return {
                "status": "ENTRY_FILL_APPLIED",
                "order_id": order_id,
                "lifecycle_state": self.lifecycle.position.state,
                **({"fill_anomaly": overfilled} if overfilled else {}),
            }

        if self.lifecycle.position.state == "EXIT_SUBMITTED":
            if self.lifecycle.position.exit_order_id != order_id:
                return {
                    "status": "NO_LIFECYCLE_CHANGE",
                    "reason": "filled_order_is_not_current_exit_order",
                    "lifecycle_state": self.lifecycle.position.state,
                }

            self.lifecycle.on_exit_filled()
            self._journal_fill(order_id, "EXIT", status, filled_quantity,
                               avg_fill_price)
            self._hold_on_overfill(order_id, "EXIT", requested_quantity, filled_quantity)

            return {
                "status": "EXIT_FILL_APPLIED",
                "order_id": order_id,
                "lifecycle_state": self.lifecycle.position.state,
            }

        return {
            "status": "NO_LIFECYCLE_CHANGE",
            "reason": f"state={self.lifecycle.position.state}",
            "lifecycle_state": self.lifecycle.position.state,
        }
    
    # ---- F28 / CL-1085: the live stop, wired (R-CL1085-1, ledger addendum 1911) ----------
    # E3 (R-CL809-1) as `exit_plan` decides it, per tick, through this bot's own journal and
    # adapter: BOOK then SEND the protective stop after an entry fill; read its state from the
    # VENUE by our client id after a restart (C2); spare it on every cancel-everything path
    # (B2, `tradeability.orders_to_cancel` and `venue_heartbeat`); a stop FILL closes the
    # position; the strategy's own exit CANCELS the stop, waits for the confirmation, then
    # SELLS. A stop the venue REFUSES halts the bot by name: a held position the bot cannot
    # protect is a person's to act on (`scripts/operator_flatten.py`), never retried blind.

    #: The stop's own states beyond `exit_plan`'s: in the middle of its send, or asked of the
    #: venue after a restart or a lost answer.
    STOP_SENDING, STOP_VERIFY, STOP_UNKNOWN, STOP_REFUSED = "SENDING", "VERIFY", "UNKNOWN", "REFUSED"

    def _stop_plan_exit_terms(self) -> dict:
        """The plan's distances for the lifecycle: the stop (so `stop_price` is the level the
        venue holds) and the strategy's own target and horizon (its own exit)."""
        plan = self.lifecycle.position.metadata.get("stop_plan")
        if not isinstance(plan, dict):
            return {}
        out = {"stop_bps": float(plan["stop_bps"])}
        try:
            if plan.get("target_bps") is not None and float(plan["target_bps"]) > 0:
                out["target_bps"] = float(plan["target_bps"])
            if plan.get("horizon_days") is not None and float(plan["horizon_days"]) > 0:
                out["max_hold_seconds"] = float(plan["horizon_days"]) * 86400.0
        except (TypeError, ValueError):
            pass
        return out

    def _stop_record(self) -> dict:
        stop = self.lifecycle.position.metadata.get("stop")
        if not isinstance(stop, dict):
            stop = {"state": exit_plan.NONE, "attempt": 0}
            self.lifecycle.position.metadata["stop"] = stop
        return stop

    def _stop_client_id(self, attempt: int) -> str:
        plan = self.lifecycle.position.metadata.get("stop_plan") or {}
        anchor = plan.get("entry_client_order_id") or self.lifecycle.position.entry_order_id
        return venue_client_order_id(f"STOP|{anchor}|{attempt}")

    def _place_protective_stop(self) -> dict | None:
        """E3: BOOK the protective stop, then SEND it. A no-op unless a live position under a
        stop plan holds no stop; called after every entry fill and on every tick."""
        pos = self.lifecycle.position
        plan = pos.metadata.get("stop_plan")
        if self.validate_only or not isinstance(plan, dict) or pos.state != "OPEN":
            return None
        if pos.metadata.get("exit_reason"):
            return None                 # an exit in progress cancelled it on purpose
        stop = self._stop_record()
        if stop.get("state") != exit_plan.NONE:
            return None
        if not (float(pos.quantity or 0.0) > 0 and float(pos.entry_price or 0.0) > 0):
            return None
        attempt = int(stop.get("attempt", 0)) + 1
        cid = self._stop_client_id(attempt)
        level = live_stops.stop_level(float(pos.entry_price), float(plan["stop_bps"]))
        symbol = str(plan.get("symbol") or pos.symbol)
        # the ruled order of acts, read from the planner rather than restated (BOOK, SEND)
        acts = [a.kind for a in exit_plan.plan_after_entry_fill(
            quantity=float(pos.quantity), stop_level=level, client_order_id=cid)]
        assert acts == [exit_plan.BOOK_STOP, exit_plan.SEND_STOP], acts
        req = live_stops.stop_order_request(
            asset_class=str(plan["asset_class"]), symbol=symbol, venue=str(plan["venue"]),
            quantity=float(pos.quantity), stop_price=level, client_order_id=cid)
        deadline = None
        if self.clock is not None:
            deadline = float(self.clock()) + sr.DEADLINE_SECONDS
            req["deadline_epoch"] = deadline
        stop.update({"state": self.STOP_SENDING, "attempt": attempt, "client_order_id": cid,
                     "level": level, "quantity": float(pos.quantity), "order_id": None,
                     "deadline": deadline, "empty": 0})
        # BOOK: our own record first, so the stop is never a FOREIGN order to the sync.
        self.order_book.upsert(LiveOrder(
            order_id=cid, symbol=symbol, venue=str(plan["venue"]), side="SELL",
            quantity=float(pos.quantity), status=self.STOP_SENDING,
            submitted_ts=str(self._now() or ""), role=live_stops.ROLE_PROTECTIVE))
        written = self._journal(oel.SUBMIT_INTENT, client_order_id=cid, symbol=symbol,
                                quantity=float(pos.quantity), deadline=deadline,
                                venue=str(plan["venue"]), path="STOP", side="SELL",
                                stop_price=level, trigger=req.get("trigger"),
                                sizing=plan.get("sizing"))
        if self.event_log is not None and not written:
            self.order_book.orders.pop(cid, None)
            stop["state"] = exit_plan.NONE
            return {"status": "FAIL_CLOSED", "symbol": symbol,
                    "reason": "the stop's intent could not be journaled; retried next tick"}
        # SEND
        sent_at = self._now()
        try:
            resp = self.adapter.submit_order(req)
        except Exception as exc:  # noqa: BLE001 - classified below, never swallowed
            refusal = refusal_of(exc)
            self.order_book.orders.pop(cid, None)
            if refusal.rejection_class is RejectionClass.TRANSIENT:
                stop["state"] = exit_plan.NONE          # nothing exists; next tick sends again
                self._journal(oel.SUBMIT_REFUSED, client_order_id=cid, symbol=symbol,
                              path="STOP", rejection_class=refusal.rejection_class.value,
                              codes=list(refusal.codes), reason=refusal.detail)
                return None
            if refusal.rejection_class is RejectionClass.PERMANENT:
                stop["state"] = self.STOP_REFUSED
                self.refusal_halt = (f"the venue REFUSED the protective stop {cid} "
                                     f"({list(refusal.codes)}): the position is held with no "
                                     "venue stop; an authorised person acts "
                                     "(scripts/operator_flatten.py), R-CL1085-1")
                self._journal(oel.SUBMIT_REFUSED, client_order_id=cid, symbol=symbol,
                              path="STOP", rejection_class=refusal.rejection_class.value,
                              codes=list(refusal.codes), reason=refusal.detail)
                return {"status": "STOP_REFUSED", "symbol": symbol, "reason": refusal.detail}
            stop["state"] = self.STOP_UNKNOWN           # it MAY exist: asked by client id
            self._journal(oel.SUBMIT_UNKNOWN, client_order_id=cid, symbol=symbol, path="STOP",
                          rejection_class=refusal.rejection_class.value, reason=refusal.detail)
            return {"status": "STOP_SUBMIT_UNKNOWN", "symbol": symbol, "client_order_id": cid}
        oid = str(resp.get("order_id"))
        self._journal(oel.SUBMIT_ACK, client_order_id=cid, symbol=symbol, path="STOP",
                      venue_order_id=oid, status=str(resp.get("status")),
                      **self._observe_round_trip(sent_at, LatencyPath.ENTRY))
        self._rekey_stop(cid, oid, "WORKING")
        stop.update({"state": exit_plan.RESTING, "order_id": oid})
        return None

    def _rekey_stop(self, cid: str, oid: str, status: str) -> None:
        """The booked stop under the venue's own order id, as the sync and the poll know it."""
        stop = self._stop_record()
        booked = self.order_book.orders.pop(cid, None)
        self.order_book.upsert(LiveOrder(
            order_id=oid, symbol=str((booked.symbol if isinstance(booked, LiveOrder) else None)
                                     or self.lifecycle.position.symbol),
            venue=str((self.lifecycle.position.metadata.get("stop_plan") or {}).get("venue", "")),
            side="SELL", quantity=float(stop.get("quantity") or 0.0), status=status,
            submitted_ts=str(self._now() or ""), role=live_stops.ROLE_PROTECTIVE))

    def _tend_protective_stop(self, market_event: dict) -> dict | None:
        """Every answered tick: a stop whose state is not known is asked of the VENUE by our
        client id (C2: the venue wins); a missing stop is placed. Returns a status only when the
        tick must stop here."""
        pos = self.lifecycle.position
        if self.validate_only or not isinstance(pos.metadata.get("stop_plan"), dict):
            return None
        if pos.state != "OPEN":
            return None
        stop = self._stop_record()
        if stop.get("state") in (self.STOP_VERIFY, self.STOP_UNKNOWN):
            finder = getattr(self.adapter, "find_order_by_client_id", None)
            cid = stop.get("client_order_id")
            if finder is None or not cid:
                self.reconciliation_required = True
                return {"status": "BLOCKED_BY_STOP_STATE", "symbol": pos.symbol,
                        "reason": "the stop's state cannot be asked of the venue (no client-id "
                                  "lookup): reconcile before trading (R-CL1085-1 C2)"}
            try:
                found = finder(cid)
            except Exception as exc:  # noqa: BLE001 - could not ask is not absent
                return {"status": "BLOCKED_BY_STOP_STATE", "symbol": pos.symbol,
                        "reason": f"the venue could not be asked for stop {cid}: "
                                  f"{type(exc).__name__}: {str(exc)[:120]}"}
            if found is None:
                stop["empty"] = int(stop.get("empty", 0)) + 1
                res = sr.resolve(found=None, lookup_failed=False, empty_lookups=stop["empty"],
                                 now=self._now(), deadline=stop.get("deadline"),
                                 clock_verified=self.clock_check.verified)
                if res.verdict != sr.ABSENT and stop.get("state") == self.STOP_UNKNOWN:
                    return {"status": "BLOCKED_BY_STOP_STATE", "symbol": pos.symbol,
                            "reason": f"stop {cid} not yet found by client id: {res.basis}"}
                # the venue holds no stop of ours: the position is bare, so it is placed again
                self._journal(oel.RESOLVED_ABSENT, client_order_id=cid, symbol=pos.symbol,
                              path="STOP", reason="the venue holds no such stop (C2): placed again")
                old = stop.get("order_id")
                if old:
                    self.order_book.orders.pop(str(old), None)
                stop.update({"state": exit_plan.NONE, "order_id": None, "empty": 0})
            else:
                oid = str(found.get("order_id"))
                if stop.get("order_id") and str(stop["order_id"]) != oid:
                    self.order_book.orders.pop(str(stop["order_id"]), None)
                if self.order_book.get(oid) is None:
                    self._rekey_stop(cid, oid, str(found.get("status") or "UNKNOWN"))
                stop.update({"order_id": oid, "state": exit_plan.RESTING, "empty": 0})
                self._journal(oel.RESOLVED_ADOPTED, client_order_id=cid, symbol=pos.symbol,
                              path="STOP", venue_order_id=oid,
                              reason=f"the venue's record of our stop (C2): {found.get('status')}")
                answer = self._sync_protective_stop(oid, found)
                if answer is not None and answer.get("status") == "STOP_FILL_APPLIED":
                    return answer
        if stop.get("state") == exit_plan.NONE:
            return self._place_protective_stop()
        return None

    def _sync_protective_stop(self, order_id: str, status: dict) -> dict | None:
        """The venue's answer about OUR stop. None when the order is not our stop."""
        pos = self.lifecycle.position
        stop = pos.metadata.get("stop")
        if not isinstance(stop, dict) or str(stop.get("order_id")) != str(order_id):
            return None
        broker_status = str((status or {}).get("status") or "")
        filled = float((status or {}).get("filled_quantity", 0.0) or 0.0)
        if broker_status in ("FILLED", "CLOSED") or (broker_status in TERMINAL_UNFILLED
                                                     and filled > 0):
            # the venue's stop closed the position (E3's protection did its job)
            stop["state"] = exit_plan.FILLED
            if pos.state == "OPEN":
                pos.exit_order_id = str(order_id)
                pos.set_state("EXIT_SUBMITTED")
            if pos.state == "EXIT_SUBMITTED" and str(pos.exit_order_id) == str(order_id):
                self.lifecycle.on_exit_filled()
            self._journal_fill(order_id, "STOP", status, filled,
                               float((status or {}).get("avg_fill_price", 0.0) or 0.0))
            pos.metadata.pop("exit_reason", None)
            return {"status": "STOP_FILL_APPLIED", "order_id": order_id,
                    "lifecycle_state": pos.state}
        if broker_status in TERMINAL_UNFILLED:
            if stop.get("state") == exit_plan.CANCEL_SENT:
                stop["state"] = exit_plan.CANCEL_CONFIRMED       # E3: now the sell may go
                why = "our cancel confirmed by the venue"
            else:
                stop["state"] = exit_plan.NONE                   # removed by someone else
                why = "removed at the venue by something other than this bot: placed again"
            self.order_book.orders.pop(str(order_id), None)
            self._journal(oel.CANCEL_RESULT, venue_order_id=order_id, path="STOP",
                          outcome=broker_status, reason=why)
            return {"status": "STOP_ENDED", "order_id": order_id, "stop_state": stop["state"]}
        if broker_status and stop.get("state") not in (exit_plan.CANCEL_SENT,):
            stop["state"] = exit_plan.RESTING
        return {"status": "STOP_RESTING", "order_id": order_id, "stop_state": stop.get("state")}

    def _strategy_exit_step(self, market_event: dict) -> dict | None:
        """The strategy's OWN exit (its target or its horizon; the stop is the venue's), as E3
        sequences it: CANCEL the stop, wait for the venue's CONFIRMATION, then SELL. One step per
        tick, never a sell over a resting stop (Kraken K7: a sell over it is refused)."""
        pos = self.lifecycle.position
        if self.validate_only or pos.state != "OPEN":
            return None
        if not isinstance(pos.metadata.get("stop_plan"), dict):
            return None
        if self.refusal_halt or self.reconciliation_required:
            return None
        price = next((market_event.get(k) for k in ("last", "close", "price")
                      if market_event.get(k)), None)
        reason = pos.metadata.get("exit_reason")
        if not reason:
            if not price:
                return None
            now = self._epoch(market_event.get("ts"))
            verdict = self.lifecycle.evaluate_exit(float(price), now_ts=now)
            if not verdict or verdict.get("reason") == "STOP_LOSS":
                return None                 # the stop is the venue's; it is never sold here
            reason = str(verdict["reason"])
            pos.metadata["exit_reason"] = reason
            self._journal(oel.DECISION, ts_origin=market_event.get("ts"),
                          event="strategy_exit", symbol=pos.symbol, reason=reason)
        stop = self._stop_record()
        state = stop.get("state")
        if state in (self.STOP_SENDING, self.STOP_VERIFY, self.STOP_UNKNOWN):
            return {"status": "EXIT_WAITS_ON_STOP_STATE", "symbol": pos.symbol,
                    "reason": f"the stop's state is {state}: no cancel or sell until it is known"}
        if state == self.STOP_REFUSED:
            state = exit_plan.NONE
        acts = exit_plan.plan_strategy_exit(stop_state=state, quantity=float(pos.quantity or 0),
                                            stop_client_order_id=str(stop.get("order_id") or ""))
        if not acts:
            return {"status": "EXIT_WAITS_ON_CANCEL", "symbol": pos.symbol,
                    "reason": f"stop {stop.get('order_id')} cancel sent, not yet confirmed"}
        act = acts[0]
        if act.kind == exit_plan.CANCEL_STOP:
            oid = str(stop.get("order_id"))
            self._journal(oel.CANCEL_REQUEST, venue_order_id=oid, symbol=pos.symbol,
                          path="STOP", reason=f"strategy exit {reason}: cancel, confirm, sell")
            try:
                self.adapter.cancel_order(oid)
            except Exception as exc:  # noqa: BLE001 - the stop may have filled first
                self._journal(oel.CANCEL_RESULT, venue_order_id=oid, path="STOP",
                              outcome="REFUSED", reason=str(exc)[:160])
                stop["state"] = self.STOP_VERIFY            # ask the venue what it holds
                return {"status": "STOP_CANCEL_REFUSED", "symbol": pos.symbol,
                        "reason": str(exc)[:160]}
            stop["state"] = exit_plan.CANCEL_SENT
            return {"status": "STOP_CANCEL_SENT", "symbol": pos.symbol, "order_id": oid}
        return self._submit_exit_sell(act.quantity, reason, market_event)

    def _submit_exit_sell(self, quantity: float, reason: str, market_event: dict) -> dict:
        """E3's SELL, after the stop's cancel is CONFIRMED. Journaled first; any outcome but an
        acknowledgement halts the bot by name, because a held position whose stop was cancelled
        and whose sell is unknown is a person's to resolve."""
        pos = self.lifecycle.position
        plan = pos.metadata.get("stop_plan") or {}
        symbol, venue = str(plan.get("symbol") or pos.symbol), str(plan.get("venue") or "")
        session = order_session.resolve(symbol, venue, self._send_time(market_event))
        req = self.order_router.build_exit_order(symbol, venue, float(quantity), reason,
                                                 session=session)
        cid = venue_client_order_id(f"EXIT|{plan.get('entry_client_order_id')}|{reason}")
        req["client_order_id"] = cid
        deadline = None
        if self.clock is not None:
            deadline = float(self.clock()) + sr.DEADLINE_SECONDS
            req["deadline_epoch"] = deadline
        written = self._journal(oel.SUBMIT_INTENT, ts_origin=market_event.get("ts"),
                                client_order_id=cid, symbol=symbol, quantity=float(quantity),
                                deadline=deadline, venue=venue, path="EXIT", side="SELL",
                                reason=reason)
        if self.event_log is not None and not written:
            return {"status": "FAIL_CLOSED", "symbol": symbol,
                    "reason": "the exit's intent could not be journaled"}
        try:
            resp = self.adapter.submit_order(req)
        except Exception as exc:  # noqa: BLE001
            refusal = refusal_of(exc)
            self.refusal_halt = (f"the strategy exit sell {cid} was not acknowledged "
                                 f"({refusal.rejection_class.value}: {refusal.detail[:120]}); "
                                 "its stop is cancelled: an authorised person acts "
                                 "(scripts/operator_flatten.py), R-CL1085-1")
            self._journal(oel.SUBMIT_REFUSED, client_order_id=cid, symbol=symbol, path="EXIT",
                          rejection_class=refusal.rejection_class.value,
                          codes=list(refusal.codes), reason=refusal.detail)
            return {"status": "EXIT_SUBMIT_FAILED", "symbol": symbol, "reason": refusal.detail}
        oid = str(resp.get("order_id"))
        self._journal(oel.SUBMIT_ACK, client_order_id=cid, symbol=symbol, path="EXIT",
                      venue_order_id=oid, status=str(resp.get("status")))
        self.order_book.upsert(LiveOrder(order_id=oid, symbol=symbol, venue=venue, side="SELL",
                                         quantity=float(quantity),
                                         status=str(resp.get("status", "SUBMITTED")),
                                         submitted_ts=str(resp.get("submitted_ts", ""))))
        self.lifecycle.on_exit_submitted(oid)
        self._stop_record()["state"] = exit_plan.NONE
        return {"status": "EXIT_SUBMITTED", "symbol": symbol, "order_id": oid,
                "reason": reason, "lifecycle_state": pos.state}

    def snapshot_state(self) -> dict:
        position = self.lifecycle.position

        return {
            "lifecycle": {
                "symbol": position.symbol,
                "state": position.state,
                "entry_order_id": position.entry_order_id,
                "exit_order_id": position.exit_order_id,
                "quantity": position.quantity,
                "entry_price": position.entry_price,
                "entry_ts": position.entry_ts,
                "stop_price": position.stop_price,
                "target_price": position.target_price,
                "max_hold_seconds": position.max_hold_seconds,
                "last_error": position.last_error,
                "metadata": position.metadata,
            },
            "orders": self._snapshot_orders(),
            "execution_tokens": sorted(self.token_registry.consumed),
            # Family B1, 2026-08-13. Rides inside the snapshot the runner
            # already persists through `LiveStateStore` — an ambiguity
            # latch that dies with the process is worthless for the case
            # it exists for, and a bespoke store would be a second
            # persistence mechanism for one question.
            "ambiguity": self.ambiguity.snapshot(),
            # Family C6. A pause held only in memory is lifted by a crash.
            "capital_state": self.capital_state.snapshot(),
            "pause_ledger": self.pause_ledger.snapshot(),
            # F23 (CL-67): an order whose existence is unknown survives the
            # restart as unknown, with its lookup state.
            "pending_unknown": {k: dict(v) for k, v in self.pending_unknown.items()},
            "refusal_halt": self.refusal_halt,
        }


    def restore_state(self, state: dict) -> dict:
        if not state:
            return {
                "status": "RESTORE_BLOCKED",
                "reason": "empty_state",
            }

        lifecycle_state = state.get("lifecycle")
        if not lifecycle_state:
            return {
                "status": "RESTORE_BLOCKED",
                "reason": "missing_lifecycle_state",
            }

        required = {"symbol", "state"}
        missing = required - set(lifecycle_state.keys())
        if missing:
            return {
                "status": "RESTORE_BLOCKED",
                "reason": f"missing_fields={sorted(missing)}",
            }

        position = self.lifecycle.position

        position.symbol = lifecycle_state["symbol"]
        position.set_state(lifecycle_state["state"])
        position.entry_order_id = lifecycle_state.get("entry_order_id")
        position.exit_order_id = lifecycle_state.get("exit_order_id")
        position.quantity = float(lifecycle_state.get("quantity", 0.0) or 0.0)
        position.entry_price = lifecycle_state.get("entry_price")
        position.entry_ts = lifecycle_state.get("entry_ts")
        position.stop_price = lifecycle_state.get("stop_price")
        position.target_price = lifecycle_state.get("target_price")
        position.max_hold_seconds = lifecycle_state.get("max_hold_seconds")
        position.last_error = lifecycle_state.get("last_error")
        position.metadata = lifecycle_state.get("metadata", {}) or {}

        self._restore_orders(state.get("orders", {}))
        self.token_registry = ExecutionTokenRegistry.restore(
            {"consumed_tokens": state.get("execution_tokens", [])}
        )

        # Open ambiguities survive the restart AS OPEN. A restart is not
        # an answer from the venue, and treating it as one is the exact
        # assumption -- "it probably did not happen" -- that the ledger
        # exists to refuse.
        self.ambiguity = AmbiguityLedger.restore(state.get("ambiguity"))
        # An active pause stays active across a restart.
        self.capital_state = CapitalState.restore(state.get("capital_state"))
        self.pause_ledger = PauseLedger.restore(state.get("pause_ledger"))
        if self.ambiguity.blocking:
            self.reconciliation_required = True

        # F23 (CL-67, CL-70): unknown orders carried in the snapshot, and —
        # the case the snapshot cannot carry — intents on the journal that
        # the process died before answering. Each is looked up by client id
        # before anything else is sent.
        self.pending_unknown = {k: dict(v) for k, v in
                                (state.get("pending_unknown") or {}).items()}
        self.refusal_halt = state.get("refusal_halt")
        if self.event_log is not None:
            for row in oel.unanswered_intents(oel.read(self.event_log.path).rows):
                cid = row.get("client_order_id")
                if not cid or cid in self.pending_unknown:
                    continue
                aid = f"{row.get('decision_id')}:intent-unanswered-at-restart"
                if not any(a.action_id == aid for a in self.ambiguity.all_actions):
                    self.ambiguity.record(
                        action_id=aid, instrument=str(row.get("symbol")),
                        kind=ActionKind.ORDER_SUBMIT, reason=AmbiguityReason.RESTART,
                        opened_at=str(row.get("ts_origin")),
                        detail="journaled intent with no answer: the process died "
                               "between writing the intent and recording the reply")
                self.pending_unknown[cid] = {
                    "tag": row.get("tag"), "deadline": row.get("deadline"),
                    "empty": 0, "action_id": aid,
                    "decision_id": row.get("decision_id"),
                    "symbol": row.get("symbol"), "class": "RESTART"}
            self._journal(oel.RESTART, unknown=sorted(self.pending_unknown))
        if self.pending_unknown:
            self.reconciliation_required = True

        # §30 restart discipline: an order in flight at restart is UNKNOWN,
        # never assumed unfilled and resent. Reconciliation against the venue
        # is required before any further order is sent, for any symbol.
        marked_unknown = self._mark_non_terminal_orders_unknown()
        if marked_unknown:
            self.reconciliation_required = True
            self._restart_reconcile_due = True

        return {
            "status": "RESTORED",
            "lifecycle_state": position.state,
            "symbol": position.symbol,
            "order_count": len(self.order_book.all_orders()),
            "reconciliation_required": self.reconciliation_required,
        }


    def _snapshot_orders(self) -> dict:
        orders = {}

        for order_id, order in self.order_book.orders.items():
            if isinstance(order, dict):
                orders[order_id] = order
            else:
                orders[order_id] = {
                    "order_id": order.order_id,
                    "symbol": order.symbol,
                    "venue": order.venue,
                    "side": order.side,
                    "quantity": order.quantity,
                    "status": order.status,
                    "submitted_ts": order.submitted_ts,
                    "avg_fill_price": order.avg_fill_price,
                    "filled_quantity": order.filled_quantity,
                    "fill_ts": order.fill_ts,
                    # F72 / CL-992: the quote the order was placed against,
                    # so a restart between submit and fill does not turn its
                    # execution UNMEASURABLE.
                    "quote_bid": order.quote_bid,
                    "quote_ask": order.quote_ask,
                    "quote_ts": order.quote_ts,
                    # F28 / CL-1085: B2 and C2 read the role after a restart.
                    "role": order.role,
                }

        return orders


    def _restore_orders(self, orders: dict) -> None:
        if not isinstance(orders, dict):
            raise RuntimeError("Cannot restore orders: orders must be a dict")

        self.order_book.orders.clear()

        for order_id, order in orders.items():
            self.order_book.orders[order_id] = order

    _TERMINAL_ORDER_STATUSES = {"FILLED", "CANCELLED", "CANCELED", "REJECTED", "EXPIRED"}

    def _mark_non_terminal_orders_unknown(self) -> bool:
        # Two passes, deliberately: decide before mutating anything, so a
        # refusal below never leaves the order book partially marked.
        non_terminal_ids = []
        for order_id, order in self.order_book.orders.items():
            status = order["status"] if isinstance(order, dict) else order.status
            if live_stops.is_protective(order):
                # F28 / CL-1085 (R-CL1085-1 C2): a resting protective stop is not an ambiguous
                # entry. Its state is asked of the VENUE by our client id (`_tend_protective_
                # stop`, VERIFY), because it lives through our downtime and may have filled or
                # been removed while we were down.
                if status not in self._TERMINAL_ORDER_STATUSES:
                    stop = self.lifecycle.position.metadata.get("stop")
                    if isinstance(stop, dict) and stop.get("state") in (
                            exit_plan.RESTING, exit_plan.CANCEL_SENT, "SENDING"):
                        stop["state"] = "VERIFY"
                continue
            if status not in self._TERMINAL_ORDER_STATUSES and status != "UNKNOWN":
                non_terminal_ids.append(order_id)

        if len(non_terminal_ids) > 1:
            # The point of reliance: LiveReconciler only compares counts, it
            # cannot say which of several ambiguous orders resolved to what.
            # Silently taking the single-order reconciliation_required=True
            # path here would be open item #12's blind spot made real
            # instead of hypothetical — refuse instead of guessing.
            raise ReconciliationImpossibleError(
                f"{len(non_terminal_ids)} orders are simultaneously "
                f"non-terminal at restart ({sorted(non_terminal_ids)}) — the "
                f"wired {type(self.reconciler).__name__} cannot resolve more "
                "than one ambiguous order at a time. See open item #12."
            )

        for order_id in non_terminal_ids:
            order = self.order_book.orders[order_id]
            if isinstance(order, dict):
                order["status"] = "UNKNOWN"
            else:
                order.status = "UNKNOWN"

        return bool(non_terminal_ids)