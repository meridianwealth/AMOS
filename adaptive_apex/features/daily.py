from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Union

from adaptive_apex.contracts.resolution import AbsentField


class DailyFeatureInvalid(ValueError):
    """A REQUIRED daily input is missing, non-numeric or non-finite, or an
    optional one is present and malformed (F11 / CL-1195). Fatal, as
    `features.execution.ExecutionFeatureInvalid` is: a NaN ADX read as a
    trend strength of 0.0 is a manufactured number (R-TB-2)."""


def _required(event: dict, key: str, exc) -> float:
    if key not in event or event[key] is None:
        raise exc(f"{key} is missing; a required input is not defaulted")
    try:
        value = float(event[key])
    except (TypeError, ValueError) as e:
        raise exc(f"{key}={event[key]!r} is not numeric") from e
    if not math.isfinite(value):
        raise exc(f"{key}={value} is not finite (NaN/inf)")
    return value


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
    # other field above is. ~~Default 0.5 (neutral breadth) so existing
    # strategies/fixtures that never set breadth_advance_pct_d are
    # unaffected~~ *(struck 2026-12-10, F11 / CL-1195: a manufactured 0.5 was
    # appended to S023's thrust history as if measured.)* Absent, it is an
    # `AbsentField`: strategies that never read it are still unaffected, and
    # S023 (Zweig Breadth Thrust), the one reader, fails clearly (R-TB-2).
    breadth_advance_pct: Union[float, AbsentField] = AbsentField(
        "breadth_advance_pct", "breadth_advance_pct_d")


class DailyFeatureBuilder:
    """
    Builds slow regime features from daily inputs.
    For Phase 2, inputs may be precomputed values supplied in the event.
    """

    def build(self, market_event: dict) -> DailyFeatures:
        # F11 / CL-1195: required inputs are refused when missing, non-numeric
        # or non-finite; before, a NaN ADX built trend_strength 0.0
        # (max(0.0, nan) is 0.0) and a zero close an atr_pct of 0.0.
        e, bad = market_event, DailyFeatureInvalid
        close = _required(e, "close_d", bad)
        ema_50 = _required(e, "ema_50_d", bad)
        ema_200 = _required(e, "ema_200_d", bad)
        adx_14 = _required(e, "adx_14_d", bad)
        atr_20 = _required(e, "atr_20_d", bad)
        if close <= 0.0:
            raise bad(f"close_d={close} is not a price; atr_pct is not "
                      "defined and is not set to 0.0")
        if e.get("breadth_advance_pct_d") is None:
            breadth_advance_pct = AbsentField(
                "breadth_advance_pct", "breadth_advance_pct_d",
                "cross-sectional breadth is supplied on the event or not at all")
        else:
            breadth_advance_pct = _required(e, "breadth_advance_pct_d", bad)
            if not 0.0 <= breadth_advance_pct <= 1.0:
                raise bad(f"breadth_advance_pct_d={breadth_advance_pct} is "
                          "outside [0, 1]; it is a share of advancing issues")

        atr_pct = (atr_20 / close) * 100.0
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