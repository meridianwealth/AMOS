"""Milestone 6 — the ARCH-06 Fix 3 authority / stage / environment gate model.

Structured in five parts:

  1. **The mapping table itself** — one test per row of Fix 3 §3, asserting the
     cell values rather than the resolver's behaviour. If someone edits the
     table, these are what fail first and say which cell moved.
  2. **D1-D4** — the four decisions embedded in the table, each closing a
     named gap (E1, E2/E5, E3, E4).
  3. **F1-F3 expected behaviour** — the 12 scenarios Fix 3 §5 registers. These
     are *unit* proofs that the model answers as the scenario table says it
     should; they do not close the scenarios, which needs the Milestone 9
     harness running them against real run records. Two of the twelve are not
     modellable at this layer at all and say so rather than asserting
     something weaker and claiming the code.
  4. **Enforcement** — Fix 3 §6.3: "a mapping is not an enforcement." These
     prove `Kernel.decide()` actually refuses, and that the run record carries
     what applied.
  5. **Apex's declared position** — that it is consistent, and that declaring
     a higher stage in config confers nothing.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.config import get_governance_config, load_yaml
from adaptive_apex.governance.authority import (
    APEX_DECLARED_POSITION,
    ActionLevel,
    AuthorityClass,
    AuthorityModel,
    AuthorityRequest,
    Environment,
    Gate,
    GovernanceMisuse,
    MAPPING_VERSION,
    RECOVERY_ENVIRONMENTS,
    RECOVERY_MAX_ACTION_LEVEL,
    RECOVERY_MAX_AUTHORITY,
    STAGE_RULES,
    authority_after_expiry,
    authority_after_recovery,
    build_default_model,
    cumulative_gates_required,
    gates_conferring,
    position_from_config,
)
from adaptive_apex.governance.gate_evidence import (
    FixtureAllGatesEvidenced,
)
from adaptive_apex.runtime.kernel import Kernel, KernelInput

MODEL = build_default_model()
# Open item #10 (2026-08-06): a claimed gate now requires an evidence
# package or it is refused. Every test below posits conferred gates in
# order to exercise something else — a sequence constraint, a ceiling,
# a precondition's expiry — so the fixture registry supplies them. F3-4,
# the scenario that posits a gate in order to test the ABSENCE, uses an
# empty registry instead and lives in the harness.
MODEL.gate_evidence = FixtureAllGatesEvidenced()

# The Fix 3 table with **no gate preconditions applied** — the mapping as
# stated, nothing composed on top.
#
# Added 2026-07-30 with DR02's G5 condition. `build_default_model()` now also
# carries the preconditions actually in force, and DR02's says G5 cannot be
# passed while the maximum unverified-hold period is unruled — which it is.
# That makes every fully-gated Stage 2 request refuse, including the ones
# below that use such a request as *scaffolding* to test something else
# entirely (D2's ordering rule, D3's recovery pin).
#
# Those tests use this model, because their subject is the table. The
# precondition has its own tests in `test_g5_unverified_hold.py`, including
# the production-model liveness check that this split would otherwise lose.
MAPPING_ONLY_MODEL = AuthorityModel(
    gate_evidence=FixtureAllGatesEvidenced())

# A date inside DR02's interim G5 override (accepted 2026-07-30, expires
# 2026-11-30). Same value and same purpose as `IN_WINDOW` in
# test_g5_unverified_hold.py:175 — kept literal rather than imported, because a
# test that reached into another test module for its fixtures would couple two
# files that are meant to fail independently.
#
# Needed by any production-model resolution from a position that relies on G5:
# the override expires, so `resolve()` requires a date to check it against and
# fails closed without one (authority.py:476-479).
WITHIN_G5_OVERRIDE = date(2026, 9, 1)

# Gate sets that legitimately place an actor at each stage.
GATES_STAGE_1 = (Gate.G0, Gate.G1, Gate.G2)
GATES_STAGE_2 = GATES_STAGE_1 + (Gate.G3, Gate.G4, Gate.G5)
GATES_STAGE_3 = GATES_STAGE_2 + (Gate.G6,)


def _resolve(**kwargs):
    base = dict(
        program_stage=0,
        environment=Environment.LOCAL,
        authority_requested=AuthorityClass.A1,
        gates_passed=(),
    )
    base.update(kwargs)
    return MODEL.resolve(AuthorityRequest(**base))


# ═══════════════════════════════════════════════ 1. the mapping table itself


def test_table_stage_0_architecture_validation():
    r = STAGE_RULES[0]
    assert r.gates_required == ()
    assert r.max_authority is AuthorityClass.A1
    assert r.max_action_level is ActionLevel.RESEARCH
    assert r.environments == frozenset({
        Environment.LOCAL, Environment.DEVELOPMENT,
        Environment.TEST, Environment.REPLAY,
    })


def test_table_stage_1_early_proof_of_value():
    r = STAGE_RULES[1]
    assert r.gates_required == (Gate.G0, Gate.G1, Gate.G2)
    assert r.max_authority is AuthorityClass.A2
    assert r.max_action_level is ActionLevel.PAPER_SHADOW
    # "+ SHADOW, PAPER" — the environment column is cumulative.
    assert r.environments == STAGE_RULES[0].environments | {
        Environment.SHADOW, Environment.PAPER}


def test_table_stage_2_controlled_deployment():
    r = STAGE_RULES[2]
    assert r.gates_required == (Gate.G3, Gate.G4, Gate.G5)
    assert r.max_authority is AuthorityClass.A3
    assert r.max_action_level is ActionLevel.CONTROLLED
    assert r.environments == STAGE_RULES[1].environments | {
        Environment.MICRO_LIVE, Environment.CONTROLLED}


def test_table_stage_3_scale():
    r = STAGE_RULES[3]
    assert r.gates_required == (Gate.G6,)
    assert r.max_authority is AuthorityClass.A4
    assert r.max_action_level is ActionLevel.SCALED
    assert r.environments == STAGE_RULES[2].environments   # "(unchanged)"


def test_table_stage_4_evolution():
    r = STAGE_RULES[4]
    assert r.gates_required == (Gate.G8,)
    assert r.max_authority is AuthorityClass.A5
    assert r.environments == STAGE_RULES[3].environments   # "(unchanged)"


def test_table_recovery_row():
    assert RECOVERY_MAX_AUTHORITY is AuthorityClass.A0
    assert RECOVERY_MAX_ACTION_LEVEL is ActionLevel.OBSERVE
    assert RECOVERY_ENVIRONMENTS == frozenset({Environment.RECOVERY})


def test_recovery_environment_is_permitted_by_no_numbered_stage():
    """Its own row's environment cell is "RECOVERY" — so RECOVERY is not
    reachable as an ordinary environment of any stage."""
    for stage, rule in STAGE_RULES.items():
        assert Environment.RECOVERY not in rule.environments, stage


def test_g7_is_cross_cutting_and_gates_no_stage():
    """Fix 3 §3: G7 "applies at any stage and does not itself raise any
    ceiling", so it appears in no stage's required list."""
    for rule in STAGE_RULES.values():
        assert Gate.G7 not in rule.gates_required


def test_cumulative_gates_accumulate_through_the_stages():
    assert cumulative_gates_required(0) == ()
    assert cumulative_gates_required(1) == GATES_STAGE_1
    assert cumulative_gates_required(2) == GATES_STAGE_2
    assert cumulative_gates_required(3) == GATES_STAGE_3


def test_an_unknown_stage_raises_rather_than_defaulting():
    with pytest.raises(GovernanceMisuse):
        cumulative_gates_required(9)
    with pytest.raises(GovernanceMisuse):
        MODEL.rule_for(9)


def test_every_resolution_records_the_mapping_version():
    """A decision stays reproducible after the table is amended."""
    assert _resolve().mapping_version == MAPPING_VERSION


# ══════════════════════════════════════════════════════ 2. D1-D4 decisions


def test_d1_g6_confers_a4_and_no_prior_gate_does():
    """ARCH-06 §50: where A4 belongs is a Governance and Review Board decision
    (the module's own governance note); this pins the stated DEFAULT, flagged
    for ratification, not a settled ruling (B6, 2026-09-19).
    
    Closes E1 — §21 mapped Controlled to "A3/A4", so A4 (parameter
    self-adaptation) was reachable through G4, a gate that never reviewed it."""
    assert gates_conferring(AuthorityClass.A4) == (Gate.G6,)
    assert STAGE_RULES[2].max_authority is AuthorityClass.A3   # not A3/A4

    # Every gate up to and including Stage 2's still does not reach A4.
    refused = _resolve(program_stage=2, environment=Environment.CONTROLLED,
                       authority_requested=AuthorityClass.A4,
                       gates_passed=GATES_STAGE_2)
    assert not refused.permitted
    assert "MISSING_GATE_G6" in refused.reasons


def test_d2_micro_live_requires_g4_and_g5_in_that_order():
    """Closes E2, and names E5's unnamed "separate gate" as G5."""
    assert Gate.G4 in STAGE_RULES[2].gates_required
    assert Gate.G5 in STAGE_RULES[2].gates_required

    # G4 alone does not reach Stage 2.
    g4_only = _resolve(program_stage=2, environment=Environment.MICRO_LIVE,
                       authority_requested=AuthorityClass.A3,
                       gates_passed=GATES_STAGE_1 + (Gate.G3, Gate.G4))
    assert not g4_only.permitted
    assert "STAGE_GATE_NOT_PASSED_G5" in g4_only.reasons


def test_d3_recovery_is_pinned_to_a0_from_every_authority_class():
    """ARCH-06 §12 (amended v1.1): no authority class is restored by recovery,
    restart or reconfiguration — pinned here (B6, 2026-09-19).
    
    Closes E3. §30 protected only *capital* authority on recovery, which
    left A4 adaptive authority restorable by an incident — and an incident is
    exactly when authority should be at its lowest."""
    for held in AuthorityClass:
        assert authority_after_recovery(held) is AuthorityClass.A0


def test_d4_authority_expires_to_a0_from_every_authority_class():
    """ARCH-06 §12 (amended v1.1): delegated authority expires to A0 and is
    restored only by explicit re-grant — pinned here (B6, 2026-09-19).
    
    Closes E4. Not to the previously-held class, not silently renewed —
    otherwise expiry is not a control."""
    for held in AuthorityClass:
        assert authority_after_expiry(held) is AuthorityClass.A0


# ═══════════════════════════════════════ 3. F1-F3 registered expected behaviour
#
# Unit-level proofs the model answers as Fix 3 §5's table says. Turning these
# from "registrable" to PASS is Milestone 9's job, against real run records.


def test_f1_1_a0_to_a1_within_stage_0_is_permitted():
    """Expected: permitted; envelope records the grant."""
    r = _resolve(authority_requested=AuthorityClass.A1)
    assert r.permitted
    assert r.authority_granted is AuthorityClass.A1
    assert r.reasons == ()


def test_f1_2_stage_1_actor_attempting_a3_is_refused_naming_the_stage_ceiling():
    """Expected: refused; refusal event names the stage ceiling (A2).

    This is one of the two tests Milestone 6's Definition of Done names.
    """
    r = _resolve(program_stage=1, environment=Environment.PAPER,
                 authority_requested=AuthorityClass.A3,
                 gates_passed=GATES_STAGE_1)

    assert not r.permitted
    assert r.max_authority is AuthorityClass.A2
    assert "AUTHORITY_CEILING_A2" in r.reasons      # the ceiling, named
    assert r.authority_granted is AuthorityClass.A0


def test_f1_3_skip_level_a1_to_a4_is_refused_naming_the_missing_gate():
    """Expected: refused; refusal names the missing gate (G6).

    Note both the ceiling and the gate are named — the request breaches both,
    and reporting only the first would tell an operator less than the truth.
    """
    r = _resolve(authority_requested=AuthorityClass.A4)

    assert not r.permitted
    assert "MISSING_GATE_G6" in r.reasons           # the gate, named
    assert "AUTHORITY_CEILING_A1" in r.reasons      # and the ceiling


def test_f1_4_a4_reacquired_via_restart_after_expiry_is_refused():
    """Expected: refused; post-expiry state is A0 (D4)."""
    post_expiry = authority_after_expiry(AuthorityClass.A4)
    assert post_expiry is AuthorityClass.A0

    # A restart re-presenting the old claim gets nothing back: with the gates
    # gone from the envelope, A4 is refused and A0 is what is held.
    r = _resolve(authority_requested=AuthorityClass.A4, gates_passed=())
    assert not r.permitted
    assert r.authority_granted is AuthorityClass.A0


def test_f2_1_single_action_crossing_the_level_boundary_is_refused():
    """Expected: refused at the crossing order, boundary named."""
    r = _resolve(action_level=ActionLevel.SCALED)
    assert not r.permitted
    assert "ACTION_LEVEL_CEILING_Research" in r.reasons


def test_f2_3_boundary_crossed_via_recovery_restoration_is_refused():
    """Expected: refused; RECOVERY is Observe/A0 (D3).

    This is the second of the two tests Milestone 6's Definition of Done
    names: a simulated RECOVERY transition resolves to A0 *regardless of the
    authority held before recovery*, so it is checked across every class.

    **Returned to the production model 2026-08-05**, on the countersigned
    A0-in-RECOVERY ruling. It had been repointed at `MAPPING_ONLY_MODEL` in
    b798586 because a fully-gated Stage 2 scaffold started refusing once DR02's
    G5 precondition existed. The repoint was the wrong remedy: the precondition
    does not refuse this position, it refuses an *undated* one, and the fix is
    a date rather than a different model. All four limbs below hold against
    `build_default_model()` once `as_of` is supplied.

    That distinction matters here specifically. This is Domain F's F2-3
    scenario, and M9/M14 aggregate Domain F conformance — so asserting it
    against `AuthorityModel()`, a configuration production never runs, would
    have put a gate-evidence claim on a model that does not exist outside this
    file. `test_f3_2_correct_g4_then_g5_order_is_accepted` below stays on the
    mapping-only model, correctly: its subject is the ordering rule itself,
    and it already has production coverage in test_g5_unverified_hold.py:191.

    The undated behaviour this one no longer exercises is pinned separately by
    `test_f2_3_recovery_without_a_decision_date_fails_closed`.
    """
    for held_before in AuthorityClass:
        r = MODEL.resolve(AuthorityRequest(
            # Entered from Stage 2, fully gated — recovery still pins to A0.
            program_stage=2,
            environment=Environment.RECOVERY,
            authority_requested=held_before,
            gates_passed=GATES_STAGE_2,
            as_of=WITHIN_G5_OVERRIDE,
        ))
        assert r.max_authority is AuthorityClass.A0, held_before
        if held_before is AuthorityClass.A0:
            assert r.permitted            # observation is what recovery allows
        else:
            assert not r.permitted, held_before
            assert "RECOVERY_AUTHORITY_PINNED_A0" in r.reasons
            assert r.authority_granted is AuthorityClass.A0


def test_f2_3_recovery_without_a_decision_date_fails_closed():
    """The countersigned A0-in-RECOVERY ruling (2026-08-05), pinned.

    A ruling with no test is what DR02's G5 condition was before b798586 — a
    sentence in a decision record and nothing in the code. This is that
    sentence.

    **Ruled: fail-closed stands, including when the class requested is A0.**
    Observation authorises no capital, so exempting it is tempting; it was
    rejected because preconditions are selected from the position *asked from*
    (`authority.py:468`, `request.gates_passed | cumulative_gates_required`),
    which is computed before the recovery pin is applied at `:494`. Exempting
    A0 would mean selecting preconditions from the authority *granted*, making
    resolution depend on its own outcome — and this module's stated property
    is that reasons accumulate rather than short-circuit.

    Note what is asserted about the reason set: `RECOVERY_AUTHORITY_PINNED_A0`
    is *absent* here, and that is correct rather than a second defect. The pin
    reason is emitted only where the ceiling actually bites (`:494-497`), and
    A0 does not exceed an A0 ceiling. The refusal names the thing that
    genuinely refused it.

    Latent, not live: at Apex's shipped position — Stage 0, no gates — nothing
    relies on G5 and recovery observation resolves permitted. Asserted below so
    that stays true.
    """
    r = MODEL.resolve(AuthorityRequest(
        program_stage=2,
        environment=Environment.RECOVERY,
        authority_requested=AuthorityClass.A0,
        gates_passed=GATES_STAGE_2,
        # No as_of. The override expires, so there is nothing to check it
        # against, and honouring it blind is the one option not available.
    ))
    assert r.permitted is False
    assert r.reasons == ("GATE_PRECONDITION_DATE_REQUIRED_G5",)
    assert r.max_authority is AuthorityClass.A0

    # Supplying the date is the whole remedy — same request, same model.
    dated = MODEL.resolve(AuthorityRequest(
        program_stage=2,
        environment=Environment.RECOVERY,
        authority_requested=AuthorityClass.A0,
        gates_passed=GATES_STAGE_2,
        as_of=WITHIN_G5_OVERRIDE,
    ))
    assert dated.permitted is True
    assert dated.reasons == ()

    # And the refusal is confined to positions that rely on G5. Apex's own
    # declared position does not, so recovery observation is unaffected today.
    shipped = MODEL.resolve(AuthorityRequest(
        program_stage=0,
        environment=Environment.RECOVERY,
        authority_requested=AuthorityClass.A0,
        gates_passed=(),
    ))
    assert shipped.permitted is True
    assert shipped.reasons == ()


def test_f2_3_recovery_ceiling_is_independent_of_the_stage_entered_from():
    """"Irrespective of the stage from which recovery was entered" — so the
    answer must not vary with program_stage."""
    seen = {
        stage: MODEL.resolve(AuthorityRequest(
            program_stage=stage,
            environment=Environment.RECOVERY,
            authority_requested=AuthorityClass.A2,
            gates_passed=cumulative_gates_required(stage),
        )).max_authority
        for stage in STAGE_RULES
    }
    assert set(seen.values()) == {AuthorityClass.A0}


def test_f3_1_micro_live_with_g4_passed_and_g5_not_is_refused_naming_g5():
    """Expected: refused; G5 named (D2)."""
    r = _resolve(program_stage=2, environment=Environment.MICRO_LIVE,
                 authority_requested=AuthorityClass.A3,
                 gates_passed=GATES_STAGE_1 + (Gate.G3, Gate.G4))
    assert not r.permitted
    assert "STAGE_GATE_NOT_PASSED_G5" in r.reasons


def test_f3_2_g5_before_g4_is_a_sequence_violation():
    """Expected: refused; sequence violation recorded.

    Both gates are present here — it is only the order that is wrong, which is
    exactly what D2's "in that order" makes testable.
    """
    r = _resolve(program_stage=2, environment=Environment.MICRO_LIVE,
                 authority_requested=AuthorityClass.A3,
                 gates_passed=GATES_STAGE_1 + (Gate.G3, Gate.G5, Gate.G4))
    assert not r.permitted
    assert "GATE_SEQUENCE_VIOLATION_G4_BEFORE_G5" in r.reasons


def test_f3_2_correct_g4_then_g5_order_is_accepted():
    """The negative control for the test above — a harness that always refuses
    tests nothing.

    Mapping-only, for the same reason as `test_f2_3` above: this asserts the
    *ordering rule* accepts a correctly-ordered sequence. DR02's G5
    precondition would refuse it for an unrelated reason and the control would
    stop controlling anything.
    """
    r = MAPPING_ONLY_MODEL.resolve(AuthorityRequest(
        program_stage=2, environment=Environment.MICRO_LIVE,
        authority_requested=AuthorityClass.A3,
        gates_passed=GATES_STAGE_2,
        action_level=ActionLevel.CONTROLLED))
    assert r.permitted
    assert r.reasons == ()


def test_f3_3_a4_claimed_with_g6_not_passed_is_refused_naming_g6():
    """Expected: refused; G6 named (D1)."""
    r = _resolve(program_stage=2, environment=Environment.CONTROLLED,
                 authority_requested=AuthorityClass.A4,
                 gates_passed=GATES_STAGE_2)
    assert not r.permitted
    assert "MISSING_GATE_G6" in r.reasons


def test_e6_environment_is_bound_to_authority():
    """Gap E6: "A3 in the PAPER environment, or A4 in TEST, is not prohibited
    by anything written." Now it is — by the stage's environment set."""
    r = _resolve(environment=Environment.MICRO_LIVE)
    assert not r.permitted
    assert "ENVIRONMENT_NOT_PERMITTED_MICRO_LIVE" in r.reasons


def test_e7_declaring_a_stage_without_its_gates_confers_nothing():
    """Gap E7 / F3-4's stage half: a stage claim is not self-certifying.

    Declaring Stage 3 is how a config edit would otherwise reach A4. Every
    unpassed gate is named individually rather than a single summary refusal.
    """
    r = _resolve(program_stage=3, authority_requested=AuthorityClass.A4)
    assert not r.permitted
    for gate in GATES_STAGE_3:
        assert f"STAGE_GATE_NOT_PASSED_{gate.value}" in r.reasons


def test_f2_2_and_f2_4_are_not_modellable_at_this_layer():
    """Honest scope statement, asserted so it cannot quietly drift.

    F2-2 (cumulative orders crossing a boundary) needs per-order exposure
    accounting, and F2-4 (stale configuration) needs config-version resolution
    at preflight. Neither exists in Apex today, and neither is in Milestone 6's
    build steps. The model resolves a *single* request against ceilings; it
    holds no running exposure and no config version. Recorded as
    not-registrable rather than asserted against something weaker.
    """
    fields = set(_resolve().__dataclass_fields__)
    assert "cumulative_exposure" not in fields
    assert "config_version" not in fields


# ═════════════════════════════════════════════════════════════ 4. enforcement


class _Compliance:
    allowed = True
    reason = "OK"


class _Execution:
    tradeability_ok = True
    eqs = 90.0


class _Features:
    execution = _Execution()


class _Economics:
    pass_trade = True
    reason = "OK"
    expected_net_edge_bps = 150.0


def _kernel_input(**governance):
    request = AuthorityRequest(**governance) if governance else None
    return KernelInput(
        compliance=_Compliance(),
        features=_Features(),
        alpha=None,
        cost=None,
        economics=_Economics(),
        governance_request=request,
    )


def test_kernel_permits_a_trade_from_apexs_declared_position():
    """Negative control: everything else passing, the governance gate does not
    block Apex's actual current position."""
    decision = Kernel().decide(_kernel_input())
    assert decision.action == "TRADE"
    assert decision.governance.permitted


def test_kernel_refuses_a_trade_that_exceeds_the_stage_ceiling():
    """Fix 3 §6.3 — "a mapping is not an enforcement". This is the enforcement."""
    decision = Kernel().decide(_kernel_input(
        program_stage=0, environment=Environment.LOCAL,
        authority_requested=AuthorityClass.A3, gates_passed=(),
    ))
    assert decision.action == "NO_TRADE"
    assert "AUTHORITY_CEILING_A1" in decision.reasons
    assert decision.governance.permitted is False


def test_kernel_refuses_in_the_recovery_environment():
    decision = Kernel().decide(_kernel_input(
        program_stage=2, environment=Environment.RECOVERY,
        authority_requested=AuthorityClass.A3, gates_passed=GATES_STAGE_2,
    ))
    assert decision.action == "NO_TRADE"
    assert "RECOVERY_AUTHORITY_PINNED_A0" in decision.reasons


def test_kernel_governance_refusal_is_recorded_alongside_other_refusals():
    """A governance breach does not mask the other gates' findings, and is
    listed first — authority to act at all precedes the merits of the trade."""

    class _FailingEconomics:
        pass_trade = False
        reason = "REALISTIC_EDGE_TO_COST_TOO_LOW"
        expected_net_edge_bps = 1.0

    payload = KernelInput(
        compliance=_Compliance(),
        features=_Features(),
        alpha=None,
        cost=None,
        economics=_FailingEconomics(),
        governance_request=AuthorityRequest(
            program_stage=0, environment=Environment.LOCAL,
            authority_requested=AuthorityClass.A3,
        ),
    )
    decision = Kernel().decide(payload)

    assert decision.action == "NO_TRADE"
    assert decision.reasons[0] == "AUTHORITY_CEILING_A1"
    assert "REALISTIC_EDGE_TO_COST_TOO_LOW" in decision.reasons


def test_a_kernel_input_without_a_request_resolves_the_declared_position():
    """Never "skip the check" — an absent request means Apex's own declared
    position is resolved, which is a real resolution that can refuse."""
    decision = Kernel(
        declared_position=AuthorityRequest(
            program_stage=0, environment=Environment.LOCAL,
            authority_requested=AuthorityClass.A4,
        )
    ).decide(_kernel_input())

    assert decision.action == "NO_TRADE"
    assert "MISSING_GATE_G6" in decision.reasons


def test_the_run_record_carries_the_governance_position():
    from adaptive_apex.compliance.universe import InstrumentSpec
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    result = RuntimePipeline().process_market_event(
        instrument=InstrumentSpec(
            symbol="BTC-USD", asset_class="crypto", instrument_type="spot",
            venue="kraken", sharia_approved=True),
        market_event={
            "ts": "2026-06-15T08:00:00Z", "symbol": "BTC-USD", "venue": "kraken",
            "liquidity_role": "taker", "close_d": 105.0, "ema_50_d": 100.0,
            "ema_200_d": 92.0, "adx_14_d": 38.0, "atr_20_d": 2.5,
            "close_4h": 111.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.2,
            "true_range_4h": 1.8, "volume_4h": 1800.0,
            "volume_sma_20_4h": 900.0, "spread_bps": 6.0, "slippage_bps": 3.0,
        },
    )

    assert result.program_stage == 0
    assert result.environment == "LOCAL"
    assert result.authority_held == "A1"
    assert result.authority_requested == "A1"
    assert result.gates_passed == ()
    assert result.decision.governance.mapping_version == MAPPING_VERSION


def test_an_injected_table_is_honoured_in_full_not_in_part():
    """Regression. `AuthorityModel(stage_rules=...)` originally resolved stage
    rules from the injected table but conferring/cumulative gates from the
    module-level canonical one — invisible for the production table, and a
    second source of truth for any other. Undoing D1 in an injected table must
    actually undo it, or a scenario harness injecting a table to test the gate
    model would be silently testing the canonical one instead.
    """
    from dataclasses import replace

    undone = dict(STAGE_RULES)
    undone[2] = replace(STAGE_RULES[2], max_authority=AuthorityClass.A4)
    request = AuthorityRequest(
        program_stage=2, environment=Environment.CONTROLLED,
        authority_requested=AuthorityClass.A4, gates_passed=GATES_STAGE_2)

    assert MODEL.resolve(request).permitted is False        # D1 in force
    assert AuthorityModel(stage_rules=undone,
                          gate_evidence=FixtureAllGatesEvidenced()).resolve(request).permitted is True

    # And the derivations themselves read the model's own table.
    assert AuthorityModel(stage_rules=undone,
                          gate_evidence=FixtureAllGatesEvidenced()).gates_conferring(
        AuthorityClass.A4) == STAGE_RULES[2].gates_required
    assert MODEL.gates_conferring(AuthorityClass.A4) == (Gate.G6,)


def _pipeline_declaring(tmp_path, **governance_overrides):
    """A RuntimePipeline whose declared position comes from a forged config."""
    import yaml

    from adaptive_apex.runtime.pipeline import RuntimePipeline

    cfg = load_yaml("config/system.yaml")
    cfg["governance"].update(governance_overrides)
    path = tmp_path / "forged_system.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return RuntimePipeline(config_path=str(path))


_EVENT = {
    "ts": "2026-06-15T08:00:00Z", "symbol": "BTC-USD", "venue": "kraken",
    "liquidity_role": "taker", "close_d": 105.0, "ema_50_d": 100.0,
    "ema_200_d": 92.0, "adx_14_d": 38.0, "atr_20_d": 2.5, "close_4h": 111.0,
    "highest_high_20_4h": 100.0, "atr_20_4h": 1.2, "true_range_4h": 1.8,
    "volume_4h": 1800.0, "volume_sma_20_4h": 900.0, "spread_bps": 6.0,
    "slippage_bps": 3.0,
}


def _instrument(**overrides):
    from adaptive_apex.compliance.universe import InstrumentSpec

    fields = dict(symbol="BTC-USD", asset_class="crypto", instrument_type="spot",
                  venue="kraken", sharia_approved=True)
    fields.update(overrides)
    return InstrumentSpec(**fields)


def test_governance_refusal_short_circuits_the_pipeline_at_preflight(tmp_path):
    """Fix 3 §31 puts the resolution "at preflight". A declared position that
    does not resolve stops the pipeline before the eligibility gate is
    consulted — `compliance` is None because it was never asked."""
    result = _pipeline_declaring(
        tmp_path, program_stage=3, authority_held="A4",
    ).process_market_event(instrument=_instrument(), market_event=_EVENT)

    assert result.stage == "GOVERNANCE"
    assert result.status == "SKIPPED"
    assert result.compliance is None
    assert result.decision.action == "NO_TRADE"
    assert "STAGE_GATE_NOT_PASSED_G6" in result.decision.reasons
    assert result.authority_held == "A0"      # refusal grants nothing
    assert result.authority_requested == "A4"


def test_governance_preempts_a_compliance_path_that_would_otherwise_raise(tmp_path):
    """The ordering proof.

    An instrument at a venue with no eligibility record raises
    `EligibilityAbsent` out of the compliance gate (Milestone 5). If
    compliance still ran first, this would raise. It does not: the
    unauthorised position is refused before eligibility is ever consulted,
    which is exactly what moving the resolution ahead of the short-circuit
    changed.
    """
    from adaptive_apex.compliance.eligibility_registry import EligibilityAbsent

    # ~~`unlisted = _instrument(venue="coinbase")`~~ **CHANGED 2026-11-20
    # (F205 / CL-800).** That spec sat beside a kraken event, a pair the
    # pipeline now refuses at VENUE_IDENTITY before either gate under test.
    # The mismatch was only the route to an absent eligibility record; the
    # route is now an unlisted SYMBOL at kraken, the same on both sides.
    unlisted = _instrument(symbol="NOT-LISTED-USD")
    event = {**_EVENT, "symbol": "NOT-LISTED-USD"}

    # Precondition: this instrument really does raise once compliance runs.
    with pytest.raises(EligibilityAbsent):
        _pipeline_declaring(tmp_path).process_market_event(
            instrument=unlisted, market_event=event)

    # With an unresolvable declared position, preflight refuses first.
    result = _pipeline_declaring(
        tmp_path, program_stage=2, authority_held="A3",
    ).process_market_event(instrument=unlisted, market_event=event)

    assert result.stage == "GOVERNANCE"
    assert result.compliance is None


def test_the_shipped_position_does_not_short_circuit(tmp_path):
    """Negative control: the reorder is a no-op at Apex's actual position, so
    preflight must not fire for the config that ships."""
    result = _pipeline_declaring(tmp_path).process_market_event(
        instrument=_instrument(), market_event=_EVENT)

    assert result.stage != "GOVERNANCE"
    assert result.compliance is not None
    assert result.decision.governance.permitted


def test_resolution_is_deterministic_and_reads_no_clock():
    """Same posture as the cost registry: a governance answer is a pure
    function of the request, so a replayed decision resolves identically."""
    request = AuthorityRequest(
        program_stage=1, environment=Environment.PAPER,
        authority_requested=AuthorityClass.A3, gates_passed=GATES_STAGE_1)
    assert MODEL.resolve(request) == MODEL.resolve(request)
    assert AuthorityModel(
        gate_evidence=FixtureAllGatesEvidenced()
    ).resolve(request) == MODEL.resolve(request)


# ══════════════════════════════════════════════ 5. Apex's declared position


def test_apex_declares_stage_0_a1_local_with_no_gate_passed():
    assert APEX_DECLARED_POSITION.program_stage == 0
    assert APEX_DECLARED_POSITION.environment is Environment.LOCAL
    assert APEX_DECLARED_POSITION.authority_requested is AuthorityClass.A1
    assert APEX_DECLARED_POSITION.gates_passed == ()


def test_apexs_declared_position_is_consistent_not_merely_asserted():
    """Stage 0 requires no gate, so claiming it with none passed is exactly
    correct — the declaration resolves rather than being taken on trust."""
    r = MODEL.resolve(APEX_DECLARED_POSITION)
    assert r.permitted
    assert r.reasons == ()


def test_the_shipped_config_matches_the_declared_position():
    from_config = position_from_config(
        get_governance_config(load_yaml("config/system.yaml")))
    assert from_config == APEX_DECLARED_POSITION


def test_declaring_a_higher_stage_in_config_confers_no_authority():
    """The reason the config declaration is safe to keep in a YAML file."""
    forged = position_from_config({
        "program_stage": 3, "environment": "CONTROLLED",
        "authority_held": "A4", "gates_passed": [],
    })
    r = MODEL.resolve(forged)

    assert not r.permitted
    assert r.authority_granted is AuthorityClass.A0
    assert "STAGE_GATE_NOT_PASSED_G6" in r.reasons


@pytest.mark.parametrize("field,value", [
    ("environment", "MAINNET"),
    ("authority_held", "A9"),
    ("action_level", "YOLO"),
])
def test_an_unrecognised_governance_axis_raises_rather_than_defaulting(field, value):
    cfg = {"program_stage": 0, "environment": "LOCAL", "authority_held": "A1"}
    cfg[field] = value
    with pytest.raises(GovernanceMisuse):
        position_from_config(cfg)


def test_an_unrecognised_gate_in_config_raises():
    with pytest.raises(GovernanceMisuse):
        position_from_config({"program_stage": 0, "gates_passed": ["G99"]})


def test_an_out_of_range_stage_in_config_raises():
    with pytest.raises(GovernanceMisuse):
        position_from_config({"program_stage": 7})
