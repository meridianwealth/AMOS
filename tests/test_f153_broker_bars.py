"""F153-BROKER-BAR-CUTOVER: the broker's own bars (CL-629), the fine fill
carried onto the judged level (CL-541), and the bound derived from the live
bar loop's decisions (CL-629 (iii), CL-520's detector). Each mechanism has a
RED plant (the fault) and a GREEN twin (same path, healthy)."""

from __future__ import annotations

import datetime as dt
import json
import math

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.runtime import bar_scheduler as bs
from adaptive_apex.runtime import broker_bars as bb

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 11, 11, 15, 0, 30, tzinfo=UTC)


def _kraken_body(starts):
    # Dated note, 2026-12-23 (F268 / CL-1344, session A3, research/R-F268-broker-bar-checks.md):
    # the reader now refuses a bar whose close lies above its high. This world closed at 100+i
    # under a high of 101; the high is now at least the close. The closes, the key and the timing
    # are unchanged. A world, not a criterion.
    rows = [[s, "100", str(max(101, 100 + i)), "99", str(100 + i), "100", "2.5", 7]
            for i, s in enumerate(starts)]
    return {"error": [], "result": {"XXBTZUSD": rows, "last": starts[-1]}}


def _ibkr_body(starts_ms, delay=0, bar_s=60):
    return {"mktDataDelay": delay, "barLength": bar_s,
            "data": [{"o": 1.1, "h": 1.2, "l": 1.0, "c": 1.1 + i / 1e4, "v": 0, "t": t}
                     for i, t in enumerate(starts_ms)]}


# -- CL-629: the broker's bars -------------------------------------------------

def test_kraken_reader_drops_the_forming_candle_and_a_bar_our_clock_has_not_passed():
    t = int(NOW.timestamp()) // 60 * 60
    body = _kraken_body([t - 180, t - 120, t - 60, t])     # last = forming
    seen = {}
    r = bb.kraken_bars("BTC-USD.CC", "1m", NOW, lambda u, p: (seen.update(p), body)[1])
    assert seen == {"pair": "XBTUSD", "interval": "1"}
    assert [b.close_at for b in r.bars] == [dt.datetime.fromtimestamp(x, UTC)
                                           for x in (t - 120, t - 60, t)]
    assert r.dropped_open == 1 and r.newest.close == 102.0
    s = bb.sighting(r)
    assert s.source == "kraken_ohlc" and s.closes[-1] == r.newest.close_at


def test_plant_a_kraken_bar_closing_after_our_read_is_never_counted_closed():
    # Kraken returned a bar as finished ~1 s before its close by our clock
    # (2026-11-10): a reader that trusted the venue's word would read it
    t = int(NOW.timestamp()) // 60 * 60 + 60                # closes 29.5 s after NOW
    r = bb.kraken_bars("BTC-USD.CC", "1m", NOW, lambda u, p: _kraken_body([t - 60, t, t + 60]))
    assert all(b.close_at <= NOW for b in r.bars)


def test_ibkr_reader_reads_bar_start_milliseconds_and_refuses_delayed_data():
    t = int(NOW.timestamp()) // 60 * 60
    r = bb.ibkr_bars("EURUSD.FOREX", "1m", NOW,
                     lambda u, p: _ibkr_body([(t - 120) * 1000, (t - 60) * 1000, t * 1000]))
    assert r.source == "ibkr_history" and len(r.bars) == 2 and r.dropped_open == 1
    with pytest.raises(bb.BrokerBarsUnavailable, match="DELAYED"):
        bb.ibkr_bars("EURUSD.FOREX", "1m", NOW, lambda u, p: _ibkr_body([t * 1000], delay=900000))
    with pytest.raises(bb.BrokerBarsUnavailable, match="barLength"):
        bb.ibkr_bars("EURUSD.FOREX", "1m", NOW, lambda u, p: _ibkr_body([t * 1000], bar_s=300))


@pytest.mark.parametrize("sym,interval,why", [
    ("GBPUSD.FOREX", "1m", "no IBKR conid"),
    ("BTC-USD.CC", "2m", "not a broker bar size"),
    ("AMD.US", "1m", "no IBKR conid"),
])
def test_a_read_that_cannot_be_honest_is_refused_by_name_never_empty(sym, interval, why):
    with pytest.raises(bb.BrokerBarsUnavailable, match=why):
        bb.read_bars(sym, interval, NOW, lambda u, p: {})


def test_a_venue_error_and_a_transport_failure_are_refusals_not_no_bars():
    with pytest.raises(bb.BrokerBarsUnavailable, match="venue error"):
        bb.kraken_bars("BTC-USD.CC", "1m", NOW, lambda u, p: {"error": ["EGeneral:Too many requests"]})

    def boom(u, p):
        raise TimeoutError("read timed out")
    with pytest.raises(bb.BrokerBarsUnavailable, match="TimeoutError"):
        bb.ibkr_bars("EURUSD.FOREX", "1m", NOW, boom)


def test_routing_follows_the_estates_one_venue_owner():
    assert bb.venue_for("BTC-USD.CC") == "kraken"
    assert bb.venue_for("EURUSD.FOREX") == "ibkr"


# -- CL-541: the fine fill carried onto the judged level -------------------------

def _world(offset_bps):
    """Four 15m bars; the minute feed sits `offset_bps` BELOW the bar feed."""
    t0 = dt.datetime(2026, 10, 27, 10, 0, tzinfo=UTC)
    closes = [1.1000, 1.1010, 1.1005, 1.1020]
    stamps = [f"b{i}" for i in range(4)]
    close_utc = {s: t0 + dt.timedelta(minutes=15 * i) for i, s in enumerate(stamps)}
    k = 1.0 - offset_bps / 1e4
    fine = []
    for i in range(3):
        a, b = closes[i], closes[i + 1]
        for m in range(1, 16):
            fine.append((close_utc[stamps[i]] + dt.timedelta(minutes=m),
                         (a + (b - a) * m / 15) * k))
    fine.insert(0, (close_utc[stamps[0]], closes[0] * k))
    return list(zip(stamps, closes)), close_utc, sorted(fine)


def _round_trip(plan, closes):
    # long decided on bar 0, flat decided on bar 1: entry fills inside bar 1,
    # exit inside bar 2 -> earned on bars 1 and 2
    e1 = fc.earned(0, 1, plan.inner[1], closes[0], closes[1])
    e2 = fc.earned(1, 0, plan.inner[2], closes[1], closes[2])
    return e1, e2


def _plan(series, close_utc, fine):
    return fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m",
                         close_utc=close_utc, fine=fine, latency_s=300.0,
                         latency_basis="test")


def test_twin_with_no_level_gap_the_anchor_changes_nothing(monkeypatch):
    series, cu, fine = _world(0.0)
    closes = [c for _, c in series]
    anchored = _round_trip(_plan(series, cu, fine), closes)
    monkeypatch.setattr(fc, "FINE_ANCHOR_POLICY", "level")
    level = _round_trip(_plan(series, cu, fine), closes)
    assert anchored == pytest.approx(level, abs=1e-12)


def test_plant_a_level_gap_is_charged_as_return_only_under_the_level_policy(monkeypatch):
    series, cu, fine = _world(2.74)          # the measured EURUSD gap, 2026-10-26..30
    _, cu0, fine0 = _world(0.0)
    closes = [c for _, c in series]
    truth = _round_trip(_plan(series, cu0, fine0), closes)
    anchored = _round_trip(_plan(series, cu, fine), closes)
    assert anchored == pytest.approx(truth, abs=1e-12)        # GREEN: no level leaks
    monkeypatch.setattr(fc, "FINE_ANCHOR_POLICY", "level")
    level = _round_trip(_plan(series, cu, fine), closes)
    # RED under the old pricing: the entry leg alone carries ~2.74 bps of level
    assert abs((level[0] - truth[0]) * 1e4 - 2.74) < 0.05


def test_a_fine_feed_with_no_close_at_the_anchor_falls_back_by_name():
    series, cu, fine = _world(2.74)
    fine = [x for x in fine if x[0] != cu["b0"]]
    plan = _plan(series, cu, fine)
    assert plan.reasons[1] == fc.NO_ANCHOR and plan.executable[1] is False
    assert plan.inner[1] == series[1][1]


# -- CL-629 (iii): the bound derived from the bar loop's own decisions ----------

def _store(tmp_path, n, delay_s, venue="kraken"):
    p = tmp_path.joinpath(*bs.TICK_STORE)
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(n):
        c = dt.datetime(2026, 11, 11, 0, 0, tzinfo=UTC) + dt.timedelta(minutes=15 * i)
        rows.append(json.dumps({"module": "decision", "strategy_id": "S1", "venue": venue,
                                "scheduled": (c + dt.timedelta(seconds=2)).isoformat(),
                                "started": (c + dt.timedelta(seconds=2)).isoformat(),
                                "ended": (c + dt.timedelta(seconds=3)).isoformat(),
                                "bar_close": c.isoformat(),
                                "decided": (c + dt.timedelta(seconds=delay_s + i % 3)).isoformat(),
                                "attempts": 1}))
    p.write_text("\n".join(rows) + "\n{not json\n", encoding="utf-8")
    return tmp_path


def test_twin_too_few_decisions_keep_the_declared_bound(tmp_path, monkeypatch):
    root = _store(tmp_path, 10, 3.0)
    monkeypatch.setattr(fc, "derived_latency_s",
                        lambda v, r=None: (bs.scheduler_bound(v, root).seconds, "x"))
    b = bs.scheduler_bound("kraken", root)
    assert b.seconds is None and "close_to_decision_s" in b.basis
    secs, why = fc.declared_latency_s("kraken", "15m")
    assert secs == fc.DELAY_BOUNDS["kraken"].seconds and why.startswith("A PRIORI BOUND")


def test_enough_decisions_derive_the_bound_and_replace_the_declared_one(tmp_path, monkeypatch):
    root = _store(tmp_path, 60, 3.0)
    b = bs.scheduler_bound("kraken", root)
    assert b.seconds is not None and 3.0 <= b.seconds <= 6.0
    assert bs.scheduler_bound("ibkr", root).seconds is None      # per venue, never shared
    real = fc.derived_latency_s
    monkeypatch.setattr(fc, "derived_latency_s", lambda v, r=None: real(v, root))
    secs, why = fc.declared_latency_s("kraken", "15m")
    assert secs == b.seconds and why.startswith("DERIVED BOUND")
    assert fc.declared_latency_s("kraken", "1d")[0] is None
    monkeypatch.setattr(fc, "DERIVED_BOUND_POLICY", "declared")
    assert fc.declared_latency_s("kraken", "15m")[0] == fc.DELAY_BOUNDS["kraken"].seconds


def test_cl520_a_row_priced_on_the_declared_bound_is_due_once_a_bound_is_derived(monkeypatch):
    row = {"strategy_id": "S1", "instrument": "BTC-USD.CC", "interval": "15m",
           "fill_convention": {"plan": {"target": fc.CLOSE_PLUS_BOUND, "bars_executable": 40,
                                        "latency_basis": "A PRIORI BOUND (R-CL517-2)"}}}
    monkeypatch.setattr(fc, "derived_latency_s", lambda v, r=None: (None, "too few"))
    assert fc.bound_rejudges_due([row], None) == []
    monkeypatch.setattr(fc, "derived_latency_s", lambda v, r=None: (4.2, "DERIVED BOUND x"))
    due = fc.bound_rejudges_due([row], None)
    assert len(due) == 1 and due[0]["measured_latency_s"] == 4.2
    row["fill_convention"]["plan"]["latency_basis"] = "DERIVED BOUND (R-CL629-1 (iii))"
    assert fc.bound_rejudges_due([row], None) == []


# -- CL-654: a daily bar is due when R-TB-4 lets it be held --------------------

def test_plant_a_daily_fx_bar_is_never_due_before_r_tb_4_holds_it():
    span = (dt.datetime(2026, 11, 9, 12, tzinfo=UTC), dt.datetime(2026, 11, 11, 12, tzinfo=UTC))
    closes = bs.bar_closes("EURUSD.FOREX", "1d", *span)
    # the session clock alone says 21:00 UTC (17:00 New York); R-TB-4 holds to 00:00
    assert closes and all(c.hour == 0 and c.minute == 0 for c in closes)


def test_twin_a_session_equity_daily_bar_keeps_its_session_close():
    span = (dt.datetime(2026, 11, 9, 12, tzinfo=UTC), dt.datetime(2026, 11, 11, 12, tzinfo=UTC))
    assert [c.hour for c in bs.bar_closes("SPY.US", "1d", *span)] == [21, 21]
