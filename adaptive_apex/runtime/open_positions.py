from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class OpenPaperPosition:
    symbol: str
    venue: str
    quantity: float
    entry_price: float
    entry_ts: str
    stop_bps: float
    target_bps: float
    horizon_days: int
    model_name: str
    expected_gross_edge_bps: float
    expected_cost_bps: float
    expected_net_edge_bps: float
    expected_edge_to_cost: float
    realistic_net_edge_bps: float
    realistic_edge_to_cost: float
    # The event ordinal this position was entered on. Held on the position, not
    # recomputed, so entry, exit and snapshot all derive the same trade_id
    # (open item #30). Mirrors BacktestPosition.entry_bar_index.
    entry_bar_index: int = 0


class OpenPositionBook:
    """
    Operational store of currently open paper positions.

    Owns:
    - one open position per symbol
    - lifecycle state needed between events

    Does not own:
    - portfolio accounting
    - fill simulation
    - strategy logic
    """

    def __init__(self):
        self._positions: dict[str, OpenPaperPosition] = {}

    def has_open_position(self, symbol: str) -> bool:
        return symbol in self._positions

    def get(self, symbol: str) -> Optional[OpenPaperPosition]:
        return self._positions.get(symbol)

    def open(self, position: OpenPaperPosition) -> None:
        if position.symbol in self._positions:
            raise ValueError(f"Position already open for {position.symbol}")
        self._positions[position.symbol] = position

    def close(self, symbol: str) -> Optional[OpenPaperPosition]:
        return self._positions.pop(symbol, None)

    def all_positions(self) -> list[OpenPaperPosition]:
        return list(self._positions.values())