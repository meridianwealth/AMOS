from __future__ import annotations

from statistics import mean

from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.features.daily import DailyFeatures
from adaptive_apex.features.h4 import H4Features
from adaptive_apex.features.execution import ExecutionFeatures
from adaptive_apex.research.bar_data import Bar


# Must match H4FeatureBuilder.ZSCORE_LOOKBACK in adaptive_apex/features/h4.py
# AND _H4State.ZSCORE_LOOKBACK in adaptive_apex/indicators/indicator_engine.py.
# See audit Issue #22.
ZSCORE_LOOKBACK_M = 12


def _ema(values: list[float], period: int) -> float:
    if not values:
        raise ValueError("values must not be empty")
    if len(values) < period:
        return float(mean(values))

    k = 2.0 / (period + 1.0)
    ema_val = values[0]
    for v in values[1:]:
        ema_val = (v * k) + (ema_val * (1.0 - k))
    return float(ema_val)


def _true_range(curr: Bar, prev_close: float) -> float:
    return max(
        curr.high - curr.low,
        abs(curr.high - prev_close),
        abs(curr.low - prev_close),
    )


def _atr(bars: list[Bar], period: int) -> float:
    if len(bars) < 2:
        raise ValueError("Need at least 2 bars for ATR")

    trs = []
    for i in range(1, len(bars)):
        tr = _true_range(bars[i], bars[i - 1].close)
        trs.append(tr)

    if not trs:
        return 0.0

    if len(trs) < period:
        return float(mean(trs))

    return float(mean(trs[-period:]))


def _highest_high(bars: list[Bar], lookback: int) -> float:
    if not bars:
        raise ValueError("bars must not be empty")
    return max(bar.high for bar in bars[-lookback:])


def _adx_proxy(bars: list[Bar], period: int = 14) -> float:
    """
    Simple proxy for ADX.
    Not production-grade ADX. Good enough to build the calibration pipeline.
    """
    if len(bars) < period + 1:
        return 10.0

    closes = [b.close for b in bars[-(period + 1):]]
    diffs = [abs(closes[i] - closes[i - 1]) for i in range(1, len(closes))]
    avg_diff = mean(diffs) if diffs else 0.0
    avg_price = mean(closes)

    if avg_price <= 0:
        return 10.0

    normalized = (avg_diff / avg_price) * 1000.0
    return max(5.0, min(50.0, normalized))


def _zscore(current_close: float, prior_closes: list[float]) -> float:
    """
    Z-score of current_close vs the population mean/stddev of prior_closes.

    Returns 0.0 if the window has insufficient data or zero variance.
    Stays in lockstep with the production path in
    adaptive_apex/indicators/indicator_engine.py:_H4State.snapshot.
    """
    if len(prior_closes) < 2:
        return 0.0
    window_mean = sum(prior_closes) / len(prior_closes)
    var = sum((c - window_mean) ** 2 for c in prior_closes) / len(prior_closes)
    std = var ** 0.5
    if std <= 0.0:
        return 0.0
    return (current_close - window_mean) / std


class HistoricalFeatureBuilder:
    """
    Builds a FeatureBundle from historical daily and 4H bars.

    Bridge from real historical market data to the calibration dataset.

    NOTE: this mirrors logic from adaptive_apex/features/h4.py and
    adaptive_apex/features/daily.py. Those implementations have drifted
    before — when adding fields to H4Features or DailyFeatures, both
    builders must be updated in lockstep. See audit Issue #22 for the
    proper fix (unify into a single feature computation).
    """

    def build(
        self,
        daily_bars: list[Bar],
        h4_bars: list[Bar],
        spread_bps: float = 8.0,
        slippage_bps: float = 4.0,
        fees_bps: float = 10.0,
    ) -> FeatureBundle:
        if len(daily_bars) < 20:
            raise ValueError("Need at least 20 daily bars")
        if len(h4_bars) < 20:
            raise ValueError("Need at least 20 4H bars")

        daily_closes = [b.close for b in daily_bars]

        close_d = daily_bars[-1].close
        ema_50_d = _ema(daily_closes[-50:] if len(daily_closes) >= 50 else daily_closes, 50)
        ema_200_d = _ema(daily_closes[-200:] if len(daily_closes) >= 200 else daily_closes, 200)
        adx_14_d = _adx_proxy(daily_bars, period=14)
        atr_20_d = _atr(daily_bars, period=20)
        atr_pct = (atr_20_d / close_d) * 100.0 if close_d > 0 else 0.0
        trend_up = close_d > ema_200_d and ema_50_d > ema_200_d
        trend_strength = min(1.0, max(0.0, adx_14_d / 50.0))

        daily = DailyFeatures(
            close=close_d,
            ema_50=ema_50_d,
            ema_200=ema_200_d,
            adx_14=adx_14_d,
            atr_20=atr_20_d,
            atr_pct=atr_pct,
            trend_up=trend_up,
            trend_strength=trend_strength,
        )

        close_4h = h4_bars[-1].close
        highest_high_20_4h = (
            _highest_high(h4_bars[:-1], 20)
            if len(h4_bars) > 20
            else _highest_high(h4_bars, len(h4_bars))
        )
        atr_20_4h = _atr(h4_bars, period=20)
        true_range_4h = _true_range(h4_bars[-1], h4_bars[-2].close)
        volume_4h = h4_bars[-1].volume
        volume_sma_20_4h = (
            mean([b.volume for b in h4_bars[-20:]])
            if len(h4_bars) >= 20
            else mean([b.volume for b in h4_bars])
        )

        prev_high_available = highest_high_20_4h > 0.0
        breakout_distance_bps = (
            ((close_4h - highest_high_20_4h) / highest_high_20_4h) * 10000.0
            if highest_high_20_4h > 0.0
            else 0.0
        )
        breakout_up = prev_high_available and close_4h > highest_high_20_4h
        range_expansion = (
            true_range_4h >= (1.3 * atr_20_4h)
            if atr_20_4h > 0
            else False
        )
        volume_confirmed = (
            volume_4h >= (1.5 * volume_sma_20_4h)
            if volume_sma_20_4h > 0
            else False
        )

        # Z-score of current close vs the M bars BEFORE it.
        # Excludes the current bar from the window so we're comparing
        # "present" against "history", not against itself.
        if len(h4_bars) > ZSCORE_LOOKBACK_M:
            prior_closes_4h = [b.close for b in h4_bars[-(ZSCORE_LOOKBACK_M + 1):-1]]
        else:
            prior_closes_4h = [b.close for b in h4_bars[:-1]]
        zscore_4h = _zscore(close_4h, prior_closes_4h)

        h4 = H4Features(
            close=close_4h,
            highest_high_20=highest_high_20_4h,
            atr_20=atr_20_4h,
            true_range=true_range_4h,
            volume=volume_4h,
            volume_sma_20=volume_sma_20_4h,
            breakout_up=breakout_up,
            range_expansion=range_expansion,
            volume_confirmed=volume_confirmed,
            prev_high_available=prev_high_available,
            breakout_distance_bps=breakout_distance_bps,
            zscore=zscore_4h,
        )

        eqs = max(0.0, min(100.0, 100.0 - (spread_bps * 2.2)))
        tradeability_ok = eqs >= 65.0

        execution = ExecutionFeatures(
            spread_bps=float(spread_bps),
            fees_bps=float(fees_bps),
            slippage_bps=float(slippage_bps),
            eqs=eqs,
            tradeability_ok=tradeability_ok,
        )

        return FeatureBundle(
            daily=daily,
            h4=h4,
            execution=execution,
        )