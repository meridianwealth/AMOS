# R-BV-1 (2026-08-13): the _d and _4h field families on this path are
# computed from ONE series — values are equal by construction. A strategy
# reading both families is testing a single-resolution strategy under
# dual-resolution names. Results from such runs are INVALID (not removed)
# per ruling R-BV-1. First applications: trend_breakout_v1 INVALID,
# mean_reversion_v2 INVALID, S023/breadth_thrust_v1 unaffected.
# This block is retired only by the R3 build that removes the duplication.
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