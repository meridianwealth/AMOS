"""The ALL-IN-ONE purchase (2026-09-17, ledger addendum 292) unlocked the
one branch the data layer named for it: non-crypto intraday bars come
from EODHD's intraday endpoint into the same disposable cache, with
provenance; crypto still comes from the public Binance lane; a vendor
refusal is IntradayUnavailable, never a silent partial series."""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request

import pytest

from adaptive_apex.data_vendors import market_data as md


def _canned(closes_by_ts):
    body = json.dumps([{"timestamp": ts, "close": c, "open": c, "high": c,
                        "low": c, "volume": 1} for ts, c in closes_by_ts])

    class _R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    return _R(body.encode())


def test_non_crypto_intraday_now_fetches_from_eodhd_into_the_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    seen = []

    def fake_urlopen(req, timeout=0):
        seen.append(req.full_url)
        return _canned([(1789603200 + 3600 * i, 100.0 + i) for i in range(5)])
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(md, "_EODHD_INTRADAY_START", "2026-09-16")

    bars = md.get_bars({"symbol": "ISDW.LSE", "source": "eodhd"},
                       interval="1h", fetched_on="2026-09-17")
    assert len(bars) == 5 and bars[0][1] == 100.0
    assert "eodhd.com/api/intraday/ISDW.LSE" in seen[0] and "interval=1h" in seen[0]
    assert (tmp_path / "ISDW_LSE_1h.csv").exists()
    prov = json.loads((tmp_path / "ISDW_LSE_1h.provenance.json").read_text())
    assert prov["vendor"] == "eodhd-intraday" and prov["bars"] == 5
    # Second call is served from the cache: no new request.
    again = md.get_bars({"symbol": "ISDW.LSE", "source": "eodhd"},
                        interval="1h", fetched_on="2026-09-17")
    assert again == bars and len(seen) == 1


def test_fifteen_minute_resamples_from_native_five_minute(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    seen = []

    def fake_urlopen(req, timeout=0):
        seen.append(req.full_url)
        # 2026-09-17 13:30 UTC, the open: since CL-518 a session venue's slots start
        # there, and bars at midnight UTC would lie outside the session
        return _canned([(1789651800 + 300 * i, float(i)) for i in range(9)])
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(md, "_EODHD_INTRADAY_START", "2026-09-16")
    bars = md.get_bars({"symbol": "AMD.US", "source": "eodhd"},
                       interval="15m", fetched_on="2026-09-17")
    assert "interval=5m" in seen[0]
    assert [v for _, v in bars] == [2.0, 5.0, 8.0]


def test_a_vendor_refusal_is_unavailable_not_a_partial_series(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")

    def refuse(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    with pytest.raises(md.IntradayUnavailable, match="HTTP 403"):
        md.get_bars({"symbol": "ISDW.LSE", "source": "eodhd"},
                    interval="1h", fetched_on="2026-09-17")
    assert not (tmp_path / "ISDW_LSE_1h.csv").exists()


def test_crypto_intraday_still_uses_the_public_binance_lane(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    seen = []

    def fake_urlopen(req, timeout=0):
        seen.append(req.full_url)
        return _canned([])   # empty -> the Binance branch raises its own
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(md.IntradayUnavailable):
        md.get_bars({"symbol": "BTC-USD.CC", "source": "eodhd"},
                    interval="1h", fetched_on="2026-09-17")
    assert "binance.com" in seen[0] and "eodhd" not in seen[0]


def test_the_adapter_now_declares_fundamentals():
    from adaptive_apex.data_vendors.eodhd_adapter import EODHD_CAPABILITIES
    assert EODHD_CAPABILITIES.fundamentals is True
