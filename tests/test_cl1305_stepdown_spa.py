"""CL-1305 (F301): the step-down SPA (Romano-Wolf StepM under Hansen's consistent recentring), recorded
on the cross-rule door's verdict and deciding nothing. Research: research/R-CL1305-stepdown-and-eb.md."""
from __future__ import annotations

import random

import pytest

from adaptive_apex.research import cross_rule_door as XR
from adaptive_apex.research import hansen_spa as HS

T = 300
B = 300


def _world(seed, means, rho=0.5, sigma=0.01):
    rng = random.Random(seed)
    out = {k: [] for k in means}
    for _ in range(T):
        f = rng.gauss(0, 1)
        for k, mu in means.items():
            out[k].append(mu + sigma * (rho ** 0.5 * f + (1 - rho) ** 0.5 * rng.gauss(0, 1)))
    return out


def _masked():
    # A is strong, B real but weaker, six nulls: B sits under A's maximum at step 1
    means = {"A": 0.004, "B": 0.0018}
    means.update({f"n{i}": 0.0 for i in range(6)})
    return _world(1305, means)


def _null():
    # demeaned: no model has an edge in-sample, so no step may reject (a raw null draw rejects
    # by chance at the FWE rate, which is the gate's measurement, not a unit test's)
    w = _world(1306, {f"n{i}": 0.0 for i in range(8)})
    return {k: [x - sum(v) / len(v) for x in v] for k, v in w.items()}


def _stepdown(series):
    return HS.spa_stepdown_test(models=series, block_length=5.0, resamples=B, seed=7)


def test_plant_masked_second_edge_stepdown_rejects_both():
    """RED plant on HEAD (no step-down exists): with a strong and a weaker real rule in one pool,
    the step-down identifies BOTH at 0.05, and B's step-down p is below its single-step p."""
    s = _masked()
    res = _stepdown(s)
    rej = HS.stepdown_rejections(res, alpha=0.05)
    assert "A" in rej and "B" in rej
    assert not any(k.startswith("n") for k in rej)
    assert res.p_stepdown["B"] <= res.p_single["B"]


def test_twin_null_pool_stepdown_rejects_nothing():
    """GREEN twin, same path: an all-null pool, nothing rejected at 0.05."""
    res = _stepdown(_null())
    assert HS.stepdown_rejections(res, alpha=0.05) == ()


def test_stepdown_never_above_single_step_and_step1_is_global():
    s = _masked()
    res = _stepdown(s)
    for k in s:
        assert res.p_stepdown[k] <= res.p_single[k] + 1e-12
    first = res.order[0]
    cand = HS.spa_candidate_test(candidate="B", candidate_returns=s["B"],
                                 pool_returns={k: v for k, v in s.items() if k != "B"},
                                 block_length=5.0, resamples=B, seed=7)
    assert res.p_stepdown[first] == pytest.approx(cand.p_global)
    assert res.p_single["B"] == pytest.approx(cand.p_candidate)


def test_adjusted_p_is_monotone_in_the_step_order():
    res = _stepdown(_masked())
    ps = [res.p_stepdown[k] for k in res.order]
    assert ps == sorted(ps)


def test_alpha_is_required_and_checked():
    res = _stepdown(_null())
    with pytest.raises(HS.SPAMisuse):
        HS.stepdown_rejections(res, alpha=1.5)


def test_door_carries_no_stepdown_while_its_gate_is_red():
    """The registered gate (scripts/mc_cl1305_stepdown.py, prereg d8f43153) went RED on two green
    criteria, so by the pre-registration the door records no step-down: its verdict is the single
    step's, unchanged. A variant that passes its own gate retires this test deliberately."""
    s = _masked()
    grid = {"g1": s["n0"], "g2": s["n1"]}
    pool = XR.RulePool(series={"A": s["A"], "n2": s["n2"], "n3": s["n3"]})
    v = XR.evaluate(candidate="B", candidate_dev=s["B"], own_grid_dev=grid, rules=pool,
                    alpha=0.05, block_length=5.0, resamples=B, seed=7)
    assert "stepdown" not in v.extra and "stepdown" not in v.as_record()
    assert HS.STEPDOWN_GATE_STATE == "RED"
    assert v.state == (XR.PASSED if v.p_candidate <= v.level else XR.FAILED)
