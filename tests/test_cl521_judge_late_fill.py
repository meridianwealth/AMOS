"""CL-521's judge half (R-CL521-2 and R-CL521-3, ledger addenda 1064 and 1065).

The paper twin took both rulings under CL-523; the judge kept pricing such a
decision at the next close. A decision whose delay is longer than its bar now
fills at the first close of its own series at or after the delay; one whose
delay runs past its session's close is held. `FillPlan.retimed` carries a
rule's decided path to where it fills, so every reader's formula stands. The
gate is `scripts/mc_cl521_judge_late_fill.py`.
"""
from __future__ import annotations

import datetime as dt
import math

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import fill_convention as fc
from adaptive_apex.research import intraday_session as isn
from adaptive_apex.research import station_doors as sd

UTC = dt.timezone.utc
BASE = dt.datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
BAR = dt.timedelta(minutes=15)


def _world(n=40, bound=3660.0, closure=None, start=BASE):
    times = [start + BAR * i for i in range(n)]
    series = [(t.strftime("%Y-%m-%d %H:%M"), 100.0 + i) for i, t in enumerate(times)]
    close_at = {d: t for (d, _), t in zip(series, times)}
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[], latency_s=bound, latency_basis="test", bounded=True,
                         closure={} if closure is None else closure)
    return series, close_at, plan


def _session(series, close_at, close_i, next_open):
    """Each bar through `close_i` shuts at bar `close_i`'s close."""
    return {d: (close_at[series[close_i][0]], next_open)
            for i, (d, _) in enumerate(series) if i <= close_i}


# ---------------------------------------------------------------- R-CL521-2
def test_a_delay_longer_than_the_bar_fills_at_the_first_close_at_or_after_it():
    series, close_at, plan = _world()
    # 3,660 s past a 15m close: the fifth close on (4,500 s), never the next
    assert plan.fill_bar[3] == 8
    assert plan.target == fc.CLOSE_PLUS_BOUND and plan.n_fallback == 0
    eff = plan.retimed({i: (1 if i >= 3 else 0) for i in range(1, 39)}).positions
    assert eff[6] == 0 and eff[7] == 1      # held from bar 8's close


def test_twin_the_next_close_plan_keeps_the_same_path():
    """GREEN twin: on the shipped fallback a decision still fills one bar on."""
    series, _, _ = _world()
    plan = fc.next_close_plan([c for _, c in series], venue_class=fc.CONTINUOUS,
                              target=fc.NEXT_CLOSE, reason="twin")
    path = {i: (1 if i >= 3 else 0) for i in range(1, 39)}
    assert plan.retimed(path).positions is path


def test_a_delay_that_fits_its_bar_carries_no_late_column():
    series, _, plan = _world(bound=600.0)
    assert plan.fill_bar == ()
    # no finer bar here, so the next close by name: a data gap, not a long delay
    assert set(plan.reasons[1:]) == {fc.NO_FINE}


def test_a_daily_bar_is_never_retimed():
    series = [((BASE + dt.timedelta(days=i)).strftime("%Y-%m-%d"), 100.0 + i) for i in range(30)]
    close_at = {d: BASE + dt.timedelta(days=i) for i, (d, _) in enumerate(series)}
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="1d", close_utc=close_at,
                         fine=[], latency_s=2 * 86400.0, closure={})
    assert plan.fill_bar == () and set(plan.reasons[1:]) == {fc.NO_FINE}


# ---------------------------------------------------------------- R-CL521-3
def test_an_entry_past_the_session_close_is_not_taken_and_is_asked_again():
    series, close_at, _ = _world()
    nxt = close_at[series[30][0]]
    closure = _session(series, close_at, 20, nxt)
    _, _, plan = _world(closure=closure)
    assert plan.past_close[18] and not plan.past_close[10]
    r = plan.retimed({i: (1 if i >= 18 else 0) for i in range(1, 39)})
    # bars 18..20 are refused; bars 21+ are in no named session, so 21 enters
    assert r.refused == (18, 19, 20)
    assert not any(r.positions[j] for j in range(1, 24)) and r.positions[25] == 1


def test_an_exit_past_the_close_carries_to_the_first_close_after_the_next_open_plus_delay():
    series, close_at, _ = _world()
    nxt = close_at[series[30][0]]
    closure = _session(series, close_at, 20, nxt)
    _, _, plan = _world(closure=closure)
    path = {i: (1 if 2 <= i < 19 else 0) for i in range(1, 39)}
    r = plan.retimed(path)
    assert r.carried == (19,)
    want = next(j for j, (d, _) in enumerate(series)
                if close_at[d] >= nxt + dt.timedelta(seconds=3660.0))
    assert plan.fill_bar[19] == want
    assert r.positions[want - 2] == 1 and r.positions[want - 1] == 0


# ---------------------------------------------------------------- the readers
def test_two_orders_on_one_close_both_trade_so_both_legs_are_charged():
    """Netting them would drop the round trip the twin charges."""
    times = [BASE + BAR * i for i in range(6)]
    times += [times[-1] + dt.timedelta(hours=6) + BAR * i for i in range(6)]
    series = [(t.strftime("%Y-%m-%d %H:%M"), 100.0 + i) for i, t in enumerate(times)]
    close_at = {d: t for (d, _), t in zip(series, times)}
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[], latency_s=3660.0, closure={})
    assert plan.fill_bar[4] == plan.fill_bar[5] == 6
    r = plan.retimed({4: 1, 5: 0, 6: 0, 7: 0, 8: 0})
    assert r.moved == 1 and r.positions[5] == 1 and r.positions[6] == 0


def _long_world():
    n = rs.WARMUP + 200
    times = [BASE + BAR * i for i in range(n)]
    series = [(t.strftime("%Y-%m-%d %H:%M"),
               100.0 * math.exp(0.02 * math.sin(i / 7.0))) for i, t in enumerate(times)]
    close_at = {d: t for (d, _), t in zip(series, times)}
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[], latency_s=3660.0, closure={}, bounded=True)
    return series, plan


def test_single_returns_prices_the_retimed_path_and_moves_the_fill_later():
    series, plan = _long_world()
    fn, p = rs.SINGLE["ma_cross"], {"N": 20}
    pos = fc.positions_for(fn, series, p, rs.WARMUP)
    eff = plan.retimed(pos).positions
    got = rs.single_returns({"X": series}, "ma_cross", p, 0.0, fills={"X": plan})
    closes = [c for _, c in series]
    want = [(1.0 if eff.get(i - 2, 0) else 0.0) * math.log(closes[i] / closes[i - 1])
            for i in range(rs.WARMUP, len(series))]
    assert max(abs(a - b) for a, b in zip(got, want)) < 1e-12


def test_trades_for_opens_where_the_plan_fills_not_where_the_rule_decided():
    series, plan = _long_world()
    fn, p = rs.SINGLE["ma_cross"], {"N": 20}
    pos = fc.positions_for(fn, series, p, rs.WARMUP)
    first = min(i for i in sorted(pos) if pos[i])
    trades, _ = rs.trades_for({"X": series}, "X", "ma_cross", p, 0.0,
                              fill_path=plan.fill_path(), plan=plan)
    assert trades[0]["entry_bar_index"] == plan.fill_bar[first] - 1
    plain, _ = rs.trades_for({"X": series}, "X", "ma_cross", p, 0.0, fill_path=plan.fill_path())
    assert plain[0]["entry_bar_index"] == first     # the twin: without the plan, as before


def test_a_station_member_stands_on_its_retimed_path():
    series, plan = _long_world()
    fn = rs.SINGLE["ma_cross"]
    grid = [{"N": 20}, {"N": 40}]
    labels = {series[i][0]: "x" for i in range(rs.WARMUP, len(series))}
    b = sd.build(series, fn, grid, cost=0.0, labels=labels, warmup=rs.WARMUP, fills=plan)
    for g in grid:
        eff = plan.retimed(fc.positions_for(fn, series, g, rs.WARMUP)).positions
        assert list(b.positions[sd.member_key(g)]) == [eff[rs.WARMUP + j]
                                                       for j in range(len(series) - rs.WARMUP)]


def test_a_later_price_cannot_reach_an_earlier_return():
    series, plan = _long_world()
    bent = [(d, c * (1.5 if i > len(series) - 30 else 1.0)) for i, (d, c) in enumerate(series)]
    a = rs.single_returns({"X": series}, "ma_cross", {"N": 20}, 2e-4, fills={"X": plan})
    b = rs.single_returns({"X": bent}, "ma_cross", {"N": 20}, 2e-4, fills={"X": plan})
    upto = len(series) - 30 - rs.WARMUP - 2
    assert a[:upto] == b[:upto]


def test_the_judged_record_counts_what_the_ruling_held():
    series, _ = _long_world()
    close_at = {d: BASE + BAR * i for i, (d, _) in enumerate(series)}
    nxt = close_at[series[rs.WARMUP + 120][0]]
    closure = {d: (close_at[series[rs.WARMUP + 100][0]], nxt)
               for i, (d, _) in enumerate(series) if i <= rs.WARMUP + 100}
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[], latency_s=3660.0, closure=closure, bounded=True)
    fn, p = rs.SINGLE["ma_cross"], {"N": 20}
    held = plan.retimed(fc.positions_for(fn, series, p, rs.WARMUP))
    rec = fc.judged_record(series, fn, p, 2e-4, rs.WARMUP, series[rs.WARMUP + 50][0], plan=plan)
    assert rec["plan"]["unfillable_entries"] == len(held.refused)
    assert rec["plan"]["carried_exits"] == len(held.carried)
    assert rec["plan"]["late_rule"] == fc.LATE_RULE
    assert all(row["session_close_utc"] for row in rec["plan"]["unfillable_in_holdout"])


def test_a_plan_under_the_bound_with_late_fills_now_waits_on_a_measured_delay():
    """Before: n_executable 0, so R-CL517-2 (iii)'s wait never applied to a 15m row."""
    _, _, plan = _world()
    row = {"instrument": "EURUSD.FOREX", "interval": "15m",
           "fill_convention": {"plan": plan.as_record()}}
    assert fc.priced_under_bound(row)
    assert fc.delay_wait_reason(row, None).startswith("WAITS ON A MEASURED DELAY")


def test_the_word_reverts_to_the_plan_with_no_closure(monkeypatch):
    series, close_at, _ = _world()
    none = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[(close_at[series[0][0]], 1.0)], latency_s=3660.0)
    monkeypatch.setattr(fc, "LATE_FILL_POLICY", "next_close")
    word = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[(close_at[series[0][0]], 1.0)], latency_s=3660.0, closure={})
    assert word.inner == none.inner and word.reasons == none.reasons and not word.fill_bar
    monkeypatch.setattr(fc, "LATE_FILL_POLICY", "garbled")
    with pytest.raises(fc.FillConventionUndefined):
        fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m")


def test_the_twin_and_the_judge_read_one_closure_function():
    clock = isn.SessionClock("SPY.US")
    stamp = "2026-11-06 20:55"
    ca = {stamp: isn.close_instant("SPY.US", "15m", stamp, clock)}
    import scripts.t1_paper_run as run
    assert run.session_closures(clock, ca) == fc.session_closures(clock, ca)
    assert fc.session_closures(clock, ca)[stamp][0] is not None
