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


class H4FeatureBuilder:
    """
    Builds 4H timing features for breakout/continuation logic.
    """

    def build(self, market_event: dict) -> H4Features:
        close = float(market_event["close_4h"])
        highest_high_20 = float(market_event["highest_high_20_4h"])
        atr_20 = float(market_event["atr_20_4h"])
        true_range = float(market_event["true_range_4h"])
        volume = float(market_event.get("volume_4h", 0.0))
        volume_sma_20 = float(market_event.get("volume_sma_20_4h", 0.0))
        prev_high_available = bool(market_event.get("prev_high_available_4h", highest_high_20 > 0.0))
        breakout_distance_bps = float(
            market_event.get(
                "breakout_distance_bps_4h",
                ((close - highest_high_20) / highest_high_20) * 10000.0
                if highest_high_20 > 0.0
                else 0.0,
            )
        )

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
        )
