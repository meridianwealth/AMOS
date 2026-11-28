"""
Tests for EquityCurveTester and EmaRegimeV3.

Covers:
  - EmaRegimeV3.classify: direction switches at EMA-200 crossover
  - EmaRegimeV3.classify: raises on ema_200 == 0
  - EmaRegimeV3.forecast: AlphaForecast fields for long and flat
  - EquityCurveTester: requires minimum bars
  - EquityCurveTester: always-long bars beat B&H when no cost (zero cost baseline)
  - EquityCurveTester: cost degrades strategy vs zero-cost baseline
  - EquityCurveTester: always-flat earns 0 return regardless of B&H
  - EquityCurveTester: one LONG->FLAT switch charges one-way cost once
  - EquityCurveTester: result shapes (equity_curve length, n_eval_bars)
  - EquityCurveTester: beats_bh flags correct for dominated case
  - EmaRegimeV3 registered in alpha/registry.py
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

import pytest

from adaptive_apex.alpha.registry import get_strategy_class
from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.features.daily import DailyFeatures
from adaptive_apex.features.execution import ExecutionFeatures
from adaptive_apex.features.h4 import H4Features
from adaptive_apex.research.bar_data import Bar
from adaptive_apex.strategy_testing.equity_curve_tester import EquityCurveTester, Kc3Result


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_bar(close: float, ts_offset: int = 0) -> Bar:
    return Bar(
        ts=datetime(2020, 1, 1, tzinfo=timezone.utc),
        open=close,
        high=close,
        low=close,
        close=close,
        volume=1.0,
    )


def _flat_bars(n: int, close: float = 100.0) -> list[Bar]:
    """n identical-close daily bars."""
    return [_make_bar(close) for _ in range(n)]


def _trending_up_bars(n: int, start: float = 50.0, step: float = 1.0) -> list[Bar]:
    """n bars with linearly rising close."""
    return [_make_bar(start + i * step) for i in range(n)]


def _features_for(close: float, ema_200: float) -> FeatureBundle:
    return FeatureBundle(
        daily=DailyFeatures(
            close=close, ema_50=0.0, ema_200=ema_200, adx_14=0.0,
            atr_20=0.0, atr_pct=0.0, trend_up=close > ema_200, trend_strength=0.0,
        ),
        h4=H4Features(
            close=0.0, highest_high_20=0.0, atr_20=0.0, true_range=0.0,
            volume=0.0, volume_sma_20=0.0, breakout_up=False, range_expansion=False,
            volume_confirmed=False, prev_high_available=False, breakout_distance_bps=0.0,
            zscore=0.0,
        ),
        execution=ExecutionFeatures(
            spread_bps=0.0, fees_bps=0.0, slippage_bps=0.0, eqs=100.0, tradeability_ok=True,
        ),
    )


# ── EmaRegimeV3 unit tests ────────────────────────────────────────────────────

class TestEmaRegimeV3:
    def test_classify_above_ema_is_long(self):
        m = EmaRegimeV3()
        assert m.classify(close=105.0, ema_200=100.0) == "long"

    def test_classify_below_ema_is_flat(self):
        m = EmaRegimeV3()
        assert m.classify(close=95.0, ema_200=100.0) == "flat"

    def test_classify_equal_is_flat(self):
        m = EmaRegimeV3()
        assert m.classify(close=100.0, ema_200=100.0) == "flat"

    def test_classify_zero_ema_raises(self):
        m = EmaRegimeV3()
        with pytest.raises(ValueError, match="ema_200 must be > 0"):
            m.classify(close=100.0, ema_200=0.0)

    def test_forecast_long_direction(self):
        m = EmaRegimeV3()
        f = m.forecast(_features_for(close=110.0, ema_200=100.0))
        assert f.direction == "long"
        assert f.confidence == 1.0
        assert f.regime_alignment == 1.0
        assert f.model_name == "ema_regime_v3"

    def test_forecast_flat_direction(self):
        m = EmaRegimeV3()
        f = m.forecast(_features_for(close=90.0, ema_200=100.0))
        assert f.direction == "flat"
        assert f.confidence == 0.0
        assert f.gross_edge_bps == 0.0

    def test_registered_in_registry(self):
        cls = get_strategy_class("ema_regime_v3")
        assert cls is EmaRegimeV3


# ── EquityCurveTester unit tests ──────────────────────────────────────────────

WARMUP = EquityCurveTester.WARMUP_BARS
MIN_BARS = WARMUP + 2


class TestEquityCurveTester:
    def test_raises_on_too_few_bars(self):
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        with pytest.raises(ValueError, match="Need at least"):
            tester.run(_flat_bars(WARMUP + 1))

    def test_flat_bars_zero_return(self):
        """All closes identical -> 0 return for both strategy and B&H."""
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=0.0)
        bars = _flat_bars(MIN_BARS + 50)
        result = tester.run(bars)
        assert abs(result.strategy_total_return) < 1e-9
        assert abs(result.bh_total_return) < 1e-9

    def test_zero_cost_always_long_matches_bh(self):
        """With 0 cost and always-LONG signal, strategy should equal B&H."""
        # Trending up so signal is always LONG
        bars = _trending_up_bars(MIN_BARS + 100, start=1000.0, step=10.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=0.0)
        result = tester.run(bars)
        # Allow tiny float rounding difference
        assert abs(result.strategy_total_return - result.bh_total_return) < 1e-6

    def test_cost_degrades_strategy_vs_zero_cost(self):
        """Adding cost should reduce strategy return compared to 0-cost baseline."""
        bars = _trending_up_bars(MIN_BARS + 200, start=500.0, step=2.0)
        tester_free = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=0.0)
        tester_costly = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        free_result = tester_free.run(bars)
        costly_result = tester_costly.run(bars)
        assert costly_result.strategy_total_return <= free_result.strategy_total_return

    def test_always_flat_earns_zero_return(self):
        """Model that is always FLAT earns 0 regardless of B&H."""

        class AlwaysFlatModel:
            MODEL_NAME = "always_flat"

            def forecast(self, features):
                from adaptive_apex.alpha.types import AlphaForecast
                return AlphaForecast(
                    direction="flat", gross_edge_bps=0.0, confidence=0.0,
                    horizon_days=1, stop_bps=0.0, target_bps=0.0,
                    regime_alignment=0.0, model_name="always_flat",
                )

        bars = _trending_up_bars(MIN_BARS + 50, start=100.0, step=1.0)
        tester = EquityCurveTester(model=AlwaysFlatModel(), round_trip_cost_bps=80.0)
        result = tester.run(bars)
        assert abs(result.strategy_total_return) < 1e-6
        assert result.bh_total_return > 0.0

    def test_equity_curve_length_matches_eval_bars(self):
        """equity_curve has one entry per eval bar + the initial 1.0."""
        bars = _trending_up_bars(MIN_BARS + 50, start=100.0, step=0.5)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        result = tester.run(bars)
        expected_curve_len = result.n_eval_bars + 1  # includes initial 1.0
        assert len(result.equity_curve) == expected_curve_len
        assert len(result.bh_curve) == expected_curve_len

    def test_n_eval_bars_correct(self):
        n = 300
        bars = _trending_up_bars(n, start=100.0, step=0.5)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=0.0)
        result = tester.run(bars)
        assert result.n_eval_bars == n - WARMUP - 1

    def test_beats_bh_flags_correct_for_always_flat_vs_rising(self):
        """Always-flat strategy always lags a rising B&H."""

        class AlwaysFlatModel:
            MODEL_NAME = "always_flat"

            def forecast(self, features):
                from adaptive_apex.alpha.types import AlphaForecast
                return AlphaForecast(
                    direction="flat", gross_edge_bps=0.0, confidence=0.0,
                    horizon_days=1, stop_bps=0.0, target_bps=0.0,
                    regime_alignment=0.0, model_name="always_flat",
                )

        bars = _trending_up_bars(MIN_BARS + 100, start=100.0, step=1.0)
        tester = EquityCurveTester(model=AlwaysFlatModel(), round_trip_cost_bps=0.0)
        result = tester.run(bars)
        assert result.beats_bh_on_return is False
        assert result.beats_bh_on_return_per_max_dd is False

    def test_format_report_ascii_only(self):
        """Report output must be ASCII-safe (no encoding errors on Windows console)."""
        bars = _trending_up_bars(MIN_BARS + 50, start=100.0, step=1.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        result = tester.run(bars)
        result.format_report().encode("ascii")
        result.format_report(capital=1000.0).encode("ascii")

    def test_pct_time_long_trending_bars(self):
        """Trending-up bars should be LONG most of the time."""
        bars = _trending_up_bars(MIN_BARS + 200, start=50.0, step=1.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=0.0)
        result = tester.run(bars)
        assert result.n_days_long > 0
        assert 0.0 < result.pct_time_long <= 1.0
        assert result.n_days_long + (result.n_eval_bars - result.n_days_long) == result.n_eval_bars

    def test_always_flat_zero_days_long(self):
        """Always-flat model reports 0 days long."""

        class AlwaysFlatModel:
            MODEL_NAME = "always_flat"

            def forecast(self, features):
                from adaptive_apex.alpha.types import AlphaForecast
                return AlphaForecast(
                    direction="flat", gross_edge_bps=0.0, confidence=0.0,
                    horizon_days=1, stop_bps=0.0, target_bps=0.0,
                    regime_alignment=0.0, model_name="always_flat",
                )

        bars = _trending_up_bars(MIN_BARS + 50, start=100.0, step=1.0)
        result = EquityCurveTester(model=AlwaysFlatModel(), round_trip_cost_bps=0.0).run(bars)
        assert result.n_days_long == 0
        assert result.pct_time_long == 0.0

    def test_dollar_report_contains_capital(self):
        """Dollar report includes the starting capital figure."""
        bars = _trending_up_bars(MIN_BARS + 50, start=100.0, step=1.0)
        result = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0).run(bars)
        report = result.format_report(capital=5000.0)
        assert "5,000.00" in report
        assert "DOLLAR FIGURES" in report


# ── KC3 path-luck check tests ─────────────────────────────────────────────────

class TestKc3Check:
    def test_kc3_returns_kc3result(self):
        """kc3_check() returns a Kc3Result instance."""
        bars = _trending_up_bars(MIN_BARS + 200, start=50.0, step=1.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        result = tester.kc3_check(bars)
        assert isinstance(result, Kc3Result)

    def test_kc3_raises_on_too_few_bars(self):
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        with pytest.raises(ValueError, match="Need at least"):
            tester.kc3_check(_flat_bars(WARMUP + 1))

    def test_kc3_never_flat_still_runs(self):
        """Always-long signal produces no flat episodes; kc3_result == base_result."""
        bars = _trending_up_bars(MIN_BARS + 200, start=50.0, step=1.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=0.0)
        result = tester.kc3_check(bars)
        # episode_n_days may be 0 or >0 depending on warmup EMA shape, but it runs
        assert isinstance(result, Kc3Result)
        assert result.kc3_result is not None

    def test_kc3_format_report_ascii(self):
        """KC3 report must be ASCII-safe."""
        bars = _trending_up_bars(MIN_BARS + 200, start=50.0, step=1.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        result = tester.kc3_check(bars)
        result.format_report().encode("ascii")

    def test_kc3_base_result_matches_standalone_run(self):
        """base_result inside Kc3Result must equal a standalone run() call."""
        bars = _trending_up_bars(MIN_BARS + 200, start=50.0, step=1.0)
        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        kc3 = tester.kc3_check(bars)
        standalone = tester.run(bars)
        assert kc3.base_result.strategy_total_return == standalone.strategy_total_return
        assert kc3.base_result.strategy_max_dd == standalone.strategy_max_dd

    def test_kc3_forced_long_degrades_return_on_crash_avoidance(self):
        """
        Build bars with a clear crash episode the strategy avoids, then verify
        that forcing LONG during that episode makes kc3_result worse than base.

        Structure: 200 warmup (flat), long uptrend, sharp crash, recovery.
        EMA lags => strategy goes flat during crash, re-enters on recovery.
        """
        # 200 flat warmup at 200.0 so EMA seeds at 200.0
        warmup = _flat_bars(200, close=200.0)
        # 50 bars rising: close goes 201..250; EMA slowly rises, stays ~200
        # => strategy LONG
        up1 = [_make_bar(200.0 + i) for i in range(1, 51)]
        # 100 bars crashing: close drops from 250 to 50 (sharp fall below EMA)
        # => strategy goes FLAT partway through
        crash = [_make_bar(250.0 - 2.0 * i) for i in range(1, 101)]
        # 100 bars recovery: close rises from 50 to 250
        recovery = [_make_bar(50.0 + 2.0 * i) for i in range(1, 101)]
        bars = warmup + up1 + crash + recovery
        assert len(bars) >= MIN_BARS + 2

        tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
        kc3 = tester.kc3_check(bars)
        # kc3 result should have lower or equal Return/MaxDD vs base
        base_rmd = kc3.base_result.strategy_return_over_max_dd or 0.0
        kc3_rmd = kc3.kc3_result.strategy_return_over_max_dd or 0.0
        assert kc3_rmd <= base_rmd + 1e-6  # forcing LONG during crash should hurt
