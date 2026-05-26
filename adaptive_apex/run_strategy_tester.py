from __future__ import annotations

import argparse
import json
from pathlib import Path

from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel
from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.strategy_testing.t1_strategy_tester import StrategyTester
from adaptive_apex.evidence.evidence_recorder import EvidenceRecorder


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Adaptive Apex T1 strategy tester.")
    parser.add_argument("--csv", required=True, help="Path to OHLCV CSV file")
    parser.add_argument("--max-events", type=int, default=None)
    parser.add_argument("--mode", choices=["gated", "shadow_alpha", "both"], default="both")
    parser.add_argument("--quantity", type=float, default=1.0)
    parser.add_argument("--trades-out", default=None, help="Optional JSONL path for closed trade ledger")

    # T2 alpha parameters
    parser.add_argument("--min-adx", type=float, default=22.0)
    parser.add_argument("--min-stop-bps", type=float, default=75.0)
    parser.add_argument("--min-target-bps", type=float, default=150.0)
    parser.add_argument("--horizon-days", type=int, default=15)
    parser.add_argument("--evidence-out", default=None, help="Optional JSONL path for evidence ledger")
    args = parser.parse_args()

    modes = ["gated", "shadow_alpha"] if args.mode == "both" else [args.mode]
    summaries = {}
    all_trades = []

    alpha_model = TrendBreakoutForecastModel(
        min_adx=args.min_adx,
        min_stop_bps=args.min_stop_bps,
        min_target_bps=args.min_target_bps,
        horizon_days=args.horizon_days,
    )

    pipeline = RuntimePipeline(alpha_model=alpha_model)
    evidence_recorder = EvidenceRecorder(args.evidence_out) if args.evidence_out else None

    for mode in modes:
        adapter = CSVReplayAdapter(csv_path=args.csv, symbol="BTC-USD", venue="replay")
        tester = StrategyTester(
            replay_adapter=adapter,
            pipeline=pipeline,
            mode=mode,
            quantity=args.quantity,
            evidence_recorder=evidence_recorder,
        )
        report = tester.run(max_events=args.max_events)
        summaries[mode] = report.summary()
        all_trades.extend(report.trades_as_dicts())

    print("=== STRATEGY TEST COMPLETE ===")
    print(json.dumps(summaries, indent=2, sort_keys=True))

    print(
        json.dumps(
            {
                "alpha_params": {
                    "min_adx": args.min_adx,
                    "min_stop_bps": args.min_stop_bps,
                    "min_target_bps": args.min_target_bps,
                    "horizon_days": args.horizon_days,
                }
            },
            indent=2,
            sort_keys=True,
        )
    )

    if args.trades_out:
        path = Path(args.trades_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for trade in all_trades:
                f.write(json.dumps(trade, sort_keys=True) + "\n")
        print(json.dumps({"trades_out": str(path), "trade_rows": len(all_trades)}, indent=2))


if __name__ == "__main__":
    main()