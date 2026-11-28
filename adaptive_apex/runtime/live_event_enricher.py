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

    # Rolling z-score lookback in 4H bars. Must match
    # adaptive_apex/features/h4.py:H4FeatureBuilder.ZSCORE_LOOKBACK and
    # adaptive_apex/indicators/indicator_engine.py:_H4State.ZSCORE_LOOKBACK.
    ZSCORE_LOOKBACK: int = 12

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
        closes_4h = [b.close for b in h4_bars]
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
                # Required by mean_reversion_v2; without it the strategy can never
                # trigger on live data (the h4 builder defaults a missing zscore to 0).
                "zscore_4h": self._zscore(closes_4h, self.ZSCORE_LOOKBACK),
            }
        )

        # INTERVAL THREAD (2026-08-13). Both intervals are held on this object
        # and were dropped at this return: the enricher knew the resolution of
        # every field it computed and the constructed event carried none of it,
        # so nothing downstream could tell a daily field from a 4h one except
        # by trusting the suffix in its name.
        #
        # ADDITIVE ONLY. No `_d` or `_4h` field is renamed or repurposed, and
        # nothing downstream is required to read these yet. §35's OBJ-OBS
        # cannot be constructed by a path that cannot state its resolution;
        # this is the live path becoming able to state it. One discard point,
        # so this covers live and paper-live both.
        enriched["interval_minutes_d"] = self.daily_interval_minutes
        enriched["interval_minutes_4h"] = self.h4_interval_minutes

        return enriched

    @staticmethod
    def _zscore(closes: list[float], lookback: int) -> float:
        """Z-score of the current close vs the population mean/std of the prior
        `lookback` closes (current bar excluded). 0.0 if insufficient data or zero
        variance. Matches indicator_engine._H4State.snapshot exactly.
        """
        prior = closes[-(lookback + 1):-1]
        if len(prior) < 2:
            return 0.0
        mean = sum(prior) / len(prior)
        var = sum((c - mean) ** 2 for c in prior) / len(prior)
        std = var ** 0.5
        if std <= 0.0:
            return 0.0
        return (closes[-1] - mean) / std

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