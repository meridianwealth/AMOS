"""Conformance suite for the AMOS eligibility registry (Milestone 5),
adapted from the Meridian reference `eligibility_registry/test_eligibility.py`
into pytest style, plus the wiring tests for `ShariaComplianceGate` and the
production `build_default_registry()` DR02 interim record.

Two tests carry this milestone's stated Definition of Done directly:
  * test_e1_unknown_asset_raises_rather_than_returning_a_boolean
  * test_e9_g1_unpassable_while_no_record_carries_a_ruling_authority
The rest exercise the AMOS status/evidence/levels model this milestone ports,
and the compliance-gate wiring on top of it.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from adaptive_apex.compliance.eligibility_registry import (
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


def test_e9_g1_unpassable_while_no_record_carries_a_ruling_authority():
    """DoD: 'a second proves g1_ready() returns (False, [...]) while
    ruling_authority is empty on every record, however many records exist.'"""
    r = _registry()
    ready, blockers = r.g1_ready()
    assert ready is False
    assert blockers
    assert "4 of 4 records" in blockers[0]  # however many records exist
    assert "no ruling" in blockers[0]


def test_e9b_g1_unready_on_an_empty_registry_too():
    ready, blockers = EligibilityRegistry().g1_ready()
    assert ready is False
    assert "empty" in blockers[0]


# ------------------------------------------------------------------------ E10


def test_e10_missing_authority_is_declared_on_every_answer_not_omitted():
    r = _registry()
    a = r.resolve(asset_id="NVDA", venue="ibkr", as_of=TODAY)
    assert a.exclusions
    assert "no Sharia authority" in a.exclusions[0]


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
    """
    registry = build_default_registry()

    ready, blockers = registry.g1_ready()
    assert ready is False
    assert blockers
    assert any("ruling authority" in b for b in blockers)

    # Every record, not merely the first one sampled.
    for (asset_id, venue), record in registry._records.items():
        assert record.ruling_authority is None
        answer = registry.resolve(asset_id=asset_id, venue=venue, as_of=date(2026, 8, 5))
        assert any("no Sharia authority" in e for e in answer.exclusions), (
            f"{asset_id}/{venue} answered without declaring the missing authority"
        )
        # Interim records may permit exposure; none may read as APPROVED.
        assert record.status is not Status.APPROVED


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


def test_production_registry_g1_is_unpassable():
    """The production registry ships with exactly the DR02 interim record —
    ruling_authority=None — so G1 cannot pass no matter how the rest of the
    build progresses. This is deliberate (DR02 S1), not a gap to close here."""
    ready, blockers = build_default_registry().g1_ready()
    assert ready is False
    assert blockers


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
