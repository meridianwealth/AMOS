from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AlphaForecast:
    """
    Canonical forward-looking alpha object.

    This is the object that should eventually replace fake/hardcoded
    strategy edge and label-derived kernel edge.
    """
    direction: str              # "long" or "flat"
    gross_edge_bps: float       # expected favorable move before costs
    confidence: float           # 0.0 .. 1.0
    horizon_days: int
    stop_bps: float
    target_bps: float
    regime_alignment: float     # 0.0 .. 1.0
    model_name: str