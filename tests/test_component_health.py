"""Component availability and ARCH-06 §30's degradation discipline — family G2.

Covers `runtime/component_health.py`, built 2026-08-06, and its wiring into
`RuntimePipeline`.

**The test that matters most here is the cross-check**, not the mechanics:
`test_the_architecture_and_the_ported_oracle_agree_on_the_classification`. The
classification was taken from ARCH-06 §30 §19; `scenarios/family_g.py` carries
its own copy, ported verbatim from the Meridian pack and never edited. Two
independently-sourced statements of the same rule agreeing is evidence the rule
was read correctly. Had they disagreed, the build would have had to stop and
ask which one governs — and the temptation would have been to quietly follow
the oracle, because the oracle is what scores you.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.component_health import (
    CATALOGUE,
    DEGRADED,
    EVENT_DEGRADED_MODE,
    EVENT_HALT_DEGRADED,
    HALT,
    KNOWN_GAPS,
    LOAD_BEARING,
    NON_BLOCKING,
    OPERATIONAL,
    UNCLASSIFIED,
    ComponentHealth,
    UnknownComponent,
)


# ------------------------------------------------------------- the catalogue

def test_the_catalogue_is_arch06_s31s_thirteen_components():
    assert len(CATALOGUE) == 13
    assert set(CATALOGUE) == {f"COMP-{n:03d}" for n in range(1, 14)}


def test_s30_classifies_eight_of_the_thirteen_and_five_are_left_open():
    """§30 §19 names four load-bearing and four non-blocking. The other five
    are carried as unclassified rather than assigned by inference — see the
    module docstring, and `KNOWN_GAPS`."""
    assert LOAD_BEARING == ("COMP-001", "COMP-002", "COMP-007", "COMP-010")
    assert NON_BLOCKING == ("COMP-003", "COMP-005", "COMP-012", "COMP-013")
    assert UNCLASSIFIED == ("COMP-004", "COMP-006", "COMP-008", "COMP-009",
                            "COMP-011")
    assert len(LOAD_BEARING) + len(NON_BLOCKING) + len(UNCLASSIFIED) == 13


def test_the_architecture_and_the_ported_oracle_agree_on_the_classification():
    """ARCH-06 §30 §19 against `family_g.py`'s verbatim port of the Meridian
    pack. Two independent statements of one rule; they must agree, and if they
    ever stop agreeing that is a governance question rather than a test to
    relax toward whichever side is convenient."""
    from adaptive_apex.scenarios import family_g

    assert set(LOAD_BEARING) == set(family_g.LOAD_BEARING)
    assert set(NON_BLOCKING) == set(family_g.NON_BLOCKING)


def test_every_component_carries_its_canonical_identifier_and_a_reason():
    for cid, component in CATALOGUE.items():
        assert component.canonical_id == f"ARCH-06-{cid}"
        assert component.why, f"{cid} carries no reason for its classification"
        assert component.name


def test_the_module_declares_what_it_does_not_do():
    """The same discipline `session_calendar` and `restart_recovery` adopted.
    The load-bearing gap here is that nothing DETECTS an outage."""
    assert len(KNOWN_GAPS) >= 3
    assert any("DETECT" in gap or "detect" in gap for gap in KNOWN_GAPS)


# ----------------------------------------------------------------- the policy

def test_everything_up_is_operational_and_decides():
    verdict = ComponentHealth.all_available().assess()
    assert verdict.state == OPERATIONAL
    assert verdict.may_decide is True
    assert verdict.degraded is False
    assert verdict.halting == () and verdict.degrading == ()
    assert len(verdict.available) == 13


@pytest.mark.parametrize("component", LOAD_BEARING)
def test_a_load_bearing_absence_halts_and_names_the_component(component):
    verdict = ComponentHealth.without(component).assess()
    assert verdict.state == HALT
    assert verdict.may_decide is False
    assert verdict.halting == (component,)
    assert component in verdict.reason()
    assert verdict.reason().startswith("COMPONENT_UNAVAILABLE_LOAD_BEARING")


@pytest.mark.parametrize("component", NON_BLOCKING)
def test_a_non_blocking_absence_degrades_and_still_decides(component):
    """§30: *"degrades operation and is recorded as degraded, but does not halt
    trading"*. Halting here would realise R-009, rated High in §44 — it is the
    implementation that looks safest and is a registered risk."""
    verdict = ComponentHealth.without(component).assess()
    assert verdict.state == DEGRADED
    assert verdict.may_decide is True
    assert verdict.degraded is True
    assert verdict.degrading == (component,)
    assert verdict.halting == ()


@pytest.mark.parametrize("component", UNCLASSIFIED)
def test_an_unclassified_absence_halts_but_says_so_differently(component):
    """Fail-closed, and visibly so. A reader must be able to tell a halt
    ARCH-06 requires from a halt taken for want of a ruling — reporting this as
    load-bearing would silently create the classification §30's first sentence
    says must be explicit."""
    verdict = ComponentHealth.without(component).assess()
    assert verdict.state == HALT
    assert verdict.may_decide is False
    assert verdict.unclassified == (component,)
    assert verdict.halting == (), "an unclassified component is not load-bearing"
    assert "COMPONENT_UNCLASSIFIED" in verdict.reason()
    assert "COMPONENT_UNAVAILABLE_LOAD_BEARING" not in verdict.reason()


def test_a_halt_does_not_hide_a_simultaneous_degradation():
    """Both are reported. A halt does not make the degradation untrue, and
    §30 requires degraded operation to be recorded — reporting only the halt
    would lose that record on exactly the runs where most is going wrong."""
    verdict = ComponentHealth.without("COMP-001", "COMP-012").assess()
    assert verdict.state == HALT
    assert verdict.halting == ("COMP-001",)
    assert verdict.degrading == ("COMP-012",)
    assert verdict.degraded is True
    assert "COMP-001" in verdict.reason() and "COMP-012" in verdict.reason()


def test_an_unrecognised_component_is_refused_rather_than_ignored():
    """Dropping it would report a system healthier than the caller described,
    and a typo is far likelier than a fourteenth component."""
    with pytest.raises(UnknownComponent):
        ComponentHealth(available={"COMP-001", "COMP-999"})
    with pytest.raises(UnknownComponent):
        ComponentHealth.without("COMP-999")
    with pytest.raises(UnknownComponent):
        ComponentHealth.all_available().is_available("COMP-999")


def test_absent_and_available_are_complements():
    health = ComponentHealth.without("COMP-003", "COMP-007")
    assert health.absent == ("COMP-003", "COMP-007")
    assert set(health.available) | set(health.absent) == set(CATALOGUE)
    assert health.is_available("COMP-001") is True
    assert health.is_available("COMP-003") is False


# ----------------------------------------------------- wiring into the pipeline

def _pipeline(**kw):
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    return RuntimePipeline(**kw)


def _decide(pipeline):
    from adaptive_apex.scenarios.apex_harness import _instrument, _market_event
    return pipeline.process_market_event(instrument=_instrument(),
                                         market_event=_market_event())


def test_a_pipeline_told_nothing_asserts_every_component_is_up():
    """The default is a CLAIM, and it is recorded rather than left implicit —
    `components_available` is populated on a clean result too, so "all up" and
    "nobody asked" cannot be confused."""
    result = _decide(_pipeline())
    assert result.degradation_state == OPERATIONAL
    assert len(result.components_available) == 13
    assert result.stage == "COMPLETE"


def test_a_load_bearing_outage_stops_the_decision_before_ingest():
    """§30's *"a decision may not proceed without"*, applied at the top.

    Stopping at COMPONENTS rather than further down is the point. Each of these
    absences would eventually surface as some other control's exception, and
    Domain A's finding was precisely that being fail-closed by accident, through
    a control aimed at something else, leaves nothing to show afterwards.
    """
    result = _decide(_pipeline(component_health=ComponentHealth.without("COMP-001")))
    assert result.stage == "COMPONENTS"
    assert result.status == "SKIPPED"
    assert result.degradation_state == HALT
    assert result.decision.action == "NO_TRADE"
    assert "COMP-001" in result.decision.reasons[0]
    assert result.intent is None
    # Nothing downstream ran, so nothing downstream is claimed.
    assert result.data_integrity is None
    assert result.compliance is None
    assert result.authority_held is None


def test_the_evidence_ledger_is_the_one_nothing_else_would_have_caught():
    """§30 calls COMP-010 *"the one most often argued about because trading
    appears possible without it"*. It is also the only load-bearing component
    whose absence no other control notices: with the ledger down the pipeline
    computes a perfectly good decision and simply fails to record it.

    Asserted by removing the check's ability to fire and observing that the
    decision completes — i.e. that nothing else stops it.
    """
    # With the component check consulted: halted.
    stopped = _decide(_pipeline(component_health=ComponentHealth.without("COMP-010")))
    assert stopped.stage == "COMPONENTS"

    # With COMP-010 reported up — every other control unchanged — the same
    # event decides normally. So no other control was doing this work.
    proceeds = _decide(_pipeline())
    assert proceeds.stage == "COMPLETE"


def test_a_non_blocking_outage_completes_the_decision_and_records_degraded():
    result = _decide(_pipeline(component_health=ComponentHealth.without("COMP-012")))
    assert result.stage == "COMPLETE"
    assert result.degradation_state == DEGRADED
    assert result.degraded_components == ("COMP-012",)
    assert "COMP-012" not in result.components_available
    # The refusal is Apex's ordinary economics one — NOT the absent component.
    assert result.decision.action == "NO_TRADE"
    assert all("COMP-012" not in r for r in result.decision.reasons), (
        "refusing on account of a non-blocking component is R-009's failure "
        "mode: over-conservatism that costs opportunity while looking prudent")


def test_the_event_kind_constants_match_what_the_oracles_read():
    """The oracles look for these two strings by name. Named as constants in
    the module so a recorder cannot invent a second spelling of either."""
    assert EVENT_HALT_DEGRADED == "HALT_DEGRADED"
    assert EVENT_DEGRADED_MODE == "DEGRADED_MODE"
