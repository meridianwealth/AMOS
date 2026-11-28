"""§46.3's removal mechanism — the capability, not its use.

**Nothing is removed by this file.** The register under test is constructed
empty in each test, and the live register is never passed to it. Running the
mechanism against the real register is the ceremony turn's act, gated on the
§46.3 size amendment and the ceiling recomputation, neither of which is ruled.

The three hard-coded 176 assertions elsewhere in the suite are the tripwire
working as designed. They are untouched, and they still pass: an empty removal
register makes every count below the identity function.
"""

import pytest

from adaptive_apex.scenarios.removal import (
    RegisterStatus,
    RemovalGround,
    RemovalMisuse,
    RemovalRecord,
    RemovalRegister,
    ReversalRecord,
)


def _record(sid="C1-4", ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
            verdict="PASS"):
    return RemovalRecord(
        scenario_id=sid, ground=ground,
        defect_quoted="regime_changes = sum(1 for a, b in zip(after, after[1:]) "
                      "if a.regime_declared != b.regime_declared)",
        evidence_citation="Step 1 read-only pass; ledger addendum 49 R-CER-1",
        recorded_on="2026-08-14", verdict_at_removal=verdict)


# ───────────────────────────── grounds must be complete

@pytest.mark.parametrize("field", [
    "scenario_id", "defect_quoted", "evidence_citation", "recorded_on",
    "verdict_at_removal",
])
def test_a_removal_without_complete_grounds_is_refused(field):
    """§46.3 requires the grounds stated at the time of removal.

    A blank field states a removal nobody can check — the state the section
    exists to prevent, and the reason this mirrors addendum 43's decline
    evidence rather than accepting free prose.
    """
    kwargs = dict(
        scenario_id="C1-4", ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
        defect_quoted="d", evidence_citation="e", recorded_on="2026-08-14",
        verdict_at_removal="PASS")
    kwargs[field] = "   "
    with pytest.raises(RemovalMisuse, match=field):
        RemovalRecord(**kwargs)


def test_the_ground_must_be_one_of_section_46_3s_three_cases():
    """"A scenario that fails, or that is difficult, or that is expensive to
    satisfy, is not defective. It stays." """
    with pytest.raises(RemovalMisuse, match="three cases"):
        RemovalRecord(
            scenario_id="C1-4", ground="it was inconvenient",
            defect_quoted="d", evidence_citation="e",
            recorded_on="2026-08-14", verdict_at_removal="PASS")


# ───────────────────────────── counting

def test_a_removed_scenario_is_excluded_from_the_count():
    reg = RemovalRegister()
    ids = ("C1-1", "C1-2", "C1-3", "C1-4")
    assert reg.register_size(ids) == 4
    reg.remove(_record("C1-4"))
    assert reg.register_size(ids) == 3
    assert reg.in_register(ids) == ("C1-1", "C1-2", "C1-3")
    assert reg.removed_ids == ("C1-4",)


def test_an_empty_register_changes_no_count():
    """Why the three 176 assertions still pass with this mechanism present."""
    reg = RemovalRegister()
    ids = tuple(f"X{i}-1" for i in range(50))
    assert reg.in_register(ids) == ids
    assert reg.register_size(ids) == len(ids)


def test_an_emptied_family_is_visible_as_zero_not_as_an_absent_key():
    """Families are the unit §46.2 legislates in. A family that vanishes from
    the mapping would understate how much the register lost."""
    reg = RemovalRegister()
    ids = ("C4-1", "C4-2", "C4-3", "C4-4")
    for sid in ids:
        reg.remove(_record(sid))
    assert reg.family_sizes(ids) == {"C4": 0}


# ───────────────────────────── reversal

def test_a_reversal_without_its_record_is_refused():
    """Symmetric in rigour with the removal it undoes."""
    for field in ("established_not_defective", "evidence_citation",
                  "recorded_on"):
        kwargs = dict(scenario_id="C1-4", established_not_defective="x",
                      evidence_citation="y", recorded_on="2026-08-14")
        kwargs[field] = ""
        with pytest.raises(RemovalMisuse):
            ReversalRecord(**kwargs)


def test_a_reversal_returns_the_scenario_to_the_count():
    reg = RemovalRegister()
    ids = ("C1-1", "C1-4")
    reg.remove(_record("C1-4"))
    assert reg.register_size(ids) == 1
    reg.reverse(ReversalRecord(
        scenario_id="C1-4",
        established_not_defective="the transitions clause was amended",
        evidence_citation="hypothetical", recorded_on="2026-08-14"))
    assert reg.register_size(ids) == 2
    assert reg.status_of("C1-4") is RegisterStatus.IN_REGISTER


def test_reversing_something_never_removed_is_refused():
    """Otherwise a reversal adds a scenario to the register through the back
    door, and the register's size is a gate input."""
    reg = RemovalRegister()
    with pytest.raises(RemovalMisuse, match="not removed"):
        reg.reverse(ReversalRecord(
            scenario_id="C9-9", established_not_defective="x",
            evidence_citation="y", recorded_on="2026-08-14"))


def test_removing_the_same_scenario_twice_is_refused():
    """A second removal would overwrite the grounds the first was reviewed
    against, and §46.3 requires review before the stage exits."""
    reg = RemovalRegister()
    reg.remove(_record("C1-4"))
    with pytest.raises(RemovalMisuse, match="already removed"):
        reg.remove(_record("C1-4"))


# ───────────────────────────── the anti-gaming control

def test_removing_a_failing_scenario_is_flagged_for_stage_exit_review():
    """**THE ONE VECTOR §46.2 LINE 65 NAMES THAT SURVIVES THE STRUCTURE.**

    Removal costs coverage, so it cannot buy a pass by itself — §46.3's
    REGISTER SIZE clause makes a smaller register harder to satisfy, not
    easier. The exception is §46.5's per-scenario floor: removing a FAILING
    scenario does make the result more favourable, and it is the only move
    that does.

    Permitted but never quiet. It is not refused outright because a scenario
    can be both failing AND genuinely defective, and refusing would make a
    real defect unremovable for having been red.
    """
    reg = RemovalRegister()
    reg.remove(_record("E2-3", verdict="FAIL class 3"))
    reg.remove(_record("C1-4", verdict="PASS"))
    assert reg.awaiting_stage_exit_review == ("E2-3",)


# ───────────────────────────── BLOCKED and REMOVED stay distinct

def test_blocked_and_removed_are_not_interchangeable():
    """§46.3: *"A flagged scenario ... STAYS IN THE REGISTER."*

    Membership and scoring-status are orthogonal axes, which is why removal
    did not become a seventh `Route` member: `Route` answers why a registered
    scenario is not scored, and a removed scenario is not registered.
    """
    from adaptive_apex.scenarios.decline_evidence import Route

    assert "REMOVED" not in {r.name for r in Route}
    assert Route.BLOCKED.name == "BLOCKED"
    assert {s.name for s in RegisterStatus} == {"IN_REGISTER", "REMOVED"}

    reg = RemovalRegister()
    # A BLOCKED scenario is IN_REGISTER: nothing about blocking removes it.
    assert reg.status_of("C1-2") is RegisterStatus.IN_REGISTER
    assert reg.register_size(("C1-2",)) == 1
