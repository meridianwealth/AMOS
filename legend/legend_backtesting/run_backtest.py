from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.backtesting.backtest_runner import BacktestRunner
from adaptive_apex.backtesting.metrics import summarize_backtest


def build_instrument() -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue="coinbase",
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )


def load_events(path: str = "artifacts/backtest_events.json") -> list[dict]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"Backtest event file not found: {path}"
        )
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    instrument = build_instrument()
    rows = load_events()

    runner = BacktestRunner(instrument=instrument)
    result = runner.run(rows)

    print("=== BACKTEST RUN COMPLETE ===")
    print(f"event_count={result.event_count}")
    print(f"open_positions={result.open_positions_snapshot}")
    print(f"portfolio_snapshot={result.portfolio_snapshot}")

    metrics = summarize_backtest(output_dir="artifacts/paper")
    print("\n=== BACKTEST METRICS ===")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()