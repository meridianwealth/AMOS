"""
scripts/s023_kill_criteria.py

Runs S023 through STRATEGY_HISTORY.md §6's ratified kill criteria (KC1-KC5),
the sole governing pre-registered kill-criteria authority per §16's
twice-corrected finding.

Reuses the same real pipeline run `scripts/s023_backtest.py` performs
(RuntimePipeline -> compliance -> cost registry -> economics -> kernel);
this script does not re-implement the strategy, it evaluates the closed-trade
ledger that run produces against §6's thresholds.

Validator asset: ISUS, the traded instrument (S023/S054 revision, §23).
Buy-and-hold comparator: ISUS over the identical evaluation window, so the
comparison holds the asset, window and data source fixed and varies only the
allocation rule.

Usage:
    python scripts/s023_kill_criteria.py
"""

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

import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.alpha.breadth_thrust_v1 import BreadthThrustModel  # noqa: E402
from adaptive_apex.compliance.universe import InstrumentSpec  # noqa: E402
from adaptive_apex.replay.breadth_replay_adapter import (  # noqa: E402
    BreadthAwareStrategyTester,
    ISUSBreadthReplayAdapter,
    build_backtest_cost_model,
)
from adaptive_apex.runtime.pipeline import RuntimePipeline  # noqa: E402
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    evaluate_kill_criteria,
    format_report,
)

DATA_DIR = REPO_ROOT / "data" / "backtests" / "s023"
BACKTEST_START = date(2015, 1, 1)

KC4_NOT_EVALUATED = (
    "KC4 requires deflating the KC1 margin for the cumulative idea count. "
    "FIX4 §3.1 governs deflation programme-wide (k_eff, cumulative, never "
    "reset) but is expressed in Sharpe/t-statistic space; KC1's margin is a "
    "return-per-maxDD ratio, and no bridge between the two is specified in "
    "§6, FIX4, or the vault. Not invented here."
)
KC5_NOT_EVALUATED = (
    "KC5 is the Phase 2 cross-asset replication. Phase 1 (this run) must "
    "pass before Phase 2 is reached, per §8's own phasing."
)


def main() -> None:
    adapter = ISUSBreadthReplayAdapter(
        isus_csv_path=str(DATA_DIR / "isus_daily.csv"),
        breadth_csv_path=str(DATA_DIR / "sp500_breadth_daily.csv"),
    )
    pipeline = RuntimePipeline(
        alpha_model=BreadthThrustModel(),
        cost_model=build_backtest_cost_model(BACKTEST_START),
    )
    instrument = InstrumentSpec(
        symbol="ISUS", asset_class="equity", instrument_type="etf",
        venue="ibkr", sharia_approved=True, spot_only=True,
        uses_leverage=False, swap_free=False, purification_required=False,
    )
    tester = BreadthAwareStrategyTester(
        replay_adapter=adapter,
        pipeline=pipeline,
        instrument=instrument,
        mode="gated",
        quantity=1.0,
    )
    report = tester.run()
    trades = report.trades_as_dicts()

    # The exact close series the tester walked, in the same bar order, so
    # bar indices in the trade ledger line up with this list.
    closes = [event.close for event in adapter.iter_market_events()]

    result = evaluate_kill_criteria(
        candidate="S023 (Breadth Advance/Decline — Zweig Breadth Thrust)",
        validator_asset="ISUS (iShares MSCI USA Islamic UCITS ETF)",
        trades=trades,
        closes=closes,
        kc4_note=KC4_NOT_EVALUATED,
        kc5_note=KC5_NOT_EVALUATED,
    )

    print(format_report(result))
    print()
    print(f"Closed trades in ledger: {len(trades)}")
    print(f"Bars in evaluation window: {len(closes)}")


if __name__ == "__main__":
    main()
