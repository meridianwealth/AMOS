# R-BV-1 WARNING BLOCK RETIRED 2026-08-14, both conjuncts met (ARCH-06 §35
# line 80). (1) The path can state a resolution its source supports: the
# adapter loads a `.provenance.json` sidecar and cross-checks the declared
# interval against the file's own spacing before it will construct, and
# `require_source_resolution` refuses any adapter without one. (2) The path no
# longer maps one series into two named resolutions: one series yields one
# feature family, named by the verified resolution.
#
# THE INVALIDITY OF RUNS ALREADY MADE IS NOT RETIRED AND CANNOT BE. Results
# produced by the fabricating path stay INVALID — trend_breakout_v1 and
# mean_reversion_v2 per D-1 — and those records live in alpha/registry.py,
# alpha/__init__.py, trend_breakout_v1.py and README.md, deliberately kept.
from __future__ import annotations

import argparse
import json
from pathlib import Path

from adaptive_apex.alpha.registry import get_strategy_class, list_available_strategies
from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.strategy_testing.t1_strategy_tester import StrategyTester
from adaptive_apex.evidence.evidence_recorder import EvidenceRecorder


def build_alpha_model(strategy: str, args: argparse.Namespace):
    """Instantiate the requested registered strategy.

    Strategies are tested as registered (single source of truth). The only
    per-run overrides accepted are the v1 trend-breakout knobs, kept for
    backward compatibility with the existing tuning workflow; every other
    strategy is built with its committed defaults.
    """
    if strategy == "trend_breakout_v1":
        return TrendBreakoutForecastModel(
            min_adx=args.min_adx,
            min_stop_bps=args.min_stop_bps,
            min_target_bps=args.min_target_bps,
            horizon_days=args.horizon_days,
        )
    return get_strategy_class(strategy)()


def build_instrument(symbol: str, venue: str) -> InstrumentSpec:
    return InstrumentSpec(
        symbol=symbol,
        venue=venue,
        asset_class="crypto",
        instrument_type="spot",
        sharia_approved=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Adaptive Apex T1 strategy tester.")
    parser.add_argument(
        "--csv",
        nargs="+",
        help="One or more OHLCV CSV files. Each is backtested independently.",
    )
    parser.add_argument(
        "--strategy",
        default="trend_breakout_v1",
        help=f"Registered strategy name. Available: {list_available_strategies()}",
    )
    parser.add_argument("--symbol", default="BTC-USD")
    parser.add_argument(
        "--venue",
        default="kraken",
        help="Fee venue for the cost model. Default kraken (matches the live/measured path).",
    )
    parser.add_argument(
        "--liquidity-role",
        default="taker",
        choices=["taker", "maker"],
        help="taker = market orders (measured 40 bps/side Kraken). maker is an unvalidated lower-cost lever.",
    )
    parser.add_argument("--max-events", type=int, default=None)
    parser.add_argument("--mode", choices=["gated", "shadow_alpha", "both"], default="both")
    parser.add_argument("--quantity", type=float, default=1.0)
    parser.add_argument("--trades-out", default=None, help="Optional JSONL path for closed trade ledger")
    parser.add_argument("--evidence-out", default=None, help="Optional JSONL path for evidence ledger")
    parser.add_argument("--list-strategies", action="store_true", help="Print registered strategies and exit")

    # v1 trend-breakout overrides (applied only when --strategy trend_breakout_v1)
    parser.add_argument("--min-adx", type=float, default=22.0)
    parser.add_argument("--min-stop-bps", type=float, default=75.0)
    parser.add_argument("--min-target-bps", type=float, default=150.0)
    parser.add_argument("--horizon-days", type=int, default=15)
    args = parser.parse_args()

    if args.list_strategies:
        print(json.dumps({"available_strategies": list_available_strategies()}, indent=2))
        return

    if not args.csv:
        parser.error("--csv is required (one or more dataset paths)")

    if args.strategy not in list_available_strategies():
        parser.error(
            f"Unknown strategy {args.strategy!r}. Available: {list_available_strategies()}"
        )

    modes = ["gated", "shadow_alpha"] if args.mode == "both" else [args.mode]
    instrument = build_instrument(args.symbol, args.venue)
    evidence_recorder = EvidenceRecorder(args.evidence_out) if args.evidence_out else None

    # One pipeline / alpha instance reused across datasets and modes: the
    # strategy is stateless per-event, so this keeps a single source of truth.
    alpha_model = build_alpha_model(args.strategy, args)
    pipeline = RuntimePipeline(alpha_model=alpha_model)

    results: dict[str, dict] = {}
    all_trades = []

    for csv_path in args.csv:
        per_mode = {}
        for mode in modes:
            adapter = CSVReplayAdapter(csv_path=csv_path, symbol=args.symbol, venue=args.venue)
            tester = StrategyTester(
                replay_adapter=adapter,
                pipeline=pipeline,
                instrument=instrument,
                mode=mode,
                quantity=args.quantity,
                evidence_recorder=evidence_recorder,
                liquidity_role=args.liquidity_role,
            )
            report = tester.run(max_events=args.max_events)
            per_mode[mode] = report.summary()
            for trade in report.trades_as_dicts():
                trade["dataset"] = csv_path
                all_trades.append(trade)
        results[csv_path] = per_mode

    output = {
        "strategy": args.strategy,
        "venue": args.venue,
        "liquidity_role": args.liquidity_role,
        "datasets": results,
    }
    if args.strategy == "trend_breakout_v1":
        output["alpha_params"] = {
            "min_adx": args.min_adx,
            "min_stop_bps": args.min_stop_bps,
            "min_target_bps": args.min_target_bps,
            "horizon_days": args.horizon_days,
        }

    print("=== STRATEGY TEST COMPLETE ===")
    print(json.dumps(output, indent=2, sort_keys=True))

    if args.trades_out:
        path = Path(args.trades_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for trade in all_trades:
                f.write(json.dumps(trade, sort_keys=True) + "\n")
        print(json.dumps({"trades_out": str(path), "trade_rows": len(all_trades)}, indent=2))


if __name__ == "__main__":
    main()
