"""CL-577 and CL-576 (F142): the rule programme, its bench, its first three rules and seasonality's market bound.

The gate `scripts/mc_cl577_rule_programme.py` checks the same mechanism on real series and carries the door
simulation. These pin it on planted series, apart from the cache.
"""
from __future__ import annotations

import datetime as dt
import inspect
import math
import random

import pytest

import scripts.loop_background as lb
import scripts.run_specifications as rs
from adaptive_apex.research import breadth_admission as ba
from adaptive_apex.research import family_mechanism as fm
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import rule_bench as rb
from adaptive_apex.research import rule_library as rl
from adaptive_apex.research import rule_programme as rp
from adaptive_apex.research import shape_family_map as sfm
from adaptive_apex.research import theme_variants as tv
from adaptive_apex.series.range_input import BarRange


def _walk(n=600, seed=5, vol=0.015):
    rng = random.Random(seed)
    px, out = 100.0, []
    start = dt.date(2015, 1, 1)
    for k in range(n):
        px *= math.exp(rng.gauss(0.0, vol))
        out.append(((start + dt.timedelta(days=k)).isoformat(), px))
    return out


def _doc(*cands, **kw):
    return {"target_designed_per_cell": 2, "target_basis": "a reason", "candidates": list(cands), **kw}


def _entry(id_="A", **kw):
    base = {"id": id_, "structure": "S", "state": "OPEN", "dated": "2026-11-06", "markets": ["fx"],
            "intervals": ["1d"]}
    return {**base, **kw}


# -------------------------------------------------------------------------------------------- the rules
@pytest.mark.parametrize("month,want", [((2019, 4), "2019-04-18"), ((2025, 4), "2025-04-17"),
                                        ((2024, 3), "2024-03-15"), ((2020, 4), "2020-04-17"),
                                        ((2022, 4), "2022-04-14"), ((2026, 6), "2026-06-18")])
def test_expiry_moves_only_when_good_friday_lands_on_the_third_friday(month, want):
    assert rl.expiry_of(*month).isoformat() == want


@pytest.mark.parametrize("year,want", [(2019, "2019-04-19"), (2024, "2024-03-29"), (2025, "2025-04-18"),
                                       (2026, "2026-04-03"), (2000, "2000-04-21")])
def test_good_friday_against_published_dates(year, want):
    assert rl.good_friday(year).isoformat() == want


def test_opex_is_long_from_the_prior_friday_and_flat_at_the_exit():
    days = [dt.date(2024, 3, 1) + dt.timedelta(days=k) for k in range(31)]
    s = [(d.isoformat(), 100.0) for d in days]
    held = {s[i][0] for i in range(len(s)) if rl.r_opex_week(s, i, {"exit_offset": 0}, 0)}
    assert min(held) == "2024-03-08" and max(held) == "2024-03-14" and "2024-03-15" not in held
    early = {s[i][0] for i in range(len(s)) if rl.r_opex_week(s, i, {"exit_offset": -1}, 0)}
    assert max(early) == "2024-03-13"


def test_ratchet_is_a_function_of_closes_not_of_where_a_replay_began():
    s = _walk(900)
    n = 30
    full = [rl._ratchet_held(s, i, n) for i in range(len(s))]
    # An engine replaying from any later bar reads the same position from then on, since no state is carried.
    assert full[800:] == [rl._ratchet_held(s, i, n) for i in range(800, len(s))]
    assert any(full) and not all(full)


def test_ratchet_exits_under_a_stop_that_never_falls():
    up = [100.0 + k for k in range(60)]
    s = [(str(k), v) for k, v in enumerate(up + [up[-1] * 0.5])]
    assert rl._ratchet_held(s, 59, 30) is True and rl._ratchet_held(s, 60, 30) is False


def test_nr7_needs_the_narrowest_bar_and_an_up_close_and_reads_no_carried_range(monkeypatch):
    s = [(str(k), 100.0 + k) for k in range(20)]
    table = {str(k): BarRange(100.0, 110.0, 100.0) for k in range(20)}
    table["15"] = BarRange(100.0, 101.0, 100.0)
    monkeypatch.setattr(rl, "_range", lambda s_, i, p: table.get(s_[i][0]))
    assert rl.r_nr7_close(s, 15, {"n": 7}, 0) == 1
    assert rl.r_nr7_close(s, 14, {"n": 7}, 0) == 0
    del table["12"]
    assert rl.r_nr7_close(s, 15, {"n": 7}, 0) == 0, "a window holding a bar with no range is no entry"


def test_a_range_rule_without_its_inputs_holds_flat_as_a_scope_bound_family_does():
    s = _walk(300)
    assert all(rl.r_nr7_close(s, i, {"n": 7}, 0) == 0 for i in range(250, 300))


def test_every_programme_range_rule_is_a_range_family_and_reads_only_through_the_reader():
    readers = {f for f, r in rl.CANDIDATES.items() if r.needs_range}
    assert {f for f in rl.ADMITTED if f in readers} == set(fs.RANGE_FAMILIES)
    source = inspect.getsource(rl)
    assert "load_aux" not in source.replace("`load_aux`", "")
    assert source.count("_ri.bar_range(") == 1


def test_no_candidate_keeps_a_cache():
    """CL-297's shape: an id-keyed memo served one series another's values."""
    for name, r in rl.CANDIDATES.items():
        assert "cache" not in inspect.getsource(r.fn).lower(), name


# --------------------------------------------------------------------------------------- the bench
def test_causal_catches_a_rule_reading_the_next_bar_and_its_twin_passes():
    s = _walk(500)

    def leak(s_, i, p, pos):
        return 1 if i + 1 < len(s_) and s_[i + 1][1] < s_[i][1] else 0

    def twin(s_, i, p, pos):
        return 1 if s_[i][1] < s_[i - 1][1] else 0
    assert rb.causal(leak, s, {}, warmup=252)["moved"] > 0
    got = rb.causal(twin, s, {}, warmup=252)
    assert got["moved"] == 0 and got["checked"] > 0


def test_mechanics_counts_entries_holds_and_turnover():
    m = rb.mechanics([0, 1, 1, 0, 1, 0], 2.0)
    assert (m.trades, m.trades_per_year, m.mean_hold_bars) == (2, 1.0, 1.5)
    assert m.exposure == pytest.approx(0.5) and m.turnover_per_bar == pytest.approx(4 / 6)


def test_a_rule_that_never_trades_reports_no_hold_rather_than_zero():
    assert rb.mechanics([0, 0, 0], 1.0).mean_hold_bars is None


def test_cost_sharpe_is_cost_over_carried_volatility():
    assert rb.cost_sharpe(10, 100.0, 0.5, 0.25) == pytest.approx(0.4)
    assert rb.cost_sharpe(10, 100.0, 0.5, 0.0) is None


def test_phi_of_a_flat_path_is_no_reading_not_a_zero():
    assert rb.phi([0, 0, 0, 0], [0, 1, 0, 1]) is None
    assert rb.phi([0, 1, 0, 1], [0, 1, 0, 1]) == pytest.approx(1.0)


BASE = dict(family="x", causal_moved=0, causal_checked=5, median_trades_per_year=10.0, max_excess_phi=0.1,
            nearest="y", median_cost_sharpe=0.5, breadth_state="ok", breadth_delta=0.6, door_clears=True)


@pytest.mark.parametrize("change,want", [
    ({}, rb.ADMIT),
    ({"causal_moved": 1}, rb.REFUSE_CAUSAL),
    ({"median_trades_per_year": 2.9}, rb.REFUSE_THIN),
    ({"max_excess_phi": 0.4}, rb.REFUSE_DUPLICATE),
    ({"median_cost_sharpe": 1.01}, rb.REFUSE_COST),
    ({"breadth_delta": 0.49}, rb.REFUSE_BREADTH),
    ({"breadth_delta": None}, rb.REFUSE_BREADTH),
    ({"door_clears": False}, rb.REFUSE_DOOR)])
def test_each_door_refuses_by_its_own_name(change, want):
    assert rb.verdict(rb.BenchReading(**{**BASE, **change}))[0] == want


def test_a_candidate_never_checked_cannot_read_as_admitted():
    with pytest.raises(rb.BenchMisuse):
        rb.verdict(rb.BenchReading(**{**BASE, "causal_checked": 0}))
    with pytest.raises(rb.BenchMisuse):
        rb.verdict(rb.BenchReading(**{**BASE, "door_clears": None}))


def test_the_ruled_bars_are_read_from_their_owners():
    assert ba.ADMISSION_BAR == 0.5
    assert rb.CL254_FWER_BAR == 0.05
    source = inspect.getsource(rb.verdict)
    assert "ba.ADMISSION_BAR" in source and "0.5" not in source


def test_the_bench_computes_no_mean_return_of_a_rule():
    source = inspect.getsource(rb)
    for word in ("sharpe_ratio", "np.mean", "cagr", "pnl"):
        assert word not in source.lower(), word


def test_door_reads_the_uncounted_bar_as_a_breach():
    import numpy as np
    L = rb.door_cholesky(8, 1, 8, 0.45, 0.25, 0.37, 0.20)
    fw, _ = rb.door_run(L, 9, 1.6449, None, np.random.default_rng(1), 800)
    assert rb.upper95(fw, 800) > rb.CL254_FWER_BAR
    crit = rb.door_crit(L, list(range(17)), 1, draws=100_000)
    fw2, _ = rb.door_run(L, 9, crit, None, np.random.default_rng(1), 800)
    assert fw2 < fw


# ------------------------------------------------------------------------------------- the register
def test_a_refused_structure_cannot_return_on_its_own_cell_and_may_on_another():
    refused = _entry("A", state="REFUSED", reason="r", evidence="e", reopen_when="w")
    with pytest.raises(rp.ProgrammeMisuse):
        rp.programme_from(_doc(refused, _entry("B")))
    assert rp.programme_from(_doc(refused, _entry("B", markets=["crypto"])))


@pytest.mark.parametrize("bad", [
    _entry(state="REFUSED"),
    _entry(state="REFUSED", reason="r", evidence="e"),
    _entry(state="ADMITTED"),
    _entry(state="BLOCKED"),
    _entry(state="MAYBE"),
    _entry(markets=["bonds"]),
    _entry(intervals=["2h"]),
    _entry(dated="soon"),
    _entry(structure="")])
def test_the_register_refuses_an_entry_it_cannot_honestly_read(bad):
    with pytest.raises(rp.ProgrammeMisuse):
        rp.programme_from(_doc(bad))


def test_a_target_needs_a_basis():
    with pytest.raises(rp.ProgrammeMisuse):
        rp.programme_from({"target_designed_per_cell": 2, "target_basis": ""})


def test_a_closed_cell_needs_what_reopens_it():
    with pytest.raises(rp.ProgrammeMisuse):
        rp.programme_from(_doc(closed_cells=[{"market": "fx", "intervals": ["1h"], "reason": "r",
                                              "dated": "2026-11-06"}]))


def test_an_empty_cell_owes_research_and_an_open_candidate_owes_the_bench():
    prog = rp.programme_from(_doc(_entry("A")))
    work = {(o.interval, o.market): o.act for o in rp.owed(prog)}
    assert work[("1d", "fx")] == "BENCH" and work[("1h", "fx")] == "RESEARCH"


def test_a_closed_cell_owes_nothing_until_it_reopens():
    prog = rp.programme_from(_doc(closed_cells=[{"market": "fx", "intervals": ["1d"], "reason": "r",
                                                 "reopen_when": "w", "dated": "2026-11-06"}]))
    assert ("1d", "fx") not in {(o.interval, o.market) for o in rp.owed(prog)}


def test_the_shipped_register_loads_and_every_admitted_rule_reads_admitted_there():
    prog = rp.load(".")
    states = {c.family: c.state for c in prog.candidates if c.family}
    for fam in rl.ADMITTED:
        assert states.get(fam) == rp.ADMITTED, fam


def test_every_candidate_in_the_library_has_a_verdict_on_the_register():
    """A built rule with no entry would be a measurement nobody can find."""
    prog = rp.load(".")
    words = " ".join(c.evidence for c in prog.candidates)
    for fam in rl.CANDIDATES:
        assert fam in words, fam


# ------------------------------------------------------------------------------------------- the wiring
@pytest.mark.parametrize("family", rl.ADMITTED)
def test_an_admitted_rule_is_in_every_owner(family):
    assert rp.wiring_gaps(family, ".") == []


def test_only_admitted_rules_reach_the_engine():
    for fam in set(rl.CANDIDATES) - set(rl.ADMITTED):
        assert fam not in rs.SINGLE and fam not in rs.GRIDS, fam
        assert fam not in [f for _e, f in lb.EFFECTS], fam


def test_admitted_rules_ride_the_scoped_path_and_the_plan():
    plan = tv.load(".")
    for fam in rl.ADMITTED:
        assert fam in fs.F04_FAMILIES
        verdict = plan.allowed(fam)
        assert verdict.allowed and "R-CL577-1" in verdict.admission.ruling
        assert fm.mechanism_of(fam) == ("time_series", fm.MECHANISM_VERSION)
        assert fam in sfm.PROVISIONAL_SHAPES


@pytest.mark.parametrize("family,sym,iv,want", [
    ("opex_week", "SPY.US", "1d", True), ("opex_week", "ISUS.LSE", "1d", False),
    ("opex_week", "SPY.US", "4h", False),
    ("nr7_close", "SPY.US", "1d", True), ("nr7_close", "BTC-USD.CC", "1d", False),
    ("nr7_close", "SPY.US", "1h", False),
    ("abnormal_drop", "BTC-USD.CC", "1d", True), ("abnormal_drop", "SPY.US", "1d", False),
    ("abnormal_drop", "BTC-USD.CC", "1h", False)])
def test_scope_is_the_admitted_cells(family, sym, iv, want):
    ctx = fs.ScopeContext(root=".", pass_equities=(), aux={}, vix={})
    got = ctx.decide(family, sym, iv, "2026-11-06")
    assert got.applies is want, got.reason
    assert got.stale_feed is None


def test_a_scoped_rule_gets_its_cell_injected():
    ctx = fs.ScopeContext(root=".", pass_equities=(), aux={}, vix={})
    assert ctx.decide("opex_week", "SPY.US", "1d", "2026-11-06").params == {"symbol": "SPY.US", "interval": "1d"}


# -------------------------------------------------------------------------------- CL-576's bound
@pytest.mark.parametrize("sym,want", [("EURUSD.FOREX", False), ("CHFZAR.FOREX", False), ("BTC-USD.CC", True),
                                      ("SPY.US", True)])
def test_seasonality_is_off_fx_and_on_the_rest(sym, want):
    ctx = fs.ScopeContext(root=".", pass_equities=(), aux={}, vix={})
    assert ctx.decide("seasonality", sym, "1d", "2026-11-06").applies is want


def test_the_bound_holds_when_the_f04_state_could_not_be_built():
    """The gate's error path reads `out_of_class` too, or a failed build would put seasonality back on FX."""
    assert fs.out_of_class("seasonality", "EURUSD.FOREX")
    assert fs.out_of_class("seasonality", "BTC-USD.CC") is None
    assert fs.out_of_class("ts_momentum", "EURUSD.FOREX") is None
    for fn in (lb._f04_gate, lb.cross_rule_pool):
        assert "out_of_class" in inspect.getsource(fn), fn.__name__
