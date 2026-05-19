from __future__ import annotations

from adaptive_apex.features.technical_indicators import (
    OHLCBar,
    adx,
    atr,
    ema,
    highest_high,
    sma,
)


class LiveEventEnricher:
    """
    Converts a raw live market event into the full Apex feature-input shape.

    It does not decide trades.
    It does not calculate edge.
    It only supplies dynamic feature inputs.
    """

    def __init__(
        self,
        daily_interval_minutes: int = 1440,
        h4_interval_minutes: int = 240,
    ):
        self.daily_interval_minutes = daily_interval_minutes
        self.h4_interval_minutes = h4_interval_minutes

    def enrich(self, adapter, market_event: dict) -> dict:
        symbol = str(market_event["symbol"])

        daily_bars = adapter.get_ohlc_bars(
            symbol=symbol,
            interval_minutes=self.daily_interval_minutes,
        )
        h4_bars = adapter.get_ohlc_bars(
            symbol=symbol,
            interval_minutes=self.h4_interval_minutes,
        )

        self._validate_bars(daily_bars, min_count=50, name="daily")
        self._validate_bars(h4_bars, min_count=20, name="4h")

        closes_d = [b.close for b in daily_bars]
        close_d = closes_d[-1]

        close_4h = h4_bars[-1].close
        volumes_4h = [b.volume for b in h4_bars]

        enriched = dict(market_event)
        enriched.update(
            {
                "close_d": close_d,
                "ema_50_d": ema(closes_d, 50),
                "ema_200_d": ema(closes_d, 200),
                "adx_14_d": adx(daily_bars, 14),
                "atr_20_d": atr(daily_bars, 20),
                "close_4h": close_4h,
                "highest_high_20_4h": highest_high(h4_bars, 20),
                "atr_20_4h": atr(h4_bars, 20),
                "true_range_4h": self._last_true_range(h4_bars),
                "volume_4h": h4_bars[-1].volume,
                "volume_sma_20_4h": sma(volumes_4h, 20),
            }
        )

        return enriched

    @staticmethod
    def _validate_bars(bars: list[OHLCBar], min_count: int, name: str) -> None:
        if len(bars) < min_count:
            raise RuntimeError(
                f"Not enough {name} bars for live enrichment: got {len(bars)}, need {min_count}"
            )

    @staticmethod
    def _last_true_range(bars: list[OHLCBar]) -> float:
        if len(bars) < 2:
            raise RuntimeError("Need at least 2 bars for true range")

        last = bars[-1]
        prev = bars[-2]
        return max(
            last.high - last.low,
            abs(last.high - prev.close),
            abs(last.low - prev.close),
        )