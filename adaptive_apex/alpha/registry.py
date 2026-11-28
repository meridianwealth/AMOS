"""
adaptive_apex/alpha/registry.py

Name-to-class lookup for ForecastModel implementations.

The kernel/pipeline uses this to instantiate the active strategy chosen
in config/system.yaml rather than hardcoding a class import. To add a
new strategy: implement BaseAlphaModel, then add one line here.

Deliberately lightweight: no metadata, no lifecycle, no instantiation
parameters. Strategies use their own defaults. Parameter tuning is a
separate concern not handled here.
"""

from __future__ import annotations

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel
from adaptive_apex.alpha.mean_reversion_v2 import MeanReversionForecastModel
from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3


_STRATEGY_REGISTRY: dict[str, type[BaseAlphaModel]] = {
    # R-BV-1 (2026-08-13): this strategy's replay/backtest results are
    # INVALID — it reads both the _d and _4h field families, which the replay
    # path computes from ONE series. It stays SELECTABLE and is not removed:
    # the classification is on the RESULTS, not on the code, and removing it
    # would destroy the evidence the classification rests on.
    "trend_breakout_v1": TrendBreakoutForecastModel,
    "mean_reversion_v2": MeanReversionForecastModel,
    "ema_regime_v3": EmaRegimeV3,
}


def get_strategy_class(name: str) -> type[BaseAlphaModel]:
    """
    Resolve a strategy name to its ForecastModel class.

    Raises ValueError with the list of available strategies if the
    name is unknown — clean error mode for typos in config.
    """
    if name not in _STRATEGY_REGISTRY:
        available = sorted(_STRATEGY_REGISTRY.keys())
        raise ValueError(
            f"Unknown strategy: {name!r}. Available: {available}"
        )
    return _STRATEGY_REGISTRY[name]


def list_available_strategies() -> list[str]:
    """Return sorted list of strategy names currently registered."""
    return sorted(_STRATEGY_REGISTRY.keys())