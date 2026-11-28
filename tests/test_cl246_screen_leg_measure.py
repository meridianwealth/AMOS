"""CL-246 (F76): the measurement addendum 1006 rules must exist before R2's screen leg is decided.

Addendum 1006 (Hussain, 2026-10-30, "yes"): a pre-registered Monte Carlo over planted families,
read per threshold, marking point and world difficulty; both bars are Hussain's, set after he
reads it; "no threshold is adopted by the measurement". Before this build no such measurement
existed, so the ruling had nothing to read (`scripts/mc_f13_breadth.py` I1 measures independent
p-vectors only, at no marking point, with no SPA leg).

PLANT (RED on b3ba5815): the gate `scripts/mc_cl246_screen_leg.py` and its pieces.
TWIN (GREEN before and after): the ruled reading is untouched — the measurement adopted nothing.
Hermetic: no test here reads a live store; the estate's inputs are planted.
"""

from __future__ import annotations

import math

import numpy as np

from adaptive_apex.research import breadth_admission as ba
from adaptive_apex.research import look_ledger as LL

INP = {"looks_per_week": 12, "universe": 30, "edge_z": [2.0, 3.0], "cell_rho": 0.1,
       "arrival_per_week": 2.0, "budget_day": 700, "base_pool": 5, "instrument_share": 0.5,
       "families_hunted": 20}


def _gate():
    from scripts import mc_cl246_screen_leg as g
    g.PLANT = None
    return g


def test_twin_the_ruled_screen_leg_is_unchanged_by_the_measurement():
    assert ba.SCREEN_LEVEL == 0.05
    one = [LL.Look(trial_id="a", p_value=0.04), LL.Look(trial_id="b", p_value=0.9)]
    assert ba.screen_leg(one, family="x").state == "PASSED"
    none = [LL.Look(trial_id="a", p_value=None)]
    assert ba.screen_leg(none, family="x").state == "UNMEASURED"


def test_plant_the_vectorised_bhy_is_the_shipped_control():
    g = _gate()
    rng = np.random.default_rng(5)
    for i in range(60):
        m = int(rng.integers(1, 120))
        p = np.clip(rng.uniform(size=m) ** float(rng.choice([1, 4, 10])), 1e-12, 1)
        mine = bool(g.fdr_pass(np.sort(p)[None, :], LL.PHASE_FDR_LEVEL, True)[0])
        looks = [LL.Look(trial_id=f"t{j}", p_value=float(v)) for j, v in enumerate(p)]
        assert mine == bool(LL.phase_end_control(looks, phase=f"x{i}").discoveries), i


def test_plant_null_looks_are_unit_normal_at_the_cell_correlation():
    g = _gate()
    z = g.family_z(np.random.default_rng(3), 3000, INP, 0.1, 0.0, 1.0)[:, :30]
    assert abs(float(z.var()) - 1.0) < 0.05
    assert abs(float((g.p_of(z) <= 0.05).mean()) - 0.05) < 0.01


def test_plant_reasks_follow_the_universe_and_barely_move():
    g = _gate()
    z = g.family_z(np.random.default_rng(4), 50, INP, 0.0, 0.0, 1.0)
    assert z.shape == (50, 12 * g.HORIZON_WEEKS)
    corr = np.corrcoef(z[:, :30].ravel(), z[:, 30:60].ravel())[0, 1]
    assert corr > 0.99, "a re-ask 21 bars on reuses nearly all of its window"


def test_plant_marking_schemes_nest_as_preregistered():
    """resit@8 admits whatever single@4 admits, and weekly whatever resit@8 admits: each
    later reading sees a superset of the looks and more sittings."""
    g = _gate()
    rng = np.random.default_rng(6)
    p = g.p_of(g.family_z(rng, 400, INP, 0.1, 0.0, 1.0))
    out = g.admitted_week(p, g.readings())
    for name, by in out.items():
        a, r, w = by["single@4"] >= 0, by["resit@8"] >= 0, by["weekly"] >= 0
        assert not (a & ~r).any() and not (r & ~w).any(), name
    lit = out["literal@0.05"]
    assert (lit["weekly"] >= 0).mean() > (lit["single@4"] >= 0).mean()


def test_plant_the_table_reports_every_reading_and_scheme_and_adopts_none():
    g = _gate()
    wide = dict(INP, universe=120)          # 1 - 0.95^120 > 0.99 at independence
    worlds = g.run_worlds(8, wide, n_fam=60)
    spa = {"curves": {"rho0.0_as_passed": {k: 0.5 - 0.01 * k for k in g.SPA_FAKES},
                      "rho0.0_zero": {0: 0.0}}}
    tab = g.table(worlds, wide, spa)
    names = [n for n, _k, _l in g.readings()]
    assert set(tab) == {f"{n}|{s}" for n in names for s in g.SCHEMES}
    row = tab["literal@0.05|weekly"]
    assert row["fake_rate"] > 0.9, "the ruled reading admits nearly every null at estate scale"
    assert {"fake_rate", "fakes_per_quarter_per_null_share", "cells_displaced_per_fake_arrival",
            "expected_fakes_per_pool", "spa_rho0.0_as_passed"} <= set(row)
    assert all(k.startswith("missed_f") for k in row if k.startswith("missed_"))
    assert not any("adopt" in k or "bar" == k for k in row)


def test_plant_the_preregistration_is_fixed_in_the_script():
    g = _gate()
    for word in ("single@4", "resit@8", "weekly", "NO THRESHOLD IS ADOPTED", "Materiality",
                 "20261113", "20261114"):
        assert word in g.PREREG, word
    assert math.isclose(g.REASK_E, 21 / 3300)
