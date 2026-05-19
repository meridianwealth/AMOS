from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from adaptive_apex.runtime.trade_lifecycle import OpenPosition


@dataclass(frozen=True)
class TradeAttribution:
    symbol: str
    model_name: str

    entry_time: datetime
    exit_time: datetime
    exit_reason: str

    entry_price: float
    exit_price: float
    qty: float

    expected_net_edge_bps: float
    edge_to_cost: float
    trade_score: float

    realized_pnl_quote: float
    realized_return_bps: float


def build_trade_attribution(position: OpenPosition) -> TradeAttribution:
    if position.state != "CLOSED":
        raise ValueError("Position must be CLOSED before attribution can be built.")

    realized_pnl_quote = (float(position.exit_price) - float(position.entry_price)) * float(position.qty)
    realized_return_bps = (
        ((float(position.exit_price) - float(position.entry_price)) / float(position.entry_price)) * 10000.0
        if position.entry_price > 0 else 0.0
    )

    return TradeAttribution(
        symbol=position.symbol,
        model_name=position.model_name,
        entry_time=position.entry_time,
        exit_time=position.exit_time,
        exit_reason=position.exit_reason,
        entry_price=position.entry_price,
        exit_price=position.exit_price,
        qty=position.qty,
        expected_net_edge_bps=position.expected_net_edge_bps,
        edge_to_cost=position.edge_to_cost,
        trade_score=position.trade_score,
        realized_pnl_quote=realized_pnl_quote,
        realized_return_bps=realized_return_bps,
    )