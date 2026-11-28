from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OHLCBar:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


def ema(values: list[float], period: int) -> float:
    if not values:
        raise ValueError("ema requires at least one value")
    alpha = 2.0 / (period + 1.0)
    value = float(values[0])
    for x in values[1:]:
        value = alpha * float(x) + (1.0 - alpha) * value
    return value


def true_ranges(bars: list[OHLCBar]) -> list[float]:
    if len(bars) < 2:
        return []
    trs: list[float] = []
    prev_close = bars[0].close
    for bar in bars[1:]:
        tr = max(
            bar.high - bar.low,
            abs(bar.high - prev_close),
            abs(bar.low - prev_close),
        )
        trs.append(float(tr))
        prev_close = bar.close
    return trs


def atr(bars: list[OHLCBar], period: int) -> float:
    trs = true_ranges(bars)
    if not trs:
        raise ValueError("atr requires at least two bars")
    sample = trs[-period:] if len(trs) >= period else trs
    return sum(sample) / len(sample)


def adx(bars: list[OHLCBar], period: int = 14) -> float:
    """
    MVP ADX implementation using Wilder-style directional movement smoothing.
    Good enough for live feature generation. Not a research-grade replacement.
    """
    if len(bars) < period + 2:
        return 0.0

    plus_dm: list[float] = []
    minus_dm: list[float] = []
    tr_list: list[float] = []

    for i in range(1, len(bars)):
        current = bars[i]
        prev = bars[i - 1]

        up_move = current.high - prev.high
        down_move = prev.low - current.low

        plus_dm.append(up_move if up_move > down_move and up_move > 0 else 0.0)
        minus_dm.append(down_move if down_move > up_move and down_move > 0 else 0.0)

        tr_list.append(
            max(
                current.high - current.low,
                abs(current.high - prev.close),
                abs(current.low - prev.close),
            )
        )

    dx_values: list[float] = []

    for i in range(period, len(tr_list) + 1):
        tr_sum = sum(tr_list[i - period : i])
        if tr_sum <= 0:
            continue

        plus_di = 100.0 * sum(plus_dm[i - period : i]) / tr_sum
        minus_di = 100.0 * sum(minus_dm[i - period : i]) / tr_sum

        denom = plus_di + minus_di
        if denom <= 0:
            continue

        dx = 100.0 * abs(plus_di - minus_di) / denom
        dx_values.append(dx)

    if not dx_values:
        return 0.0

    sample = dx_values[-period:] if len(dx_values) >= period else dx_values
    return sum(sample) / len(sample)


def highest_high(bars: list[OHLCBar], period: int) -> float:
    if not bars:
        raise ValueError("highest_high requires bars")
    sample = bars[-period:] if len(bars) >= period else bars
    return max(bar.high for bar in sample)


def sma(values: list[float], period: int) -> float:
    if not values:
        raise ValueError("sma requires values")
    sample = values[-period:] if len(values) >= period else values
    return sum(sample) / len(sample)