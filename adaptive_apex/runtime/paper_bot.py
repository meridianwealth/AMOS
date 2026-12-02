from __future__ import annotations

from typing import Any

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.open_positions import OpenPositionBook, OpenPaperPosition
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.trade_recorder import TradeRecorder
from adaptive_apex.runtime.trade_lifecycle import TradeLifecycleManager
from adaptive_apex.runtime.paper_simulator import PaperBrokerSimulator
from adaptive_apex.runtime.paper_portfolio import PaperPortfolio, Lot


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
        mode: str = "paper",
    ):
        self.pipeline = pipeline or RuntimePipeline()
        self.lifecycle = lifecycle or TradeLifecycleManager()
        self.simulator = simulator or PaperBrokerSimulator()
        self.portfolio = portfolio or PaperPortfolio()
        self.recorder = recorder or TradeRecorder()
        self.position_book = position_book or OpenPositionBook()
        self.quantity = float(quantity)
        self.mode = str(mode)
        # Monotonic event ordinal, stamped onto each entry so two trades on the
        # same symbol and timestamp cannot share a trade_id (open item #30).
        self._bar_index = -1

        if self.quantity <= 0.0:
            raise ValueError("PaperBot quantity must be positive.")

    def on_market_event(self, instrument: InstrumentSpec, market_event: dict) -> dict:
        self._bar_index += 1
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
                        bar_index=open_position.entry_bar_index,
                        mode=self.mode,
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

        # CL-785 (D10): keyed like the live bot's CL-70 row, on the market
        # event's own time; the recorder refuses a row without it.
        self.recorder.record_decision(
            {
                "decision_id": f"{result.symbol}@{market_event.get('ts')}",
                "ts_origin": market_event.get("ts"),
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
            entry_bar_index=self._bar_index,
        )
        self.position_book.open(position)

        trade_id = self.recorder.build_trade_id(
            symbol=position.symbol,
            entry_ts=position.entry_ts,
            bar_index=position.entry_bar_index,
            mode=self.mode,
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
            bar_index=position.entry_bar_index,
            mode=self.mode,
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
                    bar_index=p.entry_bar_index,
                    mode=self.mode,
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

    def snapshot_state(self) -> dict:
        positions = {}
        for pos in self.position_book.all_positions():
            positions[pos.symbol] = {
                "symbol": pos.symbol,
                "venue": pos.venue,
                "quantity": pos.quantity,
                "entry_price": pos.entry_price,
                "entry_ts": pos.entry_ts,
                "stop_bps": pos.stop_bps,
                "target_bps": pos.target_bps,
                "horizon_days": pos.horizon_days,
                "model_name": pos.model_name,
                "expected_gross_edge_bps": pos.expected_gross_edge_bps,
                "expected_cost_bps": pos.expected_cost_bps,
                "expected_net_edge_bps": pos.expected_net_edge_bps,
                "expected_edge_to_cost": pos.expected_edge_to_cost,
                "realistic_net_edge_bps": pos.realistic_net_edge_bps,
                "realistic_edge_to_cost": pos.realistic_edge_to_cost,
                "entry_bar_index": pos.entry_bar_index,
            }

        portfolio_lots = {}
        for symbol, lots in self.portfolio._lots.items():
            portfolio_lots[symbol] = [
                {"quantity": lot.quantity, "price": lot.price, "ts": lot.ts}
                for lot in lots
            ]

        return {
            "positions": positions,
            "portfolio_lots": portfolio_lots,
            "portfolio_realized_pnl": self.portfolio._realized_pnl,
            "portfolio_realized_trades": list(self.portfolio._realized_trades),
        }

    def restore_state(self, state: dict) -> dict:
        if not state:
            return {"status": "RESTORE_BLOCKED", "reason": "empty_state"}

        self.position_book._positions.clear()
        self.portfolio._lots.clear()
        self.portfolio._realized_pnl = 0.0
        self.portfolio._realized_trades = []

        for symbol, p in state.get("positions", {}).items():
            required = {"symbol", "venue", "quantity", "entry_price", "entry_ts"}
            missing = required - set(p.keys())
            if missing:
                return {
                    "status": "RESTORE_BLOCKED",
                    "reason": f"position {symbol} missing_fields={sorted(missing)}",
                }
            position = OpenPaperPosition(
                symbol=str(p["symbol"]),
                venue=str(p["venue"]),
                quantity=float(p["quantity"]),
                entry_price=float(p["entry_price"]),
                entry_ts=str(p["entry_ts"]),
                stop_bps=float(p.get("stop_bps", 0.0)),
                target_bps=float(p.get("target_bps", 0.0)),
                horizon_days=int(p.get("horizon_days", 30)),
                model_name=str(p.get("model_name", "unknown")),
                expected_gross_edge_bps=float(p.get("expected_gross_edge_bps", 0.0)),
                expected_cost_bps=float(p.get("expected_cost_bps", 0.0)),
                expected_net_edge_bps=float(p.get("expected_net_edge_bps", 0.0)),
                expected_edge_to_cost=float(p.get("expected_edge_to_cost", 0.0)),
                realistic_net_edge_bps=float(p.get("realistic_net_edge_bps", 0.0)),
                realistic_edge_to_cost=float(p.get("realistic_edge_to_cost", 0.0)),
                entry_bar_index=int(p.get("entry_bar_index", 0)),
            )
            self.position_book.open(position)
            # Never re-issue an ordinal a restored position already holds.
            self._bar_index = max(self._bar_index, position.entry_bar_index)

        for symbol, lots_data in state.get("portfolio_lots", {}).items():
            self.portfolio._lots[symbol] = [
                Lot(
                    quantity=float(lot["quantity"]),
                    price=float(lot["price"]),
                    ts=str(lot["ts"]),
                )
                for lot in lots_data
            ]

        self.portfolio._realized_pnl = float(state.get("portfolio_realized_pnl", 0.0))
        self.portfolio._realized_trades = list(state.get("portfolio_realized_trades", []))

        return {
            "status": "RESTORED",
            "open_positions": list(state.get("positions", {}).keys()),
            "portfolio_realized_pnl": self.portfolio._realized_pnl,
        }