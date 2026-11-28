"""CL-479: every live order carries the session it belongs to.

An equity order sent after its venue's close goes to the NEXT OPENING
AUCTION as a market-on-open order, and only where the contract's own rules
allow one. An OTC ADR, an undeclared name, or a send inside the cutoff
margin is refused. FX and crypto are continuous. The resolver reads the
clock it is GIVEN. The research note is
`research/R-CL479-equity-order-session.md`.
"""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from adaptive_apex.execution import order_session as osn
from adaptive_apex.execution.live_order_router import LiveOrderRouter
from tests.test_live_ibkr_adapter_probe_contract import _adapter

NY, LON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")


def _at(y, m, d, h, mi, tz=NY):
    return dt.datetime(y, m, d, h, mi, tzinfo=tz)


def test_an_equity_after_the_close_goes_to_the_next_opening_auction():
    s = osn.resolve("AMD.US", "ibkr", _at(2026, 11, 2, 16, 30))
    assert (s.session, s.order_type, s.tif) == (osn.NEXT_OPEN_AUCTION, "MKT", "OPG")


def test_an_equity_in_its_session_fills_now():
    s = osn.resolve("AMD.US", "ibkr", _at(2026, 11, 2, 12, 0))
    assert (s.session, s.tif) == (osn.IN_SESSION, "DAY")


def test_inside_the_cutoff_margin_the_order_is_refused_not_sent_late():
    assert osn.resolve("AMD.US", "ibkr", _at(2026, 11, 3, 9, 25)).session == osn.REFUSED
    assert osn.resolve("ISUS", "ibkr", _at(2026, 11, 3, 7, 50, LON)).session == osn.REFUSED


def test_a_holiday_or_weekend_morning_still_targets_the_next_open():
    assert osn.resolve("AMD.US", "ibkr", _at(2026, 11, 26, 9, 25)).session == osn.NEXT_OPEN_AUCTION
    assert osn.resolve("AMD.US", "ibkr", _at(2026, 11, 7, 9, 25)).session == osn.NEXT_OPEN_AUCTION


def test_an_otc_adr_has_no_opening_auction_and_is_refused_after_the_close():
    s = osn.resolve("ATEYY.US", "ibkr", _at(2026, 11, 2, 17, 0))
    assert s.session == osn.REFUSED and "no opening auction" in s.reason


def test_an_undeclared_equity_is_refused():
    assert osn.resolve("MSFT.US", "ibkr", _at(2026, 11, 2, 12, 0)).session == osn.REFUSED


def test_fx_is_continuous_in_the_week_and_refused_at_the_weekend():
    assert osn.resolve("CHFZAR", "ibkr", _at(2026, 11, 3, 23, 0, LON)).session == osn.CONTINUOUS
    assert osn.resolve("CHFZAR", "ibkr", _at(2026, 11, 7, 12, 0, LON)).session == osn.REFUSED


def test_kraken_needs_no_time_and_any_other_venue_without_one_is_refused():
    assert osn.resolve("BTC/USD", "kraken", None).session == osn.CONTINUOUS
    assert osn.resolve("ISUS", "ibkr", None).session == osn.REFUSED


def test_a_naive_time_is_a_caller_error():
    with pytest.raises(ValueError):
        osn.resolve("ISUS", "ibkr", dt.datetime(2026, 11, 2, 12, 0))


def test_opg_permission_is_read_from_the_contracts_own_tif_types():
    assert osn.opg_permitted(["IOC/MARKET,LIMIT", "OPG/LIMIT,MARKET,a"]) is True
    assert osn.opg_permitted(["OPG/LIMIT,a"]) is False
    assert osn.opg_permitted(["GTC/o,a", "DAY/o,a"]) is False
    assert osn.opg_permitted(None) is None


def test_the_router_stamps_the_session_and_refuses_without_one():
    s = osn.resolve("ISUS", "ibkr", _at(2026, 11, 2, 18, 0, LON))
    order = LiveOrderRouter().build_entry_order("ISUS", "ibkr", 3.0, {}, session=s)
    assert (order["session"], order["order_type"], order["tif"]) == (
        osn.NEXT_OPEN_AUCTION, "MKT", "OPG")
    with pytest.raises(ValueError):
        LiveOrderRouter().build_entry_order("ISUS", "ibkr", 3.0, {}, session=None)
    refused = osn.resolve("ATEYY.US", "ibkr", _at(2026, 11, 2, 17, 0))
    with pytest.raises(ValueError):
        LiveOrderRouter().build_exit_order("ATEYY.US", "ibkr", 3.0, "x", session=refused)


def test_the_adapter_sends_opg_only_when_the_contract_allows_it():
    a = _adapter()
    a.market.contract_info_and_rules = lambda conid: {"tifTypes": ["OPG/LIMIT,MARKET,a"]}
    out = a.submit_order({"symbol": "SGLN", "side": "BUY", "quantity": 1,
                          "order_type": "MKT", "tif": "OPG", "session": osn.NEXT_OPEN_AUCTION})
    assert a.market.orders[0]["orders"][0]["tif"] == "OPG"
    assert out["session"] == osn.NEXT_OPEN_AUCTION

    b = _adapter()
    b.market.contract_info_and_rules = lambda conid: {"tifTypes": ["DAY/o,a"]}
    with pytest.raises(ValueError, match="do not allow OPG"):
        b.submit_order({"symbol": "SGLN", "side": "BUY", "quantity": 1, "tif": "OPG"})
    assert b.market.orders == []

    c = _adapter()                       # rules cannot be read: refused
    with pytest.raises(ValueError, match="could not be read"):
        c.submit_order({"symbol": "SGLN", "side": "BUY", "quantity": 1, "tif": "OPG"})
    assert c.market.orders == []


def test_the_adapter_refuses_a_tif_ibkr_does_not_accept():
    a = _adapter()
    with pytest.raises(ValueError, match="not one IBKR accepts"):
        a.submit_order({"symbol": "SGLN", "side": "BUY", "quantity": 1, "tif": "MOC"})
    assert a.market.orders == []


def test_the_live_bot_reads_its_send_time_from_the_threaded_clock():
    from adaptive_apex.runtime.live_bot import LiveBot
    bot = LiveBot.__new__(LiveBot)
    bot.clock = lambda: 1793653200.0          # 2026-11-02 21:00 UTC
    assert bot._send_time({"ts": 1.0}) == dt.datetime(2026, 11, 2, 21, 0, tzinfo=dt.timezone.utc)
    bot.clock = None
    assert bot._send_time({"ts": 1793653200.0}).hour == 21
    assert bot._send_time({}) is None
