"""F02 / CL-409 (2026-10-27): g4 measures an INTRADAY candidate.

Before: an intraday candidate (keys "YYYY-MM-DD HH:MM") shared no key with the
daily held book, so every member read `calendar` and g4 had no measurement on
about half of all judged cells. Now each bar is folded onto the member date
whose window (close(P), close(D)] holds its start, the close being CL-410's
reader's RULED close, and a member is paired only where that reader has put
it on its trading days. The gate is `scripts/mc_cl409_g4_intraday.py`; the
research note `research/R-CL409-g4-intraday.md`.

The reader (`adaptive_apex.series.series_clock`) is F14's; these tests plant
one with the three agreed names, so they do not depend on its arrival.
"""
from __future__ import annotations

import ast
import datetime as dt
import hashlib
import json
import math
import random
import types
from pathlib import Path

import pytest

from adaptive_apex.research import g4_clock as GC
from adaptive_apex.research.judge import (
    JudgeMisuse, UNMEASURED_CAUSES, g4_correlation_to_book, g4_persisted_fields)

REPO = Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc


# --------------------------------------------------------------------------
# a world: a 24/7 hourly candidate and a weekday member closing at 21:00 UTC
# --------------------------------------------------------------------------

def _world(n_days=2400, close=21, seed=1, weekday=True):
    rng = random.Random(seed)
    start = dt.datetime(2016, 1, 4)                      # a Monday
    f = []
    for d in range(n_days):
        crash = rng.random() < 0.05
        h0 = rng.randrange(24)
        for h in range(24):
            f.append(rng.gauss(0, 1) - (3.0 if crash and h0 <= h < h0 + 6 else 0.0))
    cand = {}
    for i, x in enumerate(f):
        t = start + dt.timedelta(hours=i)
        cand[t.strftime("%Y-%m-%d %H:%M")] = 0.001 * (0.6 * x + 0.8 * rng.gauss(0, 1))
    days = [start.date() + dt.timedelta(days=d) for d in range(n_days)]
    if weekday:
        days = [d for d in days if d.weekday() < 5]
    member = {}
    cum, acc = [0.0], 0.0
    for x in f:
        acc += x
        cum.append(acc)

    def close_idx(day):
        return min(len(f), (day - start.date()).days * 24 + (24 if close == 0 else close))
    for a, b in zip(days[:-1], days[1:]):
        i, j = close_idx(a), close_idx(b)
        member[b.isoformat()] = 0.001 * (0.7 * (cum[j] - cum[i]) + 0.7 * math.sqrt(j - i) * rng.gauss(0, 1))
    return cand, member


def _close_at(hour):
    def close_of(day):
        day = dt.date.fromisoformat(str(day)[:10]) if not isinstance(day, dt.date) else day
        base = dt.datetime.combine(day, dt.time(), tzinfo=UTC)
        return base + dt.timedelta(hours=24 if hour == 0 else hour)
    return close_of


def _reader(*, hour=21, relabel=None, hold=(), rule="fx_day 17:00 America/New_York",
            raise_on=None):
    """A planted CL-410 reader with the agreed names and signatures."""
    class Reading:
        def __init__(self, symbol):
            self.symbol = symbol
            self.source = rule
            self.periods = [types.SimpleNamespace(close_rule=rule)]

    class Aligned:
        def __init__(self, pairs, held, moved):
            self.pairs, self.held, self.moved = pairs, held, moved

    def reading_for(symbol):
        if raise_on == symbol:
            raise RuntimeError("planted reader failure")
        return Reading(symbol)

    def align(pairs, reading, kind="return"):
        assert kind == "return"
        out, held, moved = [], [], 0
        for d, r in pairs:
            if d in hold:
                held.append((d, "UNRELATED"))
            elif relabel and d in relabel:
                out.append((relabel[d], r))
                moved += 1
            else:
                out.append((d, r))
        return Aligned(out, held, moved)

    def anchor_close_utc(symbol, day):
        return _close_at(hour)(day)
    return reading_for, align, anchor_close_utc


def _clock(member, **kw):
    return GC.clock_one(member, "CHFZAR.FOREX", reader=_reader(**kw))


# --------------------------------------------------------------------------
# the fold
# --------------------------------------------------------------------------

def test_a_bar_belongs_to_the_window_its_START_lies_in():
    bars = GC.Bars.of({"2026-01-05 20:00": 1.0, "2026-01-05 21:00": 2.0,
                       "2026-01-06 20:00": 4.0})
    lo, hi = dt.datetime(2026, 1, 4, 21), dt.datetime(2026, 1, 5, 21)
    assert bars.window_sum(lo, hi) == (1.0, 1)           # 21:00 starts the NEXT window
    assert bars.window_sum(hi, dt.datetime(2026, 1, 6, 21)) == (6.0, 2)


def test_a_weekday_members_monday_takes_the_weekend_and_nothing_else():
    dates = ["2026-01-02", "2026-01-05", "2026-01-06"]   # Fri, Mon, Tue
    win, held = GC.vouched_windows(dates, _close_at(21))
    assert held == 1                                     # the span's first date
    assert win["2026-01-05"] == (dt.datetime(2026, 1, 2, 21), dt.datetime(2026, 1, 5, 21))
    assert win["2026-01-06"] == (dt.datetime(2026, 1, 5, 21), dt.datetime(2026, 1, 6, 21))


def test_a_date_after_a_gap_is_held_because_a_holiday_and_a_drop_look_alike():
    dates = ["2026-01-05", "2026-01-06", "2026-01-08", "2026-01-09"]   # Wed absent
    win, held = GC.vouched_windows(dates, _close_at(21))
    assert "2026-01-08" not in win and "2026-01-09" in win
    assert held == 2                                     # the first date, and Thursday


def test_a_seven_day_member_has_no_weekend_fold():
    dates = ["2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05"]
    assert GC.member_calendar(dates) == "seven_day"
    win, _ = GC.vouched_windows(dates, _close_at(0))
    assert win["2026-01-05"] == (dt.datetime(2026, 1, 5), dt.datetime(2026, 1, 6))


def test_a_bar_in_no_window_is_dropped_never_moved():
    bars = GC.Bars.of({"2026-01-07 12:00": 5.0, "2026-01-08 12:00": 1.0})
    win = {"2026-01-08": (dt.datetime(2026, 1, 7, 21), dt.datetime(2026, 1, 8, 21))}
    assert GC.fold_onto_member(bars, win) == {"2026-01-08": 1.0}


def test_the_fold_equals_a_brute_force_sum_on_a_long_series():
    cand, member = _world(n_days=200)
    win, _ = GC.vouched_windows(member, _close_at(21))
    got = GC.fold_onto_member(GC.Bars.of(cand), win)
    for d, (lo, hi) in win.items():
        ref = [v for k, v in cand.items()
               if lo <= dt.datetime.strptime(k, "%Y-%m-%d %H:%M") < hi]
        if ref:
            assert got[d] == pytest.approx(sum(ref), abs=1e-12)
        else:
            assert d not in got


def test_an_asx_session_crossing_utc_midnight_lands_on_its_own_trading_day():
    """ASX in AEDT opens 10:00 Sydney = 23:00 UTC the day BEFORE. Measured
    2026-10-27: per-UTC-day compounding reads the .AU files at r 0.646 and
    their own close at 0.985. A ruled close of 16:00 Sydney keeps the bar."""
    from zoneinfo import ZoneInfo
    syd = ZoneInfo("Australia/Sydney")

    def close_of(day):
        return dt.datetime.combine(day, dt.time(16), tzinfo=syd)
    win, _ = GC.vouched_windows(["2026-01-05", "2026-01-06"], close_of)
    bars = GC.Bars.of({"2026-01-05 23:00": 1.0, "2026-01-06 04:00": 2.0})
    assert GC.fold_onto_member(bars, win) == {"2026-01-06": 3.0}


# --------------------------------------------------------------------------
# bars longer than an hour (pre-registration amendment 5)
# --------------------------------------------------------------------------

def test_the_resampled_intervals_are_market_datas_own():
    from adaptive_apex.data_vendors import market_data
    assert GC.RESAMPLED_FROM_1H == market_data._RESAMPLE_FROM_1H


def _blocks(cand, k, phase=0):
    keys = sorted(cand)
    return {keys[i]: sum(cand[keys[j]] for j in range(i - k + 1, i + 1))
            for i in range(phase + k - 1, len(keys), k)}


def test_an_8h_block_crossing_the_members_close_holds_both_windows():
    # blocks end 08:00, 16:00, 24:00 (keys 07:00, 15:00, 23:00); a 21:00
    # close sits inside the 16:00-24:00 block every day
    cand, member = _world(n_days=30)
    b = _blocks(cand, 8)
    win, _ = GC.vouched_windows(member, _close_at(21))
    assert GC.cut_dates(GC.Bars.of(b), win, "8h") == set(win)


def test_a_block_ending_on_the_members_close_cuts_nothing():
    # 8h blocks ending 00/08/16 against a member closing at 00:00 UTC
    cand, member = _world(n_days=30, close=0, weekday=False)
    win, _ = GC.vouched_windows(member, _close_at(0))
    assert GC.cut_dates(GC.Bars.of(_blocks(cand, 8)), win, "8h") == set()


def test_native_hourly_bars_never_cut_a_whole_hour_close():
    cand, member = _world(n_days=30)
    win, _ = GC.vouched_windows(member, _close_at(21))
    assert GC.cut_dates(GC.Bars.of(cand), win, "1h") == set()


def test_a_member_whose_every_window_is_cut_reads_clock_named():
    cand, member = _world(n_days=400)
    rec = g4_correlation_to_book(_blocks(cand, 8), held_book=[("fx", member, 1.0)],
                                 member_clocks={"fx": _clock(member)},
                                 candidate_interval="8h")
    (u,) = rec.unmeasured_members
    assert u.cause == "clock" and "spanning the member's close" in u.detail
    assert rec.straddle_held_dates > 0


def test_an_intraday_candidate_without_its_interval_holds_every_member():
    cand, member = _world(n_days=400)
    rec = g4_correlation_to_book(cand, held_book=[("fx", member, 1.0)],
                                 member_clocks={"fx": _clock(member)})
    (u,) = rec.unmeasured_members
    assert u.cause == "clock" and "bar spans are unknown" in u.detail


def test_an_unknown_interval_is_refused_by_the_cut_rule():
    with pytest.raises(GC.G4ClockMisuse):
        GC.cut_dates(GC.Bars.of({"2026-01-05 10:00": 0.1}), {}, "2h")


# --------------------------------------------------------------------------
# g4 with a clock
# --------------------------------------------------------------------------

def test_an_intraday_candidate_with_a_clocked_member_is_measured():
    cand, member = _world()
    rec = g4_correlation_to_book(cand, held_book=[("fx", member, 1.0)],
                                 member_clocks={"fx": _clock(member)}, candidate_interval="1h")
    assert rec.measured_pairs == 1 and rec.correlation_to_book is not None
    assert rec.candidate_basis.startswith("intraday, folded")
    assert rec.candidate_compound["bars"] == len(cand)
    assert rec.member_close_rules == (("fx", "fx_day 17:00 America/New_York"),)


def test_the_same_member_without_a_clock_reads_clock_named():
    cand, member = _world(n_days=400)
    rec = g4_correlation_to_book(cand, held_book=[("fx", member, 1.0)])
    (u,) = rec.unmeasured_members
    assert u.cause == "clock" and "no clock reading" in u.detail
    assert "clock" in UNMEASURED_CAUSES


def test_a_member_whose_reader_gave_no_close_is_held_not_guessed():
    cand, member = _world(n_days=400)
    reading_for, align, _ = _reader()
    mc = GC.clock_one(member, "X.FOREX", reader=(reading_for, align, None))
    assert mc.windows is None and mc.state == "aligned"
    rec = g4_correlation_to_book(cand, held_book=[("x", member, 1.0)],
                                 member_clocks={"x": mc})
    (u,) = rec.unmeasured_members
    assert u.cause == "clock" and "no ruled close" in u.detail


def test_an_unrelated_member_is_held_with_cause_clock():
    cand, member = _world(n_days=400)
    mc = _clock(member, hold=set(member))
    assert mc.state == "unmeasured" and "held every date" in mc.reason
    rec = g4_correlation_to_book(cand, held_book=[("u", member, 1.0)],
                                 member_clocks={"u": mc})
    assert rec.unmeasured_members[0].cause == "clock"


def test_a_relabelled_member_is_counted():
    """A file stamped one trading day LATE (CL-410's offset), relabelled back
    by the reader: measured, and counted as relabelled."""
    cand, true = _world()
    dates = sorted(true)
    member = {dates[i + 1]: true[dates[i]] for i in range(len(dates) - 1)}
    mc = _clock(member, relabel={dates[i + 1]: dates[i] for i in range(len(dates) - 1)})
    assert mc.state == "relabelled" and mc.moved == len(member)
    rec = g4_correlation_to_book(cand, held_book=[("o", member, 1.0)],
                                 member_clocks={"o": mc}, candidate_interval="1h")
    assert rec.measured_pairs == 1 and rec.relabelled_members == 1


def test_a_raising_reader_is_named_and_does_not_fail_the_judge():
    cand, member = _world(n_days=400)
    mc = GC.clock_one(member, "BAD", reader=_reader(raise_on="BAD"))
    assert mc.state == "unmeasured" and "planted reader failure" in mc.reason
    rec = g4_correlation_to_book(cand, held_book=[("b", member, 1.0)],
                                 member_clocks={"b": mc})
    assert rec.unmeasured_members[0].cause == "clock"


def test_an_absent_reader_module_is_a_named_state(monkeypatch):
    monkeypatch.setattr(GC, "SERIES_CLOCK_MODULE", "adaptive_apex.series._no_such_reader")
    clocks = GC.member_clocks([("a", {"2026-01-05": 0.1}, 1.0)], {"a": "A.US"})
    assert clocks["a"].state == "unmeasured" and "CL-410" in clocks["a"].reason


def test_a_reader_lacking_an_agreed_name_is_a_named_state(monkeypatch):
    mod = types.ModuleType("planted_partial_reader")
    mod.reading_for = lambda s: None
    mod.align = lambda *a, **k: None
    import sys
    monkeypatch.setitem(sys.modules, "planted_partial_reader", mod)
    monkeypatch.setattr(GC, "SERIES_CLOCK_MODULE", "planted_partial_reader")
    reader, why = GC._load_reader()
    assert reader is None and "anchor_close_utc" in why


def test_a_member_with_no_symbol_or_daily_keys_is_unmeasured():
    assert GC.clock_one({"2026-01-05": 0.1}, None, reader=_reader()).state == "unmeasured"
    assert GC.clock_one({"2026-01-05 10:00": 0.1}, "X", reader=_reader()).state == "unmeasured"


def test_mixed_keys_are_refused():
    with pytest.raises(JudgeMisuse, match="mixes"):
        g4_correlation_to_book({"2026-01-05": 0.1, "2026-01-05 10:00": 0.2},
                               held_book=[("m", {"2026-01-05": 0.1}, 1.0)])


def test_a_malformed_intraday_key_is_refused():
    with pytest.raises(GC.G4ClockMisuse):
        GC.Bars.of({"2026/01/05 10:00": 0.1})


# --------------------------------------------------------------------------
# the daily path, the record, the writer
# --------------------------------------------------------------------------

def test_a_daily_candidate_does_not_read_member_clocks():
    _, member = _world(n_days=1500)
    cand = {d: v * 0.9 for d, v in member.items()}
    plain = g4_correlation_to_book(cand, held_book=[("m", member, 1.0)])
    clocked = g4_correlation_to_book(cand, held_book=[("m", member, 1.0)],
                                     member_clocks={"m": GC.unmeasured_clock("x")})
    assert g4_persisted_fields(plain) == g4_persisted_fields(clocked)
    assert plain.candidate_basis == "daily" and plain.member_close_rules == ()


def test_the_persisted_record_carries_the_fold_and_is_json():
    cand, member = _world()
    rec = g4_correlation_to_book(cand, held_book=[("fx", member, 1.0)],
                                 member_clocks={"fx": _clock(member)}, candidate_interval="1h")
    back = json.loads(json.dumps(g4_persisted_fields(rec)))
    assert back["g4_candidate_basis"].startswith("intraday")
    assert back["g4_candidate_compound"]["bars"] == len(cand)
    assert back["g4_member_close_rules"] == [["fx", "fx_day 17:00 America/New_York"]]
    assert back["g4_relabelled_members"] == 0


def test_it_is_deterministic():
    cand, member = _world(n_days=800)
    a = g4_persisted_fields(g4_correlation_to_book(
        cand, held_book=[("fx", member, 1.0)], member_clocks={"fx": _clock(member)}, candidate_interval="1h"))
    b = g4_persisted_fields(g4_correlation_to_book(
        cand, held_book=[("fx", member, 1.0)], member_clocks={"fx": _clock(member)}, candidate_interval="1h"))
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_the_creation_loop_hands_g4_the_member_clocks_for_an_intraday_cell():
    tree = ast.parse((REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "g4_correlation_to_book"]
    assert calls and all(any(k.arg == "member_clocks" for k in c.keywords) for c in calls)
    names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert "_held_book_clocks" in names


def test_the_preregistration_is_the_one_its_sha_declares_whatever_the_line_endings():
    folder = REPO / "artifacts" / "mc_cl409_g4_intraday"
    raw = (folder / "preregistration.md").read_bytes()
    declared = (folder / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    for form in (raw.replace(b"\r\n", b"\n"),
                 raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")):
        assert hashlib.sha1(form.replace(b"\r\n", b"\n")).hexdigest() == declared


# --------------------------------------------------------------------------
# a 4h/8h candidate split exactly into hourly P&L (amendment 6)
# --------------------------------------------------------------------------

def _toy_rule(s, i, p, pos):
    """Long while the close is above the close N bars back (a SINGLE-style rule)."""
    n = p["N"]
    return 0 if i < n else (1 if s[i][1] > s[i - n][1] else 0)


def _block_world(k=8, n_hours=24 * 400, seed=3, cost=0.004, warmup=5):
    rng = random.Random(seed)
    start = dt.datetime(2020, 1, 6)
    px, hourly = 100.0, []
    for h in range(n_hours):
        px *= math.exp(rng.gauss(0, 0.004))
        hourly.append(((start + dt.timedelta(hours=h)).strftime("%Y-%m-%d %H:%M"), px))
    blocks = hourly[k - 1::k]
    positions, pos = {}, 0
    for i in range(warmup, len(blocks)):
        pos = _toy_rule(blocks, i, {"N": 3}, pos)
        positions[i] = pos
    net = {}
    for i in range(warmup, len(blocks)):      # run_specifications.single_returns, one instrument
        held = positions.get(i - 1, 0)
        r = math.log(blocks[i][1] / blocks[i - 1][1]) if held else 0.0
        if positions.get(i, 0) != held:
            r -= cost / 2
        net[blocks[i][0]] = r
    return blocks, hourly, positions, cost, net


def test_a_block_candidate_splits_into_hourly_pnl_that_sums_to_each_block():
    blocks, hourly, positions, cost, net = _block_world()
    keep = dict(list(net.items())[len(net) // 2:])               # the held window
    d = GC.disaggregate_blocks(blocks, hourly, positions, cost, keep)
    assert d.returns is not None and d.blocks == len(keep)
    assert len(d.returns) == 8 * len(keep)
    at = {k: j for j, (k, _) in enumerate(hourly)}
    for b, r in keep.items():
        j = at[b]
        assert sum(d.returns[hourly[x][0]] for x in range(j - 7, j + 1)) == pytest.approx(r, abs=1e-12)


def test_one_block_that_does_not_sum_refuses_the_split_whole():
    blocks, hourly, positions, cost, net = _block_world()
    keep = dict(net)
    some = list(keep)[10]
    keep[some] += 0.001                                          # not this rule's P&L
    d = GC.disaggregate_blocks(blocks, hourly, positions, cost, keep)
    assert d.returns is None and "1 of" in d.reason


def test_positions_off_by_one_block_are_refused_not_used():
    blocks, hourly, positions, cost, net = _block_world()
    shifted = {i + 1: p for i, p in positions.items()}
    d = GC.disaggregate_blocks(blocks, hourly, shifted, cost, net)
    assert d.returns is None and "do not equal" in d.reason


def test_hourly_rows_that_are_not_the_blocks_source_are_refused():
    """Same keys, another series' closes (a refetch, a different file): the
    hours no longer sum to the blocks, so the split is refused."""
    blocks, hourly, positions, cost, net = _block_world()
    rng = random.Random(9)
    other = [(k, c * math.exp(rng.gauss(0, 0.001))) for k, c in hourly]
    d = GC.disaggregate_blocks(blocks, other, positions, cost, net)
    assert d.returns is None and "do not equal" in d.reason


def test_the_split_candidate_is_measured_where_the_blocks_are_held():
    """End to end: the 8h blocks against a 21:00 member are cut on every
    window (amendment 5); the split 1h P&L is folded exactly and measured."""
    cand, member = _world(n_days=2400)
    keys = sorted(cand)
    blocks8 = {keys[i]: sum(cand[keys[j]] for j in range(i - 7, i + 1))
               for i in range(7, len(keys), 8)}
    held = g4_correlation_to_book(blocks8, held_book=[("fx", member, 1.0)],
                                  member_clocks={"fx": _clock(member)},
                                  candidate_interval="8h")
    assert held.measured_pairs == 0 and held.unmeasured_members[0].cause == "clock"
    split = g4_correlation_to_book(cand, held_book=[("fx", member, 1.0)],
                                   member_clocks={"fx": _clock(member)},
                                   candidate_interval="1h")
    assert split.measured_pairs == 1


def test_the_creation_loop_splits_a_resampled_candidate_before_g4():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert "_g4_disaggregate" in names
    assert "g4_candidate_split" in src and "_HOURLY_ROWS" in src


# --------------------------------------------------------------------------
# the daily join through the reader (amendment 7)
# --------------------------------------------------------------------------

def _daily_pair(n=2400):
    cand, member = _world(n_days=n)
    win, _ = GC.vouched_windows(member, _close_at(21))
    daily = GC.fold_onto_member(GC.Bars.of(cand), win)          # a daily candidate on FX days
    return daily, member


def test_a_daily_candidate_against_a_day_late_member_is_paired_on_trading_days():
    daily, true = _daily_pair()
    dates = sorted(true)
    late = {dates[i + 1]: true[dates[i]] for i in range(len(dates) - 1)}
    mc = _clock(late, relabel={dates[i + 1]: dates[i] for i in range(len(dates) - 1)})
    cc = GC.clock_one(daily, "X.FOREX", reader=_reader())
    rec = g4_correlation_to_book(daily, held_book=[("late", late, 1.0)],
                                 member_clocks={"late": mc}, candidate_clock=cc)
    ref = g4_correlation_to_book(daily, held_book=[("true", true, 1.0)])
    assert rec.candidate_basis.startswith("daily, on its trading days")
    assert rec.relabelled_members == 1 and rec.measured_pairs == 1
    assert rec.correlation_to_book == pytest.approx(ref.correlation_to_book, abs=0.05)


def test_a_daily_candidate_with_no_clock_of_its_own_holds_the_book_named():
    daily, member = _daily_pair(n=600)
    cc = GC.unmeasured_clock("UNMEASURED: no anchor for X before its 1h file")
    rec = g4_correlation_to_book(daily, held_book=[("m", member, 2.0), ("n", member, 1.0)],
                                 member_clocks={"m": _clock(member), "n": _clock(member)},
                                 candidate_clock=cc)
    assert rec.measured_pairs == 0 and rec.unmeasured_weight_share == 1.0
    assert all(u.cause == "clock" and "candidate's own clock" in u.detail
               for u in rec.unmeasured_members)


def test_held_dates_are_counted_not_paired():
    daily, member = _daily_pair()
    held = set(sorted(member)[:100])
    mc = _clock(member, hold=held)
    cc = GC.clock_one(daily, "X.FOREX", reader=_reader())
    rec = g4_correlation_to_book(daily, held_book=[("m", member, 1.0)],
                                 member_clocks={"m": mc}, candidate_clock=cc)
    assert rec.clock_held_dates == 100
    assert g4_persisted_fields(rec)["g4_clock_held_dates"] == 100


def test_the_loop_clocks_a_daily_candidate_only_once_the_reader_exists():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "_g4c.daily_join_on()" in src and "candidate_clock=" in src
    assert "_g4c.reader_available()" not in src


def test_the_daily_join_policy_reverts_in_one_word_and_refuses_an_unknown_one(monkeypatch):
    monkeypatch.setattr(GC, "reader_available", lambda: True)
    assert GC.DAILY_JOIN_POLICY == "reader" and GC.daily_join_on()
    monkeypatch.setattr(GC, "DAILY_JOIN_POLICY", "stamped")
    assert not GC.daily_join_on()
    monkeypatch.setattr(GC, "DAILY_JOIN_POLICY", "candle")
    with pytest.raises(GC.G4ClockMisuse):
        GC.daily_join_on()
    monkeypatch.setattr(GC, "DAILY_JOIN_POLICY", "reader")
    monkeypatch.setattr(GC, "reader_available", lambda: False)
    assert not GC.daily_join_on()


def test_the_hold_route_threads_the_clocks_into_g4():
    from adaptive_apex.research import hold_route as hr
    daily, member = _daily_pair(n=1200)
    vals = list(daily.values())
    half = len(vals) // 2
    row = hr.judge_hold(vals[:half], vals[half:], effective_trials=2,
                        trial_sr_variance=0.1, seed=1, round_trip_cost=0.001,
                        held_map=dict(list(daily.items())[half:]),
                        held_book=[("m", member, 1.0)],
                        g4_clocks=({"m": _clock(member)},
                                   GC.unmeasured_clock("planted: no clock of its own")))
    assert row["g4_measured_pairs"] == 0
    assert row["g4_unmeasured_members"][0]["cause"] == "clock"
    assert "planted: no clock of its own" in row["g4_unmeasured_members"][0]["detail"]


def test_the_close_rule_label_is_read_from_the_readers_source_record():
    from types import SimpleNamespace as NS
    rd = NS(periods=[NS(state="aligned")],
            source={"daily": "X_daily.csv", "close_rule": "fx_day 17:00 America/New_York"})
    assert GC._close_rule(rd) == "fx_day 17:00 America/New_York"
    assert GC._close_rule(NS(periods=[], source={"daily": "X_daily.csv"})) == "the reader's ruled close"
