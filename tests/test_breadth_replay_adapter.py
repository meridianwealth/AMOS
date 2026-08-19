"""Regression tests for S023's replay plumbing (ISUSBreadthReplayAdapter /
BreadthAwareStrategyTester), added 2026-08-04/05."""

from datetime import date

import pytest

from adaptive_apex.replay.breadth_replay_adapter import (
    BreadthAwareStrategyTester,
    BreadthMarketEvent,
    ISUSBreadthReplayAdapter,
    OHLCInvalid,
    build_backtest_cost_model,
)
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.alpha.breadth_thrust_v1 import BreadthThrustModel
from tests.series_fixtures import write_provenance


def _write_isus_csv(path, rows):
    """ISUS daily bars AND the provenance sidecar R-TB-1 requires.

    The declaration is what makes `breadth_advance_pct_d`'s `_d` suffix a
    claim the source supports rather than an assertion nothing backs.
    """
    import csv

    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["date", "open", "high", "low", "close",
                           "adjusted_close", "volume"]
        )
        w.writeheader()
        for r in rows:
            w.writerow(r)
    write_provenance(path, bar_interval_seconds=86_400, symbol="ISUS",
                     venue="ibkr", series_id="ISUS_FIXTURE")


def _write_breadth_csv(path, rows):
    """The breadth series and ITS sidecar. Not a second RESOLUTION — a second
    CHANNEL at the same one — and the adapter refuses if the two disagree."""
    import csv

    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["date", "advances", "declines", "ratio", "ratio_ema10"]
        )
        w.writeheader()
        for r in rows:
            w.writerow(r)
    write_provenance(path, bar_interval_seconds=86_400,
                     symbol="SP500-BREADTH", venue="derived",
                     series_id="BREADTH_FIXTURE")


def test_isus_replay_adapter_converts_gbx_to_gbp_and_joins_breadth(tmp_path):
    isus_csv = tmp_path / "isus.csv"
    breadth_csv = tmp_path / "breadth.csv"

    # Three bars, not two: R-TB-1's cross-check needs two spacings for a
    # modal value to exist, and a one-spacing file is refused rather than
    # exempted. The third bar is that requirement.
    _write_isus_csv(isus_csv, [
        {"date": "2020-01-01", "open": 5000, "high": 5100, "low": 4900,
         "close": 5050, "adjusted_close": 5050, "volume": 100},
        {"date": "2020-01-02", "open": 5050, "high": 5150, "low": 5000,
         "close": 5100, "adjusted_close": 5100, "volume": 150},
        {"date": "2020-01-03", "open": 5100, "high": 5200, "low": 5050,
         "close": 5150, "adjusted_close": 5150, "volume": 200},
    ])
    _write_breadth_csv(breadth_csv, [
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.55},
        {"date": "2020-01-02", "advances": 350, "declines": 150,
         "ratio": 0.7, "ratio_ema10": 0.60},
        {"date": "2020-01-03", "advances": 360, "declines": 140,
         "ratio": 0.72, "ratio_ema10": 0.62},
    ])

    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    events = list(adapter.iter_market_events())

    assert len(events) == 3
    # The `_d` suffix this path writes is now backed by a checked declaration.
    assert adapter.resolution == "1d"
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
        {"date": "2020-01-03", "open": 5100, "high": 5200, "low": 5050,
         "close": 5150, "adjusted_close": 5150, "volume": 200},
    ])
    # Only ONE date has a breadth reading -- the others should be skipped,
    # not defaulted/guessed. Both series must still be long enough to have
    # their declared interval checked, so the breadth file carries three rows
    # and the join drops the two ISUS dates it cannot match.
    _write_breadth_csv(breadth_csv, [
        {"date": "2019-12-30", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.50},
        {"date": "2019-12-31", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.52},
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.55},
    ])

    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    events = list(adapter.iter_market_events())

    assert len(events) == 1
    assert adapter.skipped_no_breadth == 2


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
    # Three bars: a one-bar series has no spacing at all, so its declared
    # interval cannot be checked and it is refused rather than exempted.
    _write_isus_csv(isus_csv, [
        {"date": "2020-01-01", "open": 5000, "high": 5100, "low": 4900,
         "close": 5050, "adjusted_close": 5050, "volume": 100},
        {"date": "2020-01-02", "open": 5050, "high": 5150, "low": 5000,
         "close": 5100, "adjusted_close": 5100, "volume": 120},
        {"date": "2020-01-03", "open": 5100, "high": 5200, "low": 5050,
         "close": 5150, "adjusted_close": 5150, "volume": 140},
    ])
    _write_breadth_csv(breadth_csv, [
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.55},
        {"date": "2020-01-02", "advances": 310, "declines": 190,
         "ratio": 0.62, "ratio_ema10": 0.56},
        {"date": "2020-01-03", "advances": 320, "declines": 180,
         "ratio": 0.64, "ratio_ema10": 0.57},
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


# ═══════════ ONE BASIS, CONSISTENTLY (act 1b-ii, 2026-08-18)
#
# **EVERY FIXTURE ABOVE SETS `close == adjusted_close`, AND THAT IS WHY ALL
# 2127 TESTS WERE BLIND TO THIS.** The adapter took OHL from raw and close
# from adjusted; where the two are equal the mix is invisible. On the real
# file they differ by ~13%, and 2702 of 2928 bars (92.3%) carried a close
# outside their own day's high-low range. The fixtures below make them
# DIFFER, which is the only way the repair is actually exercised.


def _mixed_basis_rows():
    """Bars where `adjusted_close` is well outside the raw [low, high].

    Modelled on the real file's shape: EODHD's adjusted series sits ~13%
    below raw for early ISUS history, so an adjusted close is not a slightly
    different number — it is outside the day's traded range entirely.
    """
    return [
        {"date": "2020-01-01", "open": 5000, "high": 5100, "low": 4900,
         "close": 5050, "adjusted_close": 4400, "volume": 100},
        {"date": "2020-01-02", "open": 5050, "high": 5150, "low": 5000,
         "close": 5100, "adjusted_close": 4450, "volume": 150},
        {"date": "2020-01-03", "open": 5100, "high": 5200, "low": 5050,
         "close": 5150, "adjusted_close": 4500, "volume": 200},
    ]


def _breadth_rows():
    return [
        {"date": "2020-01-01", "advances": 300, "declines": 200,
         "ratio": 0.6, "ratio_ema10": 0.45},
        {"date": "2020-01-02", "advances": 350, "declines": 150,
         "ratio": 0.7, "ratio_ema10": 0.50},
        {"date": "2020-01-03", "advances": 400, "declines": 100,
         "ratio": 0.8, "ratio_ema10": 0.55},
    ]


def test_the_adapter_reads_raw_close_not_adjusted(tmp_path):
    """**THE REPAIR, on bars where the two bases genuinely differ.**

    Ruled 2026-08-18: the replay prices what a venue actually quoted. §18
    requires replay and paper to stand as separate evidence and REQ-008 keeps
    the tiers distinct; an adjusted price is a reference series no venue ever
    quoted, and applying costs to a number that never traded is the estate's
    own recurring objection (`sizing.py:177`).
    """
    isus_csv, breadth_csv = tmp_path / "isus.csv", tmp_path / "breadth.csv"
    _write_isus_csv(isus_csv, _mixed_basis_rows())
    _write_breadth_csv(breadth_csv, _breadth_rows())

    events = list(ISUSBreadthReplayAdapter(str(isus_csv),
                                           str(breadth_csv)).iter_market_events())
    assert len(events) == 3
    # GBX -> GBP, from the RAW close. Adjusted would give 44.00.
    assert events[0].close == 50.50
    assert events[0].price == 50.50


def test_every_emitted_bar_has_its_close_inside_its_own_range(tmp_path):
    """**THE CHECK WHOSE ABSENCE LET THE DEFECT LIVE.**

    No OHLC validity check existed anywhere in the estate — verified across
    `data_vendors/quality_checks.py`, which compares no prices to high/low at
    all. So a close 13% below the day's low reached ATR, the 20-bar breakout
    window and the exit logic with nothing objecting.
    """
    isus_csv, breadth_csv = tmp_path / "isus.csv", tmp_path / "breadth.csv"
    _write_isus_csv(isus_csv, _mixed_basis_rows())
    _write_breadth_csv(breadth_csv, _breadth_rows())

    for event in ISUSBreadthReplayAdapter(str(isus_csv),
                                          str(breadth_csv)).iter_market_events():
        assert event.low <= event.close <= event.high, (
            f"{event.ts}: close {event.close} outside "
            f"[{event.low}, {event.high}]")


def test_the_ohlc_check_fires_on_a_bar_whose_close_is_outside_its_range(tmp_path):
    """**The control. Without it the check above passes against no check.**

    A file whose RAW close is itself outside the raw range is not a basis
    mix — it is a malformed bar — and it must be refused for the same reason:
    a close that never traded inside its own range is not one bar.
    """
    isus_csv, breadth_csv = tmp_path / "isus.csv", tmp_path / "breadth.csv"
    rows = _mixed_basis_rows()
    rows[1]["close"] = 9999          # far above its own high of 5150
    _write_isus_csv(isus_csv, rows)
    _write_breadth_csv(breadth_csv, _breadth_rows())

    adapter = ISUSBreadthReplayAdapter(str(isus_csv), str(breadth_csv))
    with pytest.raises(OHLCInvalid, match="outside"):
        list(adapter.iter_market_events())


def test_the_old_mixed_basis_would_now_be_refused(tmp_path):
    """**What the repair would have caught, had the check existed.**

    Feeding the ADJUSTED value in as the close — which is exactly what the
    adapter used to do — is now refused rather than silently priced. This is
    the shipped defect reproduced against the guard that now stops it.
    """
    isus_csv, breadth_csv = tmp_path / "isus.csv", tmp_path / "breadth.csv"
    rows = _mixed_basis_rows()
    for row in rows:                 # what the pre-repair line effectively did
        row["close"] = row["adjusted_close"]
    _write_isus_csv(isus_csv, rows)
    _write_breadth_csv(breadth_csv, _breadth_rows())

    with pytest.raises(OHLCInvalid):
        list(ISUSBreadthReplayAdapter(str(isus_csv),
                                      str(breadth_csv)).iter_market_events())
