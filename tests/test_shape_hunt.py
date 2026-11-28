"""CL-77: the hunt by shape — full coverage per phase (ruled 2026-10-07, note
under addendum 481), the cost gate per shape, every look registered first,
BHY over every planned look at phase end."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.research import screen_core as SC
from adaptive_apex.research.edge_screen import ScreenRecord
from adaptive_apex.research.shape_hunt import (
    REFUSED_NO_BREAK_EVEN, REFUSED_NO_STATISTIC, REFUSED_OVER_BREAK_EVEN,
    HuntCell, HuntMisuse, close_phase, look_seed, plan_phase, run_phase,
    shape_pass_counts)
from adaptive_apex.research.trial_registry import read

AS_OF = date(2026, 10, 7)


def _cells():
    rules = {"ma_cross": ("faber_sma", "macd"), "stretch": ("value",),
             "trend": ("trend",), "ratio": ("carry",)}
    return [
        HuntCell("CHRW.US", "ibkr", "cash", "1D", "equity", rules, share_price=100.0),
        HuntCell("BTC-USD", "kraken", "spot", "1D", "crypto", rules),
    ]


def _reg_keys():
    reg = build_default_registry()
    return reg, {(s.instrument_id, s.venue, s.account_class) for s in reg.schedules}


def _cell_from_registry(ins, rules, asset, price=100.0):
    reg, keys = _reg_keys()
    k = next(k for k in keys if k[0] == ins)
    return reg, HuntCell(ins, k[1], k[2], "1D", asset, rules, share_price=price)


def test_full_coverage_has_no_budget_and_names_every_refusal():
    rules = {"ma_cross": ("faber_sma", "macd"), "stretch": ("value",),
             "trend": ("trend",), "ratio": ("carry",)}
    reg, chrw = _cell_from_registry("CHRW.US", rules, "equity")
    _, btc = _cell_from_registry("BTC-USD", rules, "crypto")
    plan = plan_phase([chrw, btc], registry=reg, as_of=AS_OF, size_usd=1000.0,
                      phase="P1")
    # CHRW passes ma_cross (2 rules) + stretch (1): three looks, one per RULE
    assert plan.m == 3
    assert sorted(lk.rule for lk in plan.looks) == ["faber_sma", "macd", "value"]
    reasons = plan.refusal_counts()
    assert reasons[REFUSED_OVER_BREAK_EVEN] == 2         # BTC ma_cross, stretch at 160 bps
    assert reasons[REFUSED_NO_BREAK_EVEN] == 2           # trend on both
    assert reasons[REFUSED_NO_STATISTIC] == 2            # ratio on both: SPEC SILENT
    assert "3 looks" in plan.summary()


def test_the_clip_size_is_required():
    reg, _ = _reg_keys()
    with pytest.raises(HuntMisuse):
        plan_phase([], registry=reg, as_of=AS_OF, size_usd=0, phase="P")


def test_the_draws_are_sized_to_m_so_bhy_can_discover():
    rules = {"stretch": tuple(f"r{i}" for i in range(40))}
    reg, chrw = _cell_from_registry("CHRW.US", rules, "equity")
    plan = plan_phase([chrw], registry=reg, as_of=AS_OF, size_usd=1000.0, phase="P")
    assert plan.m == 40
    assert plan.draws > SC.CALIBRATION_DRAWS
    assert plan.reversal_reading()["reachable"]


def test_an_empty_phase_says_it_is_not_a_hunt():
    reg, btc = _cell_from_registry("BTC-USD", {"stretch": ("value",)}, "crypto")
    plan = plan_phase([btc], registry=reg, as_of=AS_OF, size_usd=1000.0, phase="P")
    assert plan.m == 0 and "NO LOOKS" in plan.reversal_reading()["verdict"]


def test_look_seeds_are_stable_and_not_pythons_hash():
    assert look_seed(7, "SCREEN-A") == look_seed(7, "SCREEN-A")
    assert look_seed(7, "SCREEN-A") != look_seed(7, "SCREEN-B")
    assert look_seed(7, "SCREEN-A") == 0x0 + int(__import__("hashlib").sha256(
        b"7|SCREEN-A").hexdigest()[:15], 16)


def _dated(n=900, seed=1, drift=0.0):
    rng = np.random.default_rng(seed)
    r = rng.normal(drift, 0.01, n)
    px = 100 * np.exp(np.cumsum(r))
    d0 = date(2020, 1, 1)
    return [((d0 + timedelta(days=i)).isoformat(), float(p)) for i, p in enumerate(px)]


def test_run_and_close_register_every_look_and_count_every_one(tmp_path):
    rules = {"stretch": ("value", "dead_cat")}
    reg, chrw = _cell_from_registry("CHRW.US", rules, "equity")
    plan = plan_phase([chrw], registry=reg, as_of=AS_OF, size_usd=1000.0, phase="P1")
    dated = _dated()

    def positions_of(rule):
        def f(rows):
            c = np.array([x for _, x in rows])
            ma = np.convolve(c, np.ones(20) / 20, mode="full")[: len(c)]
            return (c < ma * (0.99 if rule == "value" else 0.97)).astype(float)
        return f

    def frame_for(cell, rule):
        return SC.dev_frame(dated, positions_of(rule), warmup=20)

    def record_for(lk):
        return ScreenRecord(instrument=lk.cell.label, position="hold below the mean",
                            window_bars=20, direction="positive", shape=lk.shape,
                            tier="known_unknown",
                            hypothesis="liquidity providers are paid to absorb the overshoot",
                            rule=lk.rule)

    pool = tmp_path / "pool.jsonl"
    res = run_phase(plan, pool_path=pool, date="2026-10-07", phase_seed=11,
                    frame_for=frame_for, record_for=record_for, draws=199)
    assert len(res) == 2 and len({r.trial_id for r in res}) == 2
    trials = read(pool)
    assert len(trials) == 2 and all(t.result_summary for t in trials)
    ctl = close_phase(plan, res)
    assert ctl.m == 2
    counts = shape_pass_counts(res, plan)
    assert counts[("equity", "stretch")][1] == 2
    with pytest.raises(HuntMisuse):
        close_phase(plan, res[:1])


def test_a_compute_bound_plan_refuses_to_run_with_fewer_draws(tmp_path, monkeypatch):
    import adaptive_apex.research.shape_hunt as SH
    monkeypatch.setattr(SH, "MAX_DRAWS_PER_LOOK", 10)
    reg, chrw = _cell_from_registry("CHRW.US", {"stretch": ("value",)}, "equity")
    plan = SH.plan_phase([chrw], registry=reg, as_of=AS_OF, size_usd=1000.0, phase="P")
    assert plan.compute_bound
    with pytest.raises(HuntMisuse):
        SH.run_phase(plan, pool_path=tmp_path / "p.jsonl", date="2026-10-07",
                     phase_seed=1, frame_for=None, record_for=None)
