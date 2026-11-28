"""F14 / CL-410: a daily file's clock, read per quarter, and the join that
respects it (`adaptive_apex/series/series_clock.py`).

Every world here is built in the test from integers; no live store is read.
"""
from __future__ import annotations

import ast
import datetime as dt
import hashlib
import math
import random
from pathlib import Path

import pytest

from adaptive_apex.series import series_clock as S

REPO = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ helpers

def _days(start: dt.date, n: int):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def _world(n=130, lag=0, seed=1, noise=0.0, start=dt.date(2024, 1, 1)):
    """An anchor of UTC-day returns and a daily file whose return dated D is
    the anchor's return dated D + lag (calendar days), as closes."""
    rnd = random.Random(seed)
    cal = [start + dt.timedelta(days=i - 7) for i in range(n * 2 + 7)]
    anchor = {d.isoformat(): rnd.gauss(0, 0.01) for d in cal}
    rows, px = [], 100.0
    days = [d for d in cal if d.weekday() < 5 and d >= start][: n]
    rows.append(((days[0] - dt.timedelta(days=1)).isoformat(), px))
    for d in days:
        src = (d + dt.timedelta(days=lag)).isoformat()
        px *= 1 + anchor[src] + rnd.gauss(0, noise)
        rows.append((d.isoformat(), px))
    return rows, anchor


# ------------------------------------------------------------- arithmetic

def test_steiger_is_zero_for_equal_correlations_and_signed():
    assert S.steiger_z(0.5, 0.5, 0.2, 100) == pytest.approx(0.0)
    assert S.steiger_z(0.9, 0.1, 0.0, 100) > S.Z_CRIT
    assert S.steiger_z(0.1, 0.9, 0.0, 100) < -S.Z_CRIT


def test_steiger_grows_with_n():
    assert S.steiger_z(0.6, 0.4, 0.1, 400) > S.steiger_z(0.6, 0.4, 0.1, 50)


def test_daily_returns_are_dated_by_the_later_row():
    r = S.daily_returns([("2024-01-05", 100.0), ("2024-01-08", 110.0)])
    assert list(r) == ["2024-01-08"] and r["2024-01-08"] == pytest.approx(0.1)


def test_quarter_and_year_units():
    assert S.quarter_of("2024-05-31") == "2024Q2"
    assert S.UNITS["year"]("2024-05-31 10:00") == "2024"


# ---------------------------------------------------------------- reading

def test_an_aligned_file_reads_aligned():
    rows, anc = _world(lag=0)
    rd = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anc)])
    full = [p for p in rd.periods if p.n >= S.N_MIN]
    assert full and all(p.verdict == S.ALIGNED and p.lag == 0 for p in full)


def test_an_offset_file_reads_offset_minus_one():
    rows, anc = _world(lag=-1)
    rd = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anc)])
    full = [p for p in rd.periods if p.n >= S.N_MIN]
    assert full and all(p.verdict == S.OFFSET and p.lag == -1 for p in full)
    assert rd.lag_on(full[0].start) == -1


def test_an_unrelated_file_reads_unrelated_never_a_lag():
    rows, _ = _world(lag=0, seed=1)
    _, other = _world(lag=0, seed=99)
    rd = S.read_clock("X.CC", rows, [(S.INTRADAY, other)])
    full = [p for p in rd.periods if p.n >= S.N_MIN]
    assert full and all(p.verdict == S.UNRELATED for p in full)
    assert all(rd.lag_on(p.start) is None for p in full)


def test_a_thin_quarter_reads_unmeasured():
    rows, anc = _world(n=30, lag=-1)
    rd = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anc)])
    assert all(p.verdict == S.UNMEASURED for p in rd.periods)


def test_a_clock_change_inside_a_quarter_is_held_mixed():
    a, anc = _world(n=130, lag=0, seed=3)
    b, _ = _world(n=130, lag=-1, seed=3)
    # first half of Q1 aligned, the rest offset: the same anchor, two clocks
    cut = "2024-02-15"
    ra, rb = dict(a), dict(b)
    keys = sorted(ra)
    rows, px = [(keys[0], 100.0)], 100.0
    ya, yb = S.daily_returns(a), S.daily_returns(b)
    for k in keys[1:]:
        px *= 1 + (ya[k] if k < cut else yb[k])
        rows.append((k, px))
    rd = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anc)])
    q1 = rd.period_of("2024-02-01")
    assert q1.verdict == S.MIXED and q1.lag is None


def test_a_partial_day_clock_does_not_move():
    """Half the bar on each day (S-HALF's shape): never OFFSET."""
    rnd = random.Random(5)
    cal = [dt.date(2024, 1, 1) + dt.timedelta(days=i) for i in range(400)]
    am = {d.isoformat(): rnd.gauss(0, 0.007) for d in cal}
    pm = {d.isoformat(): rnd.gauss(0, 0.007) for d in cal}
    anchor = {k: (1 + am[k]) * (1 + pm[k]) - 1 for k in am}
    rows, px = [("2023-12-29", 100.0)], 100.0
    for d in [d for d in cal[1:] if d.weekday() < 5][:200]:
        prev = (d - dt.timedelta(days=1)).isoformat()
        px *= (1 + pm[prev]) * (1 + am[d.isoformat()])
        rows.append((d.isoformat(), px))
    rd = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anchor)])
    assert not any(p.verdict == S.OFFSET for p in rd.periods)


def test_a_triangulation_anchor_decides_no_verdict():
    """Amendment 8: a relative clock built from legs whose own clocks are
    unmeasured is a hint in the reason, never a verdict."""
    rows, anc = _world(lag=-1)
    rd = S.read_clock("X.FOREX", rows, [(S.TRIANGULATION, anc)])
    assert rd.periods and all(p.verdict == S.UNMEASURED for p in rd.periods)
    full = [p for p in rd.periods if p.n >= S.N_MIN]
    assert full and all("triangulation would read lag -1" in p.reason for p in full)
    assert all(rd.lag_on(p.start) is None for p in rd.periods)


def test_the_intraday_anchor_is_preferred_where_it_has_pairs():
    rows, anc = _world(lag=-1)
    rd = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anc), (S.TRIANGULATION, anc)])
    full = [p for p in rd.periods if p.n >= S.N_MIN]
    assert full and all(p.anchor == S.INTRADAY and p.verdict == S.OFFSET for p in full)


def test_a_break_at_a_quarter_edge_is_held():
    """Amendment 8: a minority of M_MIN or more dates at a quarter's edge is
    caught by the head or tail window even when its month is won by the
    majority."""
    a, anc = _world(n=130, lag=0, seed=8)
    b, _ = _world(n=130, lag=-1, seed=8)
    ya, yb = S.daily_returns(a), S.daily_returns(b)
    keys = sorted(ya)
    cut = "2024-03-08"        # aligned until here, offset after: ~16 dates in March
    rows, px = [(keys[0], 100.0)], 100.0
    for k in keys:
        px *= 1 + (ya[k] if k < cut else yb[k])
        rows.append((k, px))
    q1 = S.read_clock("X.FOREX", rows, [(S.INTRADAY, anc)]).period_of("2024-02-01")
    assert q1.verdict == S.MIXED


# --------------------------------------------------------------------- join

def _reading(verdicts):
    """A hand-built reading: {quarter: (verdict, lag)}."""
    ps = [S.PeriodClock(q, "", "", v, l, {}, 99, None, S.INTRADAY)
          for q, (v, l) in sorted(verdicts.items())]
    return S.ClockReading("X.FOREX", ps, weekdays_only=True)


def test_align_moves_only_offset_dates_and_holds_the_rest():
    rd = _reading({"2024Q1": (S.OFFSET, -1), "2024Q2": (S.MIXED, None)})
    pairs = [("2024-01-10", 0.01), ("2024-01-11", 0.02), ("2024-04-10", 0.03),
             ("2023-12-29", 0.04)]
    al = S.align(pairs, rd, kind="return")
    assert dict(al.pairs) == {"2024-01-09": 0.01, "2024-01-10": 0.02}
    assert al.moved == 2 and sorted(al.moved_keys) == ["2024-01-10", "2024-01-11"]
    assert ("2024-04-10", S.MIXED) in al.held and ("2023-12-29", S.OUTSIDE) in al.held


def test_a_close_moved_onto_a_weekend_is_dropped():
    rd = _reading({"2024Q1": (S.OFFSET, -1)})
    al = S.align([("2024-01-13", 101.0), ("2024-01-16", 102.0)], rd, kind="close")
    # Saturday 13th -> Friday 12th kept; Tuesday 16th -> Monday 15th kept
    assert dict(al.pairs) == {"2024-01-12": 101.0, "2024-01-15": 102.0}
    al2 = S.align([("2024-01-15", 101.0)], rd, kind="close")      # Monday -> Sunday
    assert al2.pairs == [] and al2.dropped_weekend == 1


def test_a_return_moved_onto_a_weekend_compounds_into_the_next_weekday():
    rd = _reading({"2024Q1": (S.OFFSET, -1)})
    al = S.align([("2024-01-15", 0.10), ("2024-01-16", 0.10)], rd, kind="return")
    # Monday's (-> Sunday) return compounds into Tuesday's (-> Monday)
    assert dict(al.pairs) == {"2024-01-15": pytest.approx(0.21)}


def test_two_rows_landing_on_one_date_are_both_held():
    # Q3 2024 aligned ends Monday 30 September; Q4's first row, Tuesday 1
    # October, moves onto the same Monday
    rd = _reading({"2024Q3": (S.ALIGNED, 0), "2024Q4": (S.OFFSET, -1)})
    al = S.align([("2024-09-30", 1.0), ("2024-10-01", 2.0)], rd, kind="close")
    assert al.pairs == [] and {w for _, w in al.held} == {S.COLLISION}


def test_align_accounts_every_input():
    rd = _reading({"2024Q1": (S.OFFSET, -1), "2024Q2": (S.UNRELATED, None)})
    pairs = [((dt.date(2024, 1, 1) + dt.timedelta(days=i)).isoformat(), 0.001)
             for i in range(150)]
    al = S.align(pairs, rd, kind="close")
    assert len(pairs) == len(al.pairs) + al.dropped_weekend + len(al.held)


def test_align_refuses_an_unknown_kind():
    with pytest.raises(ValueError):
        S.align([], _reading({}), kind="price")


# ------------------------------------------------------------- the close

def test_fx_day_ends_at_17_new_york_through_dst():
    assert S.anchor_close_utc("EURUSD.FOREX", dt.date(2026, 1, 15)).hour == 22
    assert S.anchor_close_utc("EURUSD.FOREX", dt.date(2026, 7, 15)).hour == 21


def test_asx_day_ends_at_its_session_close_not_utc_midnight():
    t = S.anchor_close_utc("BHP.AU", dt.date(2026, 1, 15))
    assert t.tzinfo is not None and 4 <= t.hour <= 7
    assert "asx" in S.close_rule("BHP.AU")


def test_crypto_and_unmapped_venues_end_at_utc_midnight():
    # 2026-11-20 (session A1, S1 repair of my own F43 / CL-62 build acc626a2): the unmapped
    # venue was "005930.KO". CL-62 was RULED (a) (ledger note fe8a297e) and `.KO` now has the
    # KRX calendar, so it is no longer unmapped; `.SW` still is (measured today).
    for sym in ("BTC-USD.CC", "NESN.SW"):
        t = S.anchor_close_utc(sym, dt.date(2026, 1, 15))
        assert (t.date(), t.hour, t.minute) == (dt.date(2026, 1, 16), 0, 0)
        assert S.close_rule(sym) == S.UTC_DAY


def test_a_krx_symbol_ends_at_its_own_session_close():
    """CL-62, ruled (a): KRX closes 15:30:30 Seoul, 06:30:30 UTC, on the day itself."""
    t = S.anchor_close_utc("005930.KO", dt.date(2026, 1, 15))
    assert (t.date(), t.hour, t.minute, t.second) == (dt.date(2026, 1, 15), 6, 30, 30)
    assert S.close_rule("005930.KO") != S.UTC_DAY


def test_an_intraday_bar_belongs_to_the_day_its_close_falls_in():
    sym = "EURUSD.FOREX"           # 2026-01-15: the day ends 22:00 UTC
    rows = [("2026-01-15 20:00", 1.0), ("2026-01-15 21:00", 1.1),   # closes 22:00 -> D
            ("2026-01-15 22:00", 1.21)]                              # closes 23:00 -> D+1
    a = S.intraday_anchor(rows, sym)
    assert a["2026-01-15"] == pytest.approx(0.1)
    assert a["2026-01-16"] == pytest.approx(0.1)


def test_without_a_symbol_the_anchor_day_is_the_keys_utc_date():
    a = S.intraday_anchor([("2026-01-15 22:00", 1.0), ("2026-01-15 23:00", 1.1)])
    assert list(a) == ["2026-01-15"]


# ------------------------------------------------------------- the cache

def _write(path: Path, rows, head="date,value"):
    path.write_text(head + "\n" + "\n".join(f"{k},{v}" for k, v in rows) + "\n",
                    encoding="utf-8")


def test_reading_for_reads_the_cache_and_names_its_sources(tmp_path):
    rows, anc = _world(n=130, lag=-1)
    _write(tmp_path / "ABCDEF_FOREX_daily.csv", rows)
    px, h = 1.0, []
    for k in sorted(anc):
        px *= 1 + anc[k]
        h.append((f"{k} 20:00", px))            # one bar a day, closing 21:00
    _write(tmp_path / "ABCDEF_FOREX_1h.csv", h)
    rd = S.reading_for("ABCDEF.FOREX", cache_dir=tmp_path,
                       daily_path=tmp_path / "ABCDEF_FOREX_daily.csv")
    assert rd.source["daily"] == "ABCDEF_FOREX_daily.csv"
    assert rd.source["intraday"] == "ABCDEF_FOREX_1h.csv"
    assert "17:00" in rd.source["close_rule"]
    assert rd.record()["tally"][S.OFFSET] >= 1


def test_the_memo_moves_when_the_file_moves(tmp_path):
    rows, anc = _world(n=130, lag=0)
    p = tmp_path / "ABCDEF_FOREX_daily.csv"
    _write(p, rows)
    r1 = S.reading_for("ABCDEF.FOREX", cache_dir=tmp_path, daily_path=p)
    assert S.reading_for("ABCDEF.FOREX", cache_dir=tmp_path, daily_path=p) is r1
    _write(p, rows[:-5])
    assert S.reading_for("ABCDEF.FOREX", cache_dir=tmp_path, daily_path=p) is not r1


# --------------------------------------------------------- the gate's pins

def test_the_plant_switch_is_off():
    assert S.PLANT is None


def test_the_preregistration_is_pinned_under_either_line_ending():
    folder = REPO / "artifacts" / "mc_cl410_series_clock"
    declared = (folder / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    raw = (folder / "preregistration.md").read_bytes()
    for b in (raw.replace(b"\r\n", b"\n"), raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")):
        assert hashlib.sha1(b.replace(b"\r\n", b"\n")).hexdigest() == declared


def test_the_gate_declares_its_r24_literal():
    tree = ast.parse((REPO / "scripts" / "mc_cl410_series_clock.py").read_text(encoding="utf-8"))
    lit = next(ast.literal_eval(n.value) for n in tree.body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "R24")
    assert lit["red"] and lit["green"] and lit["same_path"]
    assert isinstance(lit["seeds"], dict) and lit["seeds"]["fixed"]
