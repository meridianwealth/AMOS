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

    # The quote this order was placed against — family E2-4, added 2026-08-07.
    # **Apex recorded the receipt and never the shop window.** `avg_fill_price`
    # has been here since Milestone 7; the bid and ask beside it have not, so
    # there was nothing to measure an effective spread against and cost was
    # priced from quotes rather than from fills.
    #
    # Optional, because an order placed before a quote was captured is still a
    # real order — and an execution with no quote is reported as unmeasurable
    # rather than as clean.
    quote_bid: Optional[float] = None
    quote_ask: Optional[float] = None
    quote_ts: Optional[str] = None

    # F28 / CL-1085 (R-CL1085-1 B2, ledger addendum 1911): the order's ROLE. A venue-held
    # protective stop carries `live_stops.ROLE_PROTECTIVE`, which the kill switch, the
    # suspension response and the dead-man read to SPARE it. None for every other order.
    role: Optional[str] = None


class LiveOrderBook:
    def __init__(self):
        self._orders: dict[str, LiveOrder | dict] = {}

    @property
    def orders(self) -> dict:
        return self._orders

    def upsert(self, order: LiveOrder) -> None:
        self._orders[order.order_id] = order

    def get(self, order_id: str) -> Optional[LiveOrder | dict]:
        return self._orders.get(order_id)

    def all_orders(self) -> list[LiveOrder | dict]:
        return list(self._orders.values())

    def open_orders(self) -> list[LiveOrder | dict]:
        terminal = {"FILLED", "CANCELLED", "CANCELED", "REJECTED", "EXPIRED"}

        result = []
        for order in self._orders.values():
            status = order["status"] if isinstance(order, dict) else order.status
            if status not in terminal:
                result.append(order)

        return result

    #: Statuses an order never leaves (F23, 2026-10-07).
    TERMINAL = frozenset({"FILLED", "CANCELLED", "CANCELED", "REJECTED", "EXPIRED"})

    def apply_order_status(self, synced_order: dict) -> None:
        order_id = synced_order["order_id"]
        status_data = synced_order["status"]

        existing = self._orders.get(order_id)

        # STATE MOVES FORWARD ONLY (F23, 2026-10-07; addendum 447 F2, the
        # REWOUND class — proposed as `CP-RACE-REWIND` and never filed). A
        # lagged lookup inside the venue's eventual-consistency window answers
        # `PENDING_LOOKUP` with no quantity fields
        # (`live_kraken_adapter.get_order_status`), and this method wrote it
        # over an applied FILLED — the book read PENDING_LOOKUP / 0.0 while the
        # lifecycle stayed OPEN. A terminal status is never replaced by a
        # non-terminal one, and a filled quantity never shrinks; the refused
        # answer is counted so a venue that keeps contradicting itself shows.
        if existing is not None:
            old_status = existing["status"] if isinstance(existing, dict) else existing.status
            new_status = status_data.get("status", "UNKNOWN")
            if old_status in self.TERMINAL and new_status not in self.TERMINAL:
                self.rewinds_refused = getattr(self, "rewinds_refused", 0) + 1
                return
            old_filled = float((existing.get("filled_quantity") if isinstance(existing, dict)
                                else existing.filled_quantity) or 0.0)
            if float(status_data.get("filled_quantity", old_filled) or 0.0) < old_filled:
                self.rewinds_refused = getattr(self, "rewinds_refused", 0) + 1
                return

        if isinstance(existing, LiveOrder):
            existing.status = status_data.get("status", "UNKNOWN")
            existing.filled_quantity = status_data.get("filled_quantity", 0.0)
            existing.avg_fill_price = status_data.get("avg_fill_price", 0.0)
            existing.fill_ts = str(
                status_data.get("close_time") or status_data.get("open_time") or ""
            )
            return

        if order_id not in self._orders:
            self._orders[order_id] = {
                "order_id": order_id,
                "broker": synced_order.get("broker"),
                "status": "UNKNOWN",
                "fills": [],
            }

        order = self._orders[order_id]

        order["status"] = status_data.get("status", "UNKNOWN")
        order["filled_quantity"] = status_data.get("filled_quantity", 0.0)
        order["remaining_quantity"] = status_data.get("remaining_quantity", 0.0)
        order["avg_fill_price"] = status_data.get("avg_fill_price", 0.0)
        order["fee"] = status_data.get("fee", 0.0)
        order["raw_status"] = status_data.get("raw_status")
        order["last_sync"] = status_data

        if synced_order.get("fills"):
            order["fills"] = synced_order["fills"]

        terminal_statuses = {"FILLED", "CANCELLED", "CANCELED", "EXPIRED", "REJECTED"}
        order["is_terminal"] = order["status"] in terminal_statuses