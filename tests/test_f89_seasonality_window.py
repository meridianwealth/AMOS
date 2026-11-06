"""F89 (CL-299, CL-569): the turn-of-month rule earns E15a's window, in trading
days, without reading the future, and is hunted on daily bars only.

The oracle is the gate's, written from E15a's words:
`scripts/mc_f89_seasonality_window.py`. Each plant carries its twin.
"""
from __future__ import annotations

import datetime as dt
import math

import scripts.loop_background as lb
import scripts.mc_f89_seasonality_window as gate
import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import fill_convention as fc


def _ctx():
    return fs.ScopeContext(root=gate.ROOT, pass_equities=(), aux={}, vix={})


# ---------------------------------------------------------------- CL-299
def test_plant_a_window_holding_days_2_to_4_goes_red():
    """The fault itself, kept as a plant: the base's rule fails the window on
    every d and earns nothing of an edge on day -1 or day 1."""
    assert gate.c1_window(gate.status_quo)
    bad = gate.c2_capture(gate.status_quo)
    assert bad["plant_day_-1"] == 0.0 and bad["plant_day_1"] == 0.0


def test_twin_the_shipped_rule_holds_the_window_on_every_d():
    fn = rs.SINGLE["seasonality"]
    assert gate.c1_window(fn) == {}
    assert gate.c2_capture(fn) == {}


def test_plant_entering_at_the_last_close_loses_the_last_day():
    """The other reading of E15a's "entry": it drops the return the R1 note
    names, so it is refused and not merely different."""
    assert gate.c2_capture(gate.no_last_day)["plant_day_-1"] == 0.0


def test_the_rule_reads_nothing_after_its_bar():
    assert gate.c4_causal(rs.SINGLE["seasonality"]) == {}
    assert gate.c4_causal(gate.lookahead)


def test_a_holiday_only_ever_makes_the_entry_late():
    """The rule knows weekdays, not holidays. The price is stated by the note;
    this pins its direction: no return outside the window is ever held."""
    got = gate.c3_holiday()
    assert got["outside_the_allowed_miss"] == 0
    assert 0 < got["share_of_window_days_missed"] < 0.05


def test_a_seven_day_venue_ends_its_month_on_the_calendar_last_day():
    assert gate.c1_window(rs.SINGLE["seasonality"]) == {}
    assert any(k.startswith("seven_day") for k in gate.c1_window(gate.weekdays_only))


def test_stray_weekend_stamps_do_not_make_a_venue_seven_day():
    assert gate.c8_fx_shape(rs.SINGLE["seasonality"]) == {}


def test_the_turnover_the_family_is_budgeted_on_does_not_move():
    assert gate.c7_turns(rs.SINGLE["seasonality"]) == {}
    assert gate.c7_turns(gate.status_quo) == {}


def test_the_judge_at_the_next_open_earns_the_last_day_after_its_open():
    """Under the creation judge's fill plan the decision at the close of day -2
    fills at day -1's open, which is E15a's own "entry: the last trading day".
    An edge planted between that open and that close is earned; the base's rule
    earns none of it."""
    days = gate.weekdays(b="2014-12-31")
    lab = gate.labels(days)
    s, opens, px = [], {}, 100.0
    for x in days:
        opens[x.isoformat()] = px
        if lab[x][1] == -1:
            px *= math.exp(0.002)
        s.append((x.isoformat(), px))
    plan = fc.plan_fills(s, venue_class=fc.SESSION, interval="1d", opens=opens)
    shipped = sum(rs.single_returns({"X": s}, "seasonality", {"d": 3}, 0.0,
                                    fills={"X": plan}))
    saved = rs.SINGLE["seasonality"]
    rs.SINGLE["seasonality"] = gate.status_quo
    try:
        base = sum(rs.single_returns({"X": s}, "seasonality", {"d": 3}, 0.0,
                                     fills={"X": plan}))
    finally:
        rs.SINGLE["seasonality"] = saved
    months = len({d.isoformat()[:7] for d in days[rs.WARMUP + 2:]})
    assert base == 0.0
    assert math.isclose(shipped / (0.002 * months), 1.0, abs_tol=0.05)


# ---------------------------------------------------------------- CL-569
def test_plant_bars_counted_as_days_goes_red():
    assert gate.c5_unit(gate.status_quo)


def test_twin_a_sub_day_series_is_long_for_whole_days():
    assert gate.c5_unit(rs.SINGLE["seasonality"]) == {}


def test_sub_day_cells_are_out_of_scope_and_a_daily_cell_is_not():
    ctx = _ctx()
    for iv in gate.SUB_DAY:
        scope = ctx.decide("seasonality", "SPY.US", iv, "2026-11-06")
        assert not scope.applies and "daily" in scope.reason
    assert ctx.decide("seasonality", "SPY.US", "1d", "2026-11-06").applies


def test_twin_no_other_family_is_bounded():
    assert gate.c6_scope() == {}
    assert fs.DAILY_ONLY_FAMILIES == ("seasonality",)
    assert "seasonality" not in fs.F04_FAMILIES


def test_the_bound_holds_when_the_f04_state_failed(monkeypatch):
    """The gate's error path runs a non-F04 family unscoped, "the pre-F04
    behaviour". The bound is not an F04 rule and must not lapse with it."""
    monkeypatch.setattr(lb, "_f04_state", lambda _run_on: {"error": "planted"})
    args = dict(run_on="2026-11-06", sym="SPY.US", data_date="2026-11-06", cell="c")
    assert lb._f04_gate(family="seasonality", interval="15m", **args)
    assert lb._f04_gate(family="seasonality", interval="1d", **args) is None
    assert lb._f04_gate(family="breakout", interval="15m", **args) is None


def test_earlier_judged_rows_are_not_read_by_the_fold():
    """Nothing in the bound or the rule reaches back: a row keeps what it
    tested, and the form on each new birth says which window it was."""
    rec = lb.form_record("seasonality")
    assert "last trading day" in rec["fields"]["E9_entry"]["value"]
    assert "first 3 trading days" not in rec["fields"]["E9_entry"]["value"]
    assert not any(x["kind"] == "CONTRADICTION" for x in rec["findings"])


def test_the_grid_is_the_convention_s_and_did_not_move():
    grid, cand = rs.GRIDS["seasonality"]
    assert [g["d"] for g in grid] == [1, 3, 5] and cand == {"d": 3}


def test_gate_literals_name_a_plant_for_each_fault():
    text = " ".join(gate.R24["red"])
    assert "CL-299" in text and "CL-569" in text


def test_dates_only_the_rule_does_not_care_about_price():
    days = gate.weekdays(b="2012-12-31")
    a = gate.series(days, lambda _x: 0.0)
    b = gate.series(days, lambda x: 0.01 if x.day % 2 else -0.01)
    fn = rs.SINGLE["seasonality"]
    assert gate.path(fn, a, {"d": 3}) == gate.path(fn, b, {"d": 3})
    assert isinstance(dt.date.fromisoformat(a[0][0]), dt.date)
