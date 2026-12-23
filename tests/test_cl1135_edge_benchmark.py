"""F284 / CL-1135, R-CL1135-1 RULED (ledger addendum 1834, Hussain "yes"): a TIMING route is sized on its
exposure-matched intercept over its own instrument held, never above today's fraction; the HOLD route is sized
against cash as before. Research: research/R-CL1135-1-edge-against-zero.md (gates mc_cl1135_edge_benchmark*.py).

Plants (RED before the build): a drift-only timer that today's sizer SIZES; a timer with no benchmark; the budget and
the scale test reading the new status. Green twins: the same series on the HOLD route, unchanged field for field.
"""
from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.testing import evidence_sizing as ES
from adaptive_apex.testing.dynamic_envelope import EnvelopeMisuse


def _world(seed: int, *, mu: float, q: float, skill: float, n: int = 400):
    """r_t = x_t * b_t; x_t a persistent in/out chain at exposure q; `skill` = foresight of the bar's sign."""
    rng = random.Random(seed)
    b = [rng.gauss(mu, 0.02) for _ in range(n)]
    x, state = [], 1 if rng.random() < q else 0
    for bt in b:
        if state == 1 and rng.random() < 0.1 * (1 - q):
            state = 0
        elif state == 0 and rng.random() < 0.1 * q:
            state = 1
        xt = state
        if skill > 0 and xt == 0 and bt > 0 and rng.random() < skill:
            xt = 1
        elif skill > 0 and xt == 1 and bt < 0 and rng.random() < skill:
            xt = 0
        x.append(xt)
    return [xt * bt for xt, bt in zip(x, b)], b


def _drift_only():
    """A drift-only timer that TODAY's sizer sizes, whose exposure-matched intercept is not positive."""
    for seed in range(1, 400):
        r, b = _world(seed, mu=0.0015, q=0.5, skill=0.0)
        es = ES.evidence_sizing(r)
        xbar = es.n_informative / es.n
        if es.status == ES.SIZED and sum(r) / len(r) - xbar * sum(b) / len(b) <= 0:
            return r, b
    raise AssertionError("no drift-only world found")


def _skilled():
    for seed in range(1, 400):
        r, b = _world(seed, mu=0.0, q=0.5, skill=0.06)
        es = ES.evidence_sizing(r)
        xbar = es.n_informative / es.n
        if es.status == ES.SIZED and sum(r) / len(r) - xbar * sum(b) / len(b) > 0:
            return r, b
    raise AssertionError("no skilled world found")


# ------------------------------------------------------------------------------------------------ plants (RED)

def test_plant_drift_only_timer_is_not_sized_on_its_instruments_drift():
    r, b = _drift_only()
    assert ES.evidence_sizing(r).status == ES.SIZED                    # today: sized on the drift
    es = ES.evidence_sizing(r, benchmark_returns=b, timing_route=True)
    assert es.status == ES.NO_TIMING_EDGE
    assert es.sized_fraction == 0.0
    assert "NO TIMING EDGE" in es.basis and "exposure-matched" in es.basis


def test_plant_timing_route_without_a_benchmark_says_the_edge_is_unmeasured():
    r, _b = _drift_only()
    e0 = ES.evidence_sizing(r)
    es = ES.evidence_sizing(r, timing_route=True)
    assert es.status == e0.status and es.sized_fraction == e0.sized_fraction   # today's ruled sizing stands
    assert "timing edge UNMEASURED" in es.basis


def test_plant_budget_reads_no_timing_edge_as_zero():
    from adaptive_apex.testing.budget_estimator import estimate_budget
    r, b = _drift_only()
    est = estimate_budget(strategy_id="S-T", venue="ibkr", declared_side_cost_bps=5.0,
                          median_dollar_volume=1e12, capital_gbp=10_000.0, forward_returns=r,
                          current_drawdown=0.0, ruled_dd_limit=0.3, benchmark_returns=b, timing_route=True)
    assert est.sizing_fraction == 0.0 and est.recommended_gbp is None
    assert "NO TIMING EDGE" in est.basis


def test_plant_scale_test_refuses_a_timer_with_no_timing_edge():
    from adaptive_apex.testing.scheduler import pilot_eligibility_from_evidence
    r, b = _drift_only()
    ok, why = pilot_eligibility_from_evidence(
        ES.evidence_sizing(r, benchmark_returns=b, timing_route=True).as_record())
    assert not ok


# ------------------------------------------------------------------------------------------------ green twins

def test_twin_hold_route_is_unchanged_field_for_field():
    r, b = _drift_only()
    plain = ES.evidence_sizing(r).as_record()
    held = ES.evidence_sizing(r, benchmark_returns=b, timing_route=False).as_record()
    assert held == plain


def test_twin_no_benchmark_and_no_route_is_todays_record():
    r, _b = _drift_only()
    es = ES.evidence_sizing(r)
    assert es.status == ES.SIZED and "R-CL1135-1" not in es.basis


def test_skilled_timer_is_sized_on_its_intercept_never_above_today():
    r, b = _skilled()
    e0 = ES.evidence_sizing(r)
    es = ES.evidence_sizing(r, benchmark_returns=b, timing_route=True)
    assert es.status == ES.SIZED
    xbar = e0.n_informative / e0.n
    ax = sum(r) / len(r) - xbar * sum(b) / len(b)
    want = min(e0.sized_fraction,
               min(1.0, ES.KELLY_FRACTION * e0.shrink * min(ax / xbar / e0.variance, ES.FULL_KELLY_CAP)))
    assert math.isclose(es.sized_fraction, want, rel_tol=1e-12)
    assert es.sized_fraction <= e0.sized_fraction
    assert f"exposure-matched intercept {ax:.6f}" in es.basis


def test_a_timer_that_sat_out_a_fall_is_capped_at_todays_fraction():
    rng = random.Random(7)
    b = [rng.gauss(-0.002, 0.02) for _ in range(400)]
    x = [1 if i % 3 == 0 else 0 for i in range(400)]
    r = [xt * bt + (0.004 if xt else 0.0) for xt, bt in zip(x, b)]
    e0 = ES.evidence_sizing(r)
    es = ES.evidence_sizing(r, benchmark_returns=b, timing_route=True)
    assert e0.status == ES.SIZED and es.status == ES.SIZED
    assert es.sized_fraction == e0.sized_fraction                   # the intercept exceeds the mean: capped


def test_a_benchmark_of_another_length_is_refused():
    r, b = _drift_only()
    with pytest.raises(EnvelopeMisuse):
        ES.evidence_sizing(r, benchmark_returns=b[:-1], timing_route=True)


def test_benchmark_over_bars_reads_each_step_and_refuses_a_gap():
    dates = ["2026-01-01", "2026-01-02", "2026-01-05"]
    closes = {"A": {"2026-01-01": 100.0, "2026-01-02": 110.0, "2026-01-05": 99.0},
              "B": {"2026-01-01": 10.0, "2026-01-02": 10.0, "2026-01-05": 11.0}}
    got = ES.benchmark_over_bars(dates, closes)
    assert got == pytest.approx([(0.10 + 0.0) / 2, (-0.10 + 0.10) / 2])
    closes["B"].pop("2026-01-02")
    assert ES.benchmark_over_bars(dates, closes) is None


def _runner_comment_above_timing(text: str) -> str:
    """The F284 comment block directly above `_timing = ...` in `_budget_for`, joined into one line."""
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.strip().startswith("_timing = "))
    block = []
    while i > 0 and lines[i - 1].strip().startswith("#"):
        i -= 1
        block.insert(0, lines[i].strip().lstrip("#").strip())
    return " ".join(block)


def test_cl1554_runner_comment_says_a_benchmark_hole_keeps_the_cash_sized_record():
    """CL-1554 (2026-12-23, session A7): the runner said a benchmark hole is one "which `evidence_sizing` sizes
    zero on a timing route"; the owner (`_against_the_hold`, addendum 1844) keeps the record sized against cash.
    The twin is `test_plant_timing_route_without_a_benchmark_says_the_edge_is_unmeasured` (the behaviour)."""
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    said = _runner_comment_above_timing(src)
    assert "sizes zero on a timing route" not in said
    assert "sized against cash" in said and "timing edge UNMEASURED" in said
