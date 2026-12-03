import pytest

from adaptive_apex.runtime.universe_applicability import (
    MULTI_INSTRUMENT_UNBLOCKER,
    REGISTER,
    TRADED_UNIVERSE_FILE,
    TRADED_UNIVERSE_KEY,
    Applicability,
    not_applicable_at_current_scope,
    reason_for,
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
    # RE-PINNED 1 -> 2 on 2026-08-20, AFTER performing the re-examination the
    # old assertion demanded — never as a way of silencing it.
    #
    # What the re-examination found, and why the ten are still declined: the
    # config anchor was satisfied and proved NECESSARY BUT NOT SUFFICIENT.
    # Measured against the real pipeline the same day, `universe_size` is None
    # and `process_market_event` takes one instrument per call, so Apex
    # DECLARES a two-member universe and does not EVALUATE one. The unblocker
    # in `universe_applicability.py` now names both facts and marks which is
    # satisfied; `test_the_evaluated_breadth_half_of_the_unblocker_is_open`
    # below is the tripwire for the half that is not.
    assert len(universe) == 2, (
        f"the traded universe is now {universe} — its size has moved again "
        "since the 2026-08-20 expansion to (BTC-USD, XRP-USD). The ten "
        "register-gated scenarios are pinned against that universe and must "
        "be re-examined rather than left under a stale disposition.")


def test_the_evaluated_breadth_half_of_the_unblocker_is_open():
    """~~The SECOND half of the unblocker, anchored on a value like the
    first... Anchored on `PipelineResult.universe_size` being None... the day
    something populates it, this goes red and the ten are forced back onto the
    table. It is designed to fail, exactly as its predecessor was.~~

    **STRUCK 2026-08-20, THE SAME DAY IT WAS WRITTEN, AND THIS IS THE
    INTERESTING PART.** The half it guarded was discharged hours later by
    `runtime/universe_state.py` — and this test DID NOT GO RED. It would never
    have gone red. It constructed `RuntimePipeline()` with no observer, and a
    pipeline with no observer reports None BY DESIGN and permanently
    (`UniverseObserver`'s docstring: a pipeline defaulting to
    `len(traded_universe)` would report a nominal count as though breadth had
    been measured, §43's stated error). So the anchor was not on the
    capability at all. It was on the default.

    **The lesson is about tripwires, not about breadth.** "Anchored on a value,
    not on prose" was the right instinct and was not sufficient: the value has
    to be one the world CHANGES, and a deliberate default is a value nobody
    will ever change. Its predecessor — `traded_universe` having one member —
    was a genuine tripwire and did fire. This one was a constant wearing a
    tripwire's docstring, and it took a build landing the same day to expose
    the difference.

    What it asserts now is BOTH facts, because either alone misleads:
    the capability exists (an observer is honoured), and the default is still
    silence (no observer means None, never a nominal count).
    """
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.universe_state import UniverseObserver
    from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

    bare = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event())
    assert bare.universe_size is None, (
        "a pipeline with no observer reported a universe size. That is §43's "
        "stated error — a NOMINAL count presented as though breadth had been "
        "measured — and no oracle would catch it.")

    returns = {"A": {i: (i % 7) * 0.01 for i in range(120)},
               "B": {i: (i % 5) * 0.01 for i in range(120)}}
    observed = RuntimePipeline(
        universe_observer=UniverseObserver(["A", "B"], returns)
    ).process_market_event(instrument=_instrument(),
                           market_event=_market_event())
    assert observed.universe_size == 2, (
        "the decision path no longer reports a universe size when an observer "
        "IS supplied — condition (2) of the unblocker has regressed, and the "
        "eight scenarios released against it are no longer scoreable.")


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
    """**R-002's shape, refused.** ~~Ten~~ inline copies of one condition would
    drift the moment the universe changed. The harness consults the register;
    identity — not equality — is what proves it did not paste the text.

    **THE COUNT MOVED 2026-08-20: ten declines became two.** The name is kept
    deliberately — renaming it would erase the fact that this pin once
    asserted ten, and the number falling is the RESULT this act produced.
    What is asserted is unchanged in kind: whatever this register declines
    carries the register's unblocker by identity.

    The assertion that the count is exactly 2 is not a re-recorded baseline.
    It is the ratchet: eight were released by building a mechanism, and the
    two that remain decline for reasons of their own (`reason_for`). If this
    number rises, a decline was re-added, and that needs a ruling, not a
    passing test.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import classify
    from adaptive_apex.scenarios.decline_evidence import Route

    ten = not_applicable_at_current_scope()
    # ~~2 (B2-2, G4-3)~~ -> 1. 2026-08-21: B2-2 left this register when `runtime/liquidity_profile.py` supplied the per-name liquid/thin split its entry named as missing. G4-3 alone remains, blocked on #54. R-COV-16 exempts a FALL from the trigger, not from the record.
    # ~~1 (G4-3)~~ -> 0. 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's NOT_APPLICABLE label is dropped"). G4-3 left by RELABEL under that ruling, not
    # by being scored: it is APPLICABLE and still declined, BLOCKED on an order
    # (#54) in `apex_harness_m11._ORDER_BLOCKED_TRANCHE`. The register now
    # declines nothing; a RISE from here still needs a ruling.
    assert len(ten) == 0, (
        "the universe register declines a scenario again after 1542 item 3 "
        "emptied it: a rise needs a ruling")
    from adaptive_apex.scenarios.apex_harness_m11 import _ORDER_BLOCKED_TRANCHE
    assert "G4-3" in _ORDER_BLOCKED_TRANCHE and classify("G4-3").kind != "RUN"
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
    """~~All four of B2 decline.~~ **THREE OF FOUR WERE RELEASED 2026-08-20**
    once `runtime/universe_state.py` made breadth evaluated rather than
    declared. Name kept so the change is visible in the diff rather than
    hidden behind a rename.

    B2-2 is asserted SEPARATELY and not as a leftover: its blocker is a
    missing per-name liquidity tier, which no breadth mechanism supplies, and
    which was invisible while the universe reason covered all four.
    """
    for i in (1, 3, 4):
        assert status_for(f"B2-{i}") is Applicability.APPLICABLE_AT_CURRENT_SCOPE
    # ~~NOT_APPLICABLE~~ -> APPLICABLE. 2026-08-21: B2-2 left this register when `runtime/liquidity_profile.py` supplied the per-name liquid/thin split its entry named as missing. G4-3 alone remains, blocked on #54. R-COV-16 exempts a FALL from the trigger, not from the record. §46.3 reserves NOT
    # APPLICABLE for conditions impossible under ANY amendment; this one
    # was merely unbuilt, so the kind was wrong before the build too.
    assert status_for("B2-2") is Applicability.APPLICABLE_AT_CURRENT_SCOPE
    assert "liquidity" in reason_for("B2-2").lower(), (
        "B2-2's entry no longer declines but must still narrate the "
        "liquid/thin split it turned on; a reason "
        "that no longer says so has drifted back to the universe claim")


def test_b1_b3_b4_families_are_applicable_at_current_scope():
    for fam in ("B1", "B3", "B4"):
        for i in (1, 2, 3, 4):
            assert status_for(f"{fam}-{i}") is Applicability.APPLICABLE_AT_CURRENT_SCOPE


def test_c2_family_is_not_applicable_at_current_scope():
    """~~All four of C2 decline.~~ **ALL FOUR WERE RELEASED 2026-08-20.** C2
    is the family the breadth mechanism was built for, so it is the family
    that clears completely. Two of the four then SCORED FAILURES, which is
    the point: an applicable scenario is one that can return a verdict, not
    one that returns a pass.
    """
    for i in (1, 2, 3, 4):
        assert status_for(f"C2-{i}") is Applicability.APPLICABLE_AT_CURRENT_SCOPE


def test_g4_concentration_and_viability_are_not_applicable_at_current_scope():
    """~~Both decline.~~ **G4-4 RELEASED 2026-08-20; G4-3 HELD.** They were
    never the same case and the shared universe reason hid it: G4-4 asks
    whether breadth fell below a floor, which is now measurable, while G4-3
    asks about concentration ACROSS POSITIONS and Apex places no order at all
    (#54). Scoring G4-3 would give a vacuous pass — both limbs of its oracle
    gate on an order that never exists.
    """
    assert status_for("G4-4") is Applicability.APPLICABLE_AT_CURRENT_SCOPE
    # ~~NOT_APPLICABLE_AT_CURRENT_SCOPE~~ -> APPLICABLE, 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's NOT_APPLICABLE label is dropped"). Still HELD
    # from scoring: it is declined BLOCKED on an order, not by this register.
    assert status_for("G4-3") is Applicability.APPLICABLE_AT_CURRENT_SCOPE
    assert "no order" in reason_for("G4-3"), (
        "G4-3 declines because Apex places no order; a reason that no longer "
        "says so has drifted back to the discharged universe claim")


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
    # ~~assert len(expected) == 10  # 4×B2 + 4×C2 + G4-3 + G4-4~~
    # 2026-08-20: eight released, two remain. The arithmetic is kept in the
    # same shape so a reader can see which terms went to zero.
    # 1 -> 0, 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's NOT_APPLICABLE label is dropped"): G4-3 relabelled APPLICABLE, still declined (BLOCKED on #54).
    assert len(expected) == 0  # was 1: 0×B2 + 0×C2 + G4-3 + 0. 2026-08-21: B2-2 left this register when `runtime/liquidity_profile.py` supplied the per-name liquid/thin split its entry named as missing. G4-3 alone remains, blocked on #54. R-COV-16 exempts a FALL from the trigger, not from the record.
    # The register's own reason is what the harness now shows a human
    # (`reason_for`), so an entry with an empty one is a decline nobody can
    # check — the exact defect `DeclineEvidence` exists to refuse.
    for sid in expected:
        assert reason_for(sid).strip()


def test_no_scenario_is_marked_a_pass():
    """This milestone's own Definition of Done: not-applicable is never
    counted as a pass. The register has no PASS/FAIL status at all — only
    applicability — so a scenario can't be scored through this module."""
    for entry in REGISTER:
        assert entry.status in (
            Applicability.APPLICABLE_AT_CURRENT_SCOPE,
            Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE,
        )
