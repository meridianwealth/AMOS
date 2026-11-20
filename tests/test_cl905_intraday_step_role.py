"""CL-905 (F199): a stepped intraday rule pays for ONE decision per bar, not the whole prefix.

THE FAULT. `intraday_session.roles_for` memoises on the series' length and last stamp. The
stepping view (F199 / CL-851) hands a rule a new length at every bar, so `decision_roles` ran
over the whole prefix at every bar: 2,000 calls on a 2,000-bar series, 16.7 s against 0.018 s
(measured 2026-11-20 at b42fee28).

THE MECHANISM. `intraday_session.role_at` answers for one bar from that bar's own trading day
and the one before it, by the same `_day_entry` `decision_roles` reads.

Cost is asserted by COUNT (whole-prefix computations, stamp rows computed), never by wall time.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import intraday_session as isn  # noqa: E402
from adaptive_apex.research.stepping_view import FutureRead, StepView  # noqa: E402

FMT = "%Y-%m-%d %H:%M:%S"


def _prices(n, seed):
    rng, px, out = random.Random(seed), 100.0, []
    for _ in range(n):
        px *= 1.0 + rng.gauss(0, 0.004)
        out.append(px)
    return out


def _clock_series(n, seed, start=dt.datetime(2026, 1, 5, 0, 0), minutes=15):
    """Every bar on the clock, all week (a crypto venue's shape)."""
    px = _prices(n, seed)
    return [((start + dt.timedelta(minutes=minutes * k)).strftime(FMT), px[k]) for k in range(n)]


def _session_series(days, seed, drop=0.0, jitter=False):
    """US session bars, 13:30 to 21:00 UTC in January (09:30 to 16:00 New York), every 15
    minutes stamped 5 minutes before the close as EODHD's positional bars are. `drop` removes
    a share of bars (gaps); `jitter` moves the phase by 5 minutes at each gap."""
    rng = random.Random(seed)
    stamps, day, phase = [], dt.date(2026, 1, 5), 0
    for _ in range(days):
        while day.weekday() >= 5:
            day += dt.timedelta(days=1)
        t = dt.datetime.combine(day, dt.time(13, 40))
        end = dt.datetime.combine(day, dt.time(21, 0))
        while t + dt.timedelta(minutes=5) <= end:
            if rng.random() >= drop:
                stamps.append(t + dt.timedelta(minutes=phase))
            elif jitter:
                phase = (phase + 5) % 15
            t += dt.timedelta(minutes=15)
        day += dt.timedelta(days=1)
    stamps = sorted(set(stamps))
    px = _prices(len(stamps), seed + 1)
    return [(s.strftime(FMT), px[k]) for k, s in enumerate(stamps)]


def _fx_series(n, seed):
    """Monday to Friday, around the clock, 15m."""
    out, t = [], dt.datetime(2026, 1, 4, 22, 0)
    while len(out) < n:
        if not (t.weekday() == 5 or (t.weekday() == 4 and t.hour >= 22) or (t.weekday() == 6 and t.hour < 22)):
            out.append(t)
        t += dt.timedelta(minutes=15)
    px = _prices(n, seed)
    return [(s.strftime(FMT), px[k]) for k, s in enumerate(out)]


CASES = [
    ("BTC-USD.CC", "15m", lambda: _clock_series(700, 1), 30, 60),
    ("BTC-USD.CC", "1h", lambda: _clock_series(500, 2, minutes=60), 60, 120),
    ("SPY.US", "15m", lambda: _session_series(14, 3), 30, 60),
    ("SPY.US", "15m", lambda: _session_series(14, 4, drop=0.15), 30, 90),
    ("SPY.US", "15m", lambda: _session_series(14, 5, drop=0.15, jitter=True), 30, 60),
    ("EURUSD.FOREX", "15m", lambda: _fx_series(900, 6), 30, 60),
    ("NOCLOCK.XX", "15m", lambda: _clock_series(120, 7), 30, 60),
]


def _prefix_reference(sym, iv, s, i, o, h):
    """The record's definition: the roles of the series AS IT STOOD at bar i, read at bar i."""
    roles = isn.decision_roles(sym, iv, [x for x, _ in s[:i + 1]], open_min=o, hold_min=h)
    r = roles.role.get(i)
    return r, (roles.entries[i] if r == isn.ENTRY else None)


@pytest.mark.parametrize("sym,iv,make,o,h", CASES)
def test_plant_role_at_is_the_prefix_roles_at_every_bar(sym, iv, make, o, h):
    s = make()
    seen = set()
    for i in range(len(s)):
        want = _prefix_reference(sym, iv, s, i, o, h)
        got = isn.role_at(sym, iv, s, i, open_min=o, hold_min=h)
        assert got == want, (sym, iv, i, s[i][0])
        seen.add(want[0])
    if sym != "NOCLOCK.XX":
        assert {isn.ENTRY, isn.HOLD, None} <= seen          # the case exercises every role


def test_plant_role_at_reads_no_stamp_after_its_bar():
    s = _session_series(8, 11, drop=0.1)
    for i in range(len(s)):
        a = isn.role_at("SPY.US", "15m", StepView(s, i), i, open_min=30, hold_min=30)
        b = isn.role_at("SPY.US", "15m", s, i, open_min=30, hold_min=30)
        assert a == b                                       # a FutureRead would have raised


def test_plant_an_unsorted_series_is_answered_by_the_prefix_not_guessed():
    s = _session_series(6, 12)
    k = len(s) // 2
    s[k], s[k + 7] = s[k + 7], s[k]                         # two bars out of order
    for i in range(len(s)):
        assert isn.role_at("SPY.US", "15m", s, i, open_min=30, hold_min=30) == \
            _prefix_reference("SPY.US", "15m", s, i, 30, 30), i


def _count_prefix_builds(monkeypatch):
    calls = {"n": 0}
    orig = isn.decision_roles

    def counted(*a, **k):
        calls["n"] += 1
        return orig(*a, **k)

    monkeypatch.setattr(isn, "decision_roles", counted)
    return calls


def _walk(s, p, viewed):
    pos, out = 0, []
    for i in range(len(s)):
        pos = rs.r_intraday_momentum(StepView(s, i) if viewed else s, i, p, pos)
        out.append(pos)
    return out


def test_plant_a_stepped_walk_builds_no_whole_prefix_roles(monkeypatch):
    """THE FAULT'S OWN PLANT: on HEAD this read one `decision_roles` call per bar."""
    s = _clock_series(600, 21)
    p = {"symbol": "BTC-USD.CC", "interval": "15m", "open_min": 30, "hold_min": 60}
    isn._ROLES.clear()
    calls = _count_prefix_builds(monkeypatch)
    _walk(s, p, viewed=True)
    assert calls["n"] <= 1, f"{calls['n']} whole-prefix role builds over {len(s)} stepped bars"


def test_plant_stamp_rows_are_computed_once_per_stamp_when_stepped(monkeypatch):
    """Linear by count: each stamp's close instant is computed once across the whole walk."""
    s = _clock_series(800, 22)
    p = {"symbol": "BTC-USD.CC", "interval": "15m", "open_min": 30, "hold_min": 60}
    isn._STAMP_ROWS.clear()
    calls = {"n": 0}
    orig = isn.close_instant

    def counted(*a, **k):
        calls["n"] += 1
        return orig(*a, **k)

    monkeypatch.setattr(isn, "close_instant", counted)
    _walk(s, p, viewed=True)
    assert calls["n"] == len(s)


def test_plant_the_walk_back_stops_at_the_previous_trading_day():
    """One decision reads its own day and the one before, however long the series is."""

    class Counting(list):
        reads = 0

        def __getitem__(self, k):
            Counting.reads += 1
            return list.__getitem__(self, k)

    s = Counting(_clock_series(96 * 30, 23))
    i = len(s) - 1
    Counting.reads = 0
    isn.role_at("BTC-USD.CC", "15m", s, i, open_min=30, hold_min=60)
    assert Counting.reads <= 2 * 96 + 2


@pytest.mark.parametrize("sym,iv,make,o,h", CASES)
def test_twin_viewed_and_whole_series_walks_hold_the_same_positions(sym, iv, make, o, h):
    """GREEN before and after: the fault moved cost, never a position."""
    s = make()
    p = {"symbol": sym, "interval": iv, "open_min": o, "hold_min": h}
    assert _walk(s, p, viewed=True) == _walk(s, p, viewed=False)


@pytest.mark.parametrize("sym,iv,make,o,h", CASES)
def test_the_rule_holds_what_the_prefix_roles_say(sym, iv, make, o, h):
    """The rule's positions against an independent walk of `decision_roles` on each prefix."""
    s = make()
    p = {"symbol": sym, "interval": iv, "open_min": o, "hold_min": h}
    pos, want = 0, []
    for i in range(len(s)):
        r, ref = _prefix_reference(sym, iv, s, i, o, h)
        if r == isn.HOLD:
            pass
        elif r == isn.ENTRY and not ref.held and s[ref.open_end][1] > s[ref.prev_close][1]:
            pos = 1
        else:
            pos = 0
        want.append(pos)
    assert _walk(s, p, viewed=True) == want


def test_a_rule_that_reads_past_its_bar_still_raises_under_the_view():
    s = _clock_series(50, 31)
    with pytest.raises(FutureRead):
        StepView(s, 10)[11]


def test_roles_for_still_answers_a_whole_series_reader():
    """The gates and measurements that read a whole series' roles are unchanged."""
    s = _session_series(6, 41)
    a = isn.roles_for("SPY.US", "15m", s, open_min=30, hold_min=30)
    b = isn.decision_roles("SPY.US", "15m", [x for x, _ in s], open_min=30, hold_min=30)
    assert a.role == b.role and a.entries == b.entries and a.held_days == b.held_days
