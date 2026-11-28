"""F131 / CL-521 — the bar scheduler's core, the publication-lag reader, and
the large-n binomial fix in `execution_delay` (research note
`research/R-F131-bar-scheduler.md`; gate `scripts/mc_f131_bar_scheduler.py`)."""

from __future__ import annotations

import datetime as dt
import importlib.util
import sys
from pathlib import Path

import pytest

from adaptive_apex.runtime import bar_scheduler as bs
from adaptive_apex.runtime import execution_delay as ed
from adaptive_apex.runtime import publication_lag as pl

U = dt.timezone.utc
ROOT = Path(__file__).resolve().parents[1]


def T(*a):
    return dt.datetime(*a, tzinfo=U)


def measured(src, p50=30.0, up=60.0, n=40):
    return pl.LagSummary(src, pl.MEASURED, n, up, 2.0, "planted", p50_s=p50)


# ── venue clocks ──────────────────────────────────────────────────────────

def test_a_session_venues_last_intraday_bar_closes_at_the_session_close():
    c = bs.bar_closes("SPY.US", "1h", T(2026, 11, 9), T(2026, 11, 10))
    assert c[-1] == T(2026, 11, 9, 21, 0)          # 16:00 New York, winter
    assert all(T(2026, 11, 9, 14, 30) < x <= T(2026, 11, 9, 21, 0) for x in c)


def test_no_session_bar_on_a_weekend_and_no_fx_bar_on_saturday():
    assert bs.bar_closes("SPY.US", "15m", T(2026, 11, 7), T(2026, 11, 8, 23)) == []
    assert bs.bar_closes("EURUSD.FOREX", "1h", T(2026, 11, 7, 1), T(2026, 11, 7, 20)) == []


def test_crypto_has_every_hour_and_a_daily_close_at_utc_midnight():
    assert len(bs.bar_closes("BTC-USD.CC", "1h", T(2026, 11, 9), T(2026, 11, 10))) == 24
    assert bs.bar_closes("BTC-USD.CC", "1d", T(2026, 11, 9), T(2026, 11, 10)) == [T(2026, 11, 10)]


def test_a_symbol_without_a_clock_is_refused_not_guessed():
    with pytest.raises(bs.SchedulerMisuse):
        bs.bar_closes("XYZ.NOWHERE", "1h", T(2026, 11, 9), T(2026, 11, 10))


# ── due ───────────────────────────────────────────────────────────────────

def test_an_unmeasured_source_has_no_due_time_and_says_why():
    h = bs.Holder("a", "BTC-USD.CC", "15m", "thin")
    thin = pl.LagSummary("thin", pl.UNMEASURED, 3, None, None, "3 seen")
    r = bs.due([h], T(2026, 11, 9, 10, 7), {}, {"thin": thin})
    assert r.firings == () and r.waiting[0][0] == "a"
    assert bs.WAIT_UNMEASURED in r.waiting[0][1]
    assert bs.due([h], T(2026, 11, 9, 10, 7), {}, {}).waiting[0][1] == bs.WAIT_NO_LAG_ROW


def test_due_fires_once_for_the_newest_bar_and_counts_the_collapsed_gap():
    h = bs.Holder("a", "BTC-USD.CC", "15m", "k")
    r = bs.due([h], T(2026, 11, 9, 10, 7), {"a": T(2026, 11, 9, 9, 0)},
               {"k": measured("k", p50=30.0, up=60.0)})
    (f,) = r.firings
    assert f.bar_close == T(2026, 11, 9, 10, 0)
    assert f.due_at == T(2026, 11, 9, 10, 0, 30)               # the MEDIAN lag
    assert f.collapsed == 3                                     # 9:15, 9:30, 9:45
    assert f.give_up_at == T(2026, 11, 9, 10, 0) + dt.timedelta(
        seconds=60 + bs.RETRY_BACKOFF_S * bs.RETRY_ATTEMPTS)
    assert r.next_due_at == T(2026, 11, 9, 10, 15, 30)


def test_a_bar_whose_lag_has_not_passed_is_not_due():
    h = bs.Holder("a", "BTC-USD.CC", "15m", "k")
    r = bs.due([h], T(2026, 11, 9, 10, 0, 20), {"a": T(2026, 11, 9, 9, 45)},
               {"k": measured("k", p50=30.0)})
    assert r.firings == ()


def test_lag_seconds_reads_the_median_and_never_above_the_bound():
    assert bs.lag_seconds(measured("k", p50=30.0, up=60.0))[0] == 30.0
    assert bs.lag_seconds(measured("k", p50=90.0, up=60.0))[0] == 60.0


def test_retry_stops_at_the_give_up_instant():
    due = T(2026, 11, 9, 10, 0, 30)
    assert bs.retry_at(due, 1) == due + dt.timedelta(seconds=bs.RETRY_BACKOFF_S)
    gu = due + dt.timedelta(seconds=40)
    assert bs.retry_at(due, 2, gu) == due + dt.timedelta(seconds=30)
    assert bs.retry_at(due, 3, gu) is None
    with pytest.raises(bs.SchedulerMisuse):
        bs.retry_at(due, 0)


def test_a_naive_instant_is_refused():
    with pytest.raises(bs.SchedulerMisuse):
        bs.due([], dt.datetime(2026, 11, 9), {}, {})


# ── bounds ────────────────────────────────────────────────────────────────

def _tick(i, delay):
    c = T(2026, 11, 9) + dt.timedelta(minutes=15 * i)
    d = c + dt.timedelta(seconds=delay)
    return bs.TickRecord("bar", "a", c, d, d, c, d, 0)


def test_the_decision_bound_is_absent_below_29_and_never_zero():
    assert bs.decision_delay_bound([_tick(i, 50) for i in range(28)]) == (None, 28)
    ub, n = bs.decision_delay_bound([_tick(i, 50 + i) for i in range(40)])
    assert n == 40 and ub is not None and ub >= 50 + 36


def test_the_derived_bound_names_the_missing_part_and_adds_accept_to_fill():
    miss = bs.derived_bound("ibkr", None)
    assert miss.seconds is None and "close_to_decision_s" in miss.basis
    got = bs.derived_bound("ibkr", 120.0, n=40)
    assert got.seconds == 120.0 + bs.ACCEPT_TO_FILL["ibkr"][0]
    assert bs.derived_bound("nowhere", 120.0).seconds is None


# ── publication lag ───────────────────────────────────────────────────────

def test_a_bar_present_at_the_first_poll_is_not_an_observation():
    c0, c1 = T(2026, 11, 9, 10, 0), T(2026, 11, 9, 10, 1)
    s = [pl.Sighting("k", "X", "1m", T(2026, 11, 9, 10, 0, 40), (c0,)),
         pl.Sighting("k", "X", "1m", T(2026, 11, 9, 10, 1, 4), (c0, c1))]
    assert pl.observed_lags(s) == {"k": [4.0]}


def test_an_in_progress_bar_recorded_as_closed_is_refused():
    s = [pl.Sighting("k", "X", "1m", T(2026, 11, 9, 10, 0), ()),
         pl.Sighting("k", "X", "1m", T(2026, 11, 9, 10, 0, 30), (T(2026, 11, 9, 10, 1),))]
    with pytest.raises(pl.PublicationLagMisuse):
        pl.observed_lags(s)


def test_too_few_sightings_read_unmeasured_with_the_count():
    assert pl.min_observations() == 29
    base = T(2026, 11, 9, 10)
    s = [pl.Sighting("k", "X", "1m", base, ())]
    for i in range(1, 29):
        s.append(pl.Sighting("k", "X", "1m", base + dt.timedelta(minutes=i, seconds=3),
                             tuple(base + dt.timedelta(minutes=j) for j in range(1, i + 1))))
    summ = pl.summarise(s)["k"]
    assert summ.state == pl.UNMEASURED and summ.n == 28 and summ.p90_upper_s is None
    s.append(pl.Sighting("k", "X", "1m", base + dt.timedelta(minutes=29, seconds=3),
                         tuple(base + dt.timedelta(minutes=j) for j in range(1, 30))))
    summ = pl.summarise(s)["k"]
    assert summ.state == pl.MEASURED and summ.n == 29 and summ.p50_s == 3.0


# ── the binomial fix in execution_delay ───────────────────────────────────

def test_the_log_space_ranks_equal_the_exact_ranks_up_to_the_boundary(monkeypatch):
    for n in (29, 300, 1000):
        for q in (0.5, 0.9):
            exact = (ed.upper_bound_rank(n, q), ed.lower_bound_rank(n, q))
            monkeypatch.setattr(ed, "EXACT_MAX_N", 0)
            ed.upper_bound_rank.cache_clear(); ed.lower_bound_rank.cache_clear()
            logged = (ed.upper_bound_rank(n, q), ed.lower_bound_rank(n, q))
            monkeypatch.setattr(ed, "EXACT_MAX_N", 1000)
            ed.upper_bound_rank.cache_clear(); ed.lower_bound_rank.cache_clear()
            assert exact == logged, (n, q)


def test_a_large_sample_no_longer_overflows():
    assert ed.upper_bound_rank(5000, 0.9) == 4536
    assert ed.lower_bound_rank(5000, 0.5) == 2442
    assert ed.quantile_upper_bound(range(3000), 0.9) is not None


# ── the gate ──────────────────────────────────────────────────────────────

def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_f131_bar_scheduler", ROOT / "scripts" / "mc_f131_bar_scheduler.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def test_one_gate_world_is_green_and_the_replay_plant_reads_red():
    g = _gate()
    r = g.judge_world(g.World(131, 0, None))
    assert all(r[k] for k in ("I1", "I2", "I3", "I4", "I6", "I7"))
    assert all(ok and below for ok, below in r["I5_pairs"])
    assert not g.judge_world(g.World(131, 0, "replay"))["I6"]
