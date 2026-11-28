from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable, Literal, Optional

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.contracts.resolution import field_suffix
from adaptive_apex.replay.replay_feature_enricher import ReplayFeatureEnricher
from adaptive_apex.research.detectability import detectability
from adaptive_apex.replay.replay_runner import require_source_resolution
from adaptive_apex.runtime.pipeline import RuntimePipeline

TesterMode = Literal["gated", "shadow_alpha"]


@dataclass
class BacktestPosition:
    trade_id: str
    symbol: str
    venue: str
    entry_ts: str
    entry_bar_index: int
    quantity: float
    entry_reference_price: float
    entry_fill_price: float
    entry_cost_bps: float
    stop_bps: float
    target_bps: float
    horizon_days: int
    model_name: str
    expected_gross_edge_bps: float
    expected_net_edge_bps: float
    expected_realistic_net_edge_bps: float
    expected_edge_to_cost: float
    realistic_edge_to_cost: float
    round_trip_cost_bps: float
    entry_reason: str


@dataclass
class BacktestTrade:
    trade_id: str
    symbol: str
    venue: str
    model_name: str
    mode: str
    entry_ts: str
    exit_ts: str
    entry_bar_index: int
    exit_bar_index: int
    bars_held: int
    quantity: float
    entry_reference_price: float
    exit_reference_price: float
    entry_fill_price: float
    exit_fill_price: float
    entry_cost_bps: float
    exit_cost_bps: float
    round_trip_cost_bps: float
    gross_pnl_bps: float
    net_pnl_bps: float
    realized_pnl_quote: float
    expected_gross_edge_bps: float
    expected_net_edge_bps: float
    expected_realistic_net_edge_bps: float
    expected_edge_to_cost: float
    realistic_edge_to_cost: float
    exit_reason: str


class BarExecutionModel:
    """
    Conservative long-only bar execution model.

    Owns fill-price conversion only.
    Does not own alpha, economics, kernel approval, or lifecycle permissioning.
    """

    def __init__(self, default_entry_cost_bps: float = 12.5, default_exit_cost_bps: float = 12.5):
        self.default_entry_cost_bps = float(default_entry_cost_bps)
        self.default_exit_cost_bps = float(default_exit_cost_bps)

    def entry_fill_price(self, reference_price: float, entry_cost_bps: float | None = None) -> float:
        cost = self.default_entry_cost_bps if entry_cost_bps is None else float(entry_cost_bps)
        return float(reference_price) * (1.0 + cost / 10000.0)

    def exit_fill_price(self, reference_price: float, exit_cost_bps: float | None = None) -> float:
        cost = self.default_exit_cost_bps if exit_cost_bps is None else float(exit_cost_bps)
        return float(reference_price) * (1.0 - cost / 10000.0)


class StrategyTesterReport:
    """MT5-style closed-trade report using net PnL after execution costs."""

    def __init__(self, trades: list[BacktestTrade], open_position: BacktestPosition | None, mode: str):
        self.trades = trades
        self.open_position = open_position
        self.mode = mode

    def summary(self) -> dict:
        trades = self.trades
        net_bps = [t.net_pnl_bps for t in trades]
        gross_bps = [t.gross_pnl_bps for t in trades]
        wins = [x for x in net_bps if x > 0]
        losses = [x for x in net_bps if x < 0]
        gross_profit = sum(wins)
        gross_loss_abs = abs(sum(losses))
        expectancy = _avg(net_bps)
        equity_curve = []
        running = 0.0
        peak = 0.0
        max_drawdown = 0.0
        for x in net_bps:
            running += x
            peak = max(peak, running)
            max_drawdown = min(max_drawdown, running - peak)
            equity_curve.append(running)

        return {
            "mode": self.mode,
            "closed_trades": len(trades),
            "open_position": self.open_position is not None,
            "win_rate": (len(wins) / len(trades)) if trades else 0.0,
            "profit_factor": (gross_profit / gross_loss_abs) if gross_loss_abs > 0 else (float("inf") if gross_profit > 0 else 0.0),
            "total_gross_pnl_bps": sum(gross_bps),
            "total_net_pnl_bps": sum(net_bps),
            "avg_gross_pnl_bps": _avg(gross_bps),
            "avg_net_pnl_bps": expectancy,
            "median_net_pnl_bps": _median(net_bps),
            "best_trade_net_bps": max(net_bps) if net_bps else 0.0,
            "worst_trade_net_bps": min(net_bps) if net_bps else 0.0,
            "max_drawdown_bps": abs(max_drawdown),
            "avg_round_trip_cost_bps": _avg([t.round_trip_cost_bps for t in trades]),
            "avg_expected_gross_edge_bps": _avg([t.expected_gross_edge_bps for t in trades]),
            "avg_expected_realistic_net_edge_bps": _avg([t.expected_realistic_net_edge_bps for t in trades]),
            "avg_realistic_edge_to_cost": _avg([t.realistic_edge_to_cost for t in trades]),
            "edge_capture_ratio": (expectancy / _avg([t.expected_realistic_net_edge_bps for t in trades])) if trades and abs(_avg([t.expected_realistic_net_edge_bps for t in trades])) > 1e-12 else 0.0,
            "exit_reason_counts": _counts([t.exit_reason for t in trades]),
            # THE DETECTABILITY BLOCK — what this run could have detected.
            #
            # **ADJACENT EVIDENCE, NEVER A VERDICT** (§46.9: reported "adjacent
            # to the evaluation count and never in place of it"). Every figure
            # above is a point estimate with no uncertainty attached; this says
            # what size of edge a run of this length could have found at all.
            #
            # Denominated in CLOSED TRADES, per the 2026-08-19 ruling: FIX4's
            # power table is in trades, and a strategy in the market 10% of the
            # time should not get credit for the 90% it sat out.
            "detectability": asdict(detectability(len(trades))),
            "mt5_quality_benchmark": {
                "order_lifecycle": "implemented: flat -> open -> closed",
                "costs": "implemented: entry and exit execution bps embedded in fill price",
                "position_accounting": "implemented: long-only single-symbol closed trade ledger",
                "stop_target_model": "implemented: OHLC intrabar check with pessimistic stop-first rule when both stop and target are touched",
                "spread_history": "partial: uses pipeline/event cost estimate, not tick-level historical bid/ask",
                "tick_modelling": "not implemented: this is bar-model testing, not MT5 every-tick modelling",
                "multi_order_book": "not implemented: one open long position per symbol",
            },
        }

    def trades_as_dicts(self) -> list[dict]:
        return [asdict(t) for t in self.trades]


class StrategyTester:
    """
    Event-driven strategy tester for Adaptive Apex.

    Modes:
    - gated: only kernel-approved TRADE decisions may enter.
    - shadow_alpha: raw alpha longs are simulated after costs for research diagnostics only.

    Does not modify runtime gates. Does not approve live trading.
    """

    def __init__(
        self,
        replay_adapter: Any,
        pipeline: RuntimePipeline | None = None,
        instrument: InstrumentSpec | None = None,
        mode: TesterMode = "gated",
        quantity: float = 1.0,
        execution_model: BarExecutionModel | None = None,
        evidence_recorder: Any | None = None,
        liquidity_role: str = "taker",
    ):
        if mode not in {"gated", "shadow_alpha"}:
            raise ValueError("mode must be 'gated' or 'shadow_alpha'")
        self.replay_adapter = replay_adapter
        self.pipeline = pipeline or RuntimePipeline()

        # THE RESOLUTION COMES FROM THE SOURCE (R-TB-1/R-TB-2). See
        # replay_runner.require_source_resolution — same seam, same refusal.
        self.resolution = require_source_resolution(replay_adapter)
        self.resolution_suffix = field_suffix(self.resolution)
        self.feature_enricher = ReplayFeatureEnricher(self.resolution)
        # The default instrument takes the ADAPTER's venue (F205 / CL-800,
        # 2026-11-20). It was the literal "replay" beside events that carry
        # the adapter's venue, so the pipeline's venue-identity guard would
        # refuse every bar of a default-constructed tester. "replay" stays
        # only for an adapter that states no venue, and such a pair is then
        # refused, loudly, rather than priced on a venue nobody judged.
        self.instrument = instrument or InstrumentSpec(
            symbol="BTC-USD",
            venue=getattr(replay_adapter, "venue", None) or "replay",
            asset_class="crypto",
            instrument_type="spot",
            sharia_approved=True,
        )
        self.mode = mode
        self.quantity = float(quantity)
        self.liquidity_role = str(liquidity_role)
        self.execution_model = execution_model or BarExecutionModel()
        self.evidence_recorder = evidence_recorder
        self.position: BacktestPosition | None = None
        self.trades: list[BacktestTrade] = []

    def run(self, max_events: int | None = None) -> StrategyTesterReport:
        for i, event in enumerate(self.replay_adapter.iter_market_events()):
            if max_events is not None and i >= max_events:
                break
            market_event = self.feature_enricher.enrich(self._event_to_market_event(event))

            if self.position is not None:
                # Keep the ingest gate's view of the feed continuous while a
                # position is open (open item #47). The pipeline is not asked
                # anything on these bars, and without this the gate sees the
                # whole holding period as a gap in the feed — S023's real run
                # produced 14 spurious STALENESS_DETECTED refusals, one per
                # position, before this line existed.
                if hasattr(self.pipeline, "observe"):
                    self.pipeline.observe(market_event)

                exit_payload = self._evaluate_exit(self.position, market_event, i)
                if exit_payload is not None:
                    self._close_position(exit_payload, market_event, i)
                    continue

            if self.position is None:
                result = self.pipeline.process_market_event(self.instrument, market_event)
                self._record_candidate_decision(result, market_event)

                if self._entry_allowed(result):
                    self._open_position(result, market_event, i)

        return StrategyTesterReport(self.trades, self.position, self.mode)

    def _entry_allowed(self, result: Any) -> bool:
        if self.mode == "gated":
            decision = result.decision
            # Real pipeline returns a KernelDecision dataclass; some callers/tests
            # pass a plain dict. Support both shapes.
            action = decision.get("action") if isinstance(decision, dict) else getattr(decision, "action", None)
            return bool(action == "TRADE" and result.alpha is not None)
        alpha = result.alpha
        return bool(alpha is not None and alpha.direction == "long" and alpha.gross_edge_bps > 0.0)

    def _open_position(self, result: Any, market_event: dict, bar_index: int) -> None:
        alpha = result.alpha
        cost = result.cost
        economics = result.economics
        entry_ref = _price(market_event, "close")
        entry_cost = _field(cost, "entry_cost_bps", 12.5)
        exit_cost = _field(cost, "exit_cost_bps", 12.5)
        round_trip_cost = _field(cost, "round_trip_cost_bps", entry_cost + exit_cost)
        fill = self.execution_model.entry_fill_price(entry_ref, entry_cost)
        ts = str(market_event.get("ts"))
        trade_id = f"{result.symbol}:{ts}:{bar_index}:{self.mode}"
        self.position = BacktestPosition(
            trade_id=trade_id,
            symbol=result.symbol,
            venue=result.venue,
            entry_ts=ts,
            entry_bar_index=bar_index,
            quantity=self.quantity,
            entry_reference_price=entry_ref,
            entry_fill_price=fill,
            entry_cost_bps=entry_cost,
            stop_bps=float(alpha.stop_bps),
            target_bps=float(alpha.target_bps),
            horizon_days=int(alpha.horizon_days),
            model_name=str(alpha.model_name),
            expected_gross_edge_bps=float(alpha.gross_edge_bps),
            expected_net_edge_bps=_field(economics, "expected_net_edge_bps", 0.0),
            expected_realistic_net_edge_bps=_field(economics, "realistic_net_edge_bps", 0.0),
            expected_edge_to_cost=_field(economics, "edge_to_cost", 0.0),
            realistic_edge_to_cost=_field(economics, "realistic_edge_to_cost", 0.0),
            round_trip_cost_bps=round_trip_cost,
            entry_reason="KERNEL_APPROVED" if self.mode == "gated" else "SHADOW_ALPHA_DIAGNOSTIC",
        )
        if self.evidence_recorder is not None and self.position is not None:
            self.evidence_recorder.record_trade_opened(
                ts=ts,
                symbol=result.symbol,
                venue=result.venue,
                mode=self.mode,
                strategy=str(alpha.model_name),
                position=self.position,
            )

    def _record_candidate_decision(self, result: Any, market_event: dict) -> None:
        if self.evidence_recorder is None:
            return

        decision = result.decision
        alpha = result.alpha
        strategy = getattr(alpha, "model_name", "unknown_alpha") if alpha is not None else "unknown_alpha"

        # decision is a KernelDecision dataclass (action, reasons, alpha_diagnostics),
        # not a dict. Read the diagnostics off the attribute and hand the recorder a
        # JSON-serializable dict form.
        alpha_diagnostics = getattr(decision, "alpha_diagnostics", None) or {}

        self.evidence_recorder.record_candidate_decision(
            ts=str(market_event.get("ts")),
            symbol=str(result.symbol),
            venue=str(result.venue),
            mode=self.mode,
            strategy=strategy,
            decision=_decision_to_dict(decision),
            alpha=alpha,
            cost=result.cost,
            economics=result.economics,
            alpha_diagnostics=alpha_diagnostics,
        )

    def _evaluate_exit(self, position: BacktestPosition, market_event: dict, bar_index: int) -> dict | None:
        high = _price(market_event, "high")
        low = _price(market_event, "low")
        close = _price(market_event, "close")
        stop_ref = position.entry_reference_price * (1.0 - position.stop_bps / 10000.0)
        target_ref = position.entry_reference_price * (1.0 + position.target_bps / 10000.0)

        stop_hit = low <= stop_ref
        target_hit = high >= target_ref
        if stop_hit and target_hit:
            return {"reason": "STOP_LOSS_PESSIMISTIC_BOTH_HIT", "exit_reference_price": stop_ref}
        if stop_hit:
            return {"reason": "STOP_LOSS", "exit_reference_price": stop_ref}
        if target_hit:
            return {"reason": "TAKE_PROFIT", "exit_reference_price": target_ref}
        if self._horizon_expired(position, market_event, bar_index):
            return {"reason": "TIME_EXIT", "exit_reference_price": close}
        return None

    def _close_position(self, exit_payload: dict, market_event: dict, bar_index: int) -> None:
        position = self.position
        if position is None:
            raise RuntimeError("Cannot close position because no position is open.")
        exit_ref = float(exit_payload["exit_reference_price"])
        exit_cost = max(0.0, position.round_trip_cost_bps - position.entry_cost_bps)
        exit_fill = self.execution_model.exit_fill_price(exit_ref, exit_cost)
        gross_bps = ((exit_ref / position.entry_reference_price) - 1.0) * 10000.0
        net_bps = ((exit_fill / position.entry_fill_price) - 1.0) * 10000.0
        realized_quote = (exit_fill - position.entry_fill_price) * position.quantity
        trade = BacktestTrade(
            trade_id=position.trade_id,
            symbol=position.symbol,
            venue=position.venue,
            model_name=position.model_name,
            mode=self.mode,
            entry_ts=position.entry_ts,
            exit_ts=str(market_event.get("ts")),
            entry_bar_index=position.entry_bar_index,
            exit_bar_index=bar_index,
            bars_held=bar_index - position.entry_bar_index,
            quantity=position.quantity,
            entry_reference_price=position.entry_reference_price,
            exit_reference_price=exit_ref,
            entry_fill_price=position.entry_fill_price,
            exit_fill_price=exit_fill,
            entry_cost_bps=position.entry_cost_bps,
            exit_cost_bps=exit_cost,
            round_trip_cost_bps=position.round_trip_cost_bps,
            gross_pnl_bps=gross_bps,
            net_pnl_bps=net_bps,
            realized_pnl_quote=realized_quote,
            expected_gross_edge_bps=position.expected_gross_edge_bps,
            expected_net_edge_bps=position.expected_net_edge_bps,
            expected_realistic_net_edge_bps=position.expected_realistic_net_edge_bps,
            expected_edge_to_cost=position.expected_edge_to_cost,
            realistic_edge_to_cost=position.realistic_edge_to_cost,
            exit_reason=str(exit_payload["reason"]),
        )

        self.trades.append(trade)

        if self.evidence_recorder is not None:
            self.evidence_recorder.record_trade_closed(
                ts=str(market_event.get("ts")),
                symbol=position.symbol,
                venue=position.venue,
                mode=self.mode,
                strategy=position.model_name,
                trade=trade,
            )

        self.position = None

    def _horizon_expired(self, position: BacktestPosition, market_event: dict, bar_index: int) -> bool:
        if position.horizon_days <= 0:
            return False
        entry_ts = _ts_to_seconds(position.entry_ts)
        event_ts = _ts_to_seconds(str(market_event.get("ts")))
        if entry_ts is not None and event_ts is not None:
            return (event_ts - entry_ts) >= position.horizon_days * 86400.0
        # Fallback for non-datetime bar streams: daily horizon cannot be proven, so do not force exit.
        return False

    def _event_to_market_event(self, event: Any) -> dict:
        """Base OHLCV plus the ONE resolution this adapter's source supports.

        The `_d` and `_4h` families were both written here from one series,
        equal by construction — the R-BV-1 fabrication. The suffix now comes
        from the adapter's VERIFIED provenance (R-TB-1), and the resolution
        with no series behind it is not written at all.

    R-BV-1 WARNING BLOCK RETIRED HERE 2026-08-14, both §35 conjuncts met: the
    path states a sidecar-declared, spacing-checked resolution, and no longer
    maps one series into two. **The invalidity of runs already made is not
    retired** — see alpha/registry.py and README.md.
    """
        suffix = self.resolution_suffix
        market_event = {
            "symbol": event.symbol,
            "venue": event.venue,
            "ts": event.ts,
            # Drives the CostModel's fee tier. Backtests default to taker (market
            # orders) to match the measured Kraken live execution path; maker is
            # an unvalidated lower-cost lever per Instructions.md.
            "liquidity_role": self.liquidity_role,
            "open": event.open,
            "high": event.high,
            "low": event.low,
            "close": event.close,
            "price": event.price,
            "volume": event.volume,
            "resolutions": (self.resolution,),
        }
        for field, value in (("open", event.open), ("high", event.high),
                             ("low", event.low), ("close", event.close),
                             ("volume", event.volume)):
            market_event[f"{field}{suffix}"] = value
        return market_event


def _price(market_event: dict, field: str) -> float:
    value = market_event.get(field)
    if value is None:
        value = market_event.get(f"{field}_4h")
    if value is None:
        raise KeyError(f"market_event missing price field: {field}")
    return float(value)


def _decision_to_dict(decision: Any) -> dict:
    """Flatten a KernelDecision (or dict) to a JSON-serializable dict for evidence."""
    if decision is None:
        return {}
    if isinstance(decision, dict):
        return decision
    return {
        "action": getattr(decision, "action", None),
        "reasons": list(getattr(decision, "reasons", ()) or ()),
    }


def _field(obj: Any, name: str, default: float) -> float:
    if obj is None:
        return float(default)
    if isinstance(obj, dict):
        return float(obj.get(name, default))
    return float(getattr(obj, name, default))


def _avg(values: Iterable[float]) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def _median(values: Iterable[float]) -> float:
    values = sorted(values)
    if not values:
        return 0.0
    mid = len(values) // 2
    if len(values) % 2:
        return values[mid]
    return (values[mid - 1] + values[mid]) / 2.0


def _counts(values: Iterable[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[str(value)] = out.get(str(value), 0) + 1
    return out


def _ts_to_seconds(value: str) -> Optional[float]:
    try:
        raw = float(value)
    except (TypeError, ValueError):
        return None
    if raw > 1_000_000_000_000:
        return raw / 1000.0
    return raw
