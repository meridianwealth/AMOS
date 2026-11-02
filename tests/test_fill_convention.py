"""CL-476 (F01): the fill each engine prices a decision at, declared once and
replayed under the others — `adaptive_apex/research/fill_convention.py`.

Hermetic: every series here is built in the test; no store is read."""
from __future__ import annotations

import datetime as dt
import math
import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402


def _walk(n=900, seed=3, vol=0.012):
    rng = random.Random(seed)
    px, out = 100.0, []
    for k in range(n):
        px *= math.exp(rng.gauss(0.0, vol))
        out.append((f"2020-{1 + k // 300:02d}-{k % 300:03d}", px))
    return out


FAMILIES = (("breakout", {"N": 20, "M": 10}),
            ("stretch_reversion", {"N": 20, "k": 2.0}),
            ("ma_cross", {"N": 200}),
            ("rsi_reversion", {"n": 14, "lower": 30, "upper": 70}))


# ── the declaration and its twin ────────────────────────────────────────────

@pytest.mark.parametrize("family,params", FAMILIES)
def test_same_close_is_single_returns_without_a_plan_float_for_float(family, params):
    """GREEN TWIN: the screen's declared convention (no plan, the same close)
    reproduces `single_returns`."""
    s = _walk()
    ref = rs.single_returns({"X": s}, family, params, 0.003)
    pos = fc.positions_for(rs.SINGLE[family], s, params, rs.WARMUP)
    mine = fc.convention_returns(s, pos, fc.fills_for(fc.SAME_CLOSE, [c for _, c in s]),
                                 0.003, rs.WARMUP)
    assert len(ref) == len(mine)
    assert all(a == b for a, (_, b) in zip(ref, mine))


def test_a_next_close_fill_is_not_the_judges_convention():
    """RED PLANT: declaring the judge NEXT_CLOSE would not reproduce it, so
    the declaration cannot drift silently to the twin's convention."""
    s = _walk()
    fam, params = "stretch_reversion", {"N": 20, "k": 2.0}
    ref = rs.single_returns({"X": s}, fam, params, 0.003)
    pos = fc.positions_for(rs.SINGLE[fam], s, params, rs.WARMUP)
    planted = fc.convention_returns(
        s, pos, fc.fills_for(fc.NEXT_CLOSE, [c for _, c in s]), 0.003, rs.WARMUP)
    assert any(a != b for a, (_, b) in zip(ref, planted) if b is not None)


def test_the_engines_declared_are_judge_executable_screen_same_close_twin_next_close():
    """R-CL476-1 (addendum 1019): the judge prices at the venue's fill, the
    screen still reads the same close, the twin stays at T-R1."""
    assert fc.ENGINES["creation_judge"].convention == fc.VENUE_EXECUTABLE
    assert fc.ENGINES["creation_screen"].convention == fc.SAME_CLOSE
    assert fc.ENGINES["paper_twin"].convention == fc.NEXT_CLOSE
    assert fc.LIVE_BY_VENUE_CLASS == {"continuous": fc.CLOSE_PLUS_LATENCY,
                                      "session": fc.NEXT_OPEN}


def test_each_engine_declaration_quotes_a_line_its_source_file_carries():
    for e in fc.ENGINES.values():
        path, _, fn = e.source.partition(" ")
        text = (REPO / path).read_text(encoding="utf-8")
        assert fn in text
        for piece in e.quote.split("; "):
            assert piece in text, (e.name, piece)


# ── the conventions' arithmetic ─────────────────────────────────────────────

def test_a_delayed_fill_earns_from_the_next_price_and_the_last_bar_reads_none():
    s = [("d0", 100.0), ("d1", 110.0), ("d2", 121.0), ("d3", 100.0)]
    pos = {0: 1, 1: 1, 2: 1, 3: 1}
    same = fc.convention_returns(s, pos, fc.fills_for(fc.SAME_CLOSE, [c for _, c in s]), 0.0, 0)
    nxt = fc.convention_returns(s, pos, fc.fills_for(fc.NEXT_CLOSE, [c for _, c in s]), 0.0, 0)
    assert same[1][1] == pytest.approx(math.log(110 / 100))
    assert nxt[1][1] == pytest.approx(math.log(121 / 110))
    assert nxt[3][1] is None                         # no fill exists yet


def test_next_open_needs_an_open_column_and_refuses_without_one():
    with pytest.raises(fc.FillConventionUndefined):
        fc.fills_for(fc.NEXT_OPEN, [1.0, 2.0])
    assert fc.fills_for(fc.NEXT_OPEN, [1.0, 2.0, 3.0], [0.9, 1.9, 2.9]) == [1.9, 2.9, None]


def test_a_turn_is_charged_half_the_round_trip_at_the_bar_it_happens():
    s = [("d0", 100.0), ("d1", 100.0), ("d2", 100.0)]
    out = fc.convention_returns(s, {0: 0, 1: 1, 2: 1}, [100.0] * 3, 0.004, 0)
    assert out[1][1] == pytest.approx(-0.002)
    assert out[2][1] == pytest.approx(0.0)


def test_latency_fills_take_the_first_fine_close_at_or_after_the_target():
    t0 = dt.datetime(2026, 1, 5, 21, tzinfo=dt.timezone.utc)
    fine = [(t0 + dt.timedelta(hours=h), 1.0 + h) for h in range(6)]
    got = fc.latency_fills([t0, t0 + dt.timedelta(hours=2)], fine, dt.timedelta(hours=1))
    assert got == [2.0, 4.0]
    gap = fc.latency_fills([t0 + dt.timedelta(hours=10)], fine, dt.timedelta(hours=1))
    assert gap == [None]                              # a gap is not a fill


# ── the open column's clock ────────────────────────────────────────────────

def _ohlc(open_from_same_row: bool, n=800, seed=9):
    rng = random.Random(seed)
    c, rows = [100.0], []
    for k in range(1, n):
        c.append(c[-1] * math.exp(rng.gauss(0, 0.006)))
    for k in range(n):
        d = (dt.date(2015, 1, 1) + dt.timedelta(days=k)).isoformat()
        o = c[k] if open_from_same_row else (c[k - 1] if k else c[0])
        rows.append((d, o, c[k]))
    return rows


def test_an_open_on_the_closes_own_row_reads_misaligned_on_a_continuous_venue():
    """RED PLANT: the vendor FX crosses' shape since 2011."""
    clock = fc.open_clock(_ohlc(True), continuous=True)
    full = [v for v in clock.values() if v.bars >= fc.OPEN_CLOCK_MIN_BARS]
    assert full and all(v.verdict == fc.MISALIGNED for v in full)
    assert all(o is None for (d, _, _), o in zip(_ohlc(True), fc.usable_opens(
        _ohlc(True), continuous=True)) if clock[d[:4]].verdict == fc.MISALIGNED)


def test_an_open_at_the_previous_close_reads_aligned():
    """GREEN TWIN: the same series with its open where a continuous venue
    reopens."""
    clock = fc.open_clock(_ohlc(False), continuous=True)
    full = [v for v in clock.values() if v.bars >= fc.OPEN_CLOCK_MIN_BARS]
    assert full and all(v.verdict == fc.ALIGNED for v in full)


def test_a_session_venues_open_is_accepted_as_recorded_never_tested_by_the_ratio():
    clock = fc.open_clock(_ohlc(True), continuous=False)
    assert {v.verdict for v in clock.values()} <= {fc.SESSION_OPEN, fc.UNREAD}


# ── the sensitivity record ─────────────────────────────────────────────────

def _dated(xs, start=0):
    return [(f"d{start + k:05d}", x) for k, x in enumerate(xs)]


def test_a_fill_that_destroys_the_edge_reads_sensitive():
    rng = random.Random(1)
    edge = [0.002 + rng.gauss(0, 0.01) for _ in range(2000)]
    none = [rng.gauss(0, 0.01) for _ in range(2000)]
    s = fc.sensitivity({fc.SAME_CLOSE: _dated(edge), fc.NEXT_OPEN: _dated(none)}, "d01000")
    assert s.word == fc.SENSITIVE
    assert s.as_record()["gates"] is False


def test_a_fill_that_keeps_the_edge_reads_robust():
    rng = random.Random(1)
    edge = [0.002 + rng.gauss(0, 0.01) for _ in range(2000)]
    s = fc.sensitivity({fc.SAME_CLOSE: _dated(edge), fc.NEXT_OPEN: _dated(edge)}, "d01000")
    assert s.word == fc.ROBUST


def test_no_executable_convention_reads_unmeasured_with_its_reason_named():
    s = fc.sensitivity({fc.SAME_CLOSE: _dated([0.01, -0.01] * 50)}, "d00000",
                       why_absent={fc.NEXT_OPEN: "no ohlcv file"})
    assert s.word == fc.UNMEASURED
    reasons = {r.convention: r.reason for r in s.readings}
    assert reasons[fc.NEXT_OPEN] == "no ohlcv file"


def test_a_delayed_convention_missing_only_the_final_bar_is_scored():
    a = _dated([0.01, -0.005] * 100)
    b = a[:-1] + [(a[-1][0], None)]
    s = fc.sensitivity({fc.SAME_CLOSE: a, fc.NEXT_CLOSE: b}, "d00000")
    assert {r.bars for r in s.readings if r.bars} == {199}


def test_a_convention_unpriced_on_held_bars_is_absent_never_a_shrunk_window():
    """RED PLANT, found by the gate's live leg on its first run: a next-open
    fill refused on every HELD bar (a misaligned open clock) used to shrink
    the common window to the flat bars, and every convention then read the
    same cost-only Sharpe. It must read absent, with the count."""
    rng = random.Random(4)
    held = [k % 3 != 0 for k in range(600)]
    a = _dated([(0.003 + rng.gauss(0, 0.01)) if h else -0.0001 for h in held])
    b = [(d, None if held[k] else r) for k, (d, r) in enumerate(a)]
    c = [(d, r * 0.5) for d, r in a]
    s = fc.sensitivity({fc.SAME_CLOSE: a, fc.NEXT_OPEN: b, fc.NEXT_CLOSE: c}, "d00000")
    rd = {r.convention: r for r in s.readings}
    assert rd[fc.NEXT_OPEN].sharpe_bar is None
    assert "unpriced on" in rd[fc.NEXT_OPEN].reason
    assert rd[fc.SAME_CLOSE].bars == 600
    assert rd[fc.NEXT_CLOSE].sharpe_bar is not None


# ── the judged row's block ──────────────────────────────────────────────────

def test_the_judged_block_without_a_plan_says_same_close_and_names_what_it_cannot_price():
    s = _walk(1200)
    rec = fc.judged_record(s, rs.SINGLE["stretch_reversion"], {"N": 20, "k": 2.0},
                           0.003, rs.WARMUP, s[1000][0])
    assert rec["gates"] is False and rec["judged_under"] == fc.SAME_CLOSE
    assert rec["plan"] == {"convention": fc.SAME_CLOSE, "reason": fc.NOT_PLANNED}
    rd = {r["convention"]: r for r in rec["readings"]}
    assert rd[fc.NEXT_CLOSE]["sharpe_bar"] is not None
    assert rd[fc.NEXT_OPEN]["sharpe_bar"] is None and "no fill plan" in rd[fc.NEXT_OPEN]["reason"]
    assert rec["engines"]["paper_twin"]["convention"] == fc.NEXT_CLOSE
    assert rec["word"] in (fc.ROBUST, fc.SENSITIVE)


# ── attribution of rows written before the record existed ──────────────────

def test_a_recorded_block_is_read_as_recorded():
    got = fc.judged_convention_of({"fill_convention": {"judged_under": fc.SAME_CLOSE,
                                                       "word": fc.ROBUST}})
    assert got == {"convention": fc.SAME_CLOSE, "basis": "recorded", "word": fc.ROBUST}


def test_an_older_row_is_attributed_from_code_history_and_a_pre_judge_row_is_unrecorded():
    got = fc.judged_convention_of({"run_on": "2026-10-01"})
    assert got["convention"] == fc.SAME_CLOSE and "code history" in got["basis"]
    assert fc.judged_convention_of({"run_on": "2026-08-01"})["basis"] == "UNRECORDED"
    assert fc.judged_convention_of({})["basis"] == "UNRECORDED"


# ── R-CL476-1: the judge's plan (ledger addendum 1019) ────────────────────

def _opens_for(s, gap_sd=0.006, seed=11, drop=()):
    """An open inside every bar: the previous close moved by an overnight
    gap. `drop` names bar indices with no recorded open."""
    rng = random.Random(seed)
    out = {}
    for j in range(1, len(s)):
        if j in drop:
            continue
        out[s[j][0]] = s[j - 1][1] * math.exp(rng.gauss(0.0, gap_sd))
    return out


def _session_plan(s, **kw):
    return fc.plan_fills(s, venue_class=fc.SESSION, opens=_opens_for(s, **kw))


@pytest.mark.parametrize("family,params", FAMILIES)
def test_the_judges_return_path_is_executable_returns_float_for_float(family, params):
    """GREEN TWIN (ruling (v)): the judge's own return path —
    `single_returns` handed the plan — reproduces the reference formula
    `executable_returns` bar for bar, on a plan that MIXES executable opens
    and next-close fallbacks."""
    s = _walk()
    plan = _session_plan(s, drop=set(range(300, 360)) | {500, 501, 777})
    assert plan.n_executable and plan.n_fallback
    ref = rs.single_returns({"X": s}, family, params, 0.003, fills={"X": plan})
    pos = fc.positions_for(rs.SINGLE[family], s, params, rs.WARMUP)
    mine = fc.executable_returns(s, pos, plan, 0.003, rs.WARMUP)
    assert len(ref) == len(mine)
    assert all(a == b for a, (_, b) in zip(ref, mine))


def test_an_all_fallback_plan_is_the_paper_twins_one_bar_of_delay():
    """GREEN TWIN: every bar at the next close is T-R1's fill — the position
    decided two bars back earns the bar, the turn charged a bar late —
    written here independently of the module."""
    s = _walk()
    fam, params = "stretch_reversion", {"N": 20, "k": 2.0}
    closes = [c for _, c in s]
    plan = fc.plan_fills(s, venue_class=fc.SESSION)          # no opens at all
    assert plan.n_executable == 0 and plan.convention() == fc.NEXT_CLOSE
    got = rs.single_returns({"X": s}, fam, params, 0.004, fills={"X": plan})
    pos = fc.positions_for(rs.SINGLE[fam], s, params, rs.WARMUP)
    want = []
    for i in range(rs.WARMUP, len(s)):
        h2, h1 = pos.get(i - 2, 0), pos.get(i - 1, 0)
        r = math.log(closes[i] / closes[i - 1]) if h2 else 0.0
        want.append(r - (0.002 if h1 != h2 else 0.0))
    assert got == pytest.approx(want, abs=1e-15)


def test_an_open_at_the_previous_close_reproduces_the_same_close_at_zero_cost():
    """GREEN TWIN: a fill AT the previous close is the same-close fill, so at
    zero cost the plan's returns equal `single_returns` with no plan."""
    s = _walk()
    fam, params = "breakout", {"N": 20, "M": 10}
    plan = fc.plan_fills(s, venue_class=fc.SESSION,
                         opens={s[j][0]: s[j - 1][1] for j in range(1, len(s))})
    a = rs.single_returns({"X": s}, fam, params, 0.0, fills={"X": plan})
    b = rs.single_returns({"X": s}, fam, params, 0.0)
    assert a == pytest.approx(b, abs=1e-12)


def test_the_plans_pnl_telescopes_onto_its_trades_and_nothing_is_earned_at_a_seam():
    """INVARIANT: the market-dated returns (what the doors read) and the
    decision-indexed fill path (what the kill criteria read) are ONE P&L —
    at zero cost their sums agree to rounding on a mixed plan, so no seam
    between an executable fill and a fallback creates or loses a basis point
    in one reader and not the other. (This is an identity of any fill
    sequence, so it says nothing about WHEN a fill was taken: the causality
    test below is that check, and its plant is the one that goes red.)"""
    s = _walk(1500)
    fam, params = "stretch_reversion", {"N": 20, "k": 2.0}
    plan = _session_plan(s, drop=set(range(600, 700)) | set(range(1100, 1103)))
    rets = rs.single_returns({"X": s}, fam, params, 0.0, fills={"X": plan})
    trades, path = rs.trades_for({"X": s}, "X", fam, params, 0.0,
                                 fill_path=plan.fill_path())
    pos = fc.positions_for(rs.SINGLE[fam], s, params, rs.WARMUP)
    closes = [c for _, c in s]
    # the open position's tail beyond its last fill, marked to the last close
    tail = 0.0
    if pos.get(len(s) - 2, 0):
        tail = math.log(closes[-1] / path[-1])
    by_trades = sum(math.log(t["exit_fill_price"] / t["entry_fill_price"])
                    for t in trades)
    assert sum(rets) == pytest.approx(by_trades + tail, abs=1e-9)


def _causal_rets(s, opens, plan_of, cut, fam="stretch_reversion",
                 params=None):
    params = params or {"N": 20, "k": 2.0}
    rets = rs.single_returns({"X": s}, fam, params, 0.003,
                             fills={"X": plan_of(s, opens)})
    return rets[:cut - rs.WARMUP + 1]


def _future_moved(s, opens, cut):
    t = [(d, c * (1.3 if k > cut else 1.0)) for k, (d, c) in enumerate(s)]
    o = {d: v * (0.7 if d > s[cut][0] else 1.0) for d, v in opens.items()}
    return t, o


def _honest(s, opens):
    return fc.plan_fills(s, venue_class=fc.SESSION, opens=opens)


def _peeking(s, opens):
    """RED PLANT: each decision 'fills' at the close AFTER the bar its fill
    must lie in — a price from the future."""
    good = _honest(s, opens)
    inner = list(good.inner)
    for j in range(1, len(s) - 1):
        inner[j] = s[j + 1][1]
    return fc.FillPlan(venue_class=fc.SESSION, target=fc.NEXT_OPEN,
                       inner=tuple(inner), executable=good.executable,
                       reasons=good.reasons)


def test_a_plans_returns_up_to_a_bar_never_read_a_price_after_it():
    """CAUSALITY, GREEN TWIN: move every close and open after bar K and the
    returns of bars up to K are identical — each fill lies inside its bar."""
    s = _walk(1500)
    opens = _opens_for(s, drop={700, 701})
    for cut in (400, 701, 1200):
        t, o = _future_moved(s, opens, cut)
        assert _causal_rets(s, opens, _honest, cut) == _causal_rets(t, o, _honest, cut)


def test_red_plant_a_fill_from_outside_its_bar_reads_the_future():
    """RED PLANT: the same check sees a plan that takes its fill from the next
    bar — the returns up to K move when only prices after K moved."""
    s = _walk(1500)
    opens = _opens_for(s)
    cut = 1200
    t, o = _future_moved(s, opens, cut)
    assert _causal_rets(s, opens, _peeking, cut) != _causal_rets(t, o, _peeking, cut)


def test_a_one_member_station_under_the_plan_is_the_rule_under_the_plan():
    """GREEN TWIN: `station_doors.priced` is `single_returns`' plan — one
    member of weight one reproduces the rule's own returns. The ensemble
    itself is called unchanged (its parameter set is pinned)."""
    from adaptive_apex.research import spec_ensemble as se
    from adaptive_apex.research import station_doors as sd
    s = _walk()
    fam, params = "stretch_reversion", {"N": 20, "k": 2.0}
    plan = _session_plan(s, drop={400, 401, 402})
    a, b = plan.split([c for _, c in s])
    dates = [s[i][0] for i in range(rs.WARMUP, len(s))]
    pos = sd.member_positions(s, rs.SINGLE[fam], params, rs.WARMUP)
    st = sd.priced(se.ensemble({"m": pos}, dates=dates,
                               logret=sd.bar_logrets(s, rs.WARMUP), cost=0.003,
                               omitted={"other": "test"}),
                   (a[rs.WARMUP:], b[rs.WARMUP:]))
    want = rs.single_returns({"X": s}, fam, params, 0.003, fills={"X": plan})
    assert list(st.net) == pytest.approx(want, abs=1e-15)


def test_the_station_build_carries_the_plan_into_its_neighbours():
    """The plateau's leave-one-bet-out neighbours are re-built with the SAME
    split, never the same close."""
    from adaptive_apex.research import station_doors as sd
    base = dt.date(2015, 1, 1)
    s = [((base + dt.timedelta(days=k)).isoformat(), c)
         for k, (_, c) in enumerate(_walk(1300))]
    fam = "stretch_reversion"
    grid, _ = rs.GRIDS[fam]
    labels = {d: "x" for d, _ in s}
    plan = _session_plan(s)
    with_plan = sd.build(s, rs.SINGLE[fam], grid, cost=0.003, labels=labels,
                         warmup=rs.WARMUP, fills=plan)
    without = sd.build(s, rs.SINGLE[fam], grid, cost=0.003, labels=labels,
                       warmup=rs.WARMUP)
    assert with_plan.split is not None and without.split is None
    assert list(with_plan.station.net) != list(without.station.net)
    assert list(with_plan.station.positions) == list(without.station.positions)


def test_trades_with_the_closes_as_the_fill_path_are_the_ledger_unchanged():
    s = _walk()
    fam, params = "ma_cross", {"N": 200}
    a = rs.trades_for({"X": s}, "X", fam, params, 0.003)
    b = rs.trades_for({"X": s}, "X", fam, params, 0.003,
                      fill_path=[c for _, c in s])
    assert a == b


def test_a_fill_path_shorter_than_its_decisions_never_prices_from_a_none():
    with pytest.raises(ValueError):
        rs.trades_for({"X": _walk()}, "X", "ma_cross", {"N": 200}, 0.0,
                      fill_path=[1.0, None, 2.0])


# ── the plan's fallbacks, each named ─────────────────────────────────────

def test_a_session_bar_with_no_open_falls_back_to_the_next_close_by_name():
    s = _walk(400)
    plan = _session_plan(s, drop={10, 11})
    assert not plan.executable[10] and plan.reasons[10] == fc.NO_OPEN
    assert plan.inner[10] == s[10][1]
    assert plan.executable[12]
    rec = plan.as_record([d for d, _ in s], s[0][0])
    assert rec["fallback_reasons"] == {fc.NO_OPEN: 2}
    assert rec["convention"] == fc.VENUE_EXECUTABLE and rec["ruling"] == fc.RULING


def test_an_intraday_bar_on_a_session_venue_is_never_priced_at_its_next_bar():
    s = _walk(300)
    plan = fc.plan_fills(s, venue_class=fc.SESSION, interval="1h",
                         opens=_opens_for(s))
    assert plan.n_executable == 0
    assert set(plan.reasons[1:]) == {fc.INTRADAY_SESSION}


def test_a_continuous_venue_without_a_measured_delay_falls_back_everywhere():
    s = _walk(300)
    lat, why = fc.measured_latency_s(None, "kraken")
    plan = fc.plan_fills(s, venue_class=fc.CONTINUOUS, latency_s=lat,
                         latency_basis=why, why_no_inputs=why)
    assert lat is None and plan.n_executable == 0
    assert plan.convention() == fc.NEXT_CLOSE


def _hourly_world(days=40):
    utc = dt.timezone.utc
    t0 = dt.datetime(2025, 1, 6, tzinfo=utc)
    fine = [(t0 + dt.timedelta(hours=h + 1), 100.0 + 0.01 * h)
            for h in range(days * 24)]
    series, close_utc = [], {}
    for d in range(days):
        cut = t0 + dt.timedelta(days=d + 1)
        key = (t0 + dt.timedelta(days=d)).date().isoformat()
        px = next(p for t, p in fine if t == cut)
        series.append((key, px))
        close_utc[key] = cut
    return series, close_utc, fine


def test_a_measured_delay_prices_the_first_hourly_close_inside_the_next_bar():
    series, close_utc, fine = _hourly_world()
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, close_utc=close_utc,
                         fine=fine, latency_s=1800.0, latency_basis="test")
    assert plan.n_fallback == 0 and plan.convention() == fc.CLOSE_PLUS_LATENCY
    # the decision of bar 4 fills one hourly close after bar 4's close
    want = next(p for t, p in fine if t == close_utc[series[4][0]] + dt.timedelta(hours=1))
    assert plan.inner[5] == want


def test_a_delay_longer_than_the_bar_or_an_unread_clock_falls_back_by_name():
    series, close_utc, fine = _hourly_world()
    long = fc.plan_fills(series, venue_class=fc.CONTINUOUS, close_utc=close_utc,
                         fine=fine, latency_s=2 * 86400.0, latency_basis="test")
    assert long.n_executable == 0 and set(long.reasons[1:]) == {fc.NO_FINE}
    held = dict(close_utc)
    del held[series[7][0]]
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, close_utc=held,
                         fine=fine, latency_s=60.0, latency_basis="test")
    assert plan.reasons[7] == fc.NO_CLOCK and plan.reasons[8] == fc.NO_CLOCK
    assert plan.executable[6] and plan.executable[9]


def test_the_measured_delay_is_the_larger_bounded_leg_and_never_a_point():
    rec = {"as_of": "2026-11-02", "summaries": {
        "kraken/ENTRY": {"p90_upper_s": 40.0, "p90_s": 12.0},
        "kraken/EXIT": {"p90_upper_s": 95.0, "p90_s": 30.0}}}
    assert fc.measured_latency_s(rec, "kraken")[0] == 95.0
    rec["summaries"]["kraken/EXIT"]["p90_upper_s"] = None
    lat, why = fc.measured_latency_s(rec, "kraken")
    assert lat is None and "EXIT unbounded" in why
    lat, why = fc.measured_latency_s(rec, "ibkr")
    assert lat is None and fc.NO_LATENCY in why


def test_the_venue_class_follows_the_loops_calendar_suffixes():
    assert fc.venue_class_for("BTC-USD.CC") == fc.CONTINUOUS
    assert fc.venue_class_for("CHFZAR.FOREX") == fc.CONTINUOUS
    assert fc.venue_class_for("XAUUSD.FOREX") == fc.CONTINUOUS
    assert fc.venue_class_for("AMD.US") == fc.SESSION
    assert fc.venue_class_for("ISUS.LSE") == fc.SESSION


# ── the judged block under a plan ─────────────────────────────────────────

def test_the_judged_block_under_a_plan_names_it_and_reads_the_twin_gap():
    s = _walk(1200)
    plan = _session_plan(s, drop={1100})
    rec = fc.judged_record(s, rs.SINGLE["stretch_reversion"], {"N": 20, "k": 2.0},
                           0.003, rs.WARMUP, s[1000][0], plan=plan)
    assert rec["gates"] is False and rec["judged_under"] == fc.VENUE_EXECUTABLE
    assert rec["plan"]["bars_fallback"] == 1
    assert rec["plan"]["holdout"]["fallback"] == 1
    rd = {r["convention"]: r for r in rec["readings"]}
    assert rd[fc.NEXT_CLOSE]["sharpe_bar"] is not None          # the twin gap
    assert rd[fc.SAME_CLOSE]["reason"].startswith("context")     # never the word
    assert rec["word"] in (fc.ROBUST, fc.SENSITIVE)
    assert fc.judged_convention_of({"fill_convention": rec})["convention"] == fc.VENUE_EXECUTABLE


def test_an_all_fallback_plan_reads_robust_because_judge_and_twin_share_the_fill():
    s = _walk(1200)
    plan = fc.plan_fills(s, venue_class=fc.CONTINUOUS)
    rec = fc.judged_record(s, rs.SINGLE["stretch_reversion"], {"N": 20, "k": 2.0},
                           0.003, rs.WARMUP, s[1000][0], plan=plan)
    assert rec["judged_under"] == fc.NEXT_CLOSE and rec["word"] == fc.ROBUST
    assert rec["plan"]["fallback_reasons"] == {fc.NO_LATENCY: len(s) - 1}


# ── the wiring: every return the judge reads is priced at the plan ─────────

def _body(src, name):
    i = src.index(f"def {name}(")
    return src[i:src.index("\ndef ", i + 10)]


def test_every_return_the_judge_and_its_pool_read_is_handed_the_plan():
    """CENSUS (ruling (i)): inside `judge_survivor` and `cross_rule_pool`,
    every `single_returns` call carries `fills=`, every `trades_for` call
    `fill_path=`, the station build `fills=` and its timing pairs
    `fill_path=`; the row carries the block; the cell pipeline builds the plan
    and hands it to both."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    import re
    for name, need in (("judge_survivor", ("single_returns(", "trades_for(")),
                       ("cross_rule_pool", ("single_returns(",))):
        body = _body(src, name)
        for call in need:
            kw = "fills=" if call == "single_returns(" else "fill_path="
            sites = [m.start() for m in re.finditer(re.escape("rs." + call), body)]
            assert sites, (name, call)
            for at in sites:
                assert kw in body[at:at + 260], (name, call, body[at:at + 260])
    judge = _body(src, "judge_survivor")
    assert "fills=fill_plan)" in judge                 # the station build
    assert "fill_path=_fpath)" in judge                # the station timing pairs
    assert '"fill_convention": _fill_block,' in judge
    pipe = _body(src, "run_cell_pipeline")
    assert "_fill_plan = _judge_fill_plan(" in pipe
    assert pipe.count("fill_plan=_fill_plan") == 2


def test_red_plant_the_census_sees_a_judge_call_without_the_plan():
    """RED PLANT: drop `fills=` from one variant call and the census above
    must fail on it."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    body = _body(src, "judge_survivor")
    planted = body.replace("cost,\n                                fills=_fills)",
                           "cost)", 1)
    assert planted != body
    import re
    at = [m.start() for m in re.finditer(re.escape("rs.single_returns("), planted)]
    assert any("fills=" not in planted[a:a + 260] for a in at)
