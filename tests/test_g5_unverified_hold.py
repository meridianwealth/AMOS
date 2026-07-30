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
    RegistryMisuse,
    UnverifiedHoldRuling,
    g5_ready,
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
    ready, blockers = g5_ready(unverified_hold_ruling())
    assert ready is False
    assert blockers
    assert "unverified-hold period is unset" in blockers[0]


def test_g5_defaults_to_refusing_when_given_nothing():
    """Fail-closed. A caller who supplies no ruling must not get a pass by
    omission — the failure mode worth designing out is the one where
    forgetting to pass an argument silently authorises capital."""
    assert g5_ready()[0] is False


def test_g5_is_ready_once_a_real_ruling_exists():
    ready, blockers = g5_ready(_ruling())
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


def test_the_production_model_refuses_g5_today():
    """The load-bearing test. DR02 asks for the condition to be wired into the
    gate, so claiming G5 must be *refused*, not merely reported elsewhere."""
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
    ready, blockers = g5_ready(unverified_hold_ruling())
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
