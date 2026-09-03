from __future__ import annotations

from pprint import pprint

from adaptive_apex.execution.live_kraken_adapter import KrakenLiveAdapter
from adaptive_apex.runtime.live_order_state import LiveOrderBook


class FakeKrakenAdapter(KrakenLiveAdapter):
    def __init__(self, raw_response: dict):
        self.raw_response = raw_response

    def connect(self) -> None:
        pass  # no-op

    def _private_request(self, path: str, data: dict | None = None) -> dict:
        if path != "QueryOrders":
            raise RuntimeError(f"Unexpected path in simulation: {path}")
        return self.raw_response


def main() -> None:
    print("=== PHASE 6L.2: SIMULATED ORDER SYNC ===")

    # ===== SIMULATED KRAKEN RESPONSE =====
    raw = {
        "OABC123": {
            "status": "closed",
            "vol": "0.001",
            "vol_exec": "0.001",
            "price": "65000.0",
            "cost": "65.0",
            "fee": "0.16",
            "opentm": 1777052000.0,
            "closetm": 1777052050.0,
            "descr": {
                "pair": "XBTUSD",
                "type": "buy",
                "ordertype": "market",
            },
        }
    }

    adapter = FakeKrakenAdapter(raw)

    print("\nSYNCING ORDER (SIMULATED)...")
    synced = adapter.sync_order("OABC123")

    print("\nNORMALIZED OUTPUT:")
    pprint(synced)

    print("\nAPPLYING TO LIVE ORDER BOOK...")
    book = LiveOrderBook()
    book.apply_order_status(synced)

    print("\nLOCAL STATE:")
    pprint(book.orders["OABC123"])

    # ===== HARD ASSERTIONS =====
    order = book.orders["OABC123"]

    assert order["status"] == "FILLED"
    assert order["filled_quantity"] == 0.001
    assert order["remaining_quantity"] == 0.0
    assert order["avg_fill_price"] == 65000.0
    assert order["is_terminal"] is True

    print("\nRESULT: SIMULATED_SYNC_PASS")
    print("=== PHASE 6L.2 COMPLETE ===")


if __name__ == "__main__":
    main()