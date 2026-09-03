"""The venue eventual-consistency window returns PENDING, never raises —
the stranding defect the two GBP10 probes found live (addenda 188, 193).

The hazard, twice realized: a market order fills instantly; for a few
seconds NEITHER QueryOrders NOR ClosedOrders lists the txid; the old code
raised, crashing the runner between a filled buy and its liquidating
sell. The fix's contract: silence during the window is PENDING_LOOKUP
(the poll loop's job to retry); a real answer flows through unchanged.
"""

from __future__ import annotations

from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter


def _adapter(responses):
    a = LiveKrakenAdapter({"api_key": "k", "api_secret": "a2V5"})
    calls = {"n": 0}

    def fake_private(path, data=None):
        out = responses[min(calls["n"], len(responses) - 1)].get(path, {})
        calls["n"] += 1
        return out

    a._private_request = fake_private
    return a


def test_double_silence_returns_pending_never_raises():
    a = _adapter([{"QueryOrders": {}, "ClosedOrders": {}},
                  {"QueryOrders": {}, "ClosedOrders": {}}])
    st = a.get_order_status("OTEST-TXID")
    assert st["status"] == "PENDING_LOOKUP"
    assert "poll again" in st["note"]


def test_closed_orders_fallback_still_answers_when_it_can():
    detail = {"status": "closed", "vol_exec": "0.0001",
              "price": "59963.1", "fee": "0.08",
              "descr": {"type": "buy", "pair": "XBTGBP"}}
    a = _adapter([{"QueryOrders": {},
                   "ClosedOrders": {"closed": {"OTEST-TXID": detail}}}])
    st = a.get_order_status("OTEST-TXID")
    assert st["status"] != "PENDING_LOOKUP"  # the fallback answered
