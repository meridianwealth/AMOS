"""LiveIBKRAdapter tests — all against a mocked IBKR session, no live
gateway or network access. Exercises the fixes made while bringing this
connector to an actually-tested state: the previously-missing
`get_ohlc_bars` (the class could not even be instantiated before), the
order-confirmation/reply flow `submit_order` was silently skipping, and the
state-provider endpoint mappings.
"""

from __future__ import annotations

import pytest

from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter, IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateProvider, IBKRStateConfig
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json_data = json_data
        self.text = ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._json_data


def _adapter(symbol_to_conid=None):
    market_cfg = IBKRConfig(gateway_url="https://localhost:5000")
    state_cfg = IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123")
    if symbol_to_conid is None:
        symbol_to_conid = {"AAPL": "265598"}
    return LiveIBKRAdapter(market_cfg, state_cfg, symbol_to_conid)


def test_adapter_is_instantiable():
    """Regression test for the bug found 2026-07-31: LiveIBKRAdapter could
    not be instantiated at all - get_ohlc_bars was declared abstract on
    LiveAdapterBase but never implemented here."""
    adapter = _adapter()
    assert adapter is not None


def test_connect_raises_when_not_authenticated(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(adapter.market.s, "get", lambda *a, **k: _FakeResponse(
        json_data={"authenticated": False}
    ))
    with pytest.raises(RuntimeError, match="not authenticated"):
        adapter.connect()


def test_smoke_test_raises_when_not_authenticated(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(adapter.market.s, "get", lambda *a, **k: _FakeResponse(
        json_data={"authenticated": False}
    ))
    with pytest.raises(RuntimeError, match="not authenticated"):
        adapter.smoke_test()


def test_smoke_test_passes_when_authenticated(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(adapter.market.s, "get", lambda *a, **k: _FakeResponse(
        json_data={"authenticated": True}
    ))
    adapter.smoke_test()  # does not raise


def test_connect_succeeds_via_tickle_and_auth_status_only(monkeypatch):
    """Regression test for the bug found live 2026-07-31: connect() used to
    also call heartbeat(), which hits GET /v1/api/iserver/heartbeat - a
    REST endpoint that does not exist (IBKR only exposes heartbeat as a
    WebSocket keepalive message, confirmed via a genuine 404 against a real
    running gateway). connect() must succeed using only tickle() +
    is_authenticated(), and must not call heartbeat() at all."""
    adapter = _adapter()
    calls = []

    def fake_get(url, *a, **k):
        calls.append(url)
        if "heartbeat" in url:
            return _FakeResponse(status_code=404)
        return _FakeResponse(json_data={"authenticated": True})

    monkeypatch.setattr(adapter.market.s, "get", fake_get)
    adapter.connect()  # does not raise, even though heartbeat would 404
    assert not any("heartbeat" in url for url in calls)


# ---- get_ohlc_bars -------------------------------------------------------

def test_get_ohlc_bars_parses_history_response(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(adapter.market.s, "get", lambda *a, **k: _FakeResponse(
        json_data={"data": [
            {"t": 1000, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.5, "v": 500.0},
            {"t": 2000, "o": 100.5, "h": 102.0, "l": 100.0, "c": 101.5, "v": 600.0},
        ]}
    ))
    bars = adapter.get_ohlc_bars("AAPL", interval_minutes=5)
    assert len(bars) == 2
    assert bars[0].close == 100.5
    assert bars[1].volume == 600.0


def test_get_ohlc_bars_raises_on_unsupported_interval():
    adapter = _adapter()
    with pytest.raises(ValueError, match="Unsupported interval_minutes"):
        adapter.get_ohlc_bars("AAPL", interval_minutes=7)


def test_get_ohlc_bars_raises_when_symbol_has_no_conid():
    adapter = _adapter(symbol_to_conid={})
    with pytest.raises(ValueError, match="No IBKR conid configured"):
        adapter.get_ohlc_bars("AAPL", interval_minutes=5)


def test_get_ohlc_bars_raises_on_empty_data(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(adapter.market.s, "get", lambda *a, **k: _FakeResponse(
        json_data={"data": []}
    ))
    with pytest.raises(RuntimeError, match="no rows"):
        adapter.get_ohlc_bars("AAPL", interval_minutes=5)


# ---- submit_order confirmation flow --------------------------------------

def test_submit_order_returns_immediately_when_no_confirmation_needed(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        adapter.market.s, "post",
        lambda *a, **k: _FakeResponse(json_data=[{"order_id": "1", "order_status": "Submitted"}]),
    )
    result = adapter.submit_order({"conid": "265598", "side": "BUY", "quantity": 1})
    assert result["order_id"] == "1"
    assert result["status"] == "Submitted"


def test_submit_order_resolves_a_single_confirmation_question(monkeypatch):
    """Regression test: the original submit_order never checked for IBKR's
    confirmation-question response shape at all - every real order needing
    confirmation (common for first-time orders) would have silently
    returned an 'UNKNOWN' status without ever actually being placed."""
    adapter = _adapter()
    calls = {"post": 0}

    def fake_post(url, **kwargs):
        calls["post"] += 1
        if "/reply/" in url:
            return _FakeResponse(json_data=[{"order_id": "42", "order_status": "Submitted"}])
        return _FakeResponse(json_data=[{"id": "q1", "message": ["confirm size?"]}])

    monkeypatch.setattr(adapter.market.s, "post", fake_post)
    result = adapter.submit_order({"conid": "265598", "side": "BUY", "quantity": 1})
    assert result["order_id"] == "42"
    assert calls["post"] == 2  # place_order + one reply


def test_submit_order_raises_if_confirmation_never_resolves(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        adapter.market.s, "post",
        lambda *a, **k: _FakeResponse(json_data=[{"id": "q1", "message": ["confirm?"]}]),
    )
    with pytest.raises(RuntimeError, match="did not resolve"):
        adapter.submit_order({"conid": "265598", "side": "BUY", "quantity": 1})


def test_submit_order_posts_wrapped_body_to_plural_orders_endpoint(monkeypatch):
    """Regression test for the bug found live 2026-07-31: place_order() used
    to POST the {"orders": [...]}-wrapped body to the SINGULAR
    /iserver/account/{accountId}/order endpoint. That endpoint is IBKR's
    documented path for modifying an existing order by ID, not placing a
    new one - it rejected the wrapped body live with a genuine 400
    ("conid or conidex is required"). IBKR's own tutorials (market/limit/
    stop, bracket, OCA, algo) consistently use the PLURAL /orders endpoint
    with the wrapped body for new-order placement; confirmed live
    post-fix that this combination returns the same valid confirmation
    question the singular+unwrapped combination happened to also produce."""
    adapter = _adapter()
    captured = {}

    def fake_post(url, json=None, **kwargs):
        captured["url"] = url
        captured["json"] = json
        return _FakeResponse(json_data=[{"order_id": "42", "order_status": "Submitted"}])

    monkeypatch.setattr(adapter.market.s, "post", fake_post)
    adapter.submit_order({"conid": "265598", "side": "BUY", "quantity": 1})

    assert captured["url"].endswith("/iserver/account/U123/orders")
    assert not captured["url"].endswith("/order")
    assert "orders" in captured["json"]
    assert isinstance(captured["json"]["orders"], list)
    assert captured["json"]["orders"][0]["conid"] == 265598


def test_submit_order_sends_conid_as_int_not_string(monkeypatch):
    """Regression test for the bug found live 2026-07-31: submit_order()
    forwarded conid straight from order_request without type coercion.
    Every other part of this codebase deliberately types conid as a
    string (symbol_to_conid: dict[str, str], GET-based endpoints), which
    is correct there - but IBKR's /orders POST body strictly requires
    conid as a JSON number. A string conid produced a genuine 400
    ("orders request includes parameter with incorrect type") against the
    real gateway; the same request with conid as an int was accepted."""
    adapter = _adapter()
    captured = {}

    def fake_post(url, json=None, **kwargs):
        captured["json"] = json
        return _FakeResponse(json_data=[{"order_id": "42", "order_status": "Submitted"}])

    monkeypatch.setattr(adapter.market.s, "post", fake_post)
    adapter.submit_order({"conid": "265598", "side": "BUY", "quantity": 1})

    sent_conid = captured["json"]["orders"][0]["conid"]
    assert isinstance(sent_conid, int)
    assert sent_conid == 265598


def test_submit_order_requires_conid():
    adapter = _adapter()
    with pytest.raises(ValueError, match="requires conid"):
        adapter.submit_order({"side": "BUY", "quantity": 1})


def test_submit_order_requires_account_id():
    market_cfg = IBKRConfig(gateway_url="https://localhost:5000")
    state_cfg = IBKRStateConfig(gateway_url="https://localhost:5000", account_id=None)
    adapter = LiveIBKRAdapter(market_cfg, state_cfg, {"AAPL": "265598"})
    with pytest.raises(ValueError, match="account_id is required"):
        adapter.submit_order({"conid": "265598", "side": "BUY", "quantity": 1})


# ---- state provider -------------------------------------------------------

def test_account_summary_parses_equity_and_cash(monkeypatch):
    provider = IBKRStateProvider(
        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123")
    )
    monkeypatch.setattr(provider.s, "get", lambda *a, **k: _FakeResponse(json_data={
        "netliquidation": {"amount": 10000.0, "currency": "USD"},
        "totalcashvalue": {"amount": 5000.0, "currency": "USD"},
    }))
    summary = provider._account_summary()
    assert summary["equity"] == 10000.0
    assert summary["cash"] == 5000.0
    assert summary["currency"] == "USD"


def test_account_summary_returns_none_fields_without_account_id():
    provider = IBKRStateProvider(
        IBKRStateConfig(gateway_url="https://localhost:5000", account_id=None)
    )
    summary = provider._account_summary()
    assert summary == {"equity": None, "cash": None, "currency": None}


def test_orders_parses_response(monkeypatch):
    provider = IBKRStateProvider(
        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123")
    )
    monkeypatch.setattr(provider.s, "get", lambda *a, **k: _FakeResponse(
        json_data={"orders": [{"order_id": "1", "symbol": "AAPL"}]}
    ))
    orders = provider._orders()
    assert orders == [{"order_id": "1", "symbol": "AAPL"}]


def test_fills_recent_parses_response(monkeypatch):
    provider = IBKRStateProvider(
        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123")
    )
    monkeypatch.setattr(provider.s, "get", lambda *a, **k: _FakeResponse(
        json_data=[{"execution_id": "e1", "symbol": "AAPL"}]
    ))
    fills = provider._fills_recent()
    assert fills == [{"execution_id": "e1", "symbol": "AAPL"}]


def test_get_broker_state_assembles_all_four_sections(monkeypatch):
    provider = IBKRStateProvider(
        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123")
    )
    monkeypatch.setattr(provider.s, "get", lambda *a, **k: _FakeResponse(json_data={}))
    state = provider.get_broker_state()
    assert set(state.keys()) == {"ts", "account", "positions", "orders", "fills"}
