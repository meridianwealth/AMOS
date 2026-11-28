"""F14 / CL-327: the 1-minute fetch (`market_data.eodhd_minutes`, the single
history channel) and its call budget (`adaptive_apex/data_vendors/
fx_minute_budget.py`)."""

from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.data_vendors import fx_minute_budget as FB
from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.series import fx_candle as FC
from adaptive_apex.series import fx_day as FD


def test_windows_are_whole_trading_days_within_the_vendors_reach_and_tile_once():
    first, last = FB.EARLIEST, dt.date(2026, 10, 16)
    ws = FB.windows("EURUSD.FOREX", first, last)
    assert all(w.end - w.start <= md.MINUTE_WINDOW_MAX_DAYS * 86400 for w in ws)
    days = list(FD.trading_days(first, last))
    covered = [d for w in ws for d in FD.trading_days(w.first, w.last)]
    assert covered == days                                     # each day once, in order
    for w in ws:
        assert w.start == int(FD.day_start_utc(w.first).timestamp())
        assert w.end == int(FD.day_end_utc(w.last).timestamp())
    assert 45 <= len(ws) <= 55                                  # ~43 a pair from 2010, measured
    assert ws[0].key == "EURUSD.FOREX@1m:2010-01-04"


def _c(day, state=FC.COMPLETE):
    return FC.Candle(day, 1, 1, 1, 1, 1440, 1440, 1.0, 0, None, None, state,
                     () if state == FC.COMPLETE else (FC.R_COVERAGE,))


def test_resume_is_incremental_and_re_asks_only_a_recent_hole():
    last = dt.date(2026, 10, 16)
    assert FB.resume_day([], last_closed=last) == FB.EARLIEST
    assert FB.resume_day([_c("2026-10-14")], last_closed=last) == dt.date(2026, 10, 15)
    assert FB.resume_day([_c("2026-10-16")], last_closed=last) is None
    tail_hole = [_c("2026-10-13", FC.HOLE), _c("2026-10-14"), _c("2026-10-15")]
    assert FB.resume_day(tail_hole, last_closed=last) == dt.date(2026, 10, 13)
    old_hole = [_c("2026-01-13", FC.HOLE), _c("2026-10-15")]
    assert FB.resume_day(old_hole, last_closed=last) == dt.date(2026, 10, 16)


def test_a_current_store_plans_nothing_and_since_overrides():
    obs = "2026-10-17T12:00:00+00:00"
    assert FB.plan("X", [_c("2026-10-16")], observed_at=obs) == []
    ws = FB.plan("X", [_c("2026-10-16")], observed_at=obs, since=dt.date(2026, 10, 1))
    assert ws[0].first == dt.date(2026, 10, 1) and ws[-1].last == dt.date(2026, 10, 16)


def test_the_budget_caps_a_run():
    b = FB.Budget(2)
    assert [b.take(), b.take(), b.take()] == [True, True, False] and b.left == 0


def test_the_memory_is_its_own_never_the_creation_loops(tmp_path):
    mem = FB.memory(tmp_path)
    assert mem.path == str(tmp_path / FB.MEMORY_FILE)
    assert "loop_state" not in mem.path
    w = FB.windows("X.FOREX", dt.date(2026, 9, 1), dt.date(2026, 9, 4))[0]
    now = dt.datetime(2026, 10, 19, tzinfo=dt.timezone.utc)
    assert FB.ask(mem, w, now=now)[0]
    mem.record_failure(w.key, vendor=FB.VENDOR, now=now,
                       refusal={"refusal_class": "UNLISTED", "http_status": 404},
                       exc_type="IntradayUnavailable", detail="HTTP 404")
    assert not FB.ask(FB.memory(tmp_path), w, now=now)[0]      # remembered across runs


def test_the_fetch_refuses_a_window_the_vendor_would_not_serve_before_any_call(monkeypatch):
    def no_key():
        raise AssertionError("no request may be built")
    monkeypatch.setattr(md, "_api_key", no_key)
    with pytest.raises(md.MarketDataMisuse):
        md.eodhd_minutes("EURUSD.FOREX", 0, 121 * 86400)
    with pytest.raises(md.MarketDataMisuse):
        md.eodhd_minutes("EURUSD.FOREX", 100, 100)


def test_the_fetch_types_a_refusal_with_its_status(monkeypatch):
    import io
    import urllib.error
    import urllib.request
    monkeypatch.setattr(md, "_api_key", lambda: "k")

    def refuse(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {},
                                     io.BytesIO(b"Ticker Not Found."))
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    with pytest.raises(md.IntradayUnavailable) as e:
        md.eodhd_minutes("NOPE.FOREX", 0, 86400)
    assert e.value.code == 404 and "holds no bars" in str(e.value)


def test_the_fetch_asks_for_the_half_open_window_at_1m(monkeypatch):
    import json
    import urllib.request
    seen = {}
    monkeypatch.setattr(md, "_api_key", lambda: "k")

    class R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps([{"timestamp": 0, "close": 1}, "junk"]).encode()

    def ok(req, timeout=0):
        seen["url"] = req.full_url
        return R()
    monkeypatch.setattr(urllib.request, "urlopen", ok)
    assert md.eodhd_minutes("EURUSD.FOREX", 600, 1200) == [{"timestamp": 0, "close": 1}]
    assert "/api/intraday/EURUSD.FOREX?interval=1m&from=600&to=1199" in seen["url"]
