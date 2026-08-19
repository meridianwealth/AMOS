"""§18's power bar on the promotion path. **It refuses; it does not record.**

S023 makes the gap concrete: its non-promotion rested on KC4/KC5 being
unevaluable — an ACCIDENT of two missing formulas. Had they existed and S023
passed, it would have been promoted on eight closed trades. Under §18 it could
not have been.
"""
from __future__ import annotations

import inspect
import math
import re
from statistics import NormalDist

import pytest

from adaptive_apex.research.detectability import (
    POWER_BAR,
    T_CRIT_ONE_SIDED_95,
    minimum_detectable_sharpe_at_power,
    power_scaling_factor,
)
from adaptive_apex.runtime import power_gate
from adaptive_apex.runtime.power_gate import Claim, assess, assess_active_strategy


# ───────────────────────── the fixed cross-check


def test_the_scaling_reproduces_fix4s_own_published_155_trades():
    """**A FIXED CROSS-CHECK, not a self-consistent one.**

    FIX4 publishes *155 trades for 80% power at per-trade Sharpe 0.20*. That
    figure was written before this module existed; if the scaling drifted, it
    moves.
    """
    z_alpha = T_CRIT_ONE_SIDED_95
    z_beta = NormalDist().inv_cdf(POWER_BAR)
    n = ((z_alpha + z_beta) / 0.20) ** 2
    assert round(n) == 155, n

    # And the module's own inverse agrees at that n.
    assert minimum_detectable_sharpe_at_power(155, hypotheses=1) == \
        pytest.approx(0.20, abs=0.001)


def test_s_min_alone_marks_the_62_percent_line_not_the_80_percent_one():
    """`s_min` is `t_crit / sqrt(n)` — the effect exactly AT the critical
    value — so a true edge of that size is detected barely more often than a
    coin toss. Invariant in `n`, which is why one constant rescales it."""
    power_of_s_min = 1 - NormalDist().cdf(
        T_CRIT_ONE_SIDED_95 - NormalDist().inv_cdf(0.975))
    assert round(power_of_s_min, 3) == 0.624

    assert round(power_scaling_factor(), 4) == 1.2687
    assert POWER_BAR == 0.80


def test_the_scaling_is_free_of_n():
    """One constant serves every sample size — asserted over a range, because
    a single point could be satisfied by a coincidence."""
    from adaptive_apex.research.detectability import minimum_detectable_sharpe
    from adaptive_apex.research.detectability import two_sided_bonferroni_t

    for n in (8, 55, 155, 900):
        base = minimum_detectable_sharpe(n, 1.0, two_sided_bonferroni_t(1))
        scaled = minimum_detectable_sharpe_at_power(n, hypotheses=1)
        assert scaled / base == pytest.approx(power_scaling_factor())


# ───────────────────────── the gate consults; it does not recompute


def test_the_gate_imports_the_research_module_and_contains_no_s_min_arithmetic():
    """**R-002.** The CALCULATION stays research-side under
    `runtime/universe.py:4-8`; consulting it is not relocating it, and a
    second copy would be the defect."""
    source = inspect.getsource(power_gate)

    assert "from adaptive_apex.research.detectability import" in source
    assert "minimum_detectable_sharpe_at_power" in source

    body = source.split('"""', 2)[-1]        # past the module docstring
    for token in ("sqrt", "inv_cdf", "NormalDist", "** 0.5", "1.2687",
                  "0.8416"):
        assert token not in body, (
            f"{token!r} appears in the runtime gate — the arithmetic has been "
            "copied rather than consulted")


# ───────────────────────── it refuses, and the refusals fire


def test_a_claim_with_no_power_figure_is_refused_exactly_as_a_failing_one_is():
    """**The half that matters most.** An unstated edge is the null that
    PERMITS a claim if unguarded — absent classification, everything carries
    confirmatory weight by omission."""
    absent = assess(Claim.PROMOTION, events=255, claimed_edge=None)
    failing = assess(Claim.PROMOTION, events=255, claimed_edge=0.01)

    assert absent.permitted is False
    assert failing.permitted is False
    assert "no claimed edge is declared" in absent.reason
    assert "not a modest one" in absent.reason


def test_the_gate_refuses_an_underpowered_RETIREMENT_not_only_a_promotion():
    """**Ruling 6.** A test that could not have detected an edge, finding
    nothing, tells you nothing — 'it failed' and 'we could not tell' look
    identical, and only one is evidence. Four of five ledger entries are
    kills, so this side bites more often."""
    verdict = assess(Claim.RETIREMENT, events=255, claimed_edge=0.05)

    assert verdict.permitted is False
    assert verdict.claim is Claim.RETIREMENT
    assert "not evidence of absence" in verdict.reason
    assert "could not tell" in verdict.reason


def test_trend_breakout_v1s_own_null_is_the_shape_this_refuses():
    """255 entries, and the estate treated the null as settled. At k=1 the
    0.80-power floor over 255 events is far above a small realised edge."""
    floor = minimum_detectable_sharpe_at_power(255, hypotheses=1)
    assert floor > 0.15, floor
    assert assess(Claim.RETIREMENT, events=255,
                  claimed_edge=0.05).permitted is False


def test_a_well_powered_claim_is_permitted():
    """Otherwise the gate refuses everything and proves nothing about its own
    discrimination."""
    permitted = assess(Claim.PROMOTION, events=400, claimed_edge=0.40)
    assert permitted.permitted is True
    assert bool(permitted) is True
    assert "PERMITTED" in permitted.reason


def test_a_run_with_no_events_is_refused_whatever_is_claimed():
    verdict = assess(Claim.PROMOTION, events=0, claimed_edge=10.0)
    assert verdict.permitted is False
    assert "observed nothing" in verdict.reason


def test_the_gate_is_direction_blind_on_the_claimed_edge():
    """Two-sided: a negative claimed edge of the same magnitude is judged the
    same way, which is what lets it see the bad direction."""
    up = assess(Claim.PROMOTION, events=400, claimed_edge=0.40)
    down = assess(Claim.PROMOTION, events=400, claimed_edge=-0.40)
    assert up.permitted == down.permitted is True


# ───────────────────────── each refusal fires on a constructed case


def test_every_refusal_fires_and_the_permitted_case_does_not():
    """**THE CONTROL.** The estate has found four tests that passed because
    they measured a uniform or empty collection, so each case is constructed
    and the discriminating case is required to pass."""
    refusals = (
        assess(Claim.PROMOTION, events=8, claimed_edge=0.30, hypotheses=45),
        assess(Claim.PROMOTION, events=255, claimed_edge=None),
        assess(Claim.RETIREMENT, events=255, claimed_edge=0.05),
        assess(Claim.PROMOTION, events=0, claimed_edge=1.0),
    )
    assert [r.permitted for r in refusals] == [False, False, False, False]
    assert len({r.reason for r in refusals}) == 4, (
        "two refusals share a message — a reader cannot tell which fired")

    assert assess(Claim.PROMOTION, events=400,
                  claimed_edge=0.40).permitted is True


def test_the_floor_moves_with_events_and_with_k():
    """A gate returning a constant would pass every test above."""
    floors = [minimum_detectable_sharpe_at_power(n) for n in (8, 55, 155, 900)]
    assert all(a > b for a, b in zip(floors, floors[1:])), floors

    assert minimum_detectable_sharpe_at_power(200, hypotheses=45) > \
        minimum_detectable_sharpe_at_power(200, hypotheses=1)


# ───────────────────────── what it refuses today, unsoftened


def test_s023_at_eight_trades_needs_an_implausible_edge():
    """Reported, not tuned around. Above 1.15 at k=45 — several times FIX4's
    most generous column."""
    floor = minimum_detectable_sharpe_at_power(8, hypotheses=45)
    assert floor > 1.15, floor
    assert assess(Claim.PROMOTION, events=8, claimed_edge=0.30,
                  hypotheses=45).permitted is False


def test_no_registered_strategy_declares_a_claimed_edge_so_all_are_refused():
    """**NO GRANDFATHERING** — including `strategy.active`'s incumbent. An
    exemption for the incumbent exempts precisely the thing least examined."""
    from adaptive_apex.alpha.registry import _STRATEGY_REGISTRY

    for name, cls in _STRATEGY_REGISTRY.items():
        declared = getattr(cls, "claimed_edge", None)
        assert declared is None, (
            f"{name} now declares an edge — the gate's input has arrived and "
            "this test should be re-scoped deliberately")
        assert assess_active_strategy(events=255,
                                      claimed_edge=declared).permitted is False


def test_the_gate_ships_active_with_no_off_switch():
    """A gate that ships switched off tends to stay switched off. Nothing is
    trading — #54 caps every order — so refusing costs nothing today."""
    # The API surface, not the prose. The docstring SAYS there is no enabled
    # flag and no bypass argument — scanning text for those words would fail
    # on the very sentence that states the guarantee.
    params = inspect.signature(assess).parameters
    assert set(params) == {"claim", "events", "claimed_edge", "hypotheses",
                           "power"}, params

    public = {n for n in dir(power_gate) if not n.startswith("_")}
    for switch in ("enabled", "ENABLED", "bypass", "BYPASS", "skip", "SKIP",
                   "disable", "DISABLE"):
        assert not any(switch in name for name in public), switch

    # And no call path returns a permit without comparing anything.
    assert assess(Claim.PROMOTION, events=8, claimed_edge=None,
                  hypotheses=45).permitted is False


def test_no_deflation_function_was_built_here():
    """`kill_criteria.py:128-133`'s refusal stands and is correct: no method
    is pre-registered, and Bonferroni, a deflated Sharpe and a raised KC1
    multiple give different verdicts on the same margin."""
    from adaptive_apex.strategy_testing.kill_criteria import KC4_MISSING

    assert "no deflation method is pre-registered" in KC4_MISSING
    source = inspect.getsource(power_gate)
    assert "def deflate" not in source
    assert not re.search(r"\bdeflat(e|ed)\s*\(", source)


def test_the_gate_is_not_wired_into_the_decision_path():
    """It sits on the PROMOTION path. Wiring it into `process_market_event`
    is what would move a scored verdict, and this act's own stop condition
    forbids that — see the report."""
    from adaptive_apex.runtime import pipeline as pipeline_module

    assert "power_gate" not in inspect.getsource(pipeline_module)
