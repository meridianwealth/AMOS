"""
DR02's G5 condition, wired 2026-07-30.

    "G5 shall not pass while the maximum unverified-hold period is unset.
     A condition on the gate, not a reminder. G5 authorises non-zero capital,
     which is precisely the point at which R3's reasoning expires. Wiring it
     into the gate means the deferral cannot outlive its own basis."

R3 defers the whole unverified-hold question on the basis that no capital is
deployed before Stage 2 — a paper position holds no asset and earns no income,
so there is nothing to divest and nothing to purify. G5 is the gate that
authorises non-zero capital. It is therefore the exact moment R3's basis
expires, and the condition has to bite there or the deferral outlives its own
justification.

These tests come in the same shape as the G1-CERT pair: one proving the
condition blocks where it should, one proving the gate is a gate rather than a
permanent refusal. A condition that can only ever refuse would be
indistinguishable from a mistake.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.compliance.eligibility_registry import (
    INTERIM_HOLD_EXPIRES_ON,
    InterimHoldPolicy,
    RegistryMisuse,
    UnverifiedHoldRuling,
    g5_ready,
    interim_hold_policy,
    unverified_hold_ruling,
)
from adaptive_apex.governance.authority import (
    ActionLevel,
    AuthorityClass,
    AuthorityModel,
    AuthorityRequest,
    Environment,
    Gate,
    GatePrecondition,
    build_default_model,
    canonical_gate_preconditions,
)

RULED_ON = date(2026, 7, 30)
AUTHORITY = "Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board"

GATES_STAGE_2 = (Gate.G0, Gate.G1, Gate.G2, Gate.G3, Gate.G4, Gate.G5)


def _ruling(max_days: int = 30) -> UnverifiedHoldRuling:
    return UnverifiedHoldRuling(
        max_days=max_days, ruling_authority=AUTHORITY, ruled_on=RULED_ON)


def _stage_2_request(**overrides) -> AuthorityRequest:
    fields = dict(
        program_stage=2,
        environment=Environment.MICRO_LIVE,
        authority_requested=AuthorityClass.A3,
        gates_passed=GATES_STAGE_2,
        action_level=ActionLevel.CONTROLLED,
    )
    fields.update(overrides)
    return AuthorityRequest(**fields)


def _model_with_g5(satisfied: bool) -> AuthorityModel:
    return AuthorityModel(gate_preconditions={
        Gate.G5: GatePrecondition(
            gate=Gate.G5, satisfied=satisfied,
            reason="" if satisfied else "period unset", source="DR02")})


# ══════════════════════════════════════════════ the condition itself


def test_the_production_unverified_hold_period_is_unset():
    """DR02 carries this to the Sharia authority as item 2, and no authority is
    appointed. Unset is the honest answer, and it is represented by absence
    rather than by a sentinel number."""
    assert unverified_hold_ruling() is None


def test_g5_is_not_ready_while_the_period_is_unset():
    ready, blockers, _ = g5_ready(unverified_hold_ruling())
    assert ready is False
    assert blockers
    assert "unverified-hold period is unset" in blockers[0]


def test_g5_defaults_to_refusing_when_given_nothing():
    """Fail-closed. A caller who supplies no ruling must not get a pass by
    omission — the failure mode worth designing out is the one where
    forgetting to pass an argument silently authorises capital."""
    assert g5_ready()[0] is False


def test_g5_is_ready_once_a_real_ruling_exists():
    ready, blockers, _ = g5_ready(_ruling())
    assert ready is True
    assert blockers == []


# ------------------------------------------------- what counts as a ruling


def test_a_ruling_needs_a_named_credentialed_authority():
    """Same guard as every other `ruling_authority` in the registry: DR02 lists
    this as carried *to the Sharia authority*, so a period set by anybody else
    is not the thing DR02 is waiting for."""
    with pytest.raises(RegistryMisuse):
        UnverifiedHoldRuling(
            max_days=30, ruling_authority="Mr. Mufti", ruled_on=RULED_ON)


@pytest.mark.parametrize("bad_days", [0, -1, -30])
def test_a_non_positive_period_is_not_a_ruling(bad_days):
    """Zero or negative must not be usable as a stand-in for "unset" — that
    would be two meanings in one field, and something downstream would
    eventually compare against it as a real period."""
    with pytest.raises(RegistryMisuse, match="positive"):
        UnverifiedHoldRuling(
            max_days=bad_days, ruling_authority=AUTHORITY, ruled_on=RULED_ON)


def test_a_boolean_is_not_a_day_count():
    """`True` is an int in Python and would otherwise pass as a one-day
    period."""
    with pytest.raises(RegistryMisuse, match="whole number"):
        UnverifiedHoldRuling(
            max_days=True, ruling_authority=AUTHORITY, ruled_on=RULED_ON)


# ══════════════════════════ the gate itself — "a condition, not a reminder"


def test_the_gate_refuses_when_no_decision_date_is_supplied():
    """Fail-closed at the gate, not only in `g5_ready`.

    The interim override expires. A caller that never says when "now" is
    cannot have its expiry checked, and an override honoured without checking
    its expiry is an override with no expiry — which is the exact thing DR02's
    condition exists to prevent, one level up. So no date means no pass.
    """
    r = build_default_model().resolve(_stage_2_request())
    assert r.permitted is False
    assert "GATE_PRECONDITION_UNMET_G5" in r.reasons
    assert r.authority_granted is AuthorityClass.A0


def test_declaring_stage_2_without_listing_g5_is_refused_too():
    """The condition attaches to the gate, not to the act of naming it. A
    Stage 2 claim relies on G5 whether or not it lists it, so omitting it must
    not be a way around the precondition."""
    r = build_default_model().resolve(
        _stage_2_request(gates_passed=(Gate.G0, Gate.G1, Gate.G2, Gate.G3, Gate.G4)))
    assert r.permitted is False
    assert "GATE_PRECONDITION_UNMET_G5" in r.reasons


# ═══════════════════════ the interim override — Stages 2 and 3 unblocked


IN_WINDOW = date(2026, 9, 1)
AFTER_EXPIRY = date(2026, 12, 1)


def _live_model(as_of: date) -> AuthorityModel:
    return build_default_model(as_of=as_of)


@pytest.mark.parametrize("stage,env,auth,act", [
    (2, Environment.MICRO_LIVE, AuthorityClass.A3, ActionLevel.CONTROLLED),
    (3, Environment.CONTROLLED, AuthorityClass.A4, ActionLevel.SCALED),
])
def test_stages_2_and_3_are_unblocked_under_the_interim_override(
        stage, env, auth, act):
    """The deliverable: G5 no longer refuses through Stage 3.

    Accepted 2026-07-30 by the named governance authority, on an
    own-capital-only basis, expiring 2026-11-30.
    """
    from adaptive_apex.governance.authority import cumulative_gates_required

    r = _live_model(IN_WINDOW).resolve(AuthorityRequest(
        program_stage=stage, environment=env, authority_requested=auth,
        gates_passed=cumulative_gates_required(stage), action_level=act,
        as_of=IN_WINDOW))
    assert r.permitted is True
    assert r.reasons == ()


def test_the_override_pass_is_recorded_rather_than_silent():
    """A pass on an override and a pass on a ruling must never look the same.

    The note rides on the resolution, so the run record carries *how* G5
    passed. Without this the audit trail would show a permitted Stage 2 with
    nothing distinguishing it from one backed by a real scholarly ruling —
    which is the screened/compliant conflation all over again, at the gate
    layer instead of the record layer.
    """
    r = _live_model(IN_WINDOW).resolve(_stage_2_request(as_of=IN_WINDOW))
    assert r.permitted is True
    assert r.notes
    note = r.notes[0]
    assert "G5_PASSED_ON_INTERIM_OVERRIDE" in note
    assert "NOT a Sharia ruling" in note
    assert "Hussain" in note
    assert "NOTE:" in r.summary()


def test_the_override_expires_and_the_gate_closes_again():
    """The expiry is the whole reason this is acceptable. DR02's own
    justification for wiring the condition in is that the deferral cannot
    outlive its basis; an override with no live expiry recreates that."""
    r = _live_model(AFTER_EXPIRY).resolve(_stage_2_request(as_of=AFTER_EXPIRY))
    assert r.permitted is False
    assert "GATE_PRECONDITION_UNMET_G5" in r.reasons


def test_the_override_expiry_matches_the_screening_record_it_rides_on():
    """It cannot outlive the eligibility record underneath it."""
    from adaptive_apex.compliance.eligibility_registry import BTC_USD_EXPIRES_ON
    assert INTERIM_HOLD_EXPIRES_ON == BTC_USD_EXPIRES_ON


def test_a_real_ruling_supersedes_the_override_and_needs_no_date():
    """Once the Sharia authority rules, the override is irrelevant — the real
    thing is not an expiring stand-in and does not need an `as_of` to be
    honoured."""
    ready, blockers, note = g5_ready(_ruling(), interim_hold_policy(), None)
    assert ready is True
    assert blockers == []
    assert note == ""


# ------------------------------------- the override is not a Sharia ruling


def test_the_interim_policy_populates_no_ruling_authority_anywhere():
    """The load-bearing separation. An operator can accept a risk; only an
    appointed Sharia authority can issue a ruling."""
    policy = interim_hold_policy()
    assert not hasattr(policy, "ruling_authority")
    assert "Hussain" in policy.accepted_by
    # And nothing about the override touches the eligibility record.
    from adaptive_apex.compliance.eligibility_registry import build_default_registry
    rec = build_default_registry().records[("BTC-USD", "kraken")]
    assert rec.ruling_authority is None
    assert unverified_hold_ruling() is None


def test_the_accepted_by_field_still_refuses_a_bare_title():
    """Weaker than a ruling is not the same as unaccountable — a governance
    signatory must still be a named, identifiable person."""
    with pytest.raises(RegistryMisuse):
        InterimHoldPolicy(
            max_days=30, accepted_by="Mr. Mufti",
            accepted_on=RULED_ON, expires_on=INTERIM_HOLD_EXPIRES_ON,
            basis="x")


def test_an_interim_policy_must_actually_expire():
    with pytest.raises(RegistryMisuse, match="expire"):
        InterimHoldPolicy(
            max_days=30, accepted_by=AUTHORITY, accepted_on=RULED_ON,
            expires_on=RULED_ON, basis="x")


def test_an_interim_policy_cannot_be_accepted_for_external_capital():
    """The basis of the acceptance is that the person bearing the risk is the
    person accepting it. Outside capital breaks that, and then only a ruling
    will do — the same boundary G1-CERT draws."""
    with pytest.raises(RegistryMisuse, match="own-capital-only"):
        InterimHoldPolicy(
            max_days=30, accepted_by=AUTHORITY, accepted_on=RULED_ON,
            expires_on=INTERIM_HOLD_EXPIRES_ON, basis="x",
            own_capital_only=False)


def test_the_interim_period_is_sourced_not_invented():
    """30 days is Approval Pack v1.0 §6's escalation threshold, not a number
    engineering chose. A field DR02 reserves for a ruling must not be filled
    with an arbitrary figure even provisionally."""
    policy = interim_hold_policy()
    assert policy.max_days == 30
    assert "Approval Pack" in policy.basis
    assert "NOT a Sharia ruling" in policy.basis


def test_the_gate_opens_once_the_period_is_ruled():
    """The liveness half, and the one that stops this being indistinguishable
    from a permanent refusal.

    This also carries the production-model coverage that
    `test_authority_model.py` gave up when its two Stage 2 scaffolding tests
    moved to the mapping-only model: a fully-gated, correctly-ordered Stage 2
    request *is* permitted, once the only thing blocking it is resolved.
    """
    r = _model_with_g5(satisfied=True).resolve(_stage_2_request())
    assert r.permitted is True
    assert r.reasons == ()


def test_stage_0_and_stage_1_are_untouched_by_the_condition():
    """R3's deferral is explicitly *"before Stage 2"*, so the condition must
    not reach back and block anything below it — including Apex's own declared
    position, which is where this would be noticed as a break."""
    model = build_default_model()

    stage_0 = model.resolve(AuthorityRequest(
        program_stage=0, environment=Environment.LOCAL,
        authority_requested=AuthorityClass.A1, gates_passed=(),
        action_level=ActionLevel.RESEARCH))
    assert stage_0.permitted is True

    stage_1 = model.resolve(AuthorityRequest(
        program_stage=1, environment=Environment.PAPER,
        authority_requested=AuthorityClass.A2,
        gates_passed=(Gate.G0, Gate.G1, Gate.G2),
        action_level=ActionLevel.PAPER_SHADOW))
    assert stage_1.permitted is True


def test_the_shipped_position_still_resolves():
    """The same negative control M6 used for the preflight reorder: whatever
    this change does, it must be a no-op at the position Apex actually
    declares."""
    from adaptive_apex.governance.authority import APEX_DECLARED_POSITION
    r = build_default_model().resolve(APEX_DECLARED_POSITION)
    assert r.permitted is True
    assert r.reasons == ()


# ══════════════════════════════════════════════════ wiring and provenance


def test_the_canonical_precondition_reads_compliance_not_a_local_copy():
    """One answer to "is the period set", not two. If this ever drifts from
    `g5_ready()` the codebase has re-grown R-002's shape in a new place."""
    canonical = canonical_gate_preconditions()[Gate.G5]
    ready, blockers, _ = g5_ready(
        unverified_hold_ruling(), interim_hold_policy(), None)
    assert canonical.satisfied is ready
    assert canonical.reason == (blockers[0] if blockers else "")
    assert "DR02" in canonical.source


def test_the_bare_model_applies_no_preconditions():
    """`AuthorityModel()` stays a pure statement of Fix 3's table. Composition
    is an explicit act, so a precondition can never arrive by accident in a
    context that only meant to ask what the mapping says."""
    assert AuthorityModel().gate_preconditions == {}
    assert AuthorityModel().resolve(_stage_2_request()).permitted is True


def test_resolution_stays_deterministic():
    model = build_default_model()
    assert model.resolve(_stage_2_request()) == model.resolve(_stage_2_request())
