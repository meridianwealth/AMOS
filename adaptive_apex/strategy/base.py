from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StrategyConfig:
    """
    Strategy config should only define how approved trades are expressed.

    It should not define edge assumptions or economics thresholds.
    """
    qty: float = 0.01
    notional: float = 1000.0
    entry_offset_bps: float = 0.0
    time_in_force: str = "GTC"
    allow_partial_fills: bool = True