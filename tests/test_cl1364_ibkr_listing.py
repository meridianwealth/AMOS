"""F90 / CL-1364: an IBKR contract must be on the LISTING its vendor suffix names.

`resolve_conid` kept CL-352's exact-symbol filter and then took the first row,
whatever its exchange, so `0700.HK` was recorded on a Frankfurt (FWB) contract
(`data/health/ibkr_quote_spreads.jsonl`, run_on 2026-10-20, conid 823072172).
The two readers of the stores matched a quote to an instrument by the symbol
string alone. Plants are the fault (RED before the fix); twins are the same
path on the right listing (GREEN before and after). No broker contact: every
gateway is planted. Note: research/R-CL1364-ibkr-listing-by-suffix.md.
"""
from __future__ import annotations

import json
from datetime import date

import pytest

import scripts.ibkr_cost_preview as m
from adaptive_apex.execution import quote_coverage as QC
from adaptive_apex.research import cell_cost as CC


class _Resp:
    def __init__(self, payload):
        self._p = payload

    def json(self):
        return self._p

    def raise_for_status(self):
        return None


class _Gateway:
    def __init__(self, rows):
        self.rows, self.calls = list(rows), []

    def post(self, url, json=None, timeout=None):
        self.calls.append(("POST", url, json))
        assert url.endswith("/iserver/secdef/search"), url
        return _Resp(self.rows)

    def get(self, url, params=None, timeout=None):                 # pragma: no cover
        raise AssertionError(f"unexpected GET {url}")


def _row(conid, symbol, exchange):
    return {"conid": conid, "symbol": symbol, "description": exchange,
            "companyHeader": f"SOME CO - {exchange}", "sections": [{"secType": "STK"}]}


FWB_0700 = _row(823072172, "0700", "FWB")
SEHK_0700 = _row(2777, "0700", "SEHK")


# --- the resolver -----------------------------------------------------------

def test_plant_hk_name_listed_abroad_first_resolves_to_its_own_listing():
    """RED before the fix: the FWB row came first and was taken."""
    g = _Gateway([FWB_0700, SEHK_0700])
    conid, how = m.resolve_conid(g, "https://x", "0700.HK", 10, {})
    assert conid == "2777" and "SEHK" in how


def test_plant_us_name_with_a_foreign_listing_first_resolves_to_the_us_listing():
    g = _Gateway([_row(111, "AMD", "MEXI"), _row(4391, "AMD", "NASDAQ")])
    conid, how = m.resolve_conid(g, "https://x", "AMD.US", 10, {})
    assert conid == "4391" and "NASDAQ" in how


def test_plant_only_a_foreign_listing_is_refused_by_name():
    """The search answered, but with no row on the suffix's market: nothing is
    priced, and the refusal names the listings seen."""
    g = _Gateway([FWB_0700])
    with pytest.raises(m.PreviewRefused, match=r"FWB.*\.HK|\.HK.*FWB"):
        m.resolve_conid(g, "https://x", "0700.HK", 10, {})


def test_plant_a_suffix_with_no_registered_listing_is_refused():
    """A suffix that names a market the map does not carry is never guessed."""
    from adaptive_apex.execution import ibkr_listing as L
    assert ".ZZ" not in L.SUFFIX_LISTINGS
    g = _Gateway([_row(9, "ABC", "SOMEWHERE")])
    with pytest.raises(m.PreviewRefused, match=r"\.ZZ"):
        m.resolve_conid(g, "https://x", "ABC.ZZ", 10, {})


def test_plant_a_null_description_is_read_from_the_company_header():
    """IBKR's own sample row carries `description: null` with the exchange in
    `companyHeader` (note section 8, grade E); both header spellings are read."""
    fwb = {"conid": 1, "symbol": "0700", "description": None,
           "companyHeader": "TENCENT HOLDINGS LTD - FWB", "sections": [{"secType": "STK"}]}
    sehk = {"conid": 2, "symbol": "0700", "description": None,
            "companyHeader": "TENCENT HOLDINGS LTD (SEHK)", "sections": [{"secType": "STK"}]}
    conid, _ = m.resolve_conid(_Gateway([fwb, sehk]), "https://x", "0700.HK", 10, {})
    assert conid == "2"


def test_twin_the_own_listing_alone_still_resolves():
    g = _Gateway([_row(4391, "AMD", "NASDAQ")])
    conid, how = m.resolve_conid(g, "https://x", "AMD.US", 10, {})
    assert conid == "4391" and how == "secdef search STK (NASDAQ)"


def test_twin_a_name_with_no_suffix_is_unchanged():
    """ISUS carries no suffix, so no listing is named and the CL-352 rule stands."""
    g = _Gateway([_row(59731455, "ISUS", "LSEETF")])
    conid, _ = m.resolve_conid(g, "https://x", "ISUS", 10, {})
    assert conid == "59731455"


def test_twin_lse_etf_listing_is_the_lse_suffix():
    g = _Gateway([_row(86656185, "SGLN", "LSEETF")])
    conid, _ = m.resolve_conid(g, "https://x", "SGLN.LSE", 10, {})
    assert conid == "86656185"


# --- the readers ------------------------------------------------------------

def _spread_store(tmp_path, symbol, source):
    d = tmp_path / "data" / "health"
    d.mkdir(parents=True)
    (d / "ibkr_quote_spreads.jsonl").write_text(json.dumps({
        "symbol": symbol, "run_on": "2026-12-01", "median_spread_bps": 12.0,
        "counted": 5, "conid": "1", "conid_source": source}) + "\n", encoding="utf-8")
    return str(tmp_path)


def test_plant_a_spread_measured_on_another_listing_is_not_the_instruments():
    root = _spread_store(tmp_path=_tmp("a"), symbol="0700.HK", source="secdef search STK (FWB)")
    assert QC.spread_key("0700.HK") not in QC.measured_spreads(root)


def test_twin_a_spread_on_the_own_listing_is_read():
    root = _spread_store(tmp_path=_tmp("b"), symbol="0700.HK", source="secdef search STK (SEHK)")
    assert QC.measured_spreads(root)[QC.spread_key("0700.HK")][2] == 12.0


def test_twin_a_registered_conid_row_is_read():
    """A conid registered in config names no listing in its source; the reader
    keeps it (the registration is the operator's verified act)."""
    root = _spread_store(tmp_path=_tmp("c"), symbol="SGLN.LSE", source="config symbol_to_conid")
    assert QC.spread_key("SGLN.LSE") in QC.measured_spreads(root)


_STAMPS = [f"2026-11-02 15:{mm:02d}:00" for mm in (15, 20, 25, 30, 35)]


def _quote_ledger(tmp_path, source):
    p = tmp_path / "q.jsonl"
    p.write_text(json.dumps({"symbol": "AMD.US", "run_on": "2026-11-02", "conid_source": source,
                             "series": [{"stamp": s, "md_grade": "D", "two_sided": True,
                                         "spread_bps": 9.0} for s in _STAMPS]}) + "\n",
                 encoding="utf-8")
    return str(p)


def test_plant_a_quote_record_on_another_listing_is_not_the_held_names(tmp_path):
    q = CC.quote_record("AMD.US", date(2026, 11, 20), _quote_ledger(tmp_path, "secdef search STK (MEXI)"))
    assert q is None


def test_twin_a_quote_record_on_the_own_listing_is_read(tmp_path):
    q = CC.quote_record("AMD.US", date(2026, 11, 20), _quote_ledger(tmp_path, "secdef search STK (NASDAQ)"))
    assert q is not None and q.n == 5


# --- the map ----------------------------------------------------------------

def test_the_map_covers_every_equity_suffix_the_estate_routes():
    """Every equity suffix the universe or catalogue discovery can emit has a
    listing set, so no routed name meets the refusal for want of a row here."""
    from adaptive_apex.execution import ibkr_listing as L
    from adaptive_apex.prospecting.catalogue_discovery import EXCHANGE_ROUTES
    wanted = {suf for suf, _ in EXCHANGE_ROUTES.values()} | {".US", ".LSE", ".L"}
    assert wanted <= set(L.SUFFIX_LISTINGS), sorted(wanted - set(L.SUFFIX_LISTINGS))


def test_listing_is_read_from_the_recorded_source():
    from adaptive_apex.execution import ibkr_listing as L
    assert L.listing_from_source("secdef search STK (FWB)") == "FWB"
    assert L.listing_from_source("config symbol_to_conid") is None
    assert L.listing_from_source("secdef search STK (?)") is None


def _tmp(tag):
    import tempfile
    from pathlib import Path
    return Path(tempfile.mkdtemp(prefix=f"cl1364_{tag}_"))
