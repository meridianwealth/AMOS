from __future__ import annotations

from typing import Any

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.open_positions import OpenPositionBook, OpenPaperPosition
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.trade_recorder import TradeRecorder
from adaptive_apex.runtime.trade_lifecycle import TradeLifecycleManager
from adaptive_apex.runtime.paper_simulator import PaperBrokerSimulator
from adaptive_apex.runtime.paper_portfolio import PaperPortfolio


class PaperBot:
    """
    MVP paper-trading bot.

    Owns:
    - event-by-event paper trading orchestration
    - exit checks for existing open positions
    - pre-trade pipeline invocation for new entries
    - entry/exit fill simulation
    - portfolio accounting updates
    - trade recording

    Does not own:
    - alpha logic
    - economics logic
    - kernel approval logic
    - reporting aggregation
    """

    def __init__(
        self,
        pipeline: RuntimePipeline | None = None,
        lifecycle: TradeLifecycleManager | None = None,
        simulator: PaperBrokerSimulator | None = None,
        portfolio: PaperPortfolio | None = None,
        recorder: TradeRecorder | None = None,
        position_book: OpenPositionBook | None = None,
        quantity: float = 1.0,
    ):
        self.pipeline = pipeline or RuntimePipeline()
        self.lifecycle = lifecycle or TradeLifecycleManager()
        self.simulator = simulator or PaperBrokerSimulator()
        self.portfolio = portfolio or PaperPortfolio()
        self.recorder = recorder or TradeRecorder()
        self.position_book = position_book or OpenPositionBook()
        self.quantity = float(quantity)

        if self.quantity <= 0.0:
            raise ValueError("PaperBot quantity must be positive.")

    def on_market_event(self, instrument: InstrumentSpec, market_event: dict) -> dict:
        symbol = str(market_event["symbol"])
        venue = str(market_event["venue"])

        open_position = self.position_book.get(symbol)
        if open_position is not None:
            exit_decision = self.lifecycle.evaluate_exit(open_position, market_event)
            if bool(exit_decision["exit"]):
                return self._handle_exit(
                    position=open_position,
                    market_event=market_event,
                    exit_decision=exit_decision,
                )

            hold_payload = {
                "status": "HOLDING",
                "symbol": symbol,
                "venue": venue,
                "reason": exit_decision["reason"],
                "observed_price": exit_decision.get("observed_price"),
                "open_position": {
                    "trade_id": self.recorder.build_trade_id(
                        symbol=open_position.symbol,
                        entry_ts=open_position.entry_ts,
                    ),
                    "entry_price": open_position.entry_price,
                    "entry_ts": open_position.entry_ts,
                    "quantity": open_position.quantity,
                    "model_name": open_position.model_name,
                    "expected_edge_to_cost": open_position.expected_edge_to_cost,
                    "realistic_edge_to_cost": open_position.realistic_edge_to_cost,
                },
            }
            return hold_payload

        result = self.pipeline.process_market_event(
            instrument=instrument,
            market_event=market_event,
        )

        self.recorder.record_decision(
            {
                "symbol": result.symbol,
                "venue": result.venue,
                "status": result.status,
                "stage": result.stage,
                "decision": result.decision,
                "intent": result.intent,
                "compliance_allowed": None
                if result.compliance is None
                else result.compliance.allowed,
                "alpha_model": None if result.alpha is None else result.alpha.model_name,
                "gross_edge_bps": None
                if result.alpha is None
                else result.alpha.gross_edge_bps,
                "round_trip_cost_bps": None
                if result.cost is None
                else result.cost.round_trip_cost_bps,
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
                "symbol": result.symbol,
                "venue": result.venue,
                "decision": result.decision,
            }

        return self._handle_entry(result=result, market_event=market_event)

    def _handle_entry(self, result: Any, market_event: dict) -> dict:
        fill = self.simulator.simulate_entry(
            symbol=result.symbol,
            venue=result.venue,
            quantity=self.quantity,
            market_event=market_event,
        )

        self.portfolio.on_buy_fill(
            symbol=result.symbol,
            quantity=float(fill["quantity"]),
            price=float(fill["price"]),
            ts=str(fill["ts"]),
        )

        position = OpenPaperPosition(
            symbol=result.symbol,
            venue=result.venue,
            quantity=float(fill["quantity"]),
            entry_price=float(fill["price"]),
            entry_ts=str(fill["ts"]),
            stop_bps=float(result.alpha.stop_bps),
            target_bps=float(result.alpha.target_bps),
            horizon_days=int(result.alpha.horizon_days),
            model_name=str(result.alpha.model_name),
            expected_gross_edge_bps=float(result.alpha.gross_edge_bps),
            expected_cost_bps=float(result.cost.round_trip_cost_bps),
            expected_net_edge_bps=float(result.economics.expected_net_edge_bps),
            expected_edge_to_cost=float(result.economics.edge_to_cost),
            realistic_net_edge_bps=float(result.economics.realistic_net_edge_bps),
            realistic_edge_to_cost=float(result.economics.realistic_edge_to_cost),
        )
        self.position_book.open(position)

        trade_id = self.recorder.build_trade_id(
            symbol=position.symbol,
            entry_ts=position.entry_ts,
        )

        self.recorder.record_entry(
            {
                "trade_id": trade_id,
                "symbol": position.symbol,
                "venue": position.venue,
                "entry_ts": position.entry_ts,
                "entry_price": position.entry_price,
                "quantity": position.quantity,
                "model_name": position.model_name,
                "stop_bps": position.stop_bps,
                "target_bps": position.target_bps,
                "horizon_days": position.horizon_days,
                "expected_gross_edge_bps": position.expected_gross_edge_bps,
                "expected_cost_bps": position.expected_cost_bps,
                "expected_net_edge_bps": position.expected_net_edge_bps,
                "expected_edge_to_cost": position.expected_edge_to_cost,
                "realistic_net_edge_bps": position.realistic_net_edge_bps,
                "realistic_edge_to_cost": position.realistic_edge_to_cost,
                "fill": fill,
            }
        )

        return {
            "status": "ENTERED",
            "trade_id": trade_id,
            "symbol": position.symbol,
            "venue": position.venue,
            "entry_ts": position.entry_ts,
            "entry_price": position.entry_price,
            "quantity": position.quantity,
            "model_name": position.model_name,
            "expected_edge_to_cost": position.expected_edge_to_cost,
            "realistic_edge_to_cost": position.realistic_edge_to_cost,
        }

    def _handle_exit(
        self,
        position: OpenPaperPosition,
        market_event: dict,
        exit_decision: dict,
    ) -> dict:
        fill = self.simulator.simulate_exit(
            symbol=position.symbol,
            venue=position.venue,
            quantity=position.quantity,
            market_event=market_event,
        )

        realized = self.portfolio.on_sell_fill(
            symbol=position.symbol,
            quantity=float(fill["quantity"]),
            price=float(fill["price"]),
            ts=str(fill["ts"]),
        )

        closed_position = self.position_book.close(position.symbol)
        if closed_position is None:
            raise RuntimeError(
                f"Exit processed for {position.symbol} but no open position was found to close."
            )

        trade_id = self.recorder.build_trade_id(
            symbol=position.symbol,
            entry_ts=position.entry_ts,
        )

        self.recorder.record_exit(
            {
                "trade_id": trade_id,
                "symbol": position.symbol,
                "venue": position.venue,
                "exit_ts": str(fill["ts"]),
                "exit_price": float(fill["price"]),
                "quantity": float(fill["quantity"]),
                "exit_reason": str(exit_decision["reason"]),
                "observed_price": exit_decision.get("observed_price"),
                "stop_price": exit_decision.get("stop_price"),
                "target_price": exit_decision.get("target_price"),
                "horizon_expired": exit_decision.get("horizon_expired"),
                "fill": fill,
            }
        )

        realized_trade_payload = {
            "trade_id": trade_id,
            "symbol": position.symbol,
            "venue": position.venue,
            "entry_ts": position.entry_ts,
            "entry_price": position.entry_price,
            "exit_ts": str(fill["ts"]),
            "exit_price": float(fill["price"]),
            "quantity": float(fill["quantity"]),
            "model_name": position.model_name,
            "expected_gross_edge_bps": position.expected_gross_edge_bps,
            "expected_cost_bps": position.expected_cost_bps,
            "expected_net_edge_bps": position.expected_net_edge_bps,
            "expected_edge_to_cost": position.expected_edge_to_cost,
            "realistic_net_edge_bps": position.realistic_net_edge_bps,
            "realistic_edge_to_cost": position.realistic_edge_to_cost,
            "exit_reason": str(exit_decision["reason"]),
            "realized": realized,
        }
        self.recorder.record_realized_trade(realized_trade_payload)

        return {
            "status": "EXITED",
            "trade_id": trade_id,
            "symbol": position.symbol,
            "venue": position.venue,
            "exit_reason": str(exit_decision["reason"]),
            "realized": realized,
        }

    def open_positions_snapshot(self) -> list[dict]:
        return [
            {
                "trade_id": self.recorder.build_trade_id(
                    symbol=p.symbol,
                    entry_ts=p.entry_ts,
                ),
                "symbol": p.symbol,
                "venue": p.venue,
                "quantity": p.quantity,
                "entry_price": p.entry_price,
                "entry_ts": p.entry_ts,
                "model_name": p.model_name,
                "expected_edge_to_cost": p.expected_edge_to_cost,
                "realistic_edge_to_cost": p.realistic_edge_to_cost,
            }
            for p in self.position_book.all_positions()
        ]

    def portfolio_snapshot(self) -> dict:
        return self.portfolio.snapshot()