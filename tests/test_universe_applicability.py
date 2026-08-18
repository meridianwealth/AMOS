import pytest

from adaptive_apex.runtime.universe_applicability import (
    MULTI_INSTRUMENT_UNBLOCKER,
    REGISTER,
    TRADED_UNIVERSE_FILE,
    TRADED_UNIVERSE_KEY,
    Applicability,
    not_applicable_at_current_scope,
    shared_unblocker,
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


# ═════════════════════════ THE SHARED UNBLOCKER (R-COV-13, 2026-08-18)


def test_the_traded_universe_still_has_exactly_one_member():
    """**THE ANTI-STALENESS CHECK, AND THE POINT OF THE WHOLE ACT.**

    The ten are BLOCKED on a named condition: `traded_universe` growing beyond
    one member. A blocked-on-a-condition claim is only honest while somebody
    is watching the condition — otherwise it becomes the same
    recorded-as-permanent state R-COV-13 was ruled to fix, just with better
    wording.

    So this asserts the universe is EXACTLY ONE today. **It is designed to
    fail.** The day a second instrument is traded, this goes red and the ten
    must be re-examined rather than left sitting under a stale BLOCKED. Read
    from the file, never from a constant here — a hand-copied number would
    make the check agree with itself.
    """
    import pathlib

    import yaml

    config = yaml.safe_load(
        pathlib.Path(TRADED_UNIVERSE_FILE).read_text(encoding="utf-8"))

    def find(node, key):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == key:
                    return v
                found = find(v, key)
                if found is not None:
                    return found
        return None

    universe = find(config, TRADED_UNIVERSE_KEY)
    assert universe is not None, (
        f"`{TRADED_UNIVERSE_KEY}` is gone from {TRADED_UNIVERSE_FILE} — the "
        "unblocking condition names a key that no longer exists, so the ten "
        "are blocked on nothing checkable")
    assert len(universe) == 1, (
        f"the traded universe is now {universe} — MORE THAN ONE INSTRUMENT. "
        "The condition unblocking all ten register-gated scenarios has been "
        "MET. They are no longer blocked and must be re-examined: each one "
        "assumes a multi-instrument universe, which now exists.")


def test_the_shared_unblocker_names_the_condition_and_not_an_intention():
    """§46.3: *"A flagged scenario names what would unblock it."* A blocker
    phrased as an intention ("when Apex supports multiple instruments") is
    satisfied whenever someone says so. This one names a file and a key."""
    unblocker = shared_unblocker()
    assert unblocker is MULTI_INSTRUMENT_UNBLOCKER
    assert TRADED_UNIVERSE_KEY in unblocker
    assert TRADED_UNIVERSE_FILE in unblocker
    assert unblocker.strip()


def test_all_ten_carry_the_shared_unblocker_by_reference_not_by_copy():
    """**R-002's shape, refused.** Ten inline copies of one condition would
    drift the moment the universe changed. The harness consults the register;
    identity — not equality — is what proves it did not paste the text."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify
    from adaptive_apex.scenarios.decline_evidence import Route

    ten = not_applicable_at_current_scope()
    assert len(ten) == 10
    for sid in ten:
        evidence = classify(sid).evidence
        assert evidence.route is Route.BLOCKED, (
            f"{sid} is not BLOCKED — R-COV-13 is unimplemented for it")
        assert evidence.unblocked_by is MULTI_INSTRUMENT_UNBLOCKER, (
            f"{sid} carries its own copy of the unblocker rather than the "
            "register's — the two can now drift")
        assert evidence.register_entry == sid


def test_the_decline_reason_no_longer_asserts_impossibility():
    """R-COV-13's actual subject. NOT_APPLICABLE said *can never*; BLOCKED says
    *not yet, and here is what changes it*. The reason string is the part a
    human reads, so it is the part that most needs to stop saying the wrong
    thing — and nothing ever asserted its content, which is why it went
    unexamined for so long."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify

    for sid in not_applicable_at_current_scope():
        reason = classify(sid).reason
        assert "BLOCKED pending" in reason, f"{sid}: reason not reclassified"
        assert "does not have" not in reason, (
            f"{sid}: the impossibility phrasing survives in the reason")
        # The constraints that DO exist, per ruling 1 — asserted here so the
        # rewrite cannot silently violate them if the ten ever enter the
        # not-registrable sweep.
        assert reason.strip() and len(reason) > 60 and "Apex" in reason


def test_a_register_supplying_no_unblocker_would_be_refused():
    """**THE ACT-SPECIFIC CONTROL.** `test_decline_evidence` already pins that
    `Route.BLOCKED` refuses a missing `unblocked_by`, and that pin is not
    repeated here. What it does NOT cover is this act's own wiring: the ten get
    their unblocker from the register, so a register that stopped supplying one
    is the failure mode this act introduced. Constructed rather than mutated,
    so nothing false is left behind."""
    from adaptive_apex.scenarios.decline_evidence import (
        DeclineEvidence, DeclineEvidenceMisuse, Route)

    with pytest.raises(DeclineEvidenceMisuse, match="unblocked_by"):
        DeclineEvidence(route=Route.BLOCKED, register_entry="B2-1",
                        unblocked_by="")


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
