from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DailyFeatures:
    close: float
    ema_50: float
    ema_200: float
    adx_14: float
    atr_20: float
    atr_pct: float
    trend_up: bool
    trend_strength: float
    # Cross-sectional breadth statistic (advances / (advances + declines)
    # across a universe, e.g. the S&P 500), precomputed and supplied on the
    # event — not derived from this instrument's own OHLC the way every
    # other field above is. Default 0.5 (neutral breadth) so existing
    # strategies/fixtures that never set breadth_advance_pct_d are
    # unaffected; only S023 (Zweig Breadth Thrust) reads this field.
    breadth_advance_pct: float = 0.5


class DailyFeatureBuilder:
    """
    Builds slow regime features from daily inputs.
    For Phase 2, inputs may be precomputed values supplied in the event.
    """

    def build(self, market_event: dict) -> DailyFeatures:
        close = float(market_event["close_d"])
        ema_50 = float(market_event["ema_50_d"])
        ema_200 = float(market_event["ema_200_d"])
        adx_14 = float(market_event["adx_14_d"])
        atr_20 = float(market_event["atr_20_d"])
        breadth_advance_pct = float(market_event.get("breadth_advance_pct_d", 0.5))

        atr_pct = (atr_20 / close) * 100.0 if close > 0 else 0.0
        trend_up = close > ema_200 and ema_50 > ema_200

        # Simple bounded regime strength proxy for now
        trend_strength = min(1.0, max(0.0, adx_14 / 50.0))

        return DailyFeatures(
            close=close,
            ema_50=ema_50,
            ema_200=ema_200,
            adx_14=adx_14,
            atr_20=atr_20,
            atr_pct=atr_pct,
            trend_up=trend_up,
            trend_strength=trend_strength,
            breadth_advance_pct=breadth_advance_pct,
        )