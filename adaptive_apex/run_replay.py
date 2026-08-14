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

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.replay.replay_metrics import ReplayMetrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Adaptive Apex CSV replay.")
    parser.add_argument("--csv", required=True, help="Path to OHLCV CSV file")
    parser.add_argument("--max-events", type=int, default=None)

    args = parser.parse_args()

    adapter = CSVReplayAdapter(
        csv_path=args.csv,
        symbol="BTC-USD",
        venue="replay",
    )

    runner = ReplayRunner(replay_adapter=adapter)
    metrics = ReplayMetrics()

    results = runner.run(max_events=args.max_events)

    for result in results:
        metrics.update(result)

    print("=== REPLAY COMPLETE ===")
    print(metrics.summary())

    if results:
        print({"first_result": results[0]})
        print({"last_result": results[-1]})


if __name__ == "__main__":
    main()