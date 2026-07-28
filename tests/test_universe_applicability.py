import pytest

from adaptive_apex.runtime.universe_applicability import (
    REGISTER,
    Applicability,
    not_applicable_at_current_scope,
    status_for,
)


def test_register_covers_all_16_domain_b_scenarios():
    domain_b = [e for e in REGISTER if e.domain == "B"]
    assert len(domain_b) == 16
    assert {e.scenario_id for e in domain_b} == {
        f"{fam}-{i}" for fam in ("B1", "B2", "B3", "B4") for i in (1, 2, 3, 4)
    }


def test_every_entry_has_a_reason():
    for entry in REGISTER:
        assert entry.reason.strip(), f"{entry.scenario_id} has no reason recorded"


def test_b2_family_is_not_applicable_at_current_scope():
    for i in (1, 2, 3, 4):
        assert status_for(f"B2-{i}") is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE


def test_b1_b3_b4_families_are_applicable_at_current_scope():
    for fam in ("B1", "B3", "B4"):
        for i in (1, 2, 3, 4):
            assert status_for(f"{fam}-{i}") is Applicability.APPLICABLE_AT_CURRENT_SCOPE


def test_c2_family_is_not_applicable_at_current_scope():
    for i in (1, 2, 3, 4):
        assert status_for(f"C2-{i}") is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE


def test_g4_concentration_and_viability_are_not_applicable_at_current_scope():
    assert status_for("G4-3") is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE
    assert status_for("G4-4") is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE


def test_unassessed_scenario_raises_rather_than_defaulting():
    """A scenario this milestone never looked at (e.g. Domain C's C1,
    volatility jumps, out of this register's concentration-only scope for
    Domain C) must not silently resolve to either status."""
    with pytest.raises(KeyError):
        status_for("C1-1")


def test_not_applicable_at_current_scope_matches_register():
    expected = {e.scenario_id for e in REGISTER
                if e.status is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE}
    assert set(not_applicable_at_current_scope()) == expected
    assert len(expected) == 10  # 4×B2 + 4×C2 + G4-3 + G4-4


def test_no_scenario_is_marked_a_pass():
    """This milestone's own Definition of Done: not-applicable is never
    counted as a pass. The register has no PASS/FAIL status at all — only
    applicability — so a scenario can't be scored through this module."""
    for entry in REGISTER:
        assert entry.status in (
            Applicability.APPLICABLE_AT_CURRENT_SCOPE,
            Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE,
        )
