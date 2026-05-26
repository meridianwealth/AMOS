from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class H4Features:
    close: float
    highest_high_20: float
    atr_20: float
    true_range: float
    volume: float
    volume_sma_20: float
    breakout_up: bool
    range_expansion: bool
    volume_confirmed: bool
    prev_high_available: bool
    breakout_distance_bps: float
    # Rolling z-score of close vs the prior M-bar close distribution.
    # Used by mean_reversion_v2 to detect extreme drawdowns.
    # Lookback M = H4FeatureBuilder.ZSCORE_LOOKBACK (= 12 bars = 48h).
    zscore: float


class H4FeatureBuilder:
    """
    Builds 4H timing features for breakout/continuation logic.

    ARCHITECTURAL NOTE: feature math here must stay in lockstep with
    adaptive_apex/research/historical_features.py:HistoricalFeatureBuilder
    and adaptive_apex/indicators/indicator_engine.py:_H4State. Any new
    field added to H4Features must be computed in all three places in
    the same commit. See audit Issue #22.
    """

    ZSCORE_LOOKBACK: int = 12  # 4H bars (= 48 hours)

    def build(self, market_event: dict) -> H4Features:
        close = float(market_event["close_4h"])
        highest_high_20 = float(market_event["highest_high_20_4h"])
        atr_20 = float(market_event["atr_20_4h"])
        true_range = float(market_event["true_range_4h"])
        volume = float(market_event.get("volume_4h", 0.0))
        volume_sma_20 = float(market_event.get("volume_sma_20_4h", 0.0))
        prev_high_available = bool(
            market_event.get("prev_high_available_4h", highest_high_20 > 0.0)
        )
        breakout_distance_bps = float(
            market_event.get(
                "breakout_distance_bps_4h",
                ((close - highest_high_20) / highest_high_20) * 10000.0
                if highest_high_20 > 0.0
                else 0.0,
            )
        )

        # zscore is pre-computed by IndicatorEngine._H4State (which holds
        # the rolling close window). Default 0.0 is a defensive fallback;
        # in production the dict always carries zscore_4h.
        zscore = float(market_event.get("zscore_4h", 0.0))

        breakout_up = prev_high_available and close > highest_high_20
        range_expansion = true_range >= (1.3 * atr_20) if atr_20 > 0 else False
        volume_confirmed = volume >= (1.5 * volume_sma_20) if volume_sma_20 > 0 else False

        return H4Features(
            close=close,
            highest_high_20=highest_high_20,
            atr_20=atr_20,
            true_range=true_range,
            volume=volume,
            volume_sma_20=volume_sma_20,
            breakout_up=breakout_up,
            range_expansion=range_expansion,
            volume_confirmed=volume_confirmed,
            prev_high_available=prev_high_available,
            breakout_distance_bps=breakout_distance_bps,
            zscore=zscore,
        )