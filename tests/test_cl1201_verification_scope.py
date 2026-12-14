"""F14 / CL-1201, O3 PROVISIONAL: the EODHD verification record per scope, in RECORD mode, on every path.

The planted run pre-registered in research/R-CL1201-verification-gate.md section 4 (committed at
2b6ac9b2 before this file). P1-P5 are RED on HEAD 2b6ac9b2: the production paths pass the bypass and no
sidecar names a verification. Twins T1-T2 are the same path, healthy. The vendor is stubbed; nothing is fetched.
"""
from __future__ import annotations

import ast
import json
import pathlib
from datetime import date

import pytest

from adaptive_apex.data_vendors import market_data as md

ROOT = pathlib.Path(__file__).resolve().parents[1]


class _Bar:
    def __init__(self, d, v):
        self.date, self.close, self.adjusted_close = d, v, v
        self.open = self.high = self.low = v
        self.volume = 1.0


class _FakeAdapter:
    built_with = []

    def __init__(self, api_key=None, verification_registry=None, bypass_verification_gate=False, **_):
        _FakeAdapter.built_with.append((verification_registry is not None, bypass_verification_gate))

    def fetch_ohlcv(self, symbol, start, end, interval="d", expect_delisting=False):
        return [_Bar(date(2026, 12, d), 100.0 + d) for d in (7, 8, 9, 10, 11)]


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setenv("EODHD_API_KEY", "test-key")
    import adaptive_apex.data_vendors.eodhd_adapter as ea
    monkeypatch.setattr(ea, "EodhdAdapter", _FakeAdapter)
    _FakeAdapter.built_with = []
    return tmp_path


def _sidecar(cache, stem):
    return json.loads((cache / f"{stem}.provenance.json").read_text(encoding="utf-8"))


def test_plant_p1_a_us_daily_fetch_names_its_scope_verified(cache):
    md.get_daily({"symbol": "AAPL.US", "source": "eodhd"}, fetched_on="2026-12-11")
    v = _sidecar(cache, "AAPL_US_daily")["verification"]
    assert v["scope"] == "us_eod" and v["state"] == "VERIFIED", v
    assert "eodhd_sample_pull_verification_2026-08-21.md" in v["log_ref"]


def test_plant_p2_a_crypto_daily_fetch_names_its_scope_unverified(cache):
    md.get_daily({"symbol": "BTC-USD.CC", "source": "eodhd"}, fetched_on="2026-12-11")
    v = _sidecar(cache, "BTC-USD_CC_daily")["verification"]
    assert (v["scope"], v["state"]) == ("crypto", "UNVERIFIED"), v


def test_plant_p3_an_intraday_fetch_names_its_scope_unverified(cache, monkeypatch):
    monkeypatch.setattr(md, "_EODHD_INTRADAY_START", "2026-12-08")
    import urllib.request

    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps([{"timestamp": 1765274400 + 3600 * i, "close": 100.0 + i}
                               for i in range(6)]).encode()
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=60: _Resp())
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    md._eodhd_intraday("AAPL.US", "1h", fetched_on="2026-12-11")
    v = _sidecar(cache, "AAPL_US_1h")["verification"]
    assert (v["scope"], v["state"]) == ("us_intraday", "UNVERIFIED"), v


def test_plant_p4_no_production_library_path_passes_the_bypass():
    hits = []
    for rel in ("adaptive_apex/data_vendors/market_data.py", "adaptive_apex/data_vendors/aux_feeds.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.keyword) and n.arg == "bypass_verification_gate":
                if isinstance(n.value, ast.Constant) and n.value.value is True:
                    hits.append(f"{rel}:{n.value.lineno}")
    assert hits == [], hits


def test_plant_p5_an_enforced_unverified_scope_refuses_its_fetch(cache, monkeypatch):
    from adaptive_apex.data_vendors import verification_gate as vg
    from adaptive_apex.data_vendors.exceptions import VendorVerificationAbsent
    monkeypatch.setattr(vg, "ENFORCED_SCOPES", frozenset({"crypto"}))
    with pytest.raises(VendorVerificationAbsent):
        md.get_daily({"symbol": "ETH-USD.CC", "source": "eodhd"}, fetched_on="2026-12-11")
    assert not (cache / "ETH-USD_CC_daily.csv").exists()


def test_twin_t1_with_nothing_enforced_every_scope_fetches(cache):
    from adaptive_apex.data_vendors import verification_gate as vg
    assert vg.ENFORCED_SCOPES == frozenset()
    for sym in ("MSFT.US", "SOL-USD.CC", "EURUSD.FOREX", "SHEL.LSE"):
        md.get_daily({"symbol": sym, "source": "eodhd"}, fetched_on="2026-12-11")
    assert all(reg for reg, _bypass in _FakeAdapter.built_with)


def test_twin_t2_an_enforced_verified_scope_still_fetches(cache, monkeypatch):
    from adaptive_apex.data_vendors import verification_gate as vg
    monkeypatch.setattr(vg, "ENFORCED_SCOPES", frozenset({"us_eod"}))
    md.get_daily({"symbol": "NVDA.US", "source": "eodhd"}, fetched_on="2026-12-11")
    assert _sidecar(cache, "NVDA_US_daily")["verification"]["state"] == "VERIFIED"


def test_scope_of_reads_each_scope():
    from adaptive_apex.data_vendors import verification_gate as vg
    cases = {("AAPL.US", "1d"): "us_eod", ("AAPL.US", "ohlcv"): "us_eod", ("AAPL.US", "15m"): "us_intraday",
             ("BTC-USD.CC", "1d"): "crypto", ("BTC-USD.CC", "1h"): "crypto", ("EURUSD.FOREX", "1d"): "forex",
             ("SHEL.LSE", "1d"): "non_us_equity", ("7203.TSE", "1h"): "non_us_equity"}
    for (sym, iv), want in cases.items():
        assert vg.scope_of(sym, iv) == want, (sym, iv)
