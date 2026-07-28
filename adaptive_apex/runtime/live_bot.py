from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.execution.live_order_router import LiveOrderRouter
from adaptive_apex.runtime.execution_token import (
    ExecutionTokenRegistry,
    TokenAlreadyUsedError,
    compute_execution_token,
)
from adaptive_apex.runtime.live_event_enricher import LiveEventEnricher
from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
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
    ):
        self.adapter = adapter
        self.pipeline = pipeline or RuntimePipeline()
        self.order_router = order_router or LiveOrderRouter()
        self.live_risk = live_risk or LiveRiskManager()
        self.order_book = order_book or LiveOrderBook()
        self.position_book = position_book or OpenPositionBook()
        self.reconciler = reconciler or LiveReconciler()
        self.recorder = recorder or TradeRecorder(output_dir="artifacts/live")
        self.event_enricher = event_enricher or LiveEventEnricher()
        self.quantity = float(quantity)
        self.validate_only = bool(validate_only)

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
            self._mark_adapter_unhealthy(str(exc))
            return {
                "status": "MARKET_EVENT_FETCH_FAILED",
                "symbol": instrument.symbol,
                "reason": str(exc),
            }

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
            daily_realized_pnl_quote=0.0,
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
            self._mark_adapter_unhealthy(str(exc))
            return {
                "status": "ORDER_SUBMIT_FAILED",
                "symbol": symbol,
                "venue": venue,
                "reason": str(exc),
            }

        live_order = LiveOrder(
            order_id=str(order_response["order_id"]),
            symbol=symbol,
            venue=venue,
            side="BUY",
            quantity=self.quantity,
            status=str(order_response.get("status", "SUBMITTED")),
            submitted_ts=str(order_response.get("submitted_ts", market_event.get("ts", ""))),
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

        result = self.reconciler.reconcile(
            venue_positions=venue_positions,
            venue_orders=venue_orders,
            local_open_positions=[vars(p) for p in self.position_book.all_positions()],
            local_orders=[
                vars(o) if not isinstance(o, dict) else o
                for o in self.order_book.all_orders()
            ],
        )

        # A completed reconciliation pass is what clears the restart-time
        # UNKNOWN gate — the venue has now been consulted, so it's no longer
        # a guess.
        self.reconciliation_required = False

        return result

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