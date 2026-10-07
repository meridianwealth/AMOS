from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.execution.live_order_router import LiveOrderRouter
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
    TERMINAL_UNFILLED, LiveLifecycleManager)
from adaptive_apex.runtime.live_reconcile import LiveReconciler
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.open_positions import OpenPositionBook
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.trade_recorder import TradeRecorder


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
    ):
        self.adapter = adapter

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

        self.pipeline = pipeline or RuntimePipeline(
            source_health=self.source_health, ambiguity=self.ambiguity,
            capital_state=self.capital_state,
            pause_ledger=self.pause_ledger)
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
        if self.reconciliation_required:
            return {
                "status": "BLOCKED_BY_RECONCILIATION",
                "reason": "in_flight_order_marked_unknown_at_restart_pending_reconciliation",
                "symbol": instrument.symbol,
            }

        if self._adapter_is_unhealthy():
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

        self.recorder.record_decision(
            {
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

        execution_token = compute_execution_token(
            symbol=symbol,
            venue=venue,
            ts=str(market_event.get("ts", "")),
            side="BUY",
            quantity=self.quantity,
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
            quantity=self.quantity,
            intent=result.intent,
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

        try:
            order_response = self.adapter.submit_order(order_request)
        except Exception as exc:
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
            }

        live_order = LiveOrder(
            order_id=str(order_response["order_id"]),
            symbol=symbol,
            venue=venue,
            side="BUY",
            quantity=self.quantity,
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
            if cancel is not None:
                try:
                    cancel(verdict.order_id)
                except Exception as exc:
                    self._mark_adapter_unhealthy(str(exc))
                    continue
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

        try:
            venue_positions = self.adapter.get_open_positions()
            venue_orders = self.adapter.list_open_orders()
        except Exception as exc:
            self._mark_adapter_unhealthy(str(exc))
            return {"status": "RECONCILE_FAILED", "reason": str(exc)}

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
            result = self.reconciler.reconcile(
                venue_positions=venue_positions,
                local_positions=local_positions,
                venue_orders=venue_orders,
                local_orders=local_orders,
            )
        else:
            result = self.reconciler.reconcile(
                venue_positions=venue_positions,
                venue_orders=venue_orders,
                local_open_positions=local_positions,
                local_orders=local_orders,
            )

        # A completed reconciliation pass is what clears the restart-time
        # UNKNOWN gate — the venue has now been consulted, so it's no longer
        # a guess.
        self.reconciliation_required = False

        return result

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
    def sync_order_into_lifecycle(self, synced_order: dict) -> dict:
        order_id = synced_order["order_id"]
        status = synced_order["status"]
        fills = synced_order.get("fills", [])

        self.order_book.apply_order_status(synced_order)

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
            ended = self.lifecycle.on_entry_ended(
                order_id, broker_status, filled_quantity)
            return {
                "status": f"ENTRY_ENDED_{ended}",
                "reason": f"broker_status={broker_status}, "
                          f"filled_quantity={filled_quantity}",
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

        if filled_quantity < requested_quantity:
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
            )

            return {
                "status": "ENTRY_FILL_APPLIED",
                "order_id": order_id,
                "lifecycle_state": self.lifecycle.position.state,
            }

        if self.lifecycle.position.state == "EXIT_SUBMITTED":
            if self.lifecycle.position.exit_order_id != order_id:
                return {
                    "status": "NO_LIFECYCLE_CHANGE",
                    "reason": "filled_order_is_not_current_exit_order",
                    "lifecycle_state": self.lifecycle.position.state,
                }

            self.lifecycle.on_exit_filled()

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

        # §30 restart discipline: an order in flight at restart is UNKNOWN,
        # never assumed unfilled and resent. Reconciliation against the venue
        # is required before any further order is sent, for any symbol.
        marked_unknown = self._mark_non_terminal_orders_unknown()
        if marked_unknown:
            self.reconciliation_required = True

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