from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ForwardOutcome:
    """
    Realized forward outcome for one candidate trade.

    All return-like values are expressed in basis points (bps).
    """
    forward_return_bps: float
    max_favorable_bps: float
    max_adverse_bps: float
    hit_target: bool
    hit_stop: bool
    holding_period_bars: int
    exit_price: float
    exit_reason: str


def _price_to_bps(entry_price: float, other_price: float) -> float:
    """
    Convert a price move from entry_price to other_price into basis points.
    """
    if entry_price <= 0.0:
        raise ValueError("entry_price must be > 0")
    return ((other_price - entry_price) / entry_price) * 10000.0


def compute_forward_outcome(
    entry_price: float,
    future_prices: list[float],
    stop_bps: float,
    target_bps: float,
) -> ForwardOutcome:
    """
    Compute the realized forward outcome for a long-only trade.

    Rules:
    - Entry is assumed at entry_price.
    - future_prices are evaluated in order.
    - First touch wins:
        * if price >= target_price -> TAKE_PROFIT
        * if price <= stop_price   -> STOP_LOSS
    - If neither target nor stop is hit, exit at the final future price
      with exit_reason = TIME_EXIT.

    Parameters
    ----------
    entry_price:
        Filled entry price for the trade.
    future_prices:
        Ordered future prices after entry.
    stop_bps:
        Stop distance in basis points below entry.
    target_bps:
        Target distance in basis points above entry.

    Returns
    -------
    ForwardOutcome
    """
    if entry_price <= 0.0:
        raise ValueError("entry_price must be > 0")

    if not future_prices:
        raise ValueError("future_prices must not be empty")

    if stop_bps < 0.0:
        raise ValueError("stop_bps must be >= 0")

    if target_bps < 0.0:
        raise ValueError("target_bps must be >= 0")

    stop_price = entry_price * (1.0 - stop_bps / 10000.0)
    target_price = entry_price * (1.0 + target_bps / 10000.0)

    max_price = entry_price
    min_price = entry_price

    hit_target = False
    hit_stop = False

    exit_price = float(future_prices[-1])
    exit_reason = "TIME_EXIT"
    holding_period_bars = len(future_prices)

    for i, price in enumerate(future_prices):
        px = float(price)

        if px > max_price:
            max_price = px
        if px < min_price:
            min_price = px

        # For long-only logic, first touched level determines exit.
        if px >= target_price:
            hit_target = True
            exit_price = px
            exit_reason = "TAKE_PROFIT"
            holding_period_bars = i + 1
            break

        if px <= stop_price:
            hit_stop = True
            exit_price = px
            exit_reason = "STOP_LOSS"
            holding_period_bars = i + 1
            break

    forward_return_bps = _price_to_bps(entry_price, exit_price)
    max_favorable_bps = _price_to_bps(entry_price, max_price)
    max_adverse_bps = _price_to_bps(entry_price, min_price)

    return ForwardOutcome(
        forward_return_bps=forward_return_bps,
        max_favorable_bps=max_favorable_bps,
        max_adverse_bps=max_adverse_bps,
        hit_target=hit_target,
        hit_stop=hit_stop,
        holding_period_bars=holding_period_bars,
        exit_price=exit_price,
        exit_reason=exit_reason,
    )