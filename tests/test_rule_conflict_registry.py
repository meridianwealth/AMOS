"""Rule conflicts: detection, precedence, and the check that lands inert.

Family G3-2 (Milestone 14, 2026-08-13). A conflict is two config-derived rules
resolving one situation two ways. G3-2's own expected behaviour names the
failure to avoid: *"silently applying whichever rule was evaluated last makes
the outcome depend on iteration order"*.

WHAT THIS FILE IS REALLY FOR
----------------------------
`test_the_cost_conflict_is_real_code_and_would_fire_on_a_june_decision` is the
one that matters. `cost_scalar_vs_registry` is registered INACTIVE, and
"inactive" is exactly the word a stub hides behind. This file runs the check
directly against the real registry and the real config scalar, on a real date,
and shows it detects a real disagreement — so the decision to leave it inert is
visibly a build decision about risk, not an unfinished implementation.
"""

from datetime import date

import pytest

from adaptive_apex.config import load_yaml
from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.runtime.config_resolution import (
    Precedence,
    RuleConflict,
    RuleConflictRegistry,
    build_default_conflict_registry,
    cost_scalar_vs_registry,
    resolve_identity,
    strategy_active_not_available,
)


@pytest.fixture
def real_identity():
    return resolve_identity(load_yaml("config/system.yaml"), computed_at="T0")


# ═══════════════════════════════════════════ the check that runs in the pipeline

def test_the_live_config_has_no_conflict(real_identity):
    """The state the suite runs in. Asserted rather than assumed: if this ever
    stops being true, every decision starts refusing and the cause should be
    named here rather than found in a wall of failures."""
    registry = build_default_conflict_registry()
    assert registry.detect(real_identity) == ()


def test_an_active_strategy_outside_the_available_list_is_a_conflict():
    """One rule selects a strategy, the other forbids it.

    Nothing reconciled these before: `pipeline.py` passes `active` straight to
    `get_strategy_class` with no membership test, which makes `available`
    decorative.
    """
    identity = resolve_identity(
        {"strategy": {"active": "ema_regime_v3",
                      "available": ["trend_breakout_v1"]}},
        computed_at="T0")
    conflict = strategy_active_not_available(identity, {})
    assert conflict is not None
    assert conflict.name == "strategy_active_not_available"
    assert "ema_regime_v3" in conflict.detail


def test_an_active_strategy_inside_the_available_list_is_not_a_conflict():
    identity = resolve_identity(
        {"strategy": {"active": "trend_breakout_v1",
                      "available": ["trend_breakout_v1", "ema_regime_v3"]}},
        computed_at="T0")
    assert strategy_active_not_available(identity, {}) is None


# ═════════════════════════════════════════════════ precedence, and its absence

def test_a_conflict_with_no_registered_precedence_is_unresolved():
    registry = build_default_conflict_registry()
    conflict = RuleConflict("strategy_active_not_available", "detail")
    assert registry.unresolved((conflict,)) == (conflict,)


def test_a_registered_precedence_resolves_it():
    registry = build_default_conflict_registry()
    registry.register_precedence(Precedence(
        conflict_name="strategy_active_not_available",
        winner="strategy.available",
        registered_by="test",
        basis="fixture"))
    conflict = RuleConflict("strategy_active_not_available", "detail")
    assert registry.unresolved((conflict,)) == ()


def test_this_build_registers_no_precedence_for_anything():
    """Choosing which side of a conflict wins is a governance act under the
    standing rule. Detection landed; the choice did not."""
    registry = build_default_conflict_registry()
    for name in registry.active_checks + registry.inactive_checks:
        assert registry.precedence_for(name) is None


def test_a_precedence_for_an_unknown_conflict_is_refused():
    """A precedence for a conflict nobody detects resolves nothing, and would
    read afterwards as though something were covered."""
    registry = build_default_conflict_registry()
    with pytest.raises(ValueError):
        registry.register_precedence(Precedence(
            conflict_name="no_such_conflict", winner="x",
            registered_by="test", basis="fixture"))


# ══════════════════════════════════ the inactive check — real, and load-bearing

def test_the_cost_conflict_is_registered_but_not_active():
    registry = build_default_conflict_registry()
    assert "cost_scalar_vs_registry" in registry.inactive_checks
    assert "cost_scalar_vs_registry" not in registry.active_checks


def test_the_cost_conflict_is_real_code_and_would_fire_on_a_june_decision(
        real_identity):
    """THE REASON IT IS INACTIVE, demonstrated rather than asserted.

    `config/system.yaml:136` carries 160.0, which matches Kraken's CURRENT
    schedule (80 bps/side taker from 2026-07-31). It does not match the
    superseded one (40 bps/side to 2026-07-31 — 80 round trip), which is the
    undated scalar's known structural limitation, already pinned by
    `test_cost_registry_pipeline_integration.py`.

    So an ACTIVE check would refuse every decision dated before 2026-07-31 —
    including the harness's own 2026-06-15 market event, which is most of the
    scenario suite. Whether Apex should refuse to trade on a date where its
    two cost sources disagree is a decision about money, not a build step.

    Figures verified against the real registry on 2026-08-13: June round trip
    80.0 bps, August 160.0 bps.
    """
    context = {
        "as_of": date(2026, 6, 15),
        "cost_registry": build_default_registry(),
        "instrument_id": "BTC-USD",
        "venue_id": "kraken",
        "account_class": "retail_spot",
        "size_usd": 1000.0,
    }
    conflict = cost_scalar_vs_registry(real_identity, context)
    assert conflict is not None
    assert conflict.name == "cost_scalar_vs_registry"
    assert "160.0" in conflict.detail and "80.0" in conflict.detail


def test_the_cost_conflict_does_not_fire_where_the_two_sources_agree(
        real_identity):
    """August: the scalar and the registry say the same thing, so there is no
    disagreement to report. A check that fired here would be noise."""
    context = {
        "as_of": date(2026, 8, 13),
        "cost_registry": build_default_registry(),
        "instrument_id": "BTC-USD",
        "venue_id": "kraken",
        "account_class": "retail_spot",
        "size_usd": 1000.0,
    }
    assert cost_scalar_vs_registry(real_identity, context) is None


def test_the_cost_conflict_declines_to_guess_without_a_date(real_identity):
    """Returns None rather than inventing an `as_of`. A check comparing the
    scalar against a date nobody chose would be manufacturing its own verdict.
    """
    assert cost_scalar_vs_registry(real_identity, {}) is None
    assert cost_scalar_vs_registry(
        real_identity, {"as_of": date(2026, 6, 15)}) is None


def test_an_absent_schedule_is_not_reported_as_a_disagreement(real_identity):
    """`CostScheduleAbsent` is the registry's deliberate fail-closed answer and
    belongs to the cost model. Reinterpreting it here as a conflict would put
    a second opinion on top of a control that already works."""
    context = {
        "as_of": date(2020, 1, 1),          # before any registered schedule
        "cost_registry": build_default_registry(),
        "instrument_id": "BTC-USD",
        "venue_id": "kraken",
        "account_class": "retail_spot",
        "size_usd": 1000.0,
    }
    assert cost_scalar_vs_registry(real_identity, context) is None


# ══════════════════════════════════════════════════════════ registry mechanics

def test_an_inactive_check_does_not_run_but_is_reachable():
    """Reachable so it can be tested. A check nobody can call is a check
    nobody can prove works."""
    registry = build_default_conflict_registry()
    assert callable(registry.check("cost_scalar_vs_registry"))


def test_registering_the_same_check_twice_is_refused():
    registry = RuleConflictRegistry()
    registry.register_check("x", lambda i, c: None)
    with pytest.raises(ValueError):
        registry.register_check("x", lambda i, c: None)


def test_detect_runs_only_active_checks():
    registry = RuleConflictRegistry()
    registry.register_check(
        "on", lambda i, c: RuleConflict("on", "fired"), active=True)
    registry.register_check(
        "off", lambda i, c: RuleConflict("off", "fired"), active=False)
    found = registry.detect(resolve_identity({}, computed_at="T0"))
    assert [c.name for c in found] == ["on"]
