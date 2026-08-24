"""Conformance suite for the AMOS eligibility registry (Milestone 5),
adapted from the Meridian reference `eligibility_registry/test_eligibility.py`
into pytest style, plus the wiring tests for `ShariaComplianceGate` and the
production `build_default_registry()` DR02 interim record.

Two tests carry this milestone's stated Definition of Done directly:
  * test_e1_unknown_asset_raises_rather_than_returning_a_boolean
  * test_e9_g1_unready_while_a_record_carries_no_screening_record
The rest exercise the AMOS status/evidence/levels model this milestone ports,
and the compliance-gate wiring on top of it.

**The second DoD test, and the production-registry test below it, were
rewritten on 2026-07-30** when the ratified screened/compliant amendment
redefined §43's G1 — it approves the *screening* record and no longer requires
`ruling_authority`, which moved to G1-CERT. The old names were
`test_e9_g1_unpassable_while_no_record_carries_a_ruling_authority` and
`test_production_registry_g1_is_unpassable`; each rewritten test states its own
supersession, so the change reads as a decision rather than as a test quietly
relaxing. See the `MILESTONE_LEDGER.md` governance addendum 2, dated
2026-07-30.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from adaptive_apex.compliance.eligibility_registry import (
    CertificationLevel,
    EligibilityAbsent,
    EligibilityRecord,
    EligibilityRegistry,
    Evidence,
    Levels,
    RegistryMisuse,
    Status,
    build_default_registry,
    no_auto_exit,
)
from adaptive_apex.compliance.sharia import ComplianceDecision, ShariaComplianceGate
from adaptive_apex.compliance.universe import InstrumentSpec

TODAY = date(2026, 7, 27)
ALL_PASS = lambda: Levels(True, True, True, True, True)


def _registry() -> EligibilityRegistry:
    r = EligibilityRegistry()
    # interim record — no ruling authority, so CONDITIONAL not APPROVED
    r.register(EligibilityRecord(
        asset_id="NVDA", venue="ibkr", status=Status.CONDITIONAL,
        evidence=Evidence.S2, levels=ALL_PASS(),
        assessed_on=date(2026, 6, 1), expires_on=date(2026, 10, 1),
        source_ref="AAOIFI SS21 / house calc v1", conditions=["ratios within threshold"]))
    r.register(EligibilityRecord(
        asset_id="BTC-USD", venue="kraken", status=Status.REVIEW,
        evidence=Evidence.S4, levels=Levels(True, True, True, True, False),
        assessed_on=date(2026, 6, 1), expires_on=date(2026, 10, 1)))
    r.register(EligibilityRecord(
        asset_id="STALE", venue="ibkr", status=Status.CONDITIONAL,
        evidence=Evidence.S2, levels=ALL_PASS(), source_ref="x",
        assessed_on=date(2025, 1, 1), expires_on=date(2025, 5, 1),
        conditions=["c"]))
    r.register(EligibilityRecord(
        asset_id="DOGE", venue="kraken", status=Status.CONDITIONAL,
        evidence=Evidence.S5, levels=ALL_PASS(),
        assessed_on=date(2026, 6, 1), expires_on=date(2026, 10, 1),
        conditions=["token purpose unresolved"]))
    return r


# ------------------------------------------------------------------------- E1


def test_e1_unknown_asset_raises_rather_than_returning_a_boolean():
    """DoD: 'a new test proves EligibilityRegistry.resolve() on an asset with
    no record raises rather than returning any boolean.'"""
    r = _registry()
    with pytest.raises(EligibilityAbsent):
        r.resolve(asset_id="UNKNOWN", venue="ibkr", as_of=TODAY)


# ------------------------------------------------------------------------- E2


def test_e2_approved_rejected_while_no_ruling_authority_is_named():
    r = _registry()
    with pytest.raises(RegistryMisuse):
        r.register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.APPROVED,
            evidence=Evidence.S1, levels=ALL_PASS(),
            assessed_on=TODAY, expires_on=TODAY + timedelta(days=120)))


# ------------------------------------------------------------------------- E3


def test_e3_expired_record_resolves_to_expired_and_blocks_new_exposure():
    r = _registry()
    a = r.resolve(asset_id="STALE", venue="ibkr", as_of=TODAY)
    assert a.effective_status == Status.EXPIRED
    assert not a.may_open_new
    assert "expired" in a.reasons[0]


# ------------------------------------------------------------------------- E4


def test_e4_s5_evidence_blocks_new_exposure_regardless_of_stored_status():
    r = _registry()
    a = r.resolve(asset_id="DOGE", venue="kraken", as_of=TODAY)
    assert a.effective_status == Status.REVIEW
    assert not a.may_open_new


# ------------------------------------------------------------------------- E5


def test_e5_failing_tradability_level_blocks_new_exposure():
    r = _registry()
    a = r.resolve(asset_id="BTC-USD", venue="kraken", as_of=TODAY)
    assert not a.may_open_new
    assert "tradability levels failing" in a.reasons[-1]


# ------------------------------------------------------------------------- E6


def test_e6_expired_record_still_permits_ordinary_disposal():
    """Hold-and-flag, per DR02 R1: compliance blocking new exposure never
    blocks disposing of what's already held."""
    r = _registry()
    a = r.resolve(asset_id="STALE", venue="ibkr", as_of=TODAY)
    assert a.may_dispose
    assert not a.may_open_new


# ------------------------------------------------------------------------- E7


def test_e7_compliance_driven_automatic_exit_is_never_permitted():
    r = _registry()
    a = r.resolve(asset_id="NVDA", venue="ibkr", as_of=TODAY)
    assert a.auto_exit_permitted is False


def test_e7b_downgrade_response_blocks_new_exposure_and_never_sells():
    """DR02 R1, the explicit test build step 3 asks for: on an eligibility
    downgrade the position is flagged and held, never auto-sold."""
    resp = no_auto_exit(Status.APPROVED, Status.BLOCK_NEW)
    assert resp["generate_sell_order"] is False
    assert resp["block_new_exposure"] is True
    assert resp["report_position"] is True


def test_e7c_downgrade_to_a_human_action_status_escalates():
    resp = no_auto_exit(Status.CONDITIONAL, Status.HUMAN_ACTION_REQUIRED)
    assert resp["generate_sell_order"] is False
    assert resp["escalate"] is True


# ------------------------------------------------------------------------- E8


def test_e8_s2_s3_evidence_requires_a_stored_source_and_version():
    r = _registry()
    with pytest.raises(RegistryMisuse):
        r.register(EligibilityRecord(
            asset_id="Y", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S2, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"]))


# ------------------------------------------------------------------------- E9


def test_e9_g1_unready_while_a_record_carries_no_screening_record():
    """**Rewritten 2026-07-30**, in the same change that rewired `g1_ready()`.

    M5's original DoD read: *'a second proves g1_ready() returns (False, [...])
    while ruling_authority is empty on every record, however many records
    exist.'* The ratified screened/compliant amendment supersedes it — §43's
    redefined G1 approves the *screening* record and explicitly does not
    require `ruling_authority`, which moved to G1-CERT.

    The DoD's shape survives the change: G1 still returns False however many
    records exist, and still names what is missing. What changed is *what* is
    missing. This fixture's four records are all INCOMPLETE — no sourced,
    versioned methodology stored against any of them — which is now the thing
    G1 refuses on.
    """
    r = _registry()
    ready, blockers = r.g1_ready()
    assert ready is False
    assert blockers
    assert "4 of 4 records" in blockers[0]  # however many records exist
    assert "no screening record" in blockers[0]
    # And the reason is emphatically *not* the missing ruling authority.
    assert not any("ruling" in b for b in blockers)


def test_e9b_g1_unready_on_an_empty_registry_too():
    ready, blockers = EligibilityRegistry().g1_ready()
    assert ready is False
    assert "empty" in blockers[0]


def test_e9c_g1_does_not_require_a_ruling_authority():
    """The positive statement of the redefinition, isolated from everything
    else so it cannot pass for an unrelated reason: one record, screened,
    sourced, and ruled on by nobody."""
    r = EligibilityRegistry()
    r.register(EligibilityRecord(
        asset_id="BTC-USD", venue="kraken", status=Status.CONDITIONAL,
        evidence=Evidence.S4, levels=ALL_PASS(),
        assessed_on=date(2026, 6, 1), expires_on=date(2026, 10, 1),
        source_ref="AAOIFI SS21 v2015 / house calc v1",
        certification_level=CertificationLevel.SCREENED,
        conditions=["spot only"]))

    ready, blockers = r.g1_ready()
    assert ready is True
    assert blockers == []
    assert r.records[("BTC-USD", "kraken")].ruling_authority is None


def test_e9d_a_ruled_record_still_fails_g1_on_unresolved_evidence():
    """§43 admits evidence tiers S1-S4. `SCREENED` already excludes S5 at
    registration, but CERTIFIED carries no tier guard — so without an explicit
    check a record could be ruled on while its evidence was still recorded as
    unresolved or conflicting."""
    r = EligibilityRegistry()
    r.register(EligibilityRecord(
        asset_id="DOGE", venue="kraken", status=Status.REVIEW,
        evidence=Evidence.S5, levels=ALL_PASS(),
        assessed_on=date(2026, 6, 1), expires_on=date(2026, 10, 1),
        ruling_authority="Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board",
        certification_level=CertificationLevel.CERTIFIED,
        certification_note="Reviewed DOGE spot at Kraken specifically."))

    ready, blockers = r.g1_ready()
    assert ready is False
    assert any("S5" in b for b in blockers)


# ------------------------------------------------------------------------ E10


def test_e10_missing_authority_is_declared_on_every_answer_not_omitted():
    r = _registry()
    a = r.resolve(asset_id="NVDA", venue="ibkr", as_of=TODAY)
    assert a.exclusions
    assert "no Sharia authority" in a.exclusions[0]


def test_e10b_the_missing_authority_exclusion_names_g1_cert_not_g1():
    """Regression pin for a stale message, corrected 2026-07-30.

    This exclusion read "cannot support G1" — correct before the ratified
    screened/compliant amendment, wrong after it, and it kept appearing on
    every answer the registry produced while `g1_ready()` returned True. The
    two directly contradicted each other.

    An empty `ruling_authority` costs certification, not screening.
    """
    a = _registry().resolve(asset_id="NVDA", venue="ibkr", as_of=TODAY)
    exclusion = a.exclusions[0]
    assert "G1-CERT" in exclusion
    assert "cannot support G1\"" not in exclusion  # the superseded wording
    assert "does not require this field" in exclusion

    # And it must not itself read as a compliance claim — this string reaches
    # EligibilityAnswer.summary(), a surface tests/test_g1_cert.py scans.
    from adaptive_apex.compliance.g1_cert import find_compliance_claims
    assert find_compliance_claims(a.summary()) == ()


# --- KEPT FROM PRE-MERGE MASTER, EXPECTED TO FAIL POST-MERGE ---
# The test below asserts the PRE-amendment position (g1_ready() is
# False because ruling_authority is empty). Commit 18c6d5e moved that
# requirement to G1-CERT, so this now asserts superseded behaviour.
# Deliberately NOT deleted and NOT loosened: its failure is the
# reportable finding. A proposed rewrite is in the merge report,
# unapplied, pending the operator's ruling.
def test_open_item_1_deferral_is_safe_only_while_production_discloses_it():
    """Open item #1 (Sharia authority named) was formally DEFERRED with a
    disclosed limitation on 2026-08-05 — deliberately NOT closed, since the
    authority is external and cannot be self-appointed.

    That deferral is only honest while the production registry keeps
    declaring the absence on every decision it answers. E10 above pins the
    behaviour on a test registry; this pins it on the one the pipeline
    actually uses, because that is the path a Stage-1 gate run would report
    from. If this test ever fails, the programme is silently substituting
    the interim DR02 scaffolding for a ruling it was never meant to be —
    exactly what the milestone plan's M14 entry warns against.

    **Rewritten 2026-08-05.** As first written this asserted the
    PRE-amendment position — that an empty `ruling_authority` holds **G1**
    open. The ratified amendment (`d302b0f` / `18c6d5e`, 2026-07-30) moved
    that requirement to **G1-CERT**; §43 redefined states G1 "does NOT
    require `ruling_authority` to be populated". The original was authored
    against master while it was running pre-amendment logic on an unmerged
    branch divergence. What the deferral actually rests on is unchanged and
    is what this now pins.
    """
    registry = build_default_registry()

    # G1 asks about screening evidence, scoped to the traded universe, and
    # that evidence is in place. It is NOT a statement that G1 has passed.
    ready, blockers = registry.g1_ready()
    assert ready is True
    assert blockers == []

    # Every record, not merely the first one sampled. Each still declares the
    # missing authority, and names G1-CERT rather than G1 as what it costs.
    for (asset_id, venue), record in registry._records.items():
        assert record.ruling_authority is None
        # Resolved at EACH RECORD'S OWN assessment date, not at one fixed
        # date for all of them. Corrected 2026-08-20, when XRP-USD/kraken
        # joined the traded universe: it was assessed that day, and a fixed
        # as_of of 2026-08-05 asked the register what it thought about an
        # instrument fifteen days before it was screened. `resolve()` raising
        # `EligibilityNotYetAssessed` there is the register working — a
        # screening does not apply backwards (open item #48) — so the fixture
        # was wrong, not the rule. Using the record's own date keeps this test
        # correct for every record added after it.
        answer = registry.resolve(asset_id=asset_id, venue=venue,
                                  as_of=record.assessed_on)
        assert any("G1-CERT" in e for e in answer.exclusions), (
            f"{asset_id}/{venue} answered without naming G1-CERT"
        )
        # Interim records may permit exposure; none may read as APPROVED,
        # and none may claim certification.
        assert record.status is not Status.APPROVED
        assert record.certification_level is not CertificationLevel.CERTIFIED

    # G1 being ready is not permission to tell anyone outside engineering
    # that AMOS is Sharia-compliant. That claim stays blocked.
    from adaptive_apex.compliance.g1_cert import (
        Audience, ClaimPosture, ComplianceClaim, evaluate_g1_cert)

    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.EXTERNAL),
        registry)
    assert verdict.triggered is True
    assert verdict.blocks is True


# --------------------------------------------------------- gate wiring (M5)


def _instrument(**overrides) -> InstrumentSpec:
    fields = dict(
        symbol="BTC-USD", asset_class="crypto", instrument_type="spot",
        venue="kraken", sharia_approved=True,
    )
    fields.update(overrides)
    return InstrumentSpec(**fields)


def test_gate_resolves_the_interim_btc_usd_record_as_allowed_and_eligible():
    gate = ShariaComplianceGate()
    decision = gate.evaluate(_instrument(), as_of=date(2026, 6, 15))

    assert isinstance(decision, ComplianceDecision)
    assert decision.allowed is True
    assert decision.eligible is True


def test_gate_raises_for_an_instrument_venue_with_no_eligibility_record():
    """A2-4: unknown eligibility must never resolve to eligible. Today's
    behaviour before this milestone was the opposite — anything not
    explicitly `sharia_approved=True` silently resolved to False, and
    anything not in the registry at all had no representation."""
    gate = ShariaComplianceGate()
    with pytest.raises(EligibilityAbsent):
        gate.evaluate(_instrument(venue="coinbase"), as_of=date(2026, 6, 15))


def test_gate_still_blocks_on_leverage_even_though_eligible():
    gate = ShariaComplianceGate()
    decision = gate.evaluate(
        _instrument(uses_leverage=True), as_of=date(2026, 6, 15)
    )
    assert decision.allowed is False
    assert decision.reason == "LEVERAGE_NOT_ALLOWED"
    # Eligible per the registry; blocked for an unrelated contract-mechanics
    # reason. The two are independent axes, not conflated into one boolean.
    assert decision.eligible is True


def test_gate_blocks_and_reports_unknown_when_the_interim_record_expires():
    gate = ShariaComplianceGate()
    decision = gate.evaluate(_instrument(), as_of=date(2027, 1, 1))
    assert decision.allowed is False
    assert decision.reason == "ELIGIBILITY_EXPIRED"
    assert decision.eligible is None


def test_production_registry_g1_evidence_is_now_complete():
    """**Rewritten 2026-07-30**, replacing `test_production_registry_g1_is_
    unpassable`, in the same change that rewired `g1_ready()`.

    The old test asserted G1 could not pass "no matter how the rest of the
    build progresses", on the grounds that `ruling_authority=None` made it
    unsatisfiable by construction. The ratified amendment moved that
    requirement to G1-CERT, and the shipped record now carries the Approval
    Pack as a stored, versioned `source_ref` at SCREENED — which is exactly
    what redefined-G1 asks for.

    So the assertion flips, and the flip is the point of the change rather
    than a relaxation of it: screening is something engineering can complete,
    and it has been completed.
    """
    ready, blockers = build_default_registry().g1_ready()
    assert ready is True
    assert blockers == []


def test_g1_evidence_being_ready_is_not_the_same_as_g1_being_passed():
    """The distinction that keeps the test above from being dangerous.

    `g1_ready()` answers "is the registry evidence in place". Conferring a
    gate is a governance act recorded in `config/system.yaml`'s
    `gates_passed`, and nothing in the registry can perform it. Reading a True
    from `g1_ready()` as "G1 passed" would be the same error the authority
    model's 'a declared stage is not self-certifying' rule exists to prevent.
    """
    from adaptive_apex.config import get_governance_config, load_yaml
    from adaptive_apex.governance.authority import Gate, position_from_config

    ready, _ = build_default_registry().g1_ready()
    assert ready is True

    shipped = position_from_config(
        get_governance_config(load_yaml("config/system.yaml")))
    assert shipped.gates_passed == ()
    assert Gate.G1 not in shipped.gates_passed


def test_the_shipped_record_still_cannot_satisfy_g1_cert():
    """DR02's safeguard S1 survives the amendment intact — it just bites in a
    different place. An empty `ruling_authority` no longer blocks the
    screening gate; it still blocks the compliance claim, so the interim list
    cannot become the compliance basis."""
    from adaptive_apex.compliance.g1_cert import (
        Audience, ClaimPosture, ComplianceClaim, evaluate_g1_cert)

    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.EXTERNAL),
        build_default_registry())
    assert verdict.triggered is True
    assert verdict.blocks is True


# NOTE (merge 2026-08-05): two orphan assertion lines from pre-merge master
# ("assert ready is False" / "assert blockers") sat here. They were the tail
# of master's test_production_registry_g1_is_unpassable, whose head the merge
# had already replaced with the worktree's rewritten test. Left in place by an
# over-literal union resolution, they attached to the function above and broke
# it with NameError. Removed as the merge artifact they are — this is not a
# governance decision and discards no content: the superseded assertion those
# lines made survives in full in
# test_open_item_1_deferral_is_safe_only_while_production_discloses_it below,
# which is deliberately retained and deliberately failing.


def test_production_registry_resolves_isus_ibkr_conditional():
    """ISUS/ibkr was registered 2026-07-31 to supersede SPUS/ibkr for the
    open item #36 probe trade (SPUS found structurally ineligible from this
    UK account on a PRIIPs KID basis, unrelated to Sharia screening).
    SPUS's own record stays registered (not Sharia-blocked, only
    venue-blocked) — this only asserts ISUS resolves, not that SPUS is
    removed."""
    registry = build_default_registry()
    answer = registry.resolve(asset_id="ISUS", venue="ibkr", as_of=date(2026, 8, 4))
    assert answer.effective_status == Status.CONDITIONAL
    assert answer.may_open_new is True
    assert answer.ruling_authority is None
