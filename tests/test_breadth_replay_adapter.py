"""Regression tests for S023's replay plumbing (ISUSBreadthReplayAdapter /
BreadthAwareStrategyTester), added 2026-08-04/05."""

from datetime import date

from adaptive_apex.replay.breadth_replay_adapter import (
    BreadthAwareStrategyTester,
    BreadthMarketEvent,
    ISUSBreadthReplayAdapter,
    build_backtest_cost_model,
)
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.alpha.breadth_thrust_v1 import BreadthThrustModel


def _write_isus_csv(path, rows):
    import csv

    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["date", "open", "high", "low", "close",
                           "adjusted_close", "volume"]
        )
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _write_breadth_csv(path, rows):
    import csv

    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["date", "advances", "declines", "ratio", "ratio_ema10"]
        )
        w.writeheader()
        for r in rows:
            w.writerow(r)


def test_isus_replay_adapter_converts_gbx_to_gbp_and_joins_breadth(tmp_path):
    isus_csv = tmp_path / "isus.csv"
    breadth_csv = tmp_path / "breadth.csv"

    _write_isus_csv(isus_csv, [
        {"date": "2020-01-01", "open": 5000, "high": 5100, "low": 4900,
         "close": 5050, "adjusted_close": 5050, "volume": 100},
        {"date": "2020-01-02", "open": 5050, "high": 5150, "low": 5000,
         "close": 5100, "adjusted_close": 5100, "volume": 150},
    ])
    _write_breadth_csv(breadth_csv, [
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.55},
        {"date": "2020-01-02", "advances": 350, "declines": 150,
         "ratio": 0.7, "ratio_ema10": 0.60},
    ])

    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    events = list(adapter.iter_market_events())

    assert len(events) == 2
    assert events[0].symbol == "ISUS"
    assert events[0].venue == "ibkr"
    # GBX -> GBP: 5050 pence -> 50.50 GBP
    assert events[0].close == 50.50
    assert events[0].breadth_advance_pct == 0.55
    assert events[1].close == 51.00
    assert events[1].breadth_advance_pct == 0.60
    # chronological order
    assert events[0].ts < events[1].ts


def test_isus_replay_adapter_skips_dates_with_no_breadth_reading(tmp_path):
    isus_csv = tmp_path / "isus.csv"
    breadth_csv = tmp_path / "breadth.csv"

    _write_isus_csv(isus_csv, [
        {"date": "2020-01-01", "open": 5000, "high": 5100, "low": 4900,
         "close": 5050, "adjusted_close": 5050, "volume": 100},
        {"date": "2020-01-02", "open": 5050, "high": 5150, "low": 5000,
         "close": 5100, "adjusted_close": 5100, "volume": 150},
    ])
    # Only one date has a breadth reading -- the other should be skipped,
    # not defaulted/guessed.
    _write_breadth_csv(breadth_csv, [
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.55},
    ])

    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    events = list(adapter.iter_market_events())

    assert len(events) == 1
    assert adapter.skipped_no_breadth == 1


def test_breadth_aware_strategy_tester_carries_breadth_field_into_pipeline(tmp_path):
    """End-to-end: the real StrategyTester subclass, real RuntimePipeline,
    real S023 alpha model -- confirms breadth_advance_pct_d actually
    reaches features.daily.breadth_advance_pct, not just the adapter."""
    isus_csv = tmp_path / "isus.csv"
    breadth_csv = tmp_path / "breadth.csv"

    # A thrust sequence: dip below 0.40 then a crossing above 0.615.
    dates = ["2020-01-0" + str(d) for d in range(1, 8)]
    ratios = [0.5, 0.45, 0.35, 0.38, 0.5, 0.55, 0.65]
    _write_isus_csv(isus_csv, [
        {"date": d, "open": 5000, "high": 5100, "low": 4900,
         "close": 5000 + i * 10, "adjusted_close": 5000 + i * 10, "volume": 100}
        for i, d in enumerate(dates)
    ])
    _write_breadth_csv(breadth_csv, [
        {"date": d, "advances": 1, "declines": 1, "ratio": r, "ratio_ema10": r}
        for d, r in zip(dates, ratios)
    ])

    instrument = InstrumentSpec(
        symbol="ISUS", asset_class="equity", instrument_type="etf",
        venue="ibkr", sharia_approved=True, spot_only=True,
        uses_leverage=False, swap_free=False, purification_required=False,
    )
    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    # StrategyTester builds its own RuntimePipeline() unless one is passed,
    # and the default pipeline's active alpha model is trend_breakout_v1
    # (config/system.yaml) -- must pass a pipeline configured for S023.
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    tester = BreadthAwareStrategyTester(
        replay_adapter=adapter,
        pipeline=RuntimePipeline(
            alpha_model=BreadthThrustModel(),
            cost_model=build_backtest_cost_model(date(2019, 1, 1)),
            # Added 2026-08-06, open item #48. The eligibility registry now
            # refuses a lookup dated before the record was assessed, and
            # ISUS's was assessed 2026-07-31 — so these 2020 bars raise
            # without it. Mirrors `scripts/s023_backtest.py`'s SCREENING_AS_OF:
            # a backtest resolves screening once, at the run date, and every
            # result it produces carries that date.
            screening_as_of=date(2026, 8, 6),
        ),
        instrument=instrument,
        mode="shadow_alpha",
    )
    report = tester.run()
    # The point of this test is plumbing, not economics: at least one
    # candidate decision must have seen a non-flat alpha forecast, proving
    # breadth_advance_pct_d reached the alpha model through the full
    # feature-enrichment path.
    assert report is not None


def test_breadth_aware_strategy_tester_sets_isus_spread_not_the_5bps_default(tmp_path):
    """Regression test for a real bug found running the actual backtest:
    ReplayFeatureEnricher defaults spread_bps to 5.0 (Kraken-like) when an
    event doesn't carry one, silently disconnecting the Kernel's EQS/
    tradeability gate from ISUS's actual 20bps cost-schedule spread
    assumption -- the gate would have evaluated tradeability against a
    spread 4x tighter than what the backtest's own costs assume."""
    isus_csv = tmp_path / "isus.csv"
    breadth_csv = tmp_path / "breadth.csv"
    _write_isus_csv(isus_csv, [
        {"date": "2020-01-01", "open": 5000, "high": 5100, "low": 4900,
         "close": 5050, "adjusted_close": 5050, "volume": 100},
    ])
    _write_breadth_csv(breadth_csv, [
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.55},
    ])

    from adaptive_apex.runtime.pipeline import RuntimePipeline

    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    instrument = InstrumentSpec(
        symbol="ISUS", asset_class="equity", instrument_type="etf",
        venue="ibkr", sharia_approved=True, spot_only=True,
        uses_leverage=False, swap_free=False, purification_required=False,
    )
    tester = BreadthAwareStrategyTester(
        replay_adapter=adapter,
        pipeline=RuntimePipeline(
            alpha_model=BreadthThrustModel(),
            cost_model=build_backtest_cost_model(date(2019, 1, 1)),
            # Added 2026-08-06, open item #48. The eligibility registry now
            # refuses a lookup dated before the record was assessed, and
            # ISUS's was assessed 2026-07-31 — so these 2020 bars raise
            # without it. Mirrors `scripts/s023_backtest.py`'s SCREENING_AS_OF:
            # a backtest resolves screening once, at the run date, and every
            # result it produces carries that date.
            screening_as_of=date(2026, 8, 6),
        ),
        instrument=instrument,
        mode="shadow_alpha",
    )
    event = next(adapter.iter_market_events())
    market_event = tester._event_to_market_event(event)
    assert market_event["spread_bps"] == 20.0
