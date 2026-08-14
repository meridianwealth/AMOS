"""
scripts/s023_backtest.py

S023 (Breadth Advance/Decline — Zweig Breadth Thrust) real backtest.

Runs through the real StrategyTester/RuntimePipeline (adaptive_apex/
replay/breadth_replay_adapter.py, adaptive_apex/alpha/breadth_thrust_v1.py)
against real EODHD-sourced data (data/backtests/s023/), not a throwaway
script computing its own P&L.

Runs BOTH tester modes, for a documented reason:
  - "gated": the real kernel/economics-gated path. ISUS's disclosed 20bps
    spread assumption produces EQS ~56, below the pipeline's
    eqs_trade_min=65 (config/system.yaml gates.execution_quality) —
    calibrated for Kraken's tight crypto spreads, not this instrument's
    realistic equity/ETF spread. This is expected to show zero gated
    trades regardless of alpha quality; reported plainly, not silently
    smoothed over.
  - "shadow_alpha": raw alpha signal after real costs, bypassing the
    kernel/EQS gate — StrategyTester's own documented "research
    diagnostics" mode. This is the real signal-quality read for the
    kill-or-promote call.

Usage:
    python scripts/s023_backtest.py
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

DATA_DIR = REPO_ROOT / "data" / "backtests" / "s023"
BACKTEST_START = date(2015, 1, 1)

# Open item #48, ruled by Hussain 2026-08-06. The eligibility registry gained
# the lower date bound it never had, so a 2015-dated bar can no longer resolve
# against a record assessed 2026-07-31 — it raises. The ruling: a backtest is
# not a decision, so screening resolves once at the RUN date, and every result
# carries `screening_as_of` to say so.
#
# **Fixed, not read off the clock.** A run-date that moves would make this
# backtest non-reproducible, which is the determinism rule. Bump it
# deliberately when the screening record is re-derived, exactly as
# BACKTEST_START is bumped deliberately.
#
# **This is a disclosed gap, not a clean result.** ISUS's Sharia eligibility
# was never verified for 2015-2026. The returns below are conditional on an
# instrument that is screened-eligible TODAY having been eligible throughout,
# which nobody has assessed.
SCREENING_AS_OF = date(2026, 8, 6)


def build_instrument() -> InstrumentSpec:
    return InstrumentSpec(
        symbol="ISUS",
        asset_class="equity",
        instrument_type="etf",
        venue="ibkr",
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )


def run_mode(mode: str) -> dict:
    adapter = ISUSBreadthReplayAdapter(
        isus_csv_path=str(DATA_DIR / "isus_daily.csv"),
        breadth_csv_path=str(DATA_DIR / "sp500_breadth_daily.csv"),
    )
    pipeline = RuntimePipeline(
        alpha_model=BreadthThrustModel(),
        cost_model=build_backtest_cost_model(BACKTEST_START),
        screening_as_of=SCREENING_AS_OF,
    )
    tester = BreadthAwareStrategyTester(
        replay_adapter=adapter,
        pipeline=pipeline,
        instrument=build_instrument(),
        mode=mode,
        quantity=1.0,
    )
    report = tester.run()
    summary = report.summary()
    summary["skipped_no_breadth_dates"] = adapter.skipped_no_breadth
    return summary, report


def main() -> None:
    for mode in ("gated", "shadow_alpha"):
        print(f"\n{'=' * 70}")
        print(f"MODE: {mode}")
        print("=" * 70)
        summary, report = run_mode(mode)
        for k, v in summary.items():
            if k == "mt5_quality_benchmark":
                continue
            print(f"  {k}: {v}")
        if summary["closed_trades"] > 0:
            print("\n  Sample trades (first 5):")
            for t in report.trades_as_dicts()[:5]:
                print(f"    {t['entry_ts']} -> {t['exit_ts']} | "
                      f"net_pnl_bps={t['net_pnl_bps']:.1f} | "
                      f"exit_reason={t['exit_reason']}")


if __name__ == "__main__":
    main()
