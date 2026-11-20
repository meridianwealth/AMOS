"""F216 / CL-777 wave 4: the two long-side FX candidates and the cost frontier the closures stand on.

Research `research/R-CL777-rule-programme-wave4.md`; gate `scripts/mc_cl777_wave4.py`. Seeded walks only: no store
and no return of a rule on a real series is read here.
"""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402
from adaptive_apex.research import rule_programme as rp  # noqa: E402
import scripts.mc_cl777_wave4 as gate  # noqa: E402

WAVE4 = ("abnormal_rise_fx", "abnormal_day_momentum")


@pytest.mark.parametrize("interval,per", [("1d", 1), ("8h", 3), ("4h", 6)])
def test_the_rise_holds_exactly_where_the_fall_holds_on_the_walk_upside_down(interval, per):
    s = gate.world(900 if per == 1 else 1500, 216 + per, interval)
    p = {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": interval}
    warm = 252 + 63 * per
    want = rb.positions(rl.r_abnormal_fall_days, gate.mirrored(s), p, warmup=warm)
    have = rb.positions(rl.r_abnormal_rise_days, s, p, warmup=warm)
    assert have == want and sum(have) > 0


def test_plant_a_rise_read_in_bars_is_not_the_fall_s_mirror_on_a_sub_day_cell():
    s = gate.world(1500, 222, "4h")
    p = {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": "4h"}
    want = rb.positions(rl.r_abnormal_fall_days, gate.mirrored(s), p, warmup=252 + 63 * 6)
    planted = rb.positions(gate.rise_fn("bars"), s, p, warmup=252 + 63 * 6)
    assert planted != want


@pytest.mark.parametrize("interval", ["8h", "4h", "1h"])
def test_day_momentum_is_flat_over_every_day_end(interval):
    s = gate.world(3200, 20261120, interval)
    p = {"n_days": 63, "k": 2.0, "interval": interval}
    path = rb.positions(rl.r_abnormal_day_momentum, s, p, warmup=252)
    assert sum(path) > 0
    for k, held in enumerate(path[:-1]):
        if held:
            assert s[252 + k][0][:10] == s[252 + k + 1][0][:10]


def test_plant_day_momentum_that_ignores_the_day_end_holds_overnight():
    s = gate.world(3200, 20261120, "4h")
    p = {"n_days": 63, "k": 2.0, "interval": "4h"}
    path = rb.positions(gate.day_fn("overnight"), s, p, warmup=252)
    assert any(held and s[252 + k][0][:10] != s[252 + k + 1][0][:10] for k, held in enumerate(path[:-1]))


def test_day_momentum_never_holds_on_daily_bars():
    s = gate.world(900, 7, "1d")
    assert sum(rb.positions(rl.r_abnormal_day_momentum, s, {"n_days": 63, "k": -50.0}, warmup=252)) == 0


def test_a_position_carried_over_a_session_gap_ends_at_the_next_day_s_first_bar():
    """A gap swallows the day's last bars, so the clock says the next bar is the same day and the row is not."""
    s = gate.world(3200, 20261120, "4h")
    p = {"n_days": 63, "k": 2.0, "interval": "4h"}
    i = next(i for i in range(600, len(s)) if s[i][0][11:13] == "00")       # a day's first bar
    assert rl.r_abnormal_day_momentum(s, i, {**p, "k": 50.0}, 1) == 0        # carried in, nothing abnormal today
    j = next(j for j in range(600, len(s)) if s[j][0][11:13] == "08")       # mid-day, entered earlier today
    assert rl.r_abnormal_day_momentum(s, j, {**p, "k": 50.0}, 1) == 1


def test_the_exit_reads_this_bar_s_own_stamp_and_never_the_next_row():
    assert rl._next_bar_same_day("2026-11-20 20:00", 6) is False
    assert rl._next_bar_same_day("2026-11-20 16:00", 6) is True
    assert rl._next_bar_same_day("2026-11-20 23:00", 24) is False
    assert rl._next_bar_same_day("2026-11-20", 6) is False               # a date-only stamp holds nothing


def test_wave4_rules_are_causal():
    for fam, iv in (("abnormal_rise_fx", "1d"), ("abnormal_day_momentum", "4h")):
        s = gate.world(1400 if iv == "1d" else 2400, 216, iv)
        p = {**rl.CANDIDATES[fam].candidate, "interval": iv}
        got = rb.causal(rl.CANDIDATES[fam].fn, s, p, warmup=252, max_cuts=25)
        assert got["checked"] > 0 and got["moved"] == 0, (fam, got)


def test_no_wave4_fx_rule_reads_the_range_that_is_refused_on_fx():
    for fam in WAVE4:
        assert rl.CANDIDATES[fam].needs_range is False


def test_no_wave4_cell_needs_more_bars_than_the_bench_reads():
    ok, got = gate.i5_no_range_and_tail_fits(None)
    assert ok, got
    assert not gate.i5_no_range_and_tail_fits("fifteen")[0]


def test_each_wave4_grid_has_two_sourced_points_and_the_stated_candidate():
    for fam in WAVE4:
        r = rl.CANDIDATES[fam]
        assert {g["k"] for g in r.grid} == {2.0, 1.5} and r.candidate["k"] == 2.0
        assert all(g["n_days"] == 63 for g in r.grid)


def test_the_register_names_each_wave4_candidate_on_cells_the_library_names():
    prog = rp.load(REPO)
    entries = {c.family: c for c in prog.candidates if c.family}
    for fam in WAVE4:
        assert fam in entries, fam
        assert set(entries[fam].intervals) <= set(rl.CANDIDATES[fam].intervals)
        assert set(entries[fam].markets) <= set(rl.CANDIDATES[fam].markets)
    assert gate.i6_on_register("noentry")[0] is False


def test_the_note_s_cost_frontier_is_the_shipped_cost_door():
    ok, got = gate.i7_frontier_is_the_door(216, None)
    assert ok, got
    assert gate.i7_frontier_is_the_door(216, "frontier")[0] is False


@pytest.mark.parametrize("family", WAVE4)
def test_each_admitted_wave4_rule_is_in_every_owner_and_reads_admitted(family):
    """The PLANT for the wiring: benched ADMIT (artifacts/rule_programme_wave4_2026-11-20/bench), so the rule must sit
    in every table rule entry spans and the register must read it ADMITTED, or the hunt never runs it."""
    assert family in rl.ADMITTED
    assert rp.wiring_gaps(family, REPO) == []
    by_family = {c.family: c for c in rp.load(REPO).candidates if c.family}
    assert by_family[family].state == rp.ADMITTED


@pytest.mark.parametrize("family,sym,iv,allowed", [
    ("abnormal_rise_fx", "EURUSD.FOREX", "1d", True), ("abnormal_rise_fx", "USDJPY.FOREX", "8h", True),
    ("abnormal_rise_fx", "EURUSD.FOREX", "4h", False),          # refused by cost, RP-abnormal-rise-fx-4h
    ("abnormal_rise_fx", "BTC-USD.CC", "1d", False),
    ("abnormal_day_momentum", "GBPUSD.FOREX", "8h", True),
    ("abnormal_day_momentum", "GBPUSD.FOREX", "4h", False),     # refused by cost
    ("abnormal_day_momentum", "GBPUSD.FOREX", "1h", False),     # refused by cost
    ("abnormal_day_momentum", "GBPUSD.FOREX", "1d", False),     # the rule cannot hold on a daily bar
    ("abnormal_day_momentum", "ETH-USD.CC", "8h", False),
])
def test_each_wave4_rule_is_scoped_to_the_cells_it_was_admitted_on(family, sym, iv, allowed):
    """The GREEN TWIN, same scope path: only the admitted cells, nothing the bench refused."""
    market = "fx" if sym.endswith(".FOREX") else "crypto"
    assert (rl.scope_refusal(family, market, sym, iv) is None) is allowed


def test_the_scope_hands_a_wave4_rule_its_symbol_and_interval():
    """Without its interval the day-unit window reads bars and the day-momentum rule holds flat, silently."""
    from adaptive_apex.research import family_scope as fs
    for family in WAVE4:
        assert family in fs.PROGRAMME_FAMILIES


def test_the_refused_wave4_cells_carry_their_own_entries_and_reopen_conditions():
    by_id = {c.id: c for c in rp.load(REPO).candidates}
    rise, day = by_id["RP-abnormal-rise-fx-4h"], by_id["RP-abnormal-day-momentum-subday"]
    assert rise.state == rp.REFUSED and rise.intervals == ("4h",) and rise.reopen_when
    assert day.state == rp.REFUSED and set(day.intervals) == {"4h", "1h"} and day.reopen_when
    assert set(by_id["RP-abnormal-rise-fx"].intervals) == {"1d", "8h"}
    assert by_id["RP-abnormal-day-momentum"].intervals == ("8h",)


@pytest.mark.parametrize("market,interval", [("crypto", "4h"), ("crypto", "8h"), ("fx", "15m"), ("fx", "1h"),
                                             ("fx", "4h")])
def test_each_wave4_closure_names_its_measured_reason_and_what_reopens_it(market, interval):
    prog = rp.load(REPO)
    cell = next(c for c in rp.coverage(prog) if c.market == market and c.interval == interval)
    assert cell.state == "CLOSED"
    assert "round trip" in cell.closed_reason and "round trip under" in cell.reopen_when


def test_a_closed_cell_still_reads_the_rule_it_holds():
    cell = next(c for c in rp.coverage(rp.load(REPO)) if c.market == "fx" and c.interval == "15m")
    assert cell.designed == ("intraday_momentum",)


def test_fx_daily_and_8h_are_at_target_and_wave4_closes_neither():
    prog = rp.load(REPO)
    for cell in rp.coverage(prog):
        if cell.market == "fx" and cell.interval in ("1d", "8h"):
            assert cell.state == "FULL" and not cell.closed_reason, cell
    assert not [o for o in rp.owed(prog)]
