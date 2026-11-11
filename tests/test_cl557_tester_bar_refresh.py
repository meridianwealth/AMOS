"""F132 / CL-557: the tester's own bar refresher (`adaptive_apex/testing/bar_refresh.py`).

The plant is `test_a_closed_bar_the_cache_lacks_is_asked_for_and_held`: on the
commit before this fold no module asks, so it fails there. Its twin is
`test_a_held_bar_is_never_asked_for`. Every test runs on a temporary cache and
a fake vendor; nothing here reads a live store or asks a real vendor.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.testing import bar_refresh as br

UTC = dt.timezone.utc


class Memory:
    """A vendor memory double: `ask` says whether it would ask."""

    def __init__(self, ask=True):
        self.ask, self.ok, self.failed = ask, [], []

    def decide(self, key, *, vendor, now):
        class D:
            pass
        d = D()
        d.ask = self.ask
        d.reason = "planted deferral"
        return d

    def record_success(self, key, *, vendor, now):
        self.ok.append(key)

    def record_failure(self, key, *, vendor, now, refusal=None, exc_type="", detail=""):
        self.failed.append((key, exc_type))


def _write_cache(d, symbol, series, observed_at):
    stem = symbol.replace("/", "-").replace(".", "_")
    side = {"symbol": symbol, "vendor": "EODHD", "field": "close", "interval": "1d",
            "fetched_on": observed_at[:10], "bars": len(series),
            "first": series[0][0], "last": series[-1][0]}
    side.update(md._completeness_sidecar(series, symbol=symbol, interval="1d",
                                         observed_at=observed_at, source="eodhd"))
    (d / f"{stem}_daily.csv").write_text(
        "date,value\n" + "\n".join(f"{a},{b}" for a, b in series), encoding="utf-8")
    (d / f"{stem}_daily.provenance.json").write_text(json.dumps(side), encoding="utf-8")


class Vendor:
    """The data door double: a cache read returns `held`; a refresh rewrites
    the temporary cache from `published` and returns it."""

    def __init__(self, cache, symbol, held, held_at, published, published_at):
        self.cache, self.symbol = cache, symbol
        self.published, self.published_at = published, published_at
        self.calls = []
        _write_cache(cache, symbol, held, held_at)
        self.current = held

    def __call__(self, spec, *, interval, fetched_on, refresh=False, observed_at=None):
        self.calls.append((spec.get("symbol"), interval, refresh))
        if refresh:
            _write_cache(self.cache, self.symbol, self.published, observed_at or self.published_at)
            self.current = self.published
        return list(self.current)


def _days(start, n):
    d0 = dt.date.fromisoformat(start)
    return [((d0 + dt.timedelta(days=k)).isoformat(), 100.0 + k) for k in range(n)]


ROW = {"strategy_id": "S-T-1", "instrument": "BTC-USD.CC", "interval": "1d"}


def _run(tmp_path, vendor, memory, now, rows=(ROW,)):
    return br.refresh_due(str(tmp_path), now, rows=list(rows), fetch=vendor,
                          memory=memory, cache_dir=vendor.cache)


@pytest.fixture
def cache(tmp_path):
    d = tmp_path / "cache"
    d.mkdir()
    return d


def test_a_closed_bar_the_cache_lacks_is_asked_for_and_held(tmp_path, cache):
    """THE PLANT. The cache holds 2026-11-08 as closed; at 11-10 02:00 UTC the
    11-09 bar has closed. The refresher asks once, with refresh, through the
    memory, and the newest held bar moves to 11-09."""
    v = Vendor(cache, "BTC-USD.CC", _days("2026-11-01", 8), "2026-11-09T00:30:00+00:00",
               _days("2026-11-01", 10), "2026-11-10T02:00:00+00:00")
    mem = Memory()
    now = dt.datetime(2026, 11, 10, 2, 0, tzinfo=UTC)
    got = _run(tmp_path, v, mem, now)
    assert [c for c in v.calls if c[2]] == [("BTC-USD.CC", "1d", True)]
    assert got[br.GOT] == 1 and got[br.DUE] == 1
    rows = [json.loads(x) for x in
            (tmp_path / br.RECORD).read_text(encoding="utf-8").splitlines()]
    assert rows[0]["outcome"] == br.GOT
    assert rows[0]["held_before"] == "2026-11-08" and rows[0]["held_after"] == "2026-11-09"
    assert mem.ok and not mem.failed


def test_a_held_bar_is_never_asked_for(tmp_path, cache):
    """THE TWIN: the same path with the newest closed bar already held."""
    v = Vendor(cache, "BTC-USD.CC", _days("2026-11-01", 10), "2026-11-10T01:00:00+00:00",
               _days("2026-11-01", 10), "2026-11-10T01:00:00+00:00")
    got = _run(tmp_path, v, Memory(), dt.datetime(2026, 11, 10, 2, 0, tzinfo=UTC))
    assert not [c for c in v.calls if c[2]]
    assert got[br.HELD] == 1 and got[br.DUE] == 0
    assert not (tmp_path / br.RECORD).exists()


def test_a_forming_24_7_row_is_not_a_held_bar(tmp_path, cache):
    """A row for 11-09 written at 11-09 13:00 while its day was forming is not
    held: once 11-09 has closed the refresher asks for it again."""
    v = Vendor(cache, "BTC-USD.CC", _days("2026-11-01", 9), "2026-11-09T13:00:00+00:00",
               _days("2026-11-01", 10), "2026-11-10T03:00:00+00:00")
    r = br.reading(br.targets([ROW])[0], v.current,
                   dt.datetime(2026, 11, 10, 3, 0, tzinfo=UTC), cache_dir=cache)
    assert r.state == br.DUE and r.held_label == "2026-11-08"
    assert r.record_state == "OK"


def test_not_yet_published_is_recorded_and_asked_again_next_cycle(tmp_path, cache):
    held = _days("2026-11-01", 8)
    v = Vendor(cache, "BTC-USD.CC", held, "2026-11-09T00:30:00+00:00",
               held, "2026-11-10T02:00:00+00:00")
    now = dt.datetime(2026, 11, 10, 2, 0, tzinfo=UTC)
    first = _run(tmp_path, v, Memory(), now)
    second = _run(tmp_path, v, Memory(), now + dt.timedelta(hours=1))
    assert first[br.NOT_YET] == 1 and second[br.NOT_YET] == 1
    assert len([c for c in v.calls if c[2]]) == 2


def test_a_deferral_by_the_vendor_memory_is_never_asked(tmp_path, cache):
    v = Vendor(cache, "BTC-USD.CC", _days("2026-11-01", 8), "2026-11-09T00:30:00+00:00",
               _days("2026-11-01", 10), "2026-11-10T02:00:00+00:00")
    got = _run(tmp_path, v, Memory(ask=False), dt.datetime(2026, 11, 10, 2, 0, tzinfo=UTC))
    assert not [c for c in v.calls if c[2]]
    assert got[br.DEFERRED] == 1


def test_a_failed_ask_is_remembered_and_never_raises(tmp_path, cache):
    v = Vendor(cache, "BTC-USD.CC", _days("2026-11-01", 8), "2026-11-09T00:30:00+00:00",
               _days("2026-11-01", 10), "2026-11-10T02:00:00+00:00")

    def boom(spec, *, interval, fetched_on, refresh=False, observed_at=None):
        if refresh:
            raise TimeoutError("planted")
        return v(spec, interval=interval, fetched_on=fetched_on)

    boom.cache = cache
    mem = Memory()
    got = br.refresh_due(str(tmp_path), dt.datetime(2026, 11, 10, 2, 0, tzinfo=UTC),
                         rows=[ROW], fetch=boom, memory=mem, cache_dir=cache)
    assert got[br.FAILED] == 1 and mem.failed == [(mem.failed[0][0], "TimeoutError")]


def test_one_ask_per_leg_however_many_strategies_hold_it(tmp_path, cache):
    v = Vendor(cache, "BTC-USD.CC", _days("2026-11-01", 8), "2026-11-09T00:30:00+00:00",
               _days("2026-11-01", 10), "2026-11-10T02:00:00+00:00")
    rows = [dict(ROW, strategy_id=f"S-T-{k}") for k in range(5)]
    _run(tmp_path, v, Memory(), dt.datetime(2026, 11, 10, 2, 0, tzinfo=UTC), rows=rows)
    assert len([c for c in v.calls if c[2]]) == 1


def test_a_session_venue_is_due_only_after_its_close():
    """AMD.US: the 11-10 bar is not due at 20:00 UTC (the session closes
    21:00 UTC in November) and is due at 21:30 UTC."""
    t = br.targets([{"strategy_id": "S", "instrument": "AMD.US", "interval": "1d"}])[0]
    held = [("2026-11-07", 1.0), ("2026-11-09", 1.0)]
    before = br.reading(t, held, dt.datetime(2026, 11, 10, 20, 0, tzinfo=UTC), cache_dir="/nonexistent")
    after = br.reading(t, held, dt.datetime(2026, 11, 10, 21, 30, tzinfo=UTC), cache_dir="/nonexistent")
    assert before.state == br.HELD and after.state == br.DUE


def test_a_venue_with_no_clock_takes_the_creation_loops_day_rule():
    t = br.targets([{"strategy_id": "S", "instrument": "ABBN.SW", "interval": "1d"}])[0]
    now = dt.datetime(2026, 11, 11, 13, 0, tzinfo=UTC)
    stale = br.reading(t, [("2026-11-10", 1.0)], now, cache_dir="/nonexistent")
    held = br.reading(t, [("2026-11-11", 1.0)], now, cache_dir="/nonexistent")
    assert stale.state == br.DUE and stale.basis == "day_rule"
    assert held.state == br.HELD and held.basis == "day_rule"


def test_targets_read_each_leg_with_the_spec_t1_reads_it_with():
    """A daily leg with a series declaration is read on its research series
    with the declaration's fields and source eodhd (T1's daily branch); any
    other leg as `resolve_access` asks for it."""
    from adaptive_apex.testing.t0_parity import SERIES_SPEC, series_spec
    declared = next(iter(SERIES_SPEC))
    ts = br.targets([{"strategy_id": "A", "instrument": declared, "interval": "1d"},
                     {"strategy_id": "B", "instrument": "BTC-USD.CC", "interval": "1h"}])
    by = {(t.symbol, t.interval): t.spec_dict() for t in ts}
    want = dict(series_spec(declared), source="eodhd")
    assert by[(want["symbol"], "1d")] == {k: str(v) for k, v in want.items()}
    assert by[("BTC-USD.CC", "1h")] == {"symbol": "BTC-USD.CC", "source": "eodhd"}


def test_the_record_is_publication_lag_sightings():
    """Answered asks become `publication_lag` sightings; a bar first seen at a
    later ask yields one observed lag, and the summary reads UNMEASURED with
    its count until 29 exist — never a zero."""
    rows = [{"at": "2026-11-10T01:00:00+00:00", "outcome": br.NOT_YET, "vendor": "eodhd",
             "interval": "1d", "symbol": "X.CC", "closes": ["2026-11-09T00:00:00+00:00"]},
            {"at": "2026-11-10T02:00:00+00:00", "outcome": br.GOT, "vendor": "eodhd",
             "interval": "1d", "symbol": "X.CC",
             "closes": ["2026-11-09T00:00:00+00:00", "2026-11-10T00:00:00+00:00"]},
            {"at": "2026-11-10T03:00:00+00:00", "outcome": br.DEFERRED, "vendor": "eodhd",
             "interval": "1d", "symbol": "X.CC"}]
    from adaptive_apex.runtime.publication_lag import observed_lags, summarise
    s = br.sightings(rows)
    assert len(s) == 2
    assert observed_lags(s) == {"eodhd:1d": [7200.0]}
    assert summarise(s)["eodhd:1d"].state == "UNMEASURED"


def test_the_tester_cycle_refreshes_before_its_stations_and_only_with_an_instant(monkeypatch):
    import scripts.loop_tester as lt
    order = []
    monkeypatch.setattr(lt, "intake_sweep", lambda on: {})
    monkeypatch.setattr(lt, "forward_learning", lambda on: {})
    monkeypatch.setattr(lt, "_stamp_cycle", lambda *a: None)
    monkeypatch.setattr(lt, "_progress", lambda row: order.append(("row", row)))
    monkeypatch.setattr(lt, "run_stations", lambda on: order.append(("stations",)) or {
        s: {"rc": 0, "tail": ""} for s in ("t0_parity_run.py", "t1_paper_run.py", "t2_live_run.py")})
    monkeypatch.setattr(lt, "_TIMING_CLOCK", None)
    import adaptive_apex.testing.bar_refresh as mod
    monkeypatch.setattr(mod, "refresh_due",
                        lambda root, now: order.append(("refresh", now)) or {"legs": 0})
    # the same stations `tests/test_f132_station_timing.py`'s fixture stubs, so
    # no live store is read or written
    import sys
    import types
    import adaptive_apex.health.lineage_probe as lp
    monkeypatch.setattr(lp, "record_cycle", lambda *a, **k: None)
    import adaptive_apex.testing.lesson_resolution as lr
    monkeypatch.setattr(lr, "append_resolutions", lambda *a, **k: {})
    import scripts.measure_proxy_fidelity as pf
    monkeypatch.setattr(pf, "measure_registry", lambda *a, **k: {})
    import adaptive_apex.testing.holder_restatement as hr
    monkeypatch.setattr(hr, "measure", lambda *a, **k: {})
    fake_re = types.ModuleType("receipt_events")
    fake_re.run = lambda *a, **k: None
    monkeypatch.setitem(sys.modules, "receipt_events", fake_re)
    import adaptive_apex.reporting.l_emitter as le
    monkeypatch.setattr(le, "render_l", lambda *a, **k: None)
    monkeypatch.setattr(lt, "_TAIL", {})
    monkeypatch.setattr(lt, "_CYCLE_NOW", None)
    lt.one_cycle("2026-11-11")
    assert not [o for o in order if o[0] == "refresh"]
    assert "bar_refresh" not in order[-1][1]
    order.clear()
    at = dt.datetime(2026, 11, 11, 13, 0, tzinfo=UTC)
    monkeypatch.setattr(lt, "_CYCLE_NOW", at)
    lt.one_cycle("2026-11-11")
    kinds = [o[0] for o in order]
    assert kinds.index("refresh") < kinds.index("stations")
    assert order[kinds.index("refresh")][1] == at
    assert order[-1][1]["bar_refresh"] == {"legs": 0}


def test_main_hands_the_one_clock_read_to_one_cycle_and_clears_it(monkeypatch):
    import sys
    import scripts.loop_tester as lt
    seen = {}

    def fake_cycle(on, recorded_at=None):
        seen["now"] = lt._CYCLE_NOW
        seen["recorded_at"] = recorded_at
        return {"cycle_on": on, "intake": {}, "t0_rc": 0, "t1_rc": 0}

    monkeypatch.setattr(lt, "one_cycle", fake_cycle)
    monkeypatch.setattr(sys, "argv", ["loop_tester.py", "--run-on", "2026-11-11"])
    assert lt.main() == 0
    now = seen["now"]
    assert now is not None and now.tzinfo is not None
    assert seen["recorded_at"] == now.astimezone().replace(
        tzinfo=None, microsecond=0).isoformat(timespec="seconds")
    assert lt._CYCLE_NOW is None
