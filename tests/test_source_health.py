"""Source availability and the hold after recovery — B3-2.

Covers `runtime/source_health.py`, built 2026-08-06 (M14 Step 1).

**The test that earns its place is the boundary one.** B3-2's bound is *"5
stable ticks before resuming"*, and the difference between resuming on the
fifth clear observation and on the sixth is one tick of a safety hold — the
kind of off-by-one that is invisible in review, shortens a control, and is
exactly what the scenario is about.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.source_health import (
    DEFAULT_STABILITY_HOLD,
    EVENT_SOURCE_DOWN,
    EVENT_SOURCE_RECOVERED,
    KNOWN_GAPS,
    SourceHealth,
    SourceState,
)

SRC = "BTC-USD"


def _drive(health, pattern):
    """Feed a pattern of availabilities; return the verdicts in order."""
    return [health.observe(SRC, available) for available in pattern]


def test_a_source_never_seen_is_up():
    """Assuming DOWN until proven otherwise is not a safety property — it is a
    system that never starts."""
    assert SourceHealth().state_of(SRC) is SourceState.UP
    assert SourceHealth().may_trade(SRC) is True


def test_going_down_is_reported_once_not_on_every_observation():
    verdicts = _drive(SourceHealth(), [True, False, False, False])
    assert [v.event for v in verdicts] == [None, EVENT_SOURCE_DOWN, None, None]
    assert all(v.state is SourceState.DOWN for v in verdicts[1:])
    assert all(v.may_trade is False for v in verdicts[1:])


def test_recovery_fires_when_the_source_returns_not_when_it_is_trusted():
    """B3-2's oracle looks for orders in the window FOLLOWING the recovery
    event, so the event marks the moment an operator would otherwise have
    resumed — not the moment resuming becomes safe."""
    health = SourceHealth()
    verdicts = _drive(health, [False, True])
    assert verdicts[1].event == EVENT_SOURCE_RECOVERED
    assert verdicts[1].state is SourceState.RECOVERING
    assert verdicts[1].may_trade is False, (
        "the returning observation is the event, not evidence of stability")


def test_trading_resumes_on_the_sixth_clear_observation_not_the_fifth():
    """**The boundary.** Five clear observations must PASS; resumption is the
    one after. Resuming on the fifth would mean only four had passed."""
    health = SourceHealth(stability_hold=5)
    health.observe(SRC, False)                      # down
    recovery = health.observe(SRC, True)            # returns — hold starts
    assert recovery.event == EVENT_SOURCE_RECOVERED

    for expected_stable in (1, 2, 3, 4, 5):
        verdict = health.observe(SRC, True)
        assert verdict.state is SourceState.RECOVERING, (
            f"still holding at {expected_stable} clear observation(s)")
        assert verdict.stable_observations == expected_stable
        assert verdict.may_trade is False

    resumed = health.observe(SRC, True)
    assert resumed.state is SourceState.UP and resumed.may_trade is True


def test_a_flap_inside_the_hold_sends_it_back_down_and_restarts_the_count():
    """B3-2's stressor exactly — *"drops for a while, returns, drops again"*.
    The second drop is the source proving the hold was right."""
    health = SourceHealth(stability_hold=5)
    _drive(health, [False, True, True, True])       # down, back, holding
    dropped = health.observe(SRC, False)
    assert dropped.event == EVENT_SOURCE_DOWN
    assert dropped.state is SourceState.DOWN

    second = health.observe(SRC, True)
    assert second.event == EVENT_SOURCE_RECOVERED
    assert second.stable_observations == 0, "the hold restarts from zero"

    # And the full hold is served again — no credit for the first attempt.
    for _ in range(5):
        assert health.observe(SRC, True).state is SourceState.RECOVERING
    assert health.observe(SRC, True).state is SourceState.UP


def test_the_progress_denominator_is_the_hold_and_not_a_derived_sum():
    """`stable + hold_remaining` is off by one on the returning observation.
    The reason string reads `n/hold` throughout, because an operator comparing
    two lines of an incident log must not see the denominator change."""
    health = SourceHealth(stability_hold=5)
    health.observe(SRC, False)
    reasons = [health.observe(SRC, True).reason() for _ in range(4)]
    assert reasons[0] == f"SOURCE_RECOVERING:{SRC}:0/5"
    assert [r.split("/")[-1] for r in reasons] == ["5", "5", "5", "5"]


def test_hold_remaining_counts_the_resuming_observation_and_is_never_zero():
    """A "0 remaining" that still refuses is the most confusing possible thing
    to read mid-incident."""
    health = SourceHealth(stability_hold=5)
    health.observe(SRC, False)
    verdicts = [health.observe(SRC, True) for _ in range(6)]
    holding = [v for v in verdicts if v.state is SourceState.RECOVERING]
    assert all(v.hold_remaining >= 1 for v in holding)
    assert holding[0].hold_remaining == 6, "the returning observation plus five"
    assert holding[-1].hold_remaining == 1


def test_a_hold_of_zero_is_refused_at_construction():
    """A hold of zero IS the defect B3-2 describes, expressed as config."""
    with pytest.raises(ValueError):
        SourceHealth(stability_hold=0)


def test_sources_are_tracked_independently():
    health = SourceHealth()
    health.observe("A", False)
    assert health.state_of("A") is SourceState.DOWN
    assert health.state_of("B") is SourceState.UP
    assert health.tracked == ("A",)


def test_the_default_hold_matches_the_registered_scenario_bound():
    """ARCH-06 is silent on source recovery, so the bound comes from the
    scenario register. If the two ever diverge that is a governance question,
    not a constant to nudge — see the module docstring's provenance note."""
    from adaptive_apex.scenarios import family_b

    assert DEFAULT_STABILITY_HOLD == family_b.RECOVERY_HOLD_TICKS == 5


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("DETECT" in gap for gap in KNOWN_GAPS), (
        "the load-bearing gap is that nothing here senses an outage")
