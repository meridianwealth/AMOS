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
    g5_precondition_basis,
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
from adaptive_apex.governance.gate_evidence import (
    FixtureAllGatesEvidenced,
)

RULED_ON = date(2026, 7, 30)
AUTHORITY = "Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board"

GATES_STAGE_2 = (Gate.G0, Gate.G1, Gate.G2, Gate.G3, Gate.G4, Gate.G5)


def _ruling(max_days: int = 30) -> UnverifiedHoldRuling:
    return UnverifiedHoldRuling(
        max_days=max_days, ruling_authority=AUTHORITY, ruled_on=RULED_ON)


def _evidenced(model: AuthorityModel) -> AuthorityModel:
    """Attach fixture gate evidence to a production-shaped model.

    Open item #10 (built 2026-08-06) made a claimed gate require an evidence
    package. Every test in this file posits G0-G5 as conferred in order to
    exercise DR02's G5 PRECONDITION — a different rule entirely — so the
    fixture supplies them. Tests that are about the evidence requirement itself
    live in `tests/test_gate_evidence.py` and use the real, empty registry.
    """
    model.gate_evidence = FixtureAllGatesEvidenced()
    return model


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
    return AuthorityModel(gate_evidence=FixtureAllGatesEvidenced(),
                          gate_preconditions={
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
    r = _evidenced(build_default_model()).resolve(_stage_2_request())
    assert r.permitted is False
    assert "GATE_PRECONDITION_DATE_REQUIRED_G5" in r.reasons
    assert r.authority_granted is AuthorityClass.A0


def test_the_precondition_applies_to_gates_relied_on_not_merely_listed():
    """The condition attaches to the gate, not to the act of naming it.

    Checked past the override's expiry and with G5 omitted from
    `gates_passed`: the expired-precondition reason must still appear, since a
    Stage 2 claim relies on G5 whether or not it lists it. Dropping a gate from
    the list must never be a route around its precondition.
    """
    r = _evidenced(build_default_model()).resolve(_stage_2_request(
        gates_passed=(Gate.G0, Gate.G1, Gate.G2, Gate.G3, Gate.G4),
        as_of=AFTER_EXPIRY))
    assert r.permitted is False
    assert "GATE_PRECONDITION_EXPIRED_G5" in r.reasons


# ═══════════════════════ the interim override — Stages 2 and 3 unblocked


IN_WINDOW = date(2026, 9, 1)
AFTER_EXPIRY = date(2026, 12, 1)


# The model no longer takes a date at all: the basis lives on the
# precondition, the expiry is evaluated per-resolution against
# `AuthorityRequest.as_of`. A model built once at process start therefore
# still expires correctly, instead of freezing the answer at startup.
def _live_model() -> AuthorityModel:
    return _evidenced(build_default_model())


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

    r = _live_model().resolve(AuthorityRequest(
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
    r = _live_model().resolve(_stage_2_request(as_of=IN_WINDOW))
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
    r = _live_model().resolve(_stage_2_request(as_of=AFTER_EXPIRY))
    assert r.permitted is False
    assert "GATE_PRECONDITION_EXPIRED_G5" in r.reasons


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

    **Corrected 2026-08-05.** This docstring previously claimed to carry the
    production-model coverage that `test_authority_model.py` gave up when its
    two Stage 2 scaffolding tests moved to the mapping-only model. It does not:
    `_model_with_g5(satisfied=True)` is a hand-built model with a forged
    precondition, not `build_default_model()`, so it cannot witness anything
    about production. The claim was false as written.

    The production-model re-coverage is real, and it is
    `test_stages_2_and_3_are_unblocked_under_the_interim_override` at line 191
    of this file — `_live_model()` is `build_default_model()`, and its first
    parametrisation is exactly that Stage 2 request shape. See DR04 (vault
    `03-decisions/`), which is the ruling this correction came out of.

    What this test does cover, and it is worth covering: the condition is
    *capable* of opening. A gate that could only ever refuse is
    indistinguishable from a bug.
    """
    r = _model_with_g5(satisfied=True).resolve(_stage_2_request())
    assert r.permitted is True
    assert r.reasons == ()


def test_stage_0_and_stage_1_are_untouched_by_the_condition():
    """R3's deferral is explicitly *"before Stage 2"*, so the condition must
    not reach back and block anything below it — including Apex's own declared
    position, which is where this would be noticed as a break."""
    model = _evidenced(build_default_model())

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
    r = _evidenced(build_default_model()).resolve(APEX_DECLARED_POSITION)
    assert r.permitted is True
    assert r.reasons == ()


# ══════════════════════════════════════════════════ wiring and provenance


def test_the_canonical_precondition_reads_compliance_not_a_local_copy():
    """One answer to "is the period set", not two. If this ever drifts from
    `g5_ready()` the codebase has re-grown R-002's shape in a new place."""
    canonical = canonical_gate_preconditions()[Gate.G5]
    satisfied, reason, note, expires_on = g5_precondition_basis(
        unverified_hold_ruling(), interim_hold_policy())
    assert canonical.satisfied is satisfied
    assert canonical.reason == reason
    assert canonical.note == note
    assert canonical.expires_on == expires_on
    assert "DR02" in canonical.source


def test_the_bare_model_applies_no_preconditions():
    """`AuthorityModel()` stays a pure statement of Fix 3's table. Composition
    is an explicit act, so a precondition can never arrive by accident in a
    context that only meant to ask what the mapping says."""
    assert AuthorityModel().gate_preconditions == {}
    assert AuthorityModel(
        gate_evidence=FixtureAllGatesEvidenced()
    ).resolve(_stage_2_request()).permitted is True


def test_resolution_stays_deterministic():
    model = _evidenced(build_default_model())
    assert model.resolve(_stage_2_request()) == model.resolve(_stage_2_request())


# ═════════════════════════ end to end — Stage 2 through the real pipeline


def _pipeline_declaring(tmp_path, **governance_overrides):
    """A RuntimePipeline whose declared position comes from a forged config.
    Same helper shape as `test_authority_model.py`."""
    import yaml

    from adaptive_apex.config import load_yaml
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    cfg = load_yaml("config/system.yaml")
    cfg["governance"].update(governance_overrides)
    path = tmp_path / "forged_system.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    # Fixture gate evidence, added 2026-08-06 (open item #10). These tests
    # forge a config declaring Stage 2 with G0-G5 in order to exercise DR02's
    # G5 PRECONDITION and its date threading. Production now refuses a
    # config-declared gate that carries no evidence package — which is #10
    # working, and is asserted directly in
    # `test_the_production_pipeline_refuses_a_config_declared_gate` below
    # rather than being allowed to silently disable these.
    return RuntimePipeline(
        config_path=str(path),
        authority_model=_evidenced(build_default_model()))


_EVENT_IN_WINDOW = {
    "ts": "2026-09-01T08:00:00Z", "symbol": "BTC-USD", "venue": "kraken",
    "liquidity_role": "taker", "close_d": 105.0, "ema_50_d": 100.0,
    "ema_200_d": 92.0, "adx_14_d": 38.0, "atr_20_d": 2.5, "close_4h": 111.0,
    "highest_high_20_4h": 100.0, "atr_20_4h": 1.2, "true_range_4h": 1.8,
    "volume_4h": 1800.0, "volume_sma_20_4h": 900.0, "spread_bps": 6.0,
    "slippage_bps": 3.0,
}
_EVENT_AFTER_EXPIRY = dict(_EVENT_IN_WINDOW, ts="2026-12-01T08:00:00Z")

_STAGE_2_CONFIG = dict(
    program_stage=2, environment="MICRO_LIVE", authority_held="A3",
    action_level="Controlled",
    gates_passed=["G0", "G1", "G2", "G3", "G4", "G5"],
)


def _instrument(**overrides):
    from adaptive_apex.compliance.universe import InstrumentSpec
    fields = dict(symbol="BTC-USD", asset_class="crypto",
                  instrument_type="spot", venue="kraken", sharia_approved=True)
    fields.update(overrides)
    return InstrumentSpec(**fields)


def test_stage_2_resolves_through_the_pipeline_inside_the_window(tmp_path):
    """The actual deliverable, end to end rather than at the model.

    A pipeline declaring Stage 2 must get past preflight — the date the
    override is checked against comes from the market event, so this also
    proves the threading works rather than only that the model would permit
    it if asked correctly.
    """
    result = _pipeline_declaring(tmp_path, **_STAGE_2_CONFIG).process_market_event(
        instrument=_instrument(), market_event=_EVENT_IN_WINDOW)

    assert result.stage != "GOVERNANCE"
    assert result.compliance is not None      # the gate was actually consulted
    assert result.decision.governance.permitted
    assert result.authority_held == "A3"


def test_the_pipeline_records_that_the_pass_was_an_override(tmp_path):
    """The qualification has to survive the trip into the run record, or the
    audit trail shows an unqualified Stage 2 grant."""
    result = _pipeline_declaring(tmp_path, **_STAGE_2_CONFIG).process_market_event(
        instrument=_instrument(), market_event=_EVENT_IN_WINDOW)

    notes = result.decision.governance.notes
    assert notes
    assert "G5_PASSED_ON_INTERIM_OVERRIDE" in notes[0]
    assert "NOT a Sharia ruling" in notes[0]


def test_the_pipeline_refuses_stage_2_once_the_override_has_expired(tmp_path):
    """Same config, a later event. The date comes from the market event, so a
    replay of December data refuses even though the process is the same one
    that permitted September — which is the whole reason the expiry is
    evaluated per-decision rather than at construction."""
    result = _pipeline_declaring(tmp_path, **_STAGE_2_CONFIG).process_market_event(
        instrument=_instrument(), market_event=_EVENT_AFTER_EXPIRY)

    assert result.stage == "GOVERNANCE"
    assert result.status == "SKIPPED"
    assert result.compliance is None
    assert "GATE_PRECONDITION_EXPIRED_G5" in result.decision.reasons
    assert result.authority_held == "A0"


def test_one_process_gives_different_answers_either_side_of_the_expiry(tmp_path):
    """The bug this design avoids, stated as a test: a model built once must
    not freeze the expiry answer at construction."""
    pipeline = _pipeline_declaring(tmp_path, **_STAGE_2_CONFIG)

    before = pipeline.process_market_event(
        instrument=_instrument(), market_event=_EVENT_IN_WINDOW)
    after = pipeline.process_market_event(
        instrument=_instrument(), market_event=_EVENT_AFTER_EXPIRY)

    assert before.decision.governance.permitted is True
    assert after.decision.governance.permitted is False


def test_the_production_pipeline_refuses_a_config_declared_gate(tmp_path):
    """The counterpart to `_pipeline_declaring`'s fixture, and the reason that
    fixture is not a way of disabling open item #10.

    Every other pipeline test in this file injects a model carrying fixture
    evidence, so none of them would notice if the evidence requirement were
    removed. This one uses the PRODUCTION default: the same forged Stage-2
    config, and the same event that those tests get a permitted resolution
    for, must be refused — because `config/system.yaml` is trivially editable
    and a gate it declares has nothing behind it.
    """
    import yaml

    from adaptive_apex.config import load_yaml
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    cfg = load_yaml("config/system.yaml")
    cfg["governance"].update(_STAGE_2_CONFIG)
    path = tmp_path / "forged_system.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    result = RuntimePipeline(config_path=str(path)).process_market_event(
        instrument=_instrument(), market_event=_EVENT_IN_WINDOW)

    assert result.stage == "GOVERNANCE"
    assert result.authority_held == "A0", "refusal grants nothing"
    reasons = result.decision.reasons
    assert any(r.startswith("GATE_EVIDENCE_ABSENT_") for r in reasons), reasons
    # All six declared gates are named, not just the first one found.
    for gate in ("G0", "G1", "G2", "G3", "G4", "G5"):
        assert f"GATE_EVIDENCE_ABSENT_{gate}" in reasons
