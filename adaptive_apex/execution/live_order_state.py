from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class LiveOrder:
    order_id: str
    symbol: str
    venue: str
    side: str
    quantity: float
    status: str
    submitted_ts: str
    avg_fill_price: Optional[float] = None
    filled_quantity: float = 0.0
    fill_ts: Optional[str] = None


class LiveOrderBook:
    def __init__(self):
        self._orders: dict[str, LiveOrder] = {}

    def upsert(self, order: LiveOrder) -> None:
        self._orders[order.order_id] = order

    def get(self, order_id: str) -> Optional[LiveOrder]:
        return self._orders.get(order_id)

    def all_orders(self) -> list[LiveOrder]:
        return list(self._orders.values())

    def open_orders(self) -> list[LiveOrder]:
        return [
            o for o in self._orders.values()
            if o.status not in {"FILLED", "CANCELED", "REJECTED"}
        ]