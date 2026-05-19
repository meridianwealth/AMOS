from adaptive_apex.execution.live_kraken_adapter import KrakenLiveAdapter
from adaptive_apex.runtime.live_order_state import LiveOrderBook


class FakeKrakenAdapter(KrakenLiveAdapter):
    def __init__(self, raw_response):
        self.raw_response = raw_response

    def _private_request(self, path: str, data: dict | None = None) -> dict:
        assert path == "QueryOrders"
        return self.raw_response


def test_kraken_closed_order_normalizes_to_filled():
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
    status = adapter.get_order_status("OABC123")
    fills = adapter.get_order_fills("OABC123")

    assert status["status"] == "FILLED"
    assert status["filled_quantity"] == 0.001
    assert status["remaining_quantity"] == 0.0
    assert status["avg_fill_price"] == 65000.0

    assert len(fills) == 1
    assert fills[0]["quantity"] == 0.001
    assert fills[0]["price"] == 65000.0
    assert fills[0]["fee"] == 0.16


def test_kraken_open_order_has_no_fills():
    raw = {
        "OOPEN123": {
            "status": "open",
            "vol": "0.002",
            "vol_exec": "0.000",
            "price": "0.0",
            "cost": "0.0",
            "fee": "0.0",
            "opentm": 1777052000.0,
            "descr": {
                "pair": "XBTUSD",
                "type": "buy",
                "ordertype": "limit",
            },
        }
    }

    adapter = FakeKrakenAdapter(raw)
    status = adapter.get_order_status("OOPEN123")
    fills = adapter.get_order_fills("OOPEN123")

    assert status["status"] == "OPEN"
    assert status["filled_quantity"] == 0.0
    assert status["remaining_quantity"] == 0.002
    assert fills == []


def test_live_order_book_applies_synced_status():
    synced = {
        "order_id": "OABC123",
        "broker": "kraken",
        "status": {
            "status": "FILLED",
            "filled_quantity": 0.001,
            "remaining_quantity": 0.0,
            "avg_fill_price": 65000.0,
            "fee": 0.16,
            "raw_status": "closed",
        },
        "fills": [
            {
                "order_id": "OABC123",
                "quantity": 0.001,
                "price": 65000.0,
                "fee": 0.16,
            }
        ],
    }

    book = LiveOrderBook()
    book.apply_order_status(synced)

    order = book.orders["OABC123"]

    assert order["status"] == "FILLED"
    assert order["filled_quantity"] == 0.001
    assert order["remaining_quantity"] == 0.0
    assert order["avg_fill_price"] == 65000.0
    assert order["fee"] == 0.16
    assert order["is_terminal"] is True
    assert len(order["fills"]) == 1