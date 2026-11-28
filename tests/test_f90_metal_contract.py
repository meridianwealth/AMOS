"""F90 / CL-352: a spot metal is never searched as a stock, and a resolved
contract must BE the contract asked for.

Measured 2026-10-20 on the authenticated gateway (read-only): `XAUUSD.FOREX`,
classed `commodity`, was searched as STK and resolved to an unrelated OTC
stock (conid 58430358). IBKR's OpenAPI spec (2.41.0) gives `secdef/search`
no CMDTY filter, so a spot metal resolves only from a registered conid,
verified against the contract's own definition. No live call here: every
gateway is planted.
"""
from __future__ import annotations

import pytest

import scripts.ibkr_cost_preview as m


class _Resp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")


class _Gateway:
    """A planted gateway: a secdef search returning `rows`, and a contract
    info returning `info` for any conid."""

    def __init__(self, rows=(), info=None):
        self.rows, self.info, self.calls = list(rows), info or {}, []

    def post(self, url, json=None, timeout=None):
        self.calls.append(("POST", url, json))
        if url.endswith("/iserver/secdef/search"):
            return _Resp(self.rows)
        raise AssertionError(f"unexpected POST {url}")

    def get(self, url, params=None, timeout=None):
        self.calls.append(("GET", url, params))
        if "/iserver/contract/" in url and url.endswith("/info"):
            return _Resp(self.info)
        raise AssertionError(f"unexpected GET {url}")


OTC_GOLD = {"conid": 58430358, "symbol": "XAUUSD", "description": "PINK",
            "sections": [{"secType": "STK"}]}


def test_plant_spot_gold_is_never_searched_as_a_stock():
    """RED before F90: XAUUSD was searched as STK and the OTC stock priced."""
    g = _Gateway(rows=[OTC_GOLD])
    with pytest.raises(m.PreviewRefused, match="no documented secdef search"):
        m.resolve_conid(g, "https://x", "XAUUSD.FOREX", 10, {})
    assert g.calls == [], "a secType with no search route is never searched"


def test_plant_a_registered_spot_gold_conid_resolves_to_the_cmdty_contract():
    g = _Gateway(info={"instrument_type": "CMDTY", "symbol": "XAUUSD", "con_id": 69067924})
    conid, how = m.resolve_conid(g, "https://x", "XAUUSD.FOREX", 10, {"XAUUSD": "69067924"})
    assert conid == "69067924" and how == "config symbol_to_conid"
    assert g.calls and g.calls[0][1].endswith("/iserver/contract/69067924/info")


def test_plant_a_registered_conid_that_is_not_the_metal_is_refused_by_name():
    g = _Gateway(info={"instrument_type": "STK", "symbol": "XAUUSD", "con_id": 58430358})
    with pytest.raises(m.PreviewRefused, match="58430358.*not CMDTY 'XAUUSD'"):
        m.resolve_conid(g, "https://x", "XAUUSD.FOREX", 10, {"XAUUSD": "58430358"})


def test_twin_an_etc_name_still_resolves_as_a_stock():
    """SGLN-like ETCs are classed equity, so they keep STK and the search."""
    row = {"conid": 86656185, "symbol": "SGLN", "description": "LSEETF",
           "sections": [{"secType": "STK"}]}
    g = _Gateway(rows=[row])
    conid, how = m.resolve_conid(g, "https://x", "SGLN.LSE", 10, {})
    assert conid == "86656185" and "STK" in how
    assert g.calls[0][2] == {"symbol": "SGLN", "secType": "STK"}


def test_plant_a_near_match_row_is_refused_by_name():
    """The search's first row is not taken on trust: a row whose own symbol
    or secType is not the one asked for is named and refused."""
    g = _Gateway(rows=[{"conid": 1, "symbol": "700", "sections": [{"secType": "STK"}]},
                       {"conid": 2, "symbol": "0700", "sections": [{"secType": "OPT"}]}])
    with pytest.raises(m.PreviewRefused, match="no row whose own symbol is '0700'"):
        m.resolve_conid(g, "https://x", "0700.HK", 10, {})


def test_twin_the_exact_row_is_chosen_even_when_it_is_not_first():
    g = _Gateway(rows=[{"conid": 7, "symbol": "AMDX", "sections": [{"secType": "STK"}]},
                       {"conid": 4391, "symbol": "AMD", "sections": [{"secType": "STK"}]}])
    conid, _ = m.resolve_conid(g, "https://x", "AMD.US", 10, {})
    assert conid == "4391"


def test_the_map_routes_each_class():
    assert m.SEC_TYPE_BY_CLASS["commodity"] == "CMDTY"
    assert m.SEC_TYPE_BY_CLASS["equity"] == "STK"
    assert m.SEC_TYPE_BY_CLASS["fx"] == "CASH"
    assert "CMDTY" not in m.SEARCHABLE_SEC_TYPES
    for metal in ("XAUUSD.FOREX", "XAGUSD.FOREX", "XPTUSD.FOREX", "XPDUSD.FOREX"):
        assert m.sec_type_for(metal)[0] == "CMDTY", metal
