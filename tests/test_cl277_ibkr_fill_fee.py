"""CL-277 (F79-VENUE-FILL-FIELDS) — an IBKR fill reaches T2's cost reader WITH its commission.

The row: the IBKR live adapter never read a fill's commission, so every IBKR
venue fill reached `exchange_rate_wire.live_costs` as "the venue reported no
fee for the fill" — counted, never priced — and IBKR strategies could get no
venue fidelity reading and no T-R8 live observation.

Measured on this tree before the fix: both of T2's reads of a fill (the
bounded wait and the settlement re-read) call `get_order_status`, which
normalised the status row with NO executions, so `fee` was None by
construction. `sync_order` read the executions and carried each commission
RAW, never summed.

The trap the fix must not fall into (measured, `research/R-CL277-ibkr-fill-
commission.md` §3): IBKR prices an LSE line in PENCE (ISUS filled at 7681.00,
STRATEGY_HISTORY §32) and charges its commission in POUNDS (the account's own
what-if: "1.00 ... 1.06 GBP"). `realised_fill_cost` takes the fee in the unit
the price is in; a commission passed through raw would read 100x too cheap.

Plants (`test_plant_*`, RED on HEAD f9ac0f81) and twins (`test_twin_*`, the
same path healthy).
"""
from __future__ import annotations

import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.connectors.ibkr_adapter import IBKRConfig  # noqa: E402
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig  # noqa: E402
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter  # noqa: E402
from adaptive_apex.testing import exchange_rate_wire as erw  # noqa: E402

ORDER_ID = "561153232"
EXEC_MS = 1_788_000_047_500


class _Resp:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json = json_data
        self.text = ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._json


def _status_row(*, symbol="ISUS", status="Filled", cum_fill="1.0", total_size="1.0",
                avg="7,681.00"):
    """`GET /iserver/account/order/status/{id}` (IB REST API 2.41.0)."""
    return {"order_id": int(ORDER_ID), "conid": 59731455, "symbol": symbol, "side": "B",
            "size": "0.0" if status == "Filled" else total_size, "total_size": total_size,
            "cum_fill": cum_fill, "order_status": status, "average_price": avg,
            "order_time": "260805100203", "currency": "GBP", "account": "U123"}


def _execution(*, size=1.0, price="7681.00", commission="3.00", sec_type="STK",
               symbol="ISUS", execution_id="0000e0d5.01", order_id=ORDER_ID):
    """One row of `GET /iserver/account/trades` with the spec's own fields."""
    row = {"execution_id": execution_id, "symbol": symbol, "side": "B",
           "trade_time": "20260805-10:02:08", "trade_time_r": EXEC_MS, "size": size,
           "price": price, "order_ref": "", "exchange": "LSE",
           "net_amount": 7681.0, "account": "U123", "conid": 59731455,
           "sec_type": sec_type, "order_id": int(order_id)}
    if commission is not None:
        row["commission"] = commission
    return row


class _Gateway:
    """A scripted Client Portal gateway behind `requests.Session.get`."""

    def __init__(self, status=None, trades=None, trades_code=200):
        self.status = status or _status_row(status="Submitted", cum_fill="0.0")
        self.trades = list(trades or [])
        self.trades_code = trades_code
        self.calls = []

    def get(self, url, *a, **k):
        self.calls.append(url)
        if "/order/status/" in url:
            return _Resp(200, dict(self.status))
        if "/iserver/account/trades" in url:
            return _Resp(self.trades_code,
                         list(self.trades) if self.trades_code == 200 else {})
        if url.endswith("/iserver/account/orders"):
            return _Resp(200, {"orders": [], "snapshot": True})
        return _Resp(404, {})


def _adapter(gw, monkeypatch):
    a = LiveIBKRAdapter(IBKRConfig(gateway_url="https://localhost:5000"),
                        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123"),
                        {"ISUS": "59731455"})
    monkeypatch.setattr(a.state.s, "get", gw.get)
    monkeypatch.setattr(a.market.s, "get", gw.get)
    return a


def _t2_fill(a):
    import t2_live_run as t2
    return t2._await_fill(a, {"order_id": ORDER_ID, "filled": False, "avg_fill_price": None},
                          wait_s=5.0, poll_s=1.0, sleep=lambda s: None,
                          clock=iter(float(x) for x in range(0, 100)).__next__)


def _live_row(fill, *, symbol="ISUS", reference_px=7680.0):
    return {"strategy_id": "S1", "side": "buy", "order": {"symbol": symbol, "venue": "ibkr"},
            "reference_px": reference_px, "fill": fill, "fill_why": "from the venue's order status"}


# ------------------------------------------------------------ plant and twin

def test_plant_t2_prices_an_ibkr_fill_with_its_commission_in_the_prices_unit(monkeypatch):
    """RED on HEAD: the fill block's `fee` was None, so `live_costs` counted the
    row "the venue reported no fee for the fill". With the commission read and
    put in the price's unit (GBP 3.00 = 300 pence against a 7681-pence fill),
    the explicit cost is 390.6 bps — §32's own "391 bps/side" for the same
    GBP 3.00 at GBP 76.81 (STRATEGY_HISTORY.md, line 3205)."""
    gw = _Gateway(status=_status_row(), trades=[_execution()])
    a = _adapter(gw, monkeypatch)
    blk, why = _t2_fill(a)
    assert blk is not None, why
    assert blk["fee"] == pytest.approx(300.0)
    costs, without = erw.live_costs([_live_row(blk)])
    assert without == [], without
    explicit = 300.0 / 7681.0 * 1e4
    implicit = (7681.0 - 7680.0) / 7680.0 * 1e4
    assert costs["S1"] == [pytest.approx(explicit + implicit)]
    assert 390.0 < explicit < 391.0


def test_twin_a_fill_whose_fee_is_already_in_the_prices_unit_is_priced_unchanged():
    """The same reader on a Kraken-shaped fill (its fee is in the quote
    currency the price is in): unchanged by the fix."""
    blk = {"filled": True, "avg_fill_price": 100.0, "filled_quantity": 2.0, "fee": 0.8,
           "status": "closed"}
    costs, without = erw.live_costs([_live_row(blk, symbol="BTC-USD", reference_px=100.0)])
    assert without == [] and costs["S1"] == [pytest.approx(0.8 / 200.0 * 1e4)]


# --------------------------------------- the commission is withheld, never guessed

def _fee_of(monkeypatch, *, status=None, trades=(), trades_code=200):
    gw = _Gateway(status=status or _status_row(), trades=list(trades), trades_code=trades_code)
    st = _adapter(gw, monkeypatch).get_order_status(ORDER_ID)
    return st, gw


def test_the_venues_commission_is_kept_in_money_beside_the_converted_fee(monkeypatch):
    st, _ = _fee_of(monkeypatch, trades=[_execution(size=0.4, commission="1.20", execution_id="a"),
                                         _execution(size=0.6, commission="1.80", execution_id="b")])
    assert st["fee"] == pytest.approx(300.0)
    assert st["fee_money"] == pytest.approx(3.0)
    assert st["fee_price_units_per_money_unit"] == 100.0
    assert st["fee_why"] is None and "listing currency" in st["fee_basis"]


@pytest.mark.parametrize("label,kw,needle", [
    ("still working", dict(status=_status_row(status="Submitted", cum_fill="0.4"),
                           trades=[_execution(size=0.4)]), "not terminal"),
    ("executions short of the fill", dict(trades=[_execution(size=0.4)]), "cover 0.4 of 1"),
    ("no commission on an execution", dict(trades=[_execution(commission=None)]), "no commission"),
    ("an unreadable commission", dict(trades=[_execution(commission="n/a")]), "no commission"),
    ("not a stock", dict(trades=[_execution(sec_type="CASH")]), "sec_type"),
    ("no executions on the read", dict(trades=[]), "no executions"),
    ("the trades read failed", dict(trades=[_execution()], trades_code=503), "HTTP 503"),
])
def test_a_commission_that_cannot_be_read_whole_is_withheld_with_its_reason(monkeypatch, label, kw, needle):
    st, _ = _fee_of(monkeypatch, **kw)
    assert st["fee"] is None, label
    assert needle in st["fee_why"], (label, st["fee_why"])


def test_a_listing_whose_price_unit_is_undeclared_is_withheld_never_assumed_one(monkeypatch):
    st, _ = _fee_of(monkeypatch, status=_status_row(symbol="DPLM"),
                    trades=[_execution(symbol="DPLM")])
    assert st["fee"] is None and "DPLM" in st["fee_why"] and "not declared" in st["fee_why"]
    assert st["fee_money"] == pytest.approx(3.0)        # the venue's number is still kept


def test_a_withheld_fee_is_counted_by_the_cost_reader_with_the_adapters_reason(monkeypatch):
    gw = _Gateway(status=_status_row(), trades=[_execution(sec_type="CASH")])
    blk, _why = _t2_fill(_adapter(gw, monkeypatch))
    costs, without = erw.live_costs([_live_row(blk)])
    assert costs == {} and len(without) == 1
    assert "sec_type" in without[0][1]


# ------------------------------------------------------------- the read's cost

def test_an_unfilled_poll_is_still_one_read_and_a_terminal_fill_reads_seven_days(monkeypatch):
    gw = _Gateway()                                       # Submitted, nothing filled
    a = _adapter(gw, monkeypatch)
    a.get_order_status(ORDER_ID)
    assert len(gw.calls) == 1
    gw.status, gw.trades = _status_row(), [_execution()]
    a.get_order_status(ORDER_ID)
    trades = [u for u in gw.calls if "/iserver/account/trades" in u]
    assert len(trades) == 1 and trades[0].endswith("/iserver/account/trades?days=7")
