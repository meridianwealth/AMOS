"""The three adapter defects the SGLN live run found (STRATEGY_HISTORY §45,
2026-09-17), pinned: bid/ask at the top level of the market event; a
symbol resolves to its conid on submit; and a caller that asks waits for
the fill (bounded) while every other caller keeps the immediate
acknowledgement."""

from __future__ import annotations

from adaptive_apex.connectors.ibkr_adapter import IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter


class _Market:
    def __init__(self):
        self.orders = []

    def get_market_event(self, symbol, conid=None):
        return {"ts": 1.0, "symbol": symbol, "source": "ibkr",
                "quote": {"bid": 6336.0, "ask": 6337.0, "mid": 6336.5,
                          "last": 6337.0},
                "spread_bps": 1.58, "raw_snapshot": {"6509": "D"},
                "conid": conid}

    def place_order(self, account_id, order):
        self.orders.append(order)
        return [{"order_id": "42", "order_status": "Submitted"}]


class _State:
    """Order status: Submitted on the first poll, Filled on the second."""

    def __init__(self):
        self.cfg = IBKRStateConfig(gateway_url="https://127.0.0.1:5000",
                                   account_id="DU1")
        self.polls = 0

        class _Resp:
            def __init__(self, j):
                self.status_code, self._j = 200, j

            def json(self):
                return self._j

        outer = self

        class _Sess:
            def get(self, url, timeout=None):
                outer.polls += 1
                if outer.polls == 1:
                    return _Resp({"order_status": "Submitted"})
                return _Resp({"order_status": "Filled",
                              "average_price": "6,329.59",
                              "last_execution_time_r": 1789657609000})
        self.s = _Sess()

    def _url(self, path):
        return self.cfg.gateway_url + path

    def get_broker_state(self):
        return {"orders": []}


def _adapter():
    a = LiveIBKRAdapter.__new__(LiveIBKRAdapter)
    a.market = _Market()
    a.state = _State()
    a.symbol_to_conid = {"SGLN": "86656185"}
    return a


def test_bid_ask_and_quote_mode_are_at_the_top_level():
    ev = _adapter().get_latest_market_event("SGLN")
    assert ev["bid"] == 6336.0 and ev["ask"] == 6337.0
    assert ev["quote_mode"] == "D"


def test_submit_by_symbol_resolves_the_conid():
    a = _adapter()
    out = a.submit_order({"symbol": "SGLN", "side": "BUY", "quantity": 18,
                          "order_type": "MKT"})
    assert a.market.orders[0]["orders"][0]["conid"] == 86656185
    # Without await_fill the caller gets the immediate acknowledgement.
    assert out["order_id"] == "42" and out["status"] == "Submitted"
    assert out["filled"] is False and a.state.polls == 0


def test_a_caller_that_asks_waits_for_the_fill_and_gets_the_price():
    a = _adapter()
    out = a.submit_order({"symbol": "SGLN", "side": "BUY", "quantity": 18,
                          "order_type": "MKT", "await_fill": True,
                          "fill_wait_s": 5.0})
    assert out["filled"] is True
    assert out["avg_fill_price"] == 6329.59
    assert out["status"] == "Filled" and a.state.polls == 2
