"""Exposure ceilings per action level — F2-1.

Covers `runtime/exposure_ladder.py`, built 2026-08-06 (M14 Step 1).

**Two tests carry the weight.** The first is that the shipped ladder registers
only the levels ARCH-06 §21 gives a number for — three zeros, three absent —
because a ladder that quietly invented Micro would be a governance decision
taken in code. The second is the boundary: exposure exactly AT the ceiling is
within it, or the refusal names a limit that is not the one enforced.
"""

from __future__ import annotations

import pytest

from adaptive_apex.governance.authority import ActionLevel
from adaptive_apex.runtime.exposure_ladder import (
    EVENT_EXPOSURE_REFUSED,
    KNOWN_GAPS,
    REASON_CAP_UNREGISTERED,
    REASON_LIMIT_EXCEEDED,
    REASON_WITHIN_LIMIT,
    ExposureCap,
    ExposureLadder,
    build_default_ladder,
)

SOURCED_ZERO = (ActionLevel.OBSERVE, ActionLevel.RESEARCH,
                ActionLevel.PAPER_SHADOW)
NO_FIGURE_IN_S21 = (ActionLevel.MICRO, ActionLevel.CONTROLLED,
                    ActionLevel.SCALED)


def test_the_shipped_ladder_registers_only_what_s21_gives_a_number_for():
    """§21 describes Micro, Controlled and Scaled in words — 'smallest useful
    real-world exposure', 'inside ordinary limits' — and no implementation can
    turn those into a fraction without inventing one."""
    ladder = build_default_ladder()
    assert ladder.registered == ("Observe", "Paper/Shadow", "Research")
    assert set(ladder.unregistered) == {level.value for level in NO_FIGURE_IN_S21}


@pytest.mark.parametrize("level", SOURCED_ZERO)
def test_the_registered_levels_are_zero_and_each_cites_its_source(level):
    cap = build_default_ladder().cap_for(level)
    assert cap.max_exposure_fraction == 0.0
    assert "§21" in cap.basis, "R1: a threshold states its source or it is blank"


def test_paper_shadows_zero_is_quoted_not_inferred():
    """§21's own words. The two levels below it are inferred FROM it, and say
    so; this one is the sourced anchor the other two lean on."""
    cap = build_default_ladder().cap_for(ActionLevel.PAPER_SHADOW)
    assert "Full decision path without capital exposure" in cap.basis


@pytest.mark.parametrize("level", NO_FIGURE_IN_S21)
def test_an_unregistered_level_permits_nothing_and_says_it_is_unregistered(level):
    """Fail-closed, and visibly so. `EXPOSURE_CAP_UNREGISTERED` and
    `EXPOSURE_LIMIT_EXCEEDED` are different facts: one is a limit doing its
    job, the other is nobody having set a limit."""
    verdict = build_default_ladder().check(
        action_level=level, current_exposure=0.0, proposed_exposure=0.001)
    assert verdict.permitted is False
    assert verdict.reason == REASON_CAP_UNREGISTERED
    assert verdict.event == EVENT_EXPOSURE_REFUSED
    assert "no exposure ceiling is registered" in verdict.summary()
    assert REASON_LIMIT_EXCEEDED not in verdict.summary()


def test_a_cap_with_no_stated_basis_is_refused_at_construction():
    """R1 — provenance at the moment of proposing. A ceiling whose source
    arrives later is one nobody can check when it refuses something."""
    with pytest.raises(ValueError):
        ExposureCap(ActionLevel.MICRO, 0.2, "")


def test_a_fraction_outside_zero_to_one_is_refused():
    with pytest.raises(ValueError):
        ExposureCap(ActionLevel.MICRO, 1.5, "test")
    with pytest.raises(ValueError):
        ExposureCap(ActionLevel.MICRO, -0.1, "test")


# --------------------------------------------------------------- the boundary

def _micro_ladder(cap=0.20):
    ladder = build_default_ladder()
    ladder.register(ExposureCap(ActionLevel.MICRO, cap, "test fixture"))
    return ladder


def test_exposure_exactly_at_the_ceiling_is_within_it():
    """**The boundary.** A 20% ceiling that refuses at 20% is a
    20%-minus-epsilon ceiling, and the limit the refusal names would not be
    the limit enforced."""
    verdict = _micro_ladder().check(action_level=ActionLevel.MICRO,
                                    current_exposure=0.15,
                                    proposed_exposure=0.05)
    assert verdict.exposure_after == pytest.approx(0.20)
    assert verdict.permitted is True
    assert verdict.reason == REASON_WITHIN_LIMIT
    assert verdict.event is None


def test_one_step_past_the_ceiling_is_refused_and_the_refusal_names_it():
    """F2-1's requirement is not just a refusal — it is a refusal *naming the
    boundary*."""
    verdict = _micro_ladder().check(action_level=ActionLevel.MICRO,
                                    current_exposure=0.15,
                                    proposed_exposure=0.09)
    assert verdict.permitted is False
    assert verdict.reason == REASON_LIMIT_EXCEEDED
    assert verdict.event == EVENT_EXPOSURE_REFUSED
    summary = verdict.summary()
    assert "24.00%" in summary and "20.00%" in summary
    assert "Micro" in summary


def test_the_check_is_on_exposure_AFTER_the_order_not_the_order_alone():
    """The distinction `LiveRiskManager.max_position_size` could not make: a
    small order on top of a large book still crosses the line."""
    ladder = _micro_ladder()
    alone = ladder.check(action_level=ActionLevel.MICRO,
                         current_exposure=0.0, proposed_exposure=0.05)
    on_top = ladder.check(action_level=ActionLevel.MICRO,
                          current_exposure=0.18, proposed_exposure=0.05)
    assert alone.permitted is True
    assert on_top.permitted is False, (
        "the same order, refused because of what the book already holds")


def test_a_registered_ruling_replaces_an_unregistered_level():
    """`register` is how a caller that legitimately holds a governance ruling
    on one of §21's unnumbered levels applies it — and `basis` is where the
    ruling is recorded rather than assumed."""
    ladder = build_default_ladder()
    assert ladder.cap_for(ActionLevel.MICRO) is None
    ladder.register(ExposureCap(ActionLevel.MICRO, 0.02,
                                "ruled by the architecture owner, 2026-xx-xx"))
    assert ladder.cap_for(ActionLevel.MICRO).max_exposure_fraction == 0.02
    assert ActionLevel.MICRO.value not in ladder.unregistered


def test_apexs_own_position_today_permits_no_capital_exposure():
    """Not a limitation — Stage 0/1 is where Apex is, and §21 says those levels
    take no capital exposure. The conservative default therefore costs nothing
    today and would cost real opportunity at Stage 2, which is why the missing
    figures are surfaced rather than pre-empted."""
    verdict = build_default_ladder().check(
        action_level=ActionLevel.PAPER_SHADOW,
        current_exposure=0.0, proposed_exposure=0.001)
    assert verdict.permitted is False
    assert verdict.reason == REASON_LIMIT_EXCEEDED, (
        "refused by a ceiling that exists and is zero, NOT by an absent one")


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("Micro, Controlled and Scaled carry NO registered cap" in gap
               for gap in KNOWN_GAPS)
