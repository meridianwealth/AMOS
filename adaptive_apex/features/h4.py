from __future__ import annotations

from dataclasses import dataclass
from typing import Union

from adaptive_apex.contracts.resolution import AbsentField
from adaptive_apex.features.daily import _required


class H4FeatureInvalid(ValueError):
    """A REQUIRED 4h input is missing, non-numeric or non-finite, or an
    optional one is present and malformed (F11 / CL-1195). Fatal, as
    `features.execution.ExecutionFeatureInvalid` is (R-TB-2)."""


_TRUE, _FALSE = ("true", "1", "yes"), ("false", "0", "no")


def _flag(raw, key: str) -> bool:
    """A boolean input read strictly. `bool("false")` is True, which is how a
    serialised flag used to read as set (F11 / CL-1195)."""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)) and raw in (0, 1):
        return bool(raw)
    if isinstance(raw, str) and raw.strip().lower() in _TRUE + _FALSE:
        return raw.strip().lower() in _TRUE
    raise H4FeatureInvalid(f"{key}={raw!r} is not a boolean")


def _optional(event: dict, key: str, field: str):
    """The input's finite value, or an `AbsentField` when it is not on the event."""
    if event.get(key) is None:
        return AbsentField(field, key)
    return _required(event, key, H4FeatureInvalid)


@dataclass(frozen=True)
class H4Features:
    close: float
    highest_high_20: float
    atr_20: float
    true_range: float
    # F11 / CL-1195: an `AbsentField` when the event carries no volume pair
    # (then `volume_confirmed` is absent too, not False), and `zscore` below
    # when the event carries no zscore_4h — never 0.0 (R-TB-2).
    volume: Union[float, AbsentField]
    volume_sma_20: Union[float, AbsentField]
    breakout_up: bool
    range_expansion: bool
    volume_confirmed: Union[bool, AbsentField]
    prev_high_available: bool
    breakout_distance_bps: float
    # Rolling z-score of close vs the prior M-bar close distribution.
    # Used by mean_reversion_v2 to detect extreme drawdowns.
    # Lookback M = H4FeatureBuilder.ZSCORE_LOOKBACK (= 12 bars = 48h).
    zscore: Union[float, AbsentField]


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
        # F11 / CL-1195: required inputs refused when missing or non-finite;
        # optional ones marked absent, never 0.0; the flag read strictly.
        e, bad = market_event, H4FeatureInvalid
        close = _required(e, "close_4h", bad)
        highest_high_20 = _required(e, "highest_high_20_4h", bad)
        atr_20 = _required(e, "atr_20_4h", bad)
        true_range = _required(e, "true_range_4h", bad)
        volume = _optional(e, "volume_4h", "volume")
        volume_sma_20 = _optional(e, "volume_sma_20_4h", "volume_sma_20")
        prev_high_available = (
            _flag(e["prev_high_available_4h"], "prev_high_available_4h")
            if e.get("prev_high_available_4h") is not None
            else highest_high_20 > 0.0)
        if e.get("breakout_distance_bps_4h") is not None:
            breakout_distance_bps = _required(e, "breakout_distance_bps_4h", bad)
        else:
            breakout_distance_bps = (
                ((close - highest_high_20) / highest_high_20) * 10000.0
                if highest_high_20 > 0.0 else 0.0)

        # zscore is pre-computed by IndicatorEngine._H4State (which holds
        # the rolling close window). ~~Default 0.0 is a defensive fallback~~
        # (struck 2026-12-10, CL-1195): a 0.0 reads as "at the mean"; absent,
        # it is an AbsentField and mean_reversion_v2 fails clearly.
        zscore = _optional(e, "zscore_4h", "zscore")

        breakout_up = prev_high_available and close > highest_high_20
        range_expansion = true_range >= (1.3 * atr_20) if atr_20 > 0 else False
        if isinstance(volume, AbsentField) or isinstance(volume_sma_20, AbsentField):
            volume_confirmed = AbsentField(
                "volume_confirmed", "volume_4h/volume_sma_20_4h",
                "no volume pair on the event")
        else:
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