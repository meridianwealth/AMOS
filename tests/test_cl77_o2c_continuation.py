"""F08 / CL-77, R-CL77-1 O2c (PROVISIONAL): the phase-end BHY can discover at the
phase's real m because each look's SAME seeded null stream continues past the
999 draws the 5% verdict reads, sequentially (Besag & Clifford, h = 10), to a cap
sized to the forecast m, and is topped up at phase end from its saved generator
state and frame snapshot.

Note: research/R-CL77-1-phase-end-bhy-reach-four-steps.md (pre-registration
a0d6fa32, C4 amended a5079526, gate scripts/mc_cl77_bhy_reach.py at 11353cf7,
results GREEN on both seeds). The build is tested for IDENTITY against the
gate's reference `o2c_live` and `top_up` on shared seeds, as the
pre-registration requires.
"""

from __future__ import annotations

import importlib.util
import math
import os
from datetime import date, timedelta

import numpy as np
import pytest

from adaptive_apex.research import look_ledger as LL
from adaptive_apex.research import screen_core as SC

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _gate():
    path = os.path.join(REPO, "scripts", "mc_cl77_bhy_reach.py")
    spec = importlib.util.spec_from_file_location("mc_cl77_bhy_reach_ref", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _look(seed, statistic, edge, shift=None):
    """One synthetic look on the gate's own world generator."""
    G = _gate()
    rng = np.random.default_rng(seed)
    r, pos = G.world_look(rng, statistic, edge)
    if shift is not None:
        r = r + shift * G.SIGMA * (pos > 0)
    return r, pos


# --------------------------------------------------------------------------
# The plant (RED on HEAD) and its twin.
# --------------------------------------------------------------------------


def test_red_a_999_draw_phase_cannot_discover_and_the_continuation_does():
    """THE FAULT: at m = 20 BHY's lone-discovery bar is below 1/1000, so the
    999-draw p of even an overwhelming edge can never be a discovery. The
    continuation, capped at `draws_needed(m)`, makes it one."""
    m = 20
    cap = LL.draws_needed(m)
    assert cap > SC.CALIBRATION_DRAWS
    looks_999, looks_cont = [], []
    for i in range(m):
        edge = i == 0
        r, pos = _look(7_000 + i, "on_off_calibrated", False, shift=1.0 if edge else None)
        stat = SC.statistic_callable("on_off_calibrated", pos)
        first, phase = SC.continued_p(stat, r, seed=100 + i, cap=cap,
                                      statistic="on_off_calibrated", positions=pos)
        looks_999.append(LL.Look(trial_id=f"T{i}", p_value=first.p_value))
        looks_cont.append(LL.Look(trial_id=f"T{i}", p_value=phase.p_value))
    assert LL.phase_end_control(looks_999, phase="P").discoveries == ()
    assert "T0" in LL.phase_end_control(looks_cont, phase="P").discoveries


def test_green_twin_the_5pct_verdict_reads_the_999_draw_p_bit_for_bit():
    """The same path, healthy: the first 999 draws are `calibrated_p`'s, so the
    per-look verdict (CL-76, and R-CL22-1 which is HELD) cannot move."""
    for i, statistic in enumerate(("on_off_calibrated", "direction") * 4):
        r, pos = _look(9_100 + i, statistic, edge=(i % 3 == 0))
        stat = SC.statistic_callable(statistic, pos)
        ref = SC.calibrated_p(stat, r, seed=500 + i)
        first, phase = SC.continued_p(stat, r, seed=500 + i, cap=2_000,
                                      statistic=statistic, positions=pos)
        assert first == ref
        assert phase.first == SC.CALIBRATION_DRAWS


# --------------------------------------------------------------------------
# Identity against the gate's reference implementation, shared seeds.
# --------------------------------------------------------------------------


def test_identity_with_the_gates_o2c_live_and_top_up():
    G = _gate()
    cap, final = 1_200, 2_600
    seen_capped = seen_stopped = 0
    for i in range(16):
        statistic = "direction" if i % 2 else "on_off_calibrated"
        r, pos = _look(4_000 + i, statistic, edge=(i % 4 == 0))
        seed = 77_000 + i
        f = G.stat_of(statistic, pos)
        p_ref, capped_ref, state_ref, frame_ref, g_ref = G.o2c_live(f, r, seed, cap)
        _, phase = SC.continued_p(SC.statistic_callable(statistic, pos), r, seed=seed,
                                  cap=cap, statistic=statistic, positions=pos)
        assert phase.p_value == p_ref
        assert phase.capped is capped_ref
        assert phase.exceedances == g_ref
        if capped_ref:
            seen_capped += 1
            assert phase.state == state_ref
            assert np.array_equal(phase.returns, frame_ref[0])
            assert phase.observed == frame_ref[1]
            topped = SC.top_up(phase, to_cap=final)
            assert topped.p_value == G.top_up(f, state_ref, frame_ref, g_ref, cap, final)
        else:
            seen_stopped += 1
    assert seen_capped and seen_stopped


def test_a_topped_up_p_equals_the_look_run_straight_to_the_final_cap():
    """E2 / the amended C4: a resumed stream IS the uninterrupted one."""
    n_capped = 0
    for i in range(12):
        statistic = "direction" if i % 2 else "on_off_calibrated"
        r, pos = _look(6_000 + i, statistic, edge=(i % 3 == 0))
        stat = SC.statistic_callable(statistic, pos)
        _, short = SC.continued_p(stat, r, seed=900 + i, cap=1_100,
                                  statistic=statistic, positions=pos)
        _, straight = SC.continued_p(stat, r, seed=900 + i, cap=2_500,
                                     statistic=statistic, positions=pos)
        topped = SC.top_up(short, to_cap=2_500)
        assert topped.p_value == straight.p_value
        assert topped.capped is straight.capped
        n_capped += short.capped
    assert n_capped


def test_a_look_with_ten_exceedances_in_999_keeps_its_fixed_p():
    r, pos = _look(1, "on_off_calibrated", edge=False)
    stat = SC.statistic_callable("on_off_calibrated", pos)
    first, phase = SC.continued_p(stat, r, seed=3, cap=5_000,
                                  statistic="on_off_calibrated", positions=pos)
    if phase.exceedances >= SC.CONTINUATION_EXCEEDANCES and phase.draws == SC.CALIBRATION_DRAWS:
        assert phase.p_value == first.p_value and not phase.capped
        assert phase.state is None and phase.returns is None   # no snapshot kept
    else:   # pragma: no cover - the seed is fixed; this branch would mean the world changed
        pytest.fail("the fixed null look was expected to stop at 999")


def test_the_continuation_refuses_a_cap_below_the_first_draws_and_a_lost_snapshot():
    r, pos = _look(2, "direction", edge=True)
    stat = SC.statistic_callable("direction", pos)
    with pytest.raises(SC.ScreenRefused):
        SC.continued_p(stat, r, seed=1, cap=500, statistic="direction", positions=pos)
    _, phase = SC.continued_p(stat, r, seed=1, cap=1_000, statistic="direction",
                              positions=pos)
    if not phase.capped:   # pragma: no cover
        pytest.fail("the edge look was expected to run to its cap")
    import dataclasses
    lost = dataclasses.replace(phase, returns=None)
    with pytest.raises(SC.ScreenRefused):
        SC.top_up(lost, to_cap=3_000)
    assert SC.top_up(phase, to_cap=900) is phase   # a smaller target leaves it alone


def test_run_screen_with_a_phase_cap_changes_nothing_the_verdict_reads():
    rng = np.random.default_rng(5)
    r = rng.normal(0, 0.01, 700)
    px = 100 * np.exp(np.cumsum(r))
    d0 = date(2020, 1, 1)
    dated = [((d0 + timedelta(days=i)).isoformat(), float(p)) for i, p in enumerate(px)]

    def positions_of(rows):
        c = np.array([x for _, x in rows])
        ma = np.convolve(c, np.ones(20) / 20, mode="full")[: len(c)]
        return (c < ma * 0.99).astype(float)

    frame = SC.dev_frame(dated, positions_of, warmup=20)
    plain = SC.run_screen(instrument="X 1D", shape="stretch", trial_id="SCREEN-1",
                          frame=frame, seed=42)
    cont = SC.run_screen(instrument="X 1D", shape="stretch", trial_id="SCREEN-1",
                         frame=frame, seed=42, phase_cap=3_000)
    assert cont.calibration == plain.calibration
    assert cont.present is plain.present
    assert plain.phase is None and cont.phase is not None
    assert cont.result_summary().startswith(plain.result_summary())
    assert LL.p_from_summary(cont.result_summary()) == LL.p_from_summary(plain.result_summary())


# --------------------------------------------------------------------------
# The cap, and the phase end.
# --------------------------------------------------------------------------


def test_the_cap_is_sized_to_the_larger_forecast_with_headroom():
    assert LL.CONTINUATION_HEADROOM == 1.5
    assert LL.continuation_cap(100, 40) == LL.draws_needed(150)
    assert LL.continuation_cap(10, 40) == LL.draws_needed(60)
    assert LL.continuation_cap(0, 7) == LL.draws_needed(math.ceil(1.5 * 7))
    with pytest.raises(LL.LookLedgerMisuse):
        LL.continuation_cap(0, 0)


def test_close_phase_tops_up_capped_looks_and_counts_a_failed_top_up(tmp_path):
    import dataclasses
    from adaptive_apex.research import shape_hunt as SH

    plan = SH.PhasePlan(phase="P", as_of="2026-12-04", size_usd=1000.0, looks=(),
                        refusals=(), draws=0, compute_bound=False)
    results = []
    for i in range(20):
        r, pos = _look(7_000 + i, "on_off_calibrated", False, shift=1.0 if i == 0 else None)
        stat = SC.statistic_callable("on_off_calibrated", pos)
        first, phase = SC.continued_p(stat, r, seed=100 + i, cap=SC.CALIBRATION_DRAWS,
                                      statistic="on_off_calibrated", positions=pos)
        results.append(SH.LookResult(f"T{i}", "stretch", "value", "X", first.p_value,
                                     "s", phase_p=phase.p_value, phase=phase))
    plan = dataclasses.replace(plan, looks=tuple(range(20)))
    ctl = SH.close_phase(plan, results)
    assert "T0" in ctl.discoveries          # topped up from 999 to draws_needed(20)
    assert any("topped up" in n for n in ctl.notes)
    # the same phase with the edge's snapshot lost: counted, at its capped p, named
    lost = list(results)
    lost[0] = dataclasses.replace(lost[0], phase=dataclasses.replace(lost[0].phase, state=None))
    ctl2 = SH.close_phase(plan, lost)
    assert ctl2.m == 20 and "T0" not in ctl2.discoveries
    assert any("could not be topped up" in n and "T0" in n for n in ctl2.notes)


def test_run_phase_continuation_refuses_explicit_draws(tmp_path):
    from adaptive_apex.research import shape_hunt as SH
    plan = SH.PhasePlan(phase="P", as_of="2026-12-04", size_usd=1000.0, looks=(),
                        refusals=(), draws=999, compute_bound=False, cap=2_000)
    with pytest.raises(SH.HuntMisuse):
        SH.run_phase(plan, pool_path=tmp_path / "p.jsonl", date="2026-12-04",
                     phase_seed=1, frame_for=None, record_for=None, draws=199,
                     continuation=True)


def test_run_phase_with_continuation_end_to_end_on_the_registry(tmp_path):
    """The hunt's own path: registered looks, the 999-draw p recorded first in
    the pool, the phase p carried, and a plan sized short topped up at close."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    from adaptive_apex.research import shape_hunt as SH
    from adaptive_apex.research.edge_screen import ScreenRecord
    from adaptive_apex.research.trial_registry import read

    reg = build_default_registry()
    key = next((s.instrument_id, s.venue, s.account_class) for s in reg.schedules
               if s.instrument_id == "CHRW.US")
    cell = SH.HuntCell(key[0], key[1], key[2], "1D", "equity",
                       {"stretch": ("value", "dead_cat")}, share_price=100.0)
    plan = SH.plan_phase([cell], registry=reg, as_of=date(2026, 10, 7), size_usd=1000.0,
                         phase="P1", pro_rata_m=1)
    assert plan.m == 2 and plan.cap == max(SC.CALIBRATION_DRAWS, LL.continuation_cap(0, 1))
    rng = np.random.default_rng(1)
    px = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 900)))
    d0 = date(2020, 1, 1)
    dated = [((d0 + timedelta(days=i)).isoformat(), float(p)) for i, p in enumerate(px)]

    def frame_for(c, rule):
        def f(rows):
            c_ = np.array([x for _, x in rows])
            ma = np.convolve(c_, np.ones(20) / 20, mode="full")[: len(c_)]
            return (c_ < ma * (0.99 if rule == "value" else 0.97)).astype(float)
        return SC.dev_frame(dated, f, warmup=20)

    def record_for(lk):
        return ScreenRecord(instrument=lk.cell.label, position="hold below the mean",
                            window_bars=20, direction="positive", shape=lk.shape,
                            tier="known_unknown",
                            hypothesis="liquidity providers are paid to absorb the overshoot",
                            rule=lk.rule)

    pool = tmp_path / "pool.jsonl"
    res = SH.run_phase(plan, pool_path=pool, date="2026-10-07", phase_seed=11,
                       frame_for=frame_for, record_for=record_for, continuation=True)
    assert all(r.phase is not None and r.phase_p is not None for r in res)
    for r in res:
        assert r.phase.first == SC.CALIBRATION_DRAWS
        assert LL.p_from_summary(r.summary) == pytest.approx(r.p_value, abs=5e-5)
        assert "phase_p=" in r.summary
    assert len(read(pool)) == 2
    ctl = SH.close_phase(plan, res)
    assert ctl.m == 2
