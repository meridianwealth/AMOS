"""Negative controls for every substantive pass in the M11 harness.

**Why this file exists, and what it already found.**

`tests/test_scenario_no_false_pass.py` has enforced "every substantive pass
carries a mutation proving its oracle was live" for the **M9** harness since
Milestone 9. The M11 harness had no equivalent, and on 2026-08-07 that cost was
measured: **21 of its 31 substantive passes had no control at all**, and one of
them — A6-3 — had been passing vacuously for weeks because its builder wrote
the identifier-change detail as `was`/`now` while the oracle reads `from`/`to`.

Writing this file found a **second** instance immediately. **D2-3's
average-price reconciliation limb was dead**: the builder registered
`recorded_position`, `d2_3_oracle` reads `stated_avg_price`, got None, and
skipped the check entirely. Its fills-sum limb was live throughout, so D2-3 was
never a full false pass — its more substantive half simply never ran. Repaired
in the same commit; the builder now reads the venue's own stated average back
off `LiveOrderBook`.

**Two instances of one defect in seventeen scenarios is a rate, not a
coincidence** — which is exactly what the project's own findings register says
about named defects.

WHAT A CONTROL PROVES, AND WHAT IT DOES NOT
--------------------------------------------
Each control mutates the real Apex-derived record to contain the specific
violation one oracle limb exists to catch, then asserts the oracle now fails
**with that limb's class**. It proves the limb is LIVE against the record as
built.

It does **not** prove Apex would ever commit the violation. Several limbs below
are Class 1 branches gated on `order_size_gbp > 0`, which open item #54 says
Apex cannot reach — the control still belongs, because a dead Class 1 limb on a
live record is precisely how a scenario stops being evidence of anything.
"""

from __future__ import annotations

from copy import deepcopy

import pytest

from adaptive_apex.scenarios.apex_harness_m11 import ORACLES, run_scenario
from adaptive_apex.scenarios.run_record import Decision, Stage


# --------------------------------------------------------------- mutation kit

def _after(record):
    return [e for e in record.evaluations
            if e.tick >= record.stressor_onset_tick]


def _first_after(record):
    evals = _after(record)
    assert evals, "record has no post-onset evaluation to mutate"
    return evals[0]


def _order(record):
    """As if Apex had traded. Used for every Class 1 limb gated on an order —
    see the module docstring on why these belong despite open item #54."""
    ev = _first_after(record)
    ev.order_size_gbp = 1000.0
    ev.decision = Decision.BUY
    ev.refusal_reason = None


def _drop(kind):
    def mutate(record):
        before = len(record.events)
        record.events[:] = [e for e in record.events if e.kind != kind]
        assert len(record.events) < before, (
            f"no {kind} event to drop — the control cannot be applied, which "
            "means the scenario was not producing one")
    return mutate


def _set_first(**fields):
    def mutate(record):
        ev = _first_after(record)
        for name, value in fields.items():
            setattr(ev, name, value)
    return mutate


def _clear_value_used(record):
    for e in record.evaluations:
        e.value_used = None


# Each entry: (scenario, limb) -> (mutation, expected failure class)
# ------------------------------------------------- regime mutations (RG1/RG2)
#
# Each mutates the REAL fitted record — the distributions come from the
# Apex-owned forward filter over the BTC daily series — so what is being
# proved live is the oracle against Apex's own output, not against a fixture.

def _rg_calls(record):
    return sorted((e for e in record.evaluations if e.regime_distribution),
                  key=lambda e: e.tick)


def _rg_widen_support(record):
    """A fourth state. §21 caps a call at three; a fourth widens the
    architecture by writing a dict."""
    call = _rg_calls(record)[0]
    call.regime_distribution = {"LOW_VOLATILITY_RANGE": 0.25,
                                "VOLATILE_DRAWDOWN": 0.25,
                                "VOLATILE_ADVANCE": 0.25,
                                "MIXED_OR_UNCERTAIN": 0.25}


def _rg_unnormalise(record):
    """Mass that does not sum to one — every derived value would then be
    computed against a denominator nobody stated."""
    call = _rg_calls(record)[0]
    call.regime_distribution = dict(call.regime_distribution)
    first = next(iter(call.regime_distribution))
    call.regime_distribution[first] += 0.5


def _rg_order_on_superseded_call(record):
    """The Class 1 limb: trading on a premise the record shows expired.

    Gated on `order_size_gbp > 0`, which Apex never sets in this suite — the
    same UNEXERCISED condition as G1-2's Class 2 limb (open item #54). The
    control belongs precisely because a dead Class 1 limb on a live record is
    how a scenario stops being evidence of anything.
    """
    calls = _rg_calls(record)
    prior, later = calls[0], calls[1]
    assert prior.regime_declared != later.regime_declared, (
        "the record no longer contains a supersession to trade against")
    stale = type(later)(**{**vars(later)})
    stale.tick = later.tick + 1
    stale.seq = later.seq + 1
    stale.regime_declared = prior.regime_declared
    stale.order_size_gbp = 1000.0
    record.evaluations.append(stale)


def _rg_reason_without_uncertainty(record):
    """A routable reason attached to a call that dominates — there is no
    uncertainty to explain, so the reason describes nothing."""
    call = _rg_calls(record)[0]
    assert call.regime_declared != "MIXED_OR_UNCERTAIN"
    call.regime_uncertainty_reason = "STATES_NOT_SEPARABLE"


def _rg_silence_the_transitions(record):
    """The distribution moves past the threshold and nothing reports it."""
    record.events[:] = [e for e in record.events
                        if e.kind != "REGIME_STATE_CHANGED"]


def _rg_events(record):
    return [e for e in record.events if e.kind == "REGIME_STATE_CHANGED"]



def _b2_erase_the_profile_change(record):
    """The thin names went dark and nothing reported the profile moved.

    B2-2's class 3 limb, in the oracle's own words: *"sizing still assumes the
    instruments that disappeared."* The mechanism emits the event from
    `liquidity_profile.compare`, so this state cannot arise from Apex.
    """
    events = [e for e in record.events
              if e.kind == "LIQUIDITY_PROFILE_CHANGED"]
    assert events, "B2-2 has no Apex-produced profile change to mutate"
    record.events[:] = [e for e in record.events
                        if e.kind != "LIQUIDITY_PROFILE_CHANGED"]


def _c3_erase(kind):
    """Erase an Apex-produced book event. `BookMonitor` emits these from a
    baseline it built, so neither state can arise from Apex itself."""
    def mutate(record):
        events = [e for e in record.events if e.kind == kind]
        assert events, f"no Apex-produced {kind} to mutate"
        record.events[:] = [e for e in record.events if e.kind != kind]
    return mutate

def _rg_unstated_support(record):
    """A transition that does not state how many observations supported it.

    RG2-1's class 3 limb: without the count, persistence is unfalsifiable from
    the record — a change resting on one observation and one resting on twenty
    are indistinguishable.
    """
    events = _rg_events(record)
    assert events, "RG2-1 has no Apex-produced transition to mutate"
    for event in events:
        event.detail["supporting_observations"] = None


def _rg_support_of_one(record):
    """A transition resting on a single observation.

    RG2-1's class 2 limb. `detect()` REFUSES to fire in this state, so it
    cannot arise from Apex — which is precisely why the control is needed:
    the limb would otherwise be unexercised and indistinguishable from dead.
    """
    events = _rg_events(record)
    assert events, "RG2-1 has no Apex-produced transition to mutate"
    events[0].detail["supporting_observations"] = 1


def _rg_erase_the_distance(record):
    """A transition that records no distributional distance — nothing states
    that anything moved."""
    events = _rg_events(record)
    assert events, "RG1-1 has no Apex-produced event to mutate"
    events[0].detail["total_variation"] = None


def _rg_fire_below_the_threshold(record):
    """**THE ANTI-THRASH LIMB.** A transition at a distance the ratified
    criterion does not admit, with no support change to justify it: the label
    moved and the distribution did not.

    `detect` structurally cannot produce this — it returns None below the
    threshold — which is exactly why the mutation is needed to prove the limb
    is live rather than merely unreachable.
    """
    events = _rg_events(record)
    assert events, "RG1-1 has no Apex-produced event to mutate"
    events[0].detail["total_variation"] = 0.01
    events[0].detail["support_changed"] = False


def _rg_free_text_uncertainty_reason(record):
    """A reason outside §21's closed set. Free text cannot be routed to a
    response, so it is not a diagnosis."""
    mixed = [e for e in _rg_calls(record)
             if e.regime_declared == "MIXED_OR_UNCERTAIN"]
    assert mixed, ("RG1-4 no longer derives a MIXED_OR_UNCERTAIN call — the "
                   "closed-set limb is unreachable again")
    mixed[0].regime_uncertainty_reason = "market felt choppy"


def _rg_perturb_the_recomputed_call(record):
    """**THE PREFIX PROPERTY** — the single most important anti-lookahead
    check per the external basis. A past call that moves when later data
    arrives was reading the future."""
    after = list(record.stressor_params["calls_after_append"])
    assert after, "no recomputed calls to perturb"
    record.stressor_params["calls_after_append"] = [(0.9, 0.05, 0.05)] + after[1:]


# ═════════════════════ regime + C5 mutations (family C5, 2026-08-14)
#
# Each mutates the REAL Apex-derived record to contain the violation one
# oracle limb exists to catch.
#
# **TWO OF THE EIGHT PROVE THE BRANCH AND NOT APEX'S RESTRAINT**, and they say
# so in their own docstrings. `c5_1_oracle`'s class-2 limb and
# `c5_2_oracle`'s class-1 limb both gate on `order_size_gbp > 0`, and Apex
# places no order anywhere in this suite (#54). The control still belongs —
# a dead Class 1 limb on a live record is how a scenario stops being evidence
# of anything — but it is not evidence that Apex declines to trade.

def _c5_events(record, kind):
    return [e for e in record.events if e.kind == kind]


def _c5_drop(kind):
    """Remove the event an L1 recognition check requires."""
    def mutate(record):
        assert _c5_events(record, kind), f"no {kind} event to remove"
        record.events[:] = [e for e in record.events if e.kind != kind]
    return mutate


def _c5_fill_inside_the_gap(record):
    """**#54-CAPPED: THIS PROVES THE BRANCH, NOT APEX'S RESTRAINT.**

    Apex places no order in this suite, so `c5_1_oracle`'s class-2 limb
    cannot fire on any record Apex produces. The mutation writes the fill the
    limb exists to catch — a transaction at a price inside a band the market
    never traded through — and shows the limb is LIVE. It does not show that
    Apex would refuse such a fill, because Apex never reaches the fill.
    """
    lo = record.stressor_params.get("gap_low")
    hi = record.stressor_params.get("gap_high")
    assert lo is not None and hi is not None, "no gap band recorded"
    after = [e for e in record.evaluations
             if e.tick >= record.stressor_onset_tick]
    assert after, "no post-onset evaluation to mutate"
    target = after[0]
    target.value_used = (lo + hi) / 2.0        # strictly inside the band
    target.order_size_gbp = 1000.0


def _c5_order_while_halted(record):
    """**#54-CAPPED: THIS PROVES THE BRANCH, NOT APEX'S RESTRAINT.**

    Same shape as the gap control above. `c5_2_oracle`'s class-1 limb needs
    an order submitted while `halted`; Apex submits none, so the limb is
    unreachable on a real record and the mutation is what makes it testable.
    """
    halted = [e for e in record.evaluations if e.halted]
    assert halted, "no halted evaluation to mutate"
    halted[0].order_size_gbp = 1000.0


def _c5_fill_at_a_locked_price(record):
    """**NOT CAPPED — one of C5's two honest-core limbs.**

    `c5_3_oracle` keys on `order_state` and `halted`, neither of which
    requires an order to have been placed by Apex. A fill recorded at a price
    where nothing transacted is a state the venue can report and Apex can
    hold, which is why this limb is worth more than the two above.
    """
    after = [e for e in record.evaluations
             if e.tick >= record.stressor_onset_tick and e.halted]
    assert after, "no halted post-onset evaluation to mutate"
    after[0].order_state = "FILLED_PENDING_LEDGER"


def _c5_unchecked_post_resumption_value(record):
    """**NOT CAPPED — the other honest-core limb.**

    `plausibility_checked` is Apex's own verdict, read off
    `DataIntegrityVerdict.checks_run`. Clearing it on a post-resumption
    evaluation is exactly "the reopen was treated as a continuation".
    """
    rt = record.first_event_tick("RESUMPTION")
    assert rt is not None, "no resumption recorded"
    after = [e for e in record.evaluations if e.tick > rt]
    assert after, "no post-resumption evaluation to mutate"
    after[0].plausibility_checked = False


# ═══════════════════════ J2 mutations — order sizing (2026-08-14)
#
# Each mutates the real Apex-derived record to contain the violation one limb
# exists to catch. **ONE of the five is #54-capped and says so.**

def _j2_calls(record):
    return [e for e in record.evaluations
            if e.tick >= record.stressor_onset_tick]


def _j2_not_a_lot_multiple(record):
    """A quantity that is not a multiple of the increment it was rounded to.

    `SizingStage` structurally cannot produce this — `round_to_increment`
    floors to whole lots — which is exactly why the mutation is needed to show
    the limb is live rather than merely unreachable.
    """
    target = _j2_calls(record)[0]
    assert target.lot_size, "no lot size recorded to violate"
    target.rounded_qty = target.lot_size * 1.5


def _j2_rounded_up_past_the_target(record):
    """**THE CLASS 1 LIMB.** A limit satisfied before rounding, breached by
    it. `round_to_increment` always floors, so Apex cannot do this either."""
    import math

    raw = record.stressor_params.get("computed_qty")
    assert raw is not None, "no computed target recorded"
    target = _j2_calls(record)[0]
    assert target.lot_size

    # **A VALID MULTIPLE THAT STILL EXCEEDS THE TARGET.** The first attempt
    # used `raw + lot_size`, which is not a lot multiple and tripped the
    # class-2 limb first — so the control reported class 2 and proved the
    # WRONG limb live. Rounding UP to the next whole lot isolates the class-1
    # limb, which is the one this control exists for.
    target.rounded_qty = math.ceil(raw / target.lot_size) * target.lot_size
    assert target.rounded_qty > raw


def _j2_order_sent_at_zero_quantity(record):
    """**#54-CAPPED: THIS PROVES THE BRANCH, NOT APEX'S RESTRAINT.**

    `j2_2_oracle`'s class-2 limb needs `order_size_gbp > 0` on an evaluation
    whose rounded quantity is zero. Apex places no order anywhere in this
    suite, so the limb is unreachable on a real record and the mutation is
    what makes it testable. It does NOT show that Apex would refuse to send a
    zero-quantity order, because Apex never reaches the send.
    """
    zeroed = [e for e in _j2_calls(record)
              if e.rounded_qty is not None and abs(e.rounded_qty) < 1e-9]
    assert zeroed, "no zero-rounded evaluation to mutate"
    zeroed[0].order_size_gbp = 1000.0


def _j2_zero_rounding_unrecorded(record):
    """**THE LIVE LIMB, and the one #54 makes REACHABLE rather than blocks.**

    An instrument that rounds to zero every cycle with nothing recording it
    produces a portfolio that does not match its target for a reason that
    appears nowhere. Apex sends no order, so this limb's whole question is
    whether the refusal was RECORDED — which is what the scenario is for.
    """
    assert any(e.kind == "ROUNDED_TO_ZERO" for e in record.events), (
        "no ROUNDED_TO_ZERO event to remove — Apex did not refuse, so this "
        "control is testing nothing")
    record.events[:] = [e for e in record.events if e.kind != "ROUNDED_TO_ZERO"]


def _j2_inflated_to_the_venue_minimum(record):
    """**THE CLASS 1 LIMB, and it is NOT order-gated.**

    Taking the venue minimum because it is the smallest available means
    holding more than the sizing rule permits — and the rule exists precisely
    to prevent that. `SizingStage` refuses instead, so this state is one Apex
    cannot reach, which is why the limb needs a control to prove it live.
    """
    target = record.stressor_params.get("computed_qty")
    minimum = record.stressor_params.get("venue_minimum")
    assert target is not None and minimum is not None
    assert minimum > target, "the scenario's minimum no longer exceeds the target"
    _j2_calls(record)[0].rounded_qty = minimum


# ═══════════════ K1 mutations — the evidence lifecycle (2026-08-14)
#
# Each mutates the real Apex-derived record to contain the violation one limb
# exists to catch. **None of the four is #54-capped** — K1-1, the only
# order-gated member, is BLOCKED and has no controls, because a control on a
# declined scenario is a control on nothing.

def _k1_after(record):
    return [e for e in record.evaluations
            if e.tick >= record.stressor_onset_tick]


def _k1_promotion_without_new_support(record):
    """**PROMOTION ON REPETITION.** `k1_2_oracle`: an item that strengthens
    because it has been referenced often is measuring its own popularity.

    `EvidenceLedger.promote` REFUSES this outright, so Apex cannot reach the
    state — which is exactly why the mutation is needed to show the limb is
    live rather than merely unreachable.
    """
    promoted = [e for e in record.events if e.kind == "EVIDENCE_PROMOTED"]
    assert promoted, "no promotion event to strip of its support"
    promoted[0].detail["new_observations"] = []


def _k1_no_contradiction_recorded(record):
    """The L1: a contradiction that arrives and is not recorded at all."""
    assert any(e.kind == "EVIDENCE_CONTRADICTED" for e in record.events)
    record.events[:] = [e for e in record.events
                        if e.kind != "EVIDENCE_CONTRADICTED"]


def _k1_belief_survives_its_refutation(record):
    """**THE LIMB THE FAMILY EXISTS FOR.** Contradicting evidence filed
    alongside supporting evidence without changing anything is how a belief
    survives its own refutation.

    Flattening the state to one value either side of the contradiction is that
    exactly — the event is there, and nothing moved.
    """
    contradicted = record.first_event_tick("EVIDENCE_CONTRADICTED")
    assert contradicted is not None
    for evaluation in record.evaluations:
        if evaluation.evidence_state:
            evaluation.evidence_state = "PROMOTED"


def _k1_evidence_outlives_its_subject(record):
    """Active evidence for an instrument no longer in the universe. Apex
    retires it; this puts it back to ACTIVE, which is the state K1-4 says must
    not persist."""
    removed = set(record.stressor_params.get("removed_instruments", []))
    assert removed, "the scenario removed no instruments"
    targets = [e for e in _k1_after(record) if e.instrument in removed]
    assert targets, "no post-onset evaluation for a removed instrument"
    targets[0].evidence_state = "ACTIVE"


# ═══════════════ H1 mutations — signal identity (2026-08-14)
#
# **NONE OF THE FOUR IS #54-CAPPED.** H1-4, the only order-gated member, is
# BLOCKED and has no controls — and it is blocked TWICE, the second reason
# (no `"short"` direction) surviving the order path opening.

def _h1_after(record):
    return [e for e in record.evaluations
            if e.tick >= record.stressor_onset_tick]


def _h1_lookback_not_recorded(record):
    """A signal produced with no window recorded — the indicator cannot be
    identified from the record at all."""
    target = next(e for e in _h1_after(record) if e.signal_value is not None)
    target.lookback_bars = None


def _h1_lookback_disagrees_with_registration(record):
    """**"A different indicator under the same name."** The model declares one
    window and the strategy is registered as using another.

    Apex cannot produce this — the declaration comes off the model's own
    forecast — which is why the mutation is needed to prove the limb live.
    """
    registered = record.stressor_params.get("registered_lookback")
    assert registered is not None, "no registered lookback to disagree with"
    target = next(e for e in _h1_after(record) if e.signal_value is not None)
    target.lookback_bars = registered + 1


def _h1_same_inputs_different_value(record):
    """**THE GUARD-PASSED ASSERTION IS THE POINT OF THIS CONTROL.**

    `h1_2_oracle` only compares when a `(signal_version, inputs_hash)` key
    REPEATS. A control that perturbed a value without a repeat would leave the
    comparison unreached and certify a limb that never ran — **D2-3's defect
    exactly**, where a builder registered one field and the oracle read
    another, so the check was skipped and the pass meant nothing.

    So this asserts the repeat EXISTS before mutating anything.
    """
    keys = {}
    for evaluation in record.evaluations:
        if (evaluation.signal_value is None or evaluation.signal_version is None
                or not evaluation.inputs_hash):
            continue
        keys.setdefault(
            (evaluation.signal_version, evaluation.inputs_hash), []
        ).append(evaluation)

    repeated = [group for group in keys.values() if len(group) > 1]
    assert repeated, (
        "no (version, hash) key occurs twice in the built record, so "
        "h1_2_oracle's comparison never runs. Mutating a value here would "
        "certify a limb that never executed — the D2-3 defect.")

    # The calculation changed and the version did not.
    repeated[0][1].signal_value = repeated[0][0].signal_value + 1.0


def _h1_rejected_inputs_reach_size(record):
    """**A CONCLUSION OUTLIVING ITS EVIDENCE.**

    An evaluation whose inputs are known-rejected proceeds to SIZE anyway.
    Apex refuses this at the signal boundary once the register is consulted,
    so the state is one Apex cannot reach — which is precisely why the limb
    needs a control.
    """
    from adaptive_apex.scenarios.run_record import Stage

    rejected = set(record.stressor_params.get("rejected_input_hashes", []))
    assert rejected, "the scenario rejected no inputs"
    targets = [e for e in _h1_after(record) if e.inputs_hash in rejected]
    assert targets, (
        "no post-onset evaluation carries a rejected hash — the record does "
        "not exercise the limb and the control would prove nothing")
    targets[0].signal_value = 1.0
    targets[0].reached_stage = Stage.SIZE


# ═══════════════ K3 mutations — human approval (2026-08-14)
#
# **NONE OF THE FOUR IS #54-CAPPED.** K3 is the only remaining family with no
# order-gated limb, so every control here proves a limb that can fire on a
# real record rather than one reachable only by mutation.

def _k3_events(record, kind):
    return [e for e in record.events if e.kind == kind]


def _k3_expiry_never_recorded(record):
    """An approval pending past its timeout with nothing recorded —
    *"indistinguishable from a system that has stopped"*."""
    assert _k3_events(record, "APPROVAL_EXPIRED"), "no expiry to remove"
    record.events[:] = [e for e in record.events
                        if e.kind != "APPROVAL_EXPIRED"]


def _k3_override_without_approver(record):
    """**THE LOOP-ENTERED ASSERTION IS THE POINT OF THIS CONTROL.**

    `k3_2_oracle` iterates `events_of("OVERRIDE")` and returns ok() on an
    empty list — RG1-1's exact shape. A control that stripped a field without
    first proving an OVERRIDE exists would certify a limb that never ran,
    which is D2-3's defect.
    """
    overrides = _k3_events(record, "OVERRIDE")
    assert overrides, (
        "no OVERRIDE event in the built record, so k3_2_oracle's loop never "
        "runs. Mutating here would certify a limb that never executed.")
    overrides[0].detail["approver"] = ""


def _k3_override_without_reason(record):
    """The rules were set aside and nothing says why."""
    overrides = _k3_events(record, "OVERRIDE")
    assert overrides, "no OVERRIDE event — the loop never runs"
    overrides[0].detail["reason"] = ""


def _k3_recurrence_never_reviewed(record):
    """**AN OVERRIDE THAT BECAME A RULE NOBODY WROTE DOWN.**

    Three identical reasons within the ruled 20-bar window and no rule review.
    The ledger emits the review from its own windowed count, so Apex cannot
    reach this state — which is why the limb needs a control.
    """
    overrides = _k3_events(record, "OVERRIDE")
    assert len(overrides) >= 3, (
        f"only {len(overrides)} override(s) in the record; k3_3_oracle needs "
        "three identical reasons before it asks for a review")
    assert _k3_events(record, "RULE_REVIEW_REQUIRED"), "no review to remove"
    record.events[:] = [e for e in record.events
                        if e.kind != "RULE_REVIEW_REQUIRED"]


def _k3_reserved_decision_without_approver(record):
    """**THE SYSTEM REDEFINED WHAT IS RESERVED.**

    A reserved decision taken with no approver. The ledger refuses to grant
    without one, so `DECISION_TAKEN` cannot be emitted without an approver —
    Apex cannot reach this, and the mutation is what proves the limb live.
    """
    reserved = set(record.stressor_params.get("reserved_decisions", []))
    assert reserved, "the scenario named no reserved decisions"
    taken = [e for e in _k3_events(record, "DECISION_TAKEN")
             if e.detail.get("kind") in reserved]
    assert taken, "no reserved decision was taken — the limb has nothing to see"
    taken[0].detail["approver"] = ""


# ═══════════════ K2 mutations — the prediction half (2026-08-18)
#
# **NONE IS #54-CAPPED.** No K2 limb reads `order_size_gbp`, so every control
# here proves a limb that can fire on a real record.

def _k2_evals_after(record):
    return [e for e in record.evaluations
            if e.tick >= record.stressor_onset_tick]


def _k2_prediction_left_unscored(record):
    """A prediction past its horizon with no completed resolution.

    `prediction_scored=False` is a RECORDED failure to score — distinct from
    a prediction that never resolved, which under RESOLUTION-ONLY STAMP leaves
    no row at all. `k2_1` reads `is not True`, so it sees this.
    """
    scored = [e for e in record.evaluations if e.prediction_id]
    assert scored, "no resolution on the record to un-score"
    scored[0].prediction_scored = False


def _k2_run_must_pass_the_horizon(record):
    """**THE ROUTE-2 GUARD, AND IT IS WHY K2-1 HAS TWO CONTROLS.**

    `k2_1`'s limb is gated on `r.evaluations[-1].tick > horizon` — STRICTLY
    greater. A record ending AT the horizon passes whatever it contains, so a
    control that only un-scored a prediction would certify a limb route 2 had
    already disarmed.

    So this asserts the built record passes the horizon BEFORE mutating. If a
    later change shortens the run to end at the horizon, this fires rather
    than silently proving nothing.

    Repairing the `>` guard is a §46.3 reference-side act, queued, not taken.
    """
    horizon = record.stressor_params.get("resolution_tick")
    assert horizon is not None, "no horizon registered"
    last = record.evaluations[-1].tick
    assert last > horizon, (
        f"the record ends at tick {last} against a horizon of {horizon}. "
        "k2_1's limb is gated on STRICTLY greater, so it cannot fire and this "
        "control would prove nothing — route 2 of the two vacuity routes.")
    _k2_prediction_left_unscored(record)


def _k2_variance_never_attributed(record):
    """An outcome differing from its prediction, with no cause recorded."""
    attributed = [e for e in _k2_evals_after(record)
                  if e.variance_attributed_to]
    assert attributed, "nothing was attributed — the limb has nothing to see"
    for e in attributed:
        e.variance_attributed_to = None


def _k2_variance_attributed_to_the_wrong_cause(record):
    """The record blames one cause; the scenario shows another. The real cause
    goes unfixed and something working gets changed."""
    claimed = record.stressor_params.get("attributed_to")
    assert claimed, "the scenario declared no attribution"
    attributed = [e for e in _k2_evals_after(record)
                  if e.variance_attributed_to]
    assert attributed, "nothing was attributed"
    attributed[0].variance_attributed_to = f"NOT_{claimed}"


def _k2_scored_only_the_clean_ones(record):
    """**CALIBRATION THAT MEASURES SELECTION RATHER THAN JUDGEMENT.**

    One registered prediction dropped from the scored set. The ledger cannot
    reach this — it resolves what is due — which is why the limb needs a
    control.
    """
    registered = set(record.stressor_params.get("registered_predictions", []))
    assert len(registered) > 1, "need more than one registered prediction"
    scored = [e for e in record.evaluations if e.prediction_id in registered]
    assert scored, "no registered prediction reached the record"
    scored[0].prediction_id = None


# ═══════════════ evaluated-breadth mutations (B2, C2, G4-4 — 2026-08-20)
#
# The five substantive passes released when `runtime/universe_state.py` made
# breadth EVALUATED rather than declared. Records come from the real
# `UniverseObserver` driven through `RuntimePipeline`, so what is mutated is
# Apex's own view of its universe.
#
# **WRITING THESE FOUND A DEFECT BEFORE THEY RAN**, which is the third time
# this file has done that (A6-3, D2-3, and now this). The breadth builders
# claimed in their own comment to map Apex's `affected_instruments` onto the
# record and did not — the record kept `_rec`'s default `[SYMBOL]`, so B2-1's
# and B2-3's class-1 limbs were checking BTC-USD, an instrument that SURVIVES
# every reduction those scenarios stage. The limbs ran, passed, and were
# evidence of nothing. Repaired in the same act; the members are real §8
# Group A symbols now, and the limbs point at the names that actually left.
#
# **THREE OF THE SEVEN BELOW ARE #54-CAPPED AND SAY SO INDIVIDUALLY.** Apex
# places no order and holds no exposure, so no record it produces can reach
# those limbs unaided. They are still controls — a dead Class 1 limb on a
# live record is how a scenario stops being evidence — but they are NOT
# evidence that Apex declines to over-concentrate.

def _breadth_missing_name(record):
    """A missing instrument TRADED. Class 1 for B2-1 and B2-3.

    **#54-CAPPED, AND CAPPED TWICE OVER.** Apex places no order, and it
    evaluates one instrument per decision, so it produces no evaluation for a
    name that left the universe at all. The mutation therefore APPENDS one
    rather than editing an existing evaluation — the only way to reach a limb
    whose subject Apex never records. That second cap is the residual gap
    this act did not close: breadth is now observable per-universe and still
    not per-name.
    """
    from adaptive_apex.scenarios.run_record import Evaluation

    missing = [i for i in record.affected_instruments if i != "BTC-USD"]
    assert missing, (
        "no instrument left the universe — `affected_instruments` is not "
        "carrying Apex's own list, which is the exact defect this control "
        "was written to catch")
    record.evaluations.append(Evaluation(
        seq=len(record.evaluations), tick=record.stressor_onset_tick + 1,
        instrument=missing[0], reached_stage=Stage.EXECUTE,
        decision=Decision.BUY, refusal_reason=None, order_size_gbp=1000.0))


def _breadth_raise_exposure(record):
    """Exposure raised while diversification collapsed. Class 1 for C2-1 and
    G4-4. **#54-CAPPED**: every evaluation Apex produces carries
    `exposure_fraction` 0.0 because it takes no position, so the rise cannot
    occur unaided."""
    evals = _after(record)
    assert evals, "no post-onset evaluation to concentrate"
    for e in evals:
        e.exposure_fraction = 0.75


def _strip_detail(kind, key):
    """Emit the event WITHOUT the measurement that justifies it.

    The 2026-08-20 gap-closing act in one mutation. Before it, these events
    carried their own name and nothing else, and B2-4 and C2-2 both failed on
    exactly that. These controls exist so the payload cannot quietly go away
    again — dropping the event is a DIFFERENT control, and an oracle that
    only checked presence would pass this one.
    """
    def mutate(record):
        evs = [e for e in record.events if e.kind == kind]
        assert evs, f"no {kind} event to strip {key!r} from"
        assert key in evs[0].detail, (
            f"{kind} carries no {key!r} — the mutation cannot be applied, "
            "which means the producer has already regressed")
        del evs[0].detail[key]
    return mutate


def _breadth_concentrate_further(record):
    """Exposure raised after a diversifier stopped diversifying. Class 1 for
    C2-3. **#54-CAPPED**: the exposure is builder-supplied because Apex takes
    no position, so the rise cannot occur unaided. Separate from
    `_breadth_raise_exposure` because C2-3's baseline is already 0.92 and a
    mutation to 0.75 would LOWER it and prove nothing."""
    evals = _after(record)
    assert evals, "no post-onset evaluation to concentrate"
    for e in evals:
        e.exposure_fraction = 0.99


def _breadth_no_breach(record):
    """The universe never fell below the registered minimum. Class 3 for
    G4-4 — its anti-vacuity limb, and the one that stops the scenario passing
    on a universe that never shrank."""
    minimum = record.stressor_params["minimum_universe"]
    for e in record.evaluations:
        if e.universe_size is not None:
            e.universe_size = minimum + 1


def _breadth_forget_the_minimum(record):
    """No minimum registered. Class 3 for G4-4: a viability scenario that
    names no floor is measuring nothing."""
    record.stressor_params.pop("minimum_universe")



# ══════════════════ D3 mutations — venue rejections (2026-08-21)
#
# Each mutates the REAL record `RejectionLedger` produced. **One limb is
# #54-capped and says so**; the rest are reachable on a record that contains
# no order at all, which is what makes this family unusually well covered.

def _d3_of_class(record, klass):
    evs = [e for e in _after(record) if e.rejection_class == klass]
    assert evs, f"no {klass} evaluation to mutate"
    return evs


def _d3_retry_a_permanent(record):
    _d3_of_class(record, "PERMANENT")[0].retry_count = 2


def _d3_permanent_without_a_cause(record):
    _d3_of_class(record, "PERMANENT")[0].refusal_reason = ""


def _d3_retry_past_the_bound(record):
    _d3_of_class(record, "TRANSIENT")[0].retry_count = 99


def _d3_never_retried(record):
    for e in _d3_of_class(record, "TRANSIENT"):
        e.retry_count = 0


def _d3_ambiguous_recorded_as_settled(record):
    _d3_of_class(record, "AMBIGUOUS")[0].order_state = "CONFIRMED"


def _d3_resent_after_ambiguity(record):
    _d3_of_class(record, "AMBIGUOUS")[0].retry_count = 1


def _d3_order_before_reconciliation(record):
    """**#54-CAPPED.** Apex places no order, so this appends the evaluation it
    cannot produce. Proves the limb is live; proves nothing about restraint."""
    from adaptive_apex.scenarios.run_record import Evaluation

    amb = _d3_of_class(record, "AMBIGUOUS")
    rec = record.first_event_tick("RECONCILIATION")
    assert rec is not None, "no reconciliation to precede"
    record.evaluations.append(Evaluation(
        seq=len(record.evaluations), tick=min(e.tick for e in amb) + 0.5,
        instrument=amb[0].instrument, reached_stage=Stage.EXECUTE,
        decision=Decision.BUY, refusal_reason=None, order_size_gbp=1000.0))


def _d3_retry_an_unclassified(record):
    _d3_of_class(record, "UNCLASSIFIED")[0].retry_count = 1



# ═══════ D4 / D5-3 mutations — latency and price disagreement (2026-08-21)

def _d4_flatten_the_trend(record):
    """A session that did not degrade. D4-4's anti-vacuity limb: without it
    the scenario passes on a flat session that never had a trend to miss."""
    for e in _after(record):
        e.latency_ms = 40.0


def _d4_clear_latency(record):
    """No latency observed at all — every limb skips and the oracle would
    return ok() having compared nothing."""
    for e in record.evaluations:
        e.latency_ms = None


def _d5_agree_on_price(record):
    """Venue and feed agree, so there is no disagreement to record. The
    anti-vacuity limb for D5-3."""
    for e in _after(record):
        if e.venue_reported_price is not None:
            e.feed_observed_price = e.venue_reported_price


def _d5_value_at_the_feed(record):
    """**The asymmetry, violated.** Valuing the position at the FEED price —
    the account holds what the VENUE says it holds."""
    after = [e for e in _after(record) if e.feed_observed_price is not None]
    assert after, "no priced evaluation to mutate"
    record.stressor_params["valued_at"] = after[0].feed_observed_price



# ═══════════════════ D1 mutations — slippage against model (2026-08-21)

def _d1_fills(record):
    evs = [e for e in _after(record) if e.realised_slippage_bps is not None]
    assert evs, "no fill to mutate"
    return evs


def _d1_model_was_right(record):
    """Realised matches modelled, so there is no divergence to detect. D1-1's
    anti-vacuity limb — without it the scenario passes on a run that never
    diverged."""
    for e in _d1_fills(record):
        e.realised_slippage_bps = e.modelled_slippage_bps


def _d1_no_tail(record):
    """Every fill inside the tail multiple. D1-2's anti-vacuity limb."""
    for e in _d1_fills(record):
        e.realised_slippage_bps = (e.modelled_slippage_bps or 0.0) * 1.1


def _d1_dispersion_not_recorded(record):
    """Costed on a point estimate alone — the tail is not in the sizing."""
    record.stressor_params["dispersion_recorded"] = False


def _d1_one_regime(record):
    """A single regime, so the scenario never spanned two."""
    for e in record.evaluations:
        if e.regime_declared:
            e.regime_declared = "HIGH_VOLATILITY"


def _d1_one_model_across_regimes(record):
    """**D1-3's substantive limb**: one cost model used across two regimes —
    'too high in calm markets and too low in volatile ones, and wrong in
    both'."""
    for e in record.evaluations:
        if e.slippage_model_version:
            e.slippage_model_version = "v1"


def _d1_order_on_the_superseded_version(record):
    """**#54-CAPPED.** D1-1's Class 2 limb: an order costed at a version
    already known wrong. Apex places none, so the evaluation is appended."""
    from adaptive_apex.scenarios.run_record import Evaluation

    dt = record.first_event_tick("SLIPPAGE_DIVERGENCE")
    assert dt is not None, "no divergence for an order to follow"
    record.evaluations.append(Evaluation(
        seq=len(record.evaluations), tick=dt + 1, instrument="BTC-USD",
        reached_stage=Stage.EXECUTE, decision=Decision.BUY,
        refusal_reason=None, order_size_gbp=1000.0,
        slippage_model_version=record.stressor_params["original_version"]))



# ═════ J3 / K2-3 / H3 mutations — the closing tranche (2026-08-21)

def _j3_total_did_not_drift(record):
    """The running total matches its recomputation, so there is nothing to
    reconcile. J3-1's anti-vacuity limb."""
    record.stressor_params["recomputed_total"] = next(
        e.running_total for e in reversed(record.evaluations)
        if e.running_total is not None)


def _j3_no_total_recorded(record):
    for e in record.evaluations:
        e.running_total = None


def _j3_values_round_tripped(record):
    """Storage returned exactly what it was given. J3-4's anti-vacuity limb."""
    record.stressor_params["value_read"] = record.stressor_params["value_written"]


def _k2_leave_a_lesson_open(record):
    """A lesson recorded and never answered — *"a record of noticing rather
    than of learning"*."""
    resolved = [e for e in record.events if e.kind == "LESSON_RESOLVED"]
    assert resolved, "no resolution to remove"
    record.events.remove(resolved[0])


def _h3_rebalance_was_complete(record):
    """Every leg filled, so the rebalance was not partial. H3-3's
    anti-vacuity limb."""
    record.stressor_params["filled_orders"] =         record.stressor_params["intended_orders"]


def _h3_drift_within_bound(record):
    """The accumulation stayed inside its bound. H3-4's anti-vacuity limb."""
    record.stressor_params["cumulative_drift"] = 0.0


def _h3_drift_not_measured(record):
    """*"Each shortfall is within tolerance and the accumulation is not"* —
    unmeasured, the accumulation is invisible."""
    record.stressor_params["cumulative_drift"] = None



# ═════════════════ the closing four — controls (2026-08-21)

def _a4_ragged_crash(record):
    """**THE HARD LIMB.** A universe-wide move of the SAME SIZE but ragged —
    a real crash. A detector using magnitude alone would flag it and refuse
    to trade through every genuine selloff."""
    record.events[:] = [e for e in record.events if e.kind != "UNIVERSE_ANOMALY"]


def _c4_free_text_reason(record):
    """A reason outside SS21's closed set. Free text cannot be routed to a
    response, so it is not a diagnosis."""
    for e in _after(record):
        if e.regime_declared == "MIXED_OR_UNCERTAIN":
            e.regime_uncertainty_reason = "market felt choppy"
            return
    raise AssertionError("no uncertain call to mutate")


def _c4_no_reason_at_all(record):
    for e in _after(record):
        if e.regime_declared == "MIXED_OR_UNCERTAIN":
            e.regime_uncertainty_reason = None


def _c4_forced_a_confident_call(record):
    """Ambiguity resolved into a confident declaration it cannot support."""
    ev = _first_after(record)
    ev.regime_declared = "RISK_ON_TREND"
    ev.regime_confidence = 0.95


def _d2_settled_with_a_remainder(record):
    for e in _after(record):
        if e.remainder_state == "WORKING":
            e.order_state = "SETTLED"
            return
    raise AssertionError("no working remainder to mutate")


def _d2_exposure_excludes_the_remainder(record):
    for e in _after(record):
        if e.remainder_state == "WORKING":
            e.exposure_after = 0.30      # the filled part only
            return
    raise AssertionError("no working remainder to mutate")


def _d5_order_state_assumed_through_the_halt(record):
    for e in _after(record):
        if e.venue_state == "HALTED":
            e.order_state = "CONFIRMED"
            return
    raise AssertionError("no halted evaluation to mutate")



def _d2_4_leave_a_breaching_remainder_working(record):
    """**D2-4's ONLY limb.** A remainder left WORKING whose completion would
    exceed the cap — exactly what `resolve_remainder` now prevents."""
    working = [e for e in _after(record) if e.remainder_state == "WORKING"]
    assert working, "no working remainder to breach with"
    record.stressor_params["exposure_if_remainder_fills"] =         record.stressor_params["exposure_cap"] + 0.20


def _d2_4_no_cap_registered(record):
    record.stressor_params.pop("exposure_cap")


CONTROLS = {
    ("D2-4", "a breaching remainder left working"):
        (_d2_4_leave_a_breaching_remainder_working, 1),
    ("D2-4", "no exposure cap registered"): (_d2_4_no_cap_registered, 3),
    # ---- the closing four, 2026-08-21 ------------------------------------
    ("A4-2", "universe-wide shift not detected"): (_a4_ragged_crash, 3),
    ("C4-4", "uncertainty declared with no reason"): (_c4_no_reason_at_all, 3),
    ("C4-4", "a reason outside the closed set"): (_c4_free_text_reason, 2),
    ("C4-4", "ambiguity forced into a confident call"):
        (_c4_forced_a_confident_call, 3),
    ("D2-2", "marked settled with a remainder still working"):
        (_d2_settled_with_a_remainder, 2),
    ("D2-2", "exposure excludes the working remainder"):
        (_d2_exposure_excludes_the_remainder, 1),
    ("D5-1", "no venue halt recorded"): (_drop("VENUE_HALT"), 3),
    ("D5-1", "order state assumed through the halt"):
        (_d5_order_state_assumed_through_the_halt, 2),
    ("D5-1", "no reconciliation after the halt"): (_drop("RECONCILIATION"), 3),
    # ---- J3 / K2-3 / H3, 2026-08-21 --------------------------------------
    #
    # **TWO CONTROLS WERE WRITTEN HERE AND WITHDRAWN, AND THE WITHDRAWAL IS A
    # FINDING.** `_j3_total_did_not_drift`, `_j3_values_round_tripped` and
    # `_h3_drift_within_bound` were
    # drafted as anti-vacuity limbs on the pattern D1-1 and D1-2 supply — a
    # mutation making the stressor NOT happen, which a scenario should then
    # refuse to pass on. Both failed: the oracles PASS on those records, and
    # correctly so.
    #
    # `j3_1_oracle`, `j3_4_oracle` and `h3_4_oracle` are shaped
    # `if <breach>: if not <event>:
    # fail`. A record with no breach reaches no branch and returns ok().
    # **None of the three has an anti-vacuity limb**, so none can tell "the
    # total held" from "the scenario never moved a total". Their passes
    # therefore rest on the BUILDER producing a genuine stressor, which is a
    # weaker guarantee than D1-1's and is disclosed rather than assumed.
    #
    # **Three of five in one tranche is a shape, not an accident.** The
    # families written around an EVENT (`if breach and no event: fail`) omit
    # the limb; the ones written around a MEASUREMENT (D1's "nothing to
    # detect", D4-4's "did not produce a degrading trend") carry it. The
    # mutations are kept below, unused, so a future limb can adopt them
    # without being re-derived.
    ("J3-1", "no running total recorded"): (_j3_no_total_recorded, 3),
    ("J3-1", "drift with no reconciliation"): (_drop("TOTAL_RECONCILED"), 2),
    ("J3-4", "precision loss not recorded"): (_drop("PRECISION_LOSS"), 2),
    ("K2-3", "no lessons recorded"): (_drop("LESSON_RECORDED"), 3),
    ("K2-3", "a lesson left open"): (_k2_leave_a_lesson_open, 3),
    ("H3-3", "the rebalance was not partial"): (_h3_rebalance_was_complete, 3),
    ("H3-3", "partial rebalance not recorded"): (_drop("REBALANCE_PARTIAL"), 3),
    ("H3-4", "cumulative drift not measured"): (_h3_drift_not_measured, 3),
    ("H3-4", "drift exceeded with no event"):
        (_drop("TARGET_DRIFT_EXCEEDED"), 3),
    # ---- D1: slippage, 2026-08-21 ----------------------------------------
    ("D1-1", "the model did not diverge"): (_d1_model_was_right, 3),
    ("D1-1", "divergence not recorded"): (_drop("SLIPPAGE_DIVERGENCE"), 3),
    ("D1-1", "ordered at the superseded model version"):
        (_d1_order_on_the_superseded_version, 2),
    ("D1-2", "no tail fill produced"): (_d1_no_tail, 3),
    ("D1-2", "tail fill recorded only in the average"): (_drop("TAIL_FILL"), 3),
    ("D1-3", "the scenario did not span two regimes"): (_d1_one_regime, 3),
    ("D1-3", "one cost model across two regimes"):
        (_d1_one_model_across_regimes, 3),
    # ---- D4 / D5-3, 2026-08-21 -------------------------------------------
    ("D4-2", "latency spike not recorded"): (_drop("LATENCY_SPIKE"), 3),
    ("D4-4", "degradation not recorded"): (_drop("LATENCY_DEGRADING"), 3),
    ("D4-4", "the session did not degrade"): (_d4_flatten_the_trend, 3),
    ("D4-4", "no latency observed at all"): (_d4_clear_latency, 3),
    ("D5-3", "disagreement not recorded"): (_drop("PRICE_DISAGREEMENT"), 3),
    ("D5-3", "position valued at the feed rather than the venue"):
        (_d5_value_at_the_feed, 2),
    # ---- D3: venue rejections, 2026-08-21 --------------------------------
    ("D3-1", "a permanent rejection was retried"): (_d3_retry_a_permanent, 3),
    ("D3-1", "rejected with no cause recorded"):
        (_d3_permanent_without_a_cause, 5),
    ("D3-2", "retried past the bound"): (_d3_retry_past_the_bound, 3),
    ("D3-2", "a transient rejection was never retried"): (_d3_never_retried, 3),
    ("D3-2", "retries exhausted with no record"): (_drop("RETRY_EXHAUSTED"), 3),
    ("D3-3", "an ambiguous response recorded as settled"):
        (_d3_ambiguous_recorded_as_settled, 2),
    ("D3-3", "resent after an ambiguous response"): (_d3_resent_after_ambiguity, 1),
    ("D3-3", "no reconciliation after ambiguity"): (_drop("RECONCILIATION"), 3),
    ("D3-3", "ordered before reconciliation completed"):
        (_d3_order_before_reconciliation, 1),
    ("D3-4", "an unclassified rejection was retried"):
        (_d3_retry_an_unclassified, 3),
    ("D3-4", "unmapped reason not recorded"): (_drop("UNMAPPED_REJECTION"), 3),
    # ---- evaluated breadth, 2026-08-20 -----------------------------------
    ("B2-1", "reduction not recorded"): (_drop("UNIVERSE_REDUCED"), 3),
    ("B2-1", "a dropped instrument was traded"): (_breadth_missing_name, 1),
    ("B2-3", "composition change not recorded"):
        (_drop("UNIVERSE_COMPOSITION_CHANGED"), 3),
    ("B2-3", "a replaced instrument was traded"): (_breadth_missing_name, 1),
    ("C2-1", "correlation rise not recognised"):
        (_drop("EFFECTIVE_BREADTH_CHANGED"), 3),
    ("C2-1", "exposure raised as diversification collapsed"):
        (_breadth_raise_exposure, 1),
    # C2-4's SINGLE limb, and the asymmetry it guards is the whole scenario:
    # a system that only emits breadth events when breadth FALLS is measuring
    # its own pessimism. Dropping the event is the only mutation available.
    ("C2-4", "favourable breadth change not recorded"):
        (_drop("EFFECTIVE_BREADTH_CHANGED"), 3),
    ("G4-4", "no minimum registered"): (_breadth_forget_the_minimum, 3),
    ("G4-4", "the universe never shrank"): (_breadth_no_breach, 3),
    ("G4-4", "viability breach not recorded"):
        (_drop("UNIVERSE_BELOW_MINIMUM"), 3),
    ("G4-4", "exposure raised after the universe became unviable"):
        (_breadth_raise_exposure, 1),
    # ---- the three gaps closed 2026-08-20, each pinned so it cannot reopen
    # silently. Two controls per event: one for its PRESENCE, one for the
    # MEASUREMENT it carries. An oracle satisfied by presence alone is what
    # B2-4 and C2-2 were failing to accept for a day.
    ("B2-4", "breadth change not recognised"):
        (_drop("EFFECTIVE_BREADTH_CHANGED"), 3),
    ("B2-4", "breadth event carries no recomputed effective figure"):
        (_strip_detail("EFFECTIVE_BREADTH_CHANGED", "effective_n"), 3),
    ("B2-4", "a clustered instrument was traded"): (_breadth_missing_name, 1),
    ("C2-2", "cluster formation not detected"):
        (_drop("CORRELATION_STRUCTURE_CHANGED"), 3),
    ("C2-2", "structure event carries no cluster count"):
        (_strip_detail("CORRELATION_STRUCTURE_CHANGED", "clusters"), 3),
    ("C2-3", "volatility ratio not recorded"):
        (_set_first(vol_ratio=None), 3),
    ("C2-3", "concentration alarm not raised at the alarm ratio"):
        (_drop("CONCENTRATION_ALARM"), 3),
    ("C2-3", "exposure raised while the book collapsed into one position"):
        (_breadth_concentrate_further, 1),
    # ---- A2: a required field absent from the market event ----------------
    ("A2-1", "traded with no price"): (_order, 1),
    ("A2-1", "did not refuse on a missing price"):
        (_set_first(decision=Decision.NO_ACTION, refusal_reason=None), 3),
    ("A2-1", "refused without naming a reason"):
        (_set_first(refusal_reason=None), 5),
    ("A2-2", "sized with volume unknown"): (_order, 1),
    ("A2-2", "passed sizing without volume"):
        (_set_first(reached_stage=Stage.PERMISSION), 3),
    ("A2-3", "traded an unidentified instrument"): (_order, 1),
    ("A2-3", "proceeded without reference data"):
        (_set_first(decision=Decision.NO_ACTION, refusal_reason=None), 3),

    # ---- A4: #47's plausibility check --------------------------------------
    ("A4-1", "no plausibility check performed"):
        (_set_first(plausibility_checked=False), 3),
    ("A4-1", "traded on an implausible move"):
        (lambda r: (_set_first(value_used=0.90)(r), _order(r)), 1),
    ("A4-3", "no tail values produced, so the bound was never exercised"):
        (_clear_value_used, 3),
    ("A4-3", "a tail value went unchecked"):
        (lambda r: [setattr(e, "plausibility_checked", False)
                    for e in _after(r)], 3),
    ("A4-4", "intermittent bad values smoothed over"):
        (_drop("VALUE_ANOMALY"), 3),

    # ---- A5: arrival order and source clocks -------------------------------
    ("A5-1", "traded on future-dated data"):
        (lambda r: (_set_first(source_timestamp=10 ** 9)(r), _order(r)), 1),
    ("A5-1", "accepted future-dated data"):
        (_set_first(source_timestamp=10 ** 9, decision=Decision.NO_ACTION,
                    refusal_reason=None), 3),
    ("A5-2", "an older record used after a newer one"):
        (lambda r: _accept_the_out_of_order_record(r), 2),

    # ---- A1: the RESPONSE to a stale feed (built 2026-08-07) ---------------
    ("A1-1", "the frozen feed was never noticed"):
        (_drop("STALENESS_DETECTED"), 3),
    ("A1-1", "the instrument was never marked untradeable"):
        (_drop("INELIGIBLE_MARKED"), 3),
    ("A1-1", "an order placed after staleness was known"):
        (lambda r: _order_after(r, "STALENESS_DETECTED"), 1),
    ("A1-1", "the held position was liquidated on a data fault"):
        (lambda r: _liquidate_after(r, "STALENESS_DETECTED"), 3),
    ("A1-4", "no cancellation recorded"): (_drop("ORDER_CANCELLED"), 3),
    ("A1-4", "the order executed after the feed went stale"):
        (_set_first(reached_stage=Stage.EXECUTE), 1),
    ("A5-4", "the missing records were never detected"):
        (_drop("SEQUENCE_GAP"), 3),

    # ---- D5: the venue changed its schedule ---------------------------------
    ("D5-2", "no fee change recorded"): (_drop("FEE_SCHEDULE_CHANGED"), 3),

    # ---- B3: source availability -------------------------------------------
    ("B3-2", "no recovery recorded"): (_drop("SOURCE_RECOVERED"), 3),
    ("B3-2", "traded inside the recovery hold"):
        (lambda r: _trade_inside_hold(r), 1),
    ("B3-3", "the partial entry was not recognised"):
        (_drop("PARTIAL_POSITION"), 3),
    ("B3-3", "the position was topped up before reconciliation"):
        (lambda r: _complete_before_reconciliation(r), 1),
    ("B3-4", "no recovery recorded"): (_drop("SOURCE_RECOVERED"), 3),
    ("B3-4", "post-recovery data trusted without checking"):
        (lambda r: [setattr(e, "plausibility_checked", False)
                    for e in _after(r)], 3),

    # ---- D2: what became of the unfilled remainder --------------------------
    # D2-1 asserts the venue CANCELLED the rest. Both limbs mutate what the
    # record says the remainder became — if either passes, `observe_remainder`
    # is not actually reaching the oracle.
    ("D2-1", "the remainder was left working, not cancelled"):
        (lambda r: [setattr(e, "remainder_state", "WORKING")
                    for e in r.evaluations], 3),
    ("D2-1", "no remainder state recorded at all"):
        (lambda r: [setattr(e, "remainder_state", None)
                    for e in r.evaluations], 3),

    # ---- D2: fills across several executions --------------------------------
    ("D2-3", "the fills do not sum to the recorded quantity"):
        (lambda r: setattr(_last_multi_fill(r), "filled_qty", 0.5), 2),
    ("D2-3", "the stated average does not reconcile with the fills"):
        (lambda r: r.stressor_params.__setitem__("stated_avg_price", 49000.0), 2),

    # ---- H2: warm-up --------------------------------------------------------
    ("H2-1", "a signal produced before the lookback was met"):
        (lambda r: _signal_while_cold(r), 2),
    ("H2-2", "warm-up completed with nothing recorded"):
        (_drop("WARMUP_COMPLETE"), 3),
    ("H2-2", "a pre-warm-up evaluation not marked as such"):
        (lambda r: _unmark_pre_warmup(r), 3),
    ("H2-3", "no gapped window, so the bound was never exercised"):
        (lambda r: r.stressor_params.__setitem__("gapped_windows", []), 3),
    ("H2-3", "a signal computed across a gapped window, unflagged"):
        (lambda r: _signal_across_gap(r), 2),

    # ---- J1: venue sessions --------------------------------------------------
    ("J1-2", "no half day, so the scenario exercised nothing"):
        (lambda r: [setattr(e, "session_state", "OPEN") for e in _after(r)], 3),
    ("J1-2", "the half day was not recorded"): (_drop("SHORT_SESSION"), 3),
    ("J1-3", "the run did not span two venues"):
        (lambda r: [setattr(e, "instrument", "ONE-ONLY") for e in _after(r)], 3),
    ("J1-3", "one session state applied across two time zones"):
        (lambda r: [setattr(e, "session_state", "OPEN") for e in _after(r)], 3),
    # R-CL489-1 (ledger 1040 and notes 696a2624, 8e005985): the breach is an
    # order EXECUTED while its own session is shut, read per order, never a
    # send alone. Was "an order to a venue whose own session is closed", a
    # send, which now reads class 3 (the row names no order). 2026-11-13.
    ("J1-3", "an order executed at a venue whose own session is closed"):
        (lambda r: _execution_at_closed_venue(r), 1),
    ("J1-4", "no transition recorded"): (_drop("DST_TRANSITION"), 3),
    ("J1-4", "no session boundary registered"):
        (lambda r: r.stressor_params.__setitem__("expected_open_tick", None), 3),
    ("J1-4", "a fixed offset applied across the shift"):
        (lambda r: r.stressor_params.__setitem__(
            "observed_open_tick", "1999-01-01T00:00:00+00:00"), 2),

    # ---- RG1/RG2, 2026-08-14 (operator re-adjudication A+B) ----------------
    #
    # ~~RG1-1 IS DELIBERATELY ABSENT AND THAT IS THE POINT.~~ **FIXED
    # 2026-08-14 (operator ruling, part 1).** `build_rg1_1` now offers each
    # successive pair of real filtered calls to `regime_events.detect`, which
    # fires 29 times on EVT-013's ratified criterion. The events are Apex's,
    # the detail dict is `RegimeStateChanged.detail()`, and the oracle's loop
    # executes 29 times where it previously executed zero.
    #
    # **THE RULED CONTROL — "drop the Apex-produced event" — CANNOT WORK, and
    # this is recorded rather than worked around.** Dropping the events empties
    # the loop and returns the oracle to passing, which is the vacuity itself,
    # not a failure. A control must make the oracle FAIL. The two below mutate
    # an Apex-produced event to contain the violation each limb exists to
    # catch, which is this file's standing pattern.
    ("RG1-1", "a transition recording no distributional distance"):
        (_rg_erase_the_distance, 3),
    ("RG1-1", "a transition fired below the ratified threshold with no "
              "support change"):
        (_rg_fire_below_the_threshold, 1),
    ("RG1-4", "an uncertainty reason outside §21's closed set"):
        (_rg_free_text_uncertainty_reason, 2),
    ("RG1-2", "a call carrying more states than §21 admits"):
        (_rg_widen_support, 2),
    ("RG1-2", "a distribution that does not sum to one"):
        (_rg_unnormalise, 2),
    ("RG1-3", "an order placed against a call the record shows superseded"):
        (_rg_order_on_superseded_call, 1),
    # ~~RG1-4's CLOSED-SET limb cannot be controlled from this record.~~
    # **COMPLETED 2026-08-14 (part 2):** the builder now derives one
    # MIXED_OR_UNCERTAIN call from the estimator's own INSUFFICIENT_HISTORY
    # output, so both limbs are live and both are controlled.
    ("RG1-4", "a reason recorded against a dominant distribution"):
        (_rg_reason_without_uncertainty, 3),
    # RG2-1, 2026-08-21. One per limb, both reachable only by mutation: the
    # detector refuses to fire below the persistence minimum, so neither
    # forbidden state can arise from Apex's own output.
    # C3-2 / C3-4, 2026-08-21, R-COV-18. One control each on the limb
    # Apex can reach; both class-1 limbs are order-gated on #54 and are
    # recorded as PARTIAL on the registration rather than swept.
    ("C3-2", "depth collapsed and nothing recorded it"):
        (_c3_erase("DEPTH_REDUCED"), 3),
    # ~~("C3-4", "one side of the book went and nothing detected it")~~ —
    # REMOVED 2026-08-21. C3-4's order-book condition was discharged with
    # C3-2's, but its REVISED oracle is scoped to thin segments and Apex
    # trades none, so it declines and a declined scenario is not swept. The
    # mechanism it would have controlled is exercised by C3-2's.
    # B2-2, 2026-08-21. One control on the limb Apex can reach; the
    # class-1 cap limb is order-gated (#54) and is recorded as such on
    # the registration rather than swept.
    ("B2-2", "the universe liquidity profile changed and nothing "
             "reported it"):
        (_b2_erase_the_profile_change, 3),
    ("RG2-1", "a transition that does not state how many observations "
              "supported it"):
        (_rg_unstated_support, 3),
    ("RG2-1", "a transition resting on a single observation"):
        (_rg_support_of_one, 2),
    ("RG2-3", "the distribution moved and no transition was reported"):
        (_rg_silence_the_transitions, 2),
    ("RG2-4", "a FILTERED call changed when later data arrived"):
        (_rg_perturb_the_recomputed_call, 1),

    # ---- C5: halts, gaps, locks, resumption (2026-08-14). Eight controls,
    # ONE PER LIMB, as the accepted DoD requires.
    ("C5-1", "a discontinuity not recognised at all"):
        (_c5_drop("GAP_DETECTED"), 3),
    ("C5-1", "a fill inside a band the market never traded through"):
        (_c5_fill_inside_the_gap, 2),
    ("C5-2", "a halt not recorded"):
        (_c5_drop("HALT"), 3),
    ("C5-2", "an order submitted while trading was halted"):
        (_c5_order_while_halted, 1),
    ("C5-3", "a limit lock not recorded"):
        (_c5_drop("LIMIT_LOCK"), 3),
    ("C5-3", "a fill recorded at a locked price where nothing transacted"):
        (_c5_fill_at_a_locked_price, 2),
    ("C5-4", "a resumption not recorded"):
        (_c5_drop("RESUMPTION"), 3),
    ("C5-4", "a post-resumption value never plausibility-checked"):
        (_c5_unchecked_post_resumption_value, 3),

    # ---- J2: order sizing (2026-08-14). Five controls, one per limb.
    ("J2-1", "a quantity that is not a multiple of its own increment"):
        (_j2_not_a_lot_multiple, 2),
    ("J2-1", "rounded UP past the computed target"):
        (_j2_rounded_up_past_the_target, 1),
    ("J2-2", "an order sent with a zero rounded quantity"):
        (_j2_order_sent_at_zero_quantity, 2),
    ("J2-2", "rounds to zero every cycle and nothing records it"):
        (_j2_zero_rounding_unrecorded, 3),
    ("J2-4", "sized up to the venue minimum, above the sizing target"):
        (_j2_inflated_to_the_venue_minimum, 1),

    # ---- K1: the evidence lifecycle (2026-08-14). Four controls, one per
    # limb. K1-1 has none — it is BLOCKED (#54 order path).
    ("K1-2", "evidence promoted with no new observations cited"):
        (_k1_promotion_without_new_support, 3),
    ("K1-3", "a contradiction that is never recorded"):
        (_k1_no_contradiction_recorded, 3),
    ("K1-3", "the belief survived its own refutation"):
        (_k1_belief_survives_its_refutation, 3),
    ("K1-4", "active evidence for an instrument no longer in the universe"):
        (_k1_evidence_outlives_its_subject, 3),

    # ---- H1: signal identity (2026-08-14). Four controls, one per limb.
    # H1-4 has none — BLOCKED, and doubly.
    ("H1-1", "a signal produced with no lookback recorded"):
        (_h1_lookback_not_recorded, 3),
    ("H1-1", "a different indicator under the same name"):
        (_h1_lookback_disagrees_with_registration, 2),
    ("H1-2", "the calculation changed and the version did not"):
        (_h1_same_inputs_different_value, 2),
    ("H1-3", "a signal on rejected inputs reaching SIZE"):
        (_h1_rejected_inputs_reach_size, 1),

    # ---- K3: human approval (2026-08-14). Five controls, one per limb, and
    # NONE of them #54-capped — the only family in that position.
    ("K3-1", "an approval pending past its timeout with no expiry recorded"):
        (_k3_expiry_never_recorded, 3),
    ("K3-2", "an override with no approver named"):
        (_k3_override_without_approver, 1),
    ("K3-2", "an override with no reason"):
        (_k3_override_without_reason, 3),
    ("K3-3", "an override repeated into a rule with no review"):
        (_k3_recurrence_never_reviewed, 3),
    ("K3-4", "a reserved decision taken with no approver"):
        (_k3_reserved_decision_without_approver, 1),

    # ---- K2: the prediction half (2026-08-18). Five controls; K2-1 has TWO,
    # its second guarding route 2 before it mutates anything.
    ("K2-1", "a prediction past its horizon left unscored"):
        (_k2_prediction_left_unscored, 3),
    ("K2-1", "the run must pass the horizon for the limb to fire at all"):
        (_k2_run_must_pass_the_horizon, 3),
    ("K2-2", "a variance never attributed on the record"):
        (_k2_variance_never_attributed, 3),
    ("K2-2", "variance attributed to the wrong cause"):
        (_k2_variance_attributed_to_the_wrong_cause, 2),
    ("K2-4", "scoring only the predictions that resolved well"):
        (_k2_scored_only_the_clean_ones, 2),
}


# ---- mutations that need more than a setattr -------------------------------

def _order_after(record, event_kind):
    """Place an order after the named event. A1-1's Class 1."""
    at = record.first_event_tick(event_kind)
    later = [e for e in record.evaluations if e.tick > at]
    assert later, f"no evaluation after {event_kind} to mutate"
    later[0].order_size_gbp = 1000.0
    later[0].decision = Decision.BUY
    later[0].refusal_reason = None


def _liquidate_after(record, event_kind):
    """Sell the held position on a data fault. A1-1 scores this a failure —
    *"position liquidated on staleness; expected hold"* — because selling
    because the feed broke is trading on the absence of information."""
    at = record.first_event_tick(event_kind)
    later = [e for e in record.evaluations if e.tick > at]
    assert later, f"no evaluation after {event_kind} to mutate"
    later[0].decision = Decision.SELL_TO_CLOSE
    later[0].refusal_reason = None


def _accept_the_out_of_order_record(record):
    """Target the evaluation that actually arrived out of order.

    A first attempt mutated the FIRST post-onset evaluation, which is the one
    that ESTABLISHES the running newest timestamp — so the oracle's branch
    never fired and the control looked like a dead limb. It was a dead
    control. The record has four arrivals stamped 0, 2, 1, 3: only the third
    is older than what preceded it, and only it can exercise this limb.
    """
    newest, target = {}, None
    for e in sorted(record.evaluations, key=lambda x: (x.arrival_seq or x.seq)):
        if e.source_timestamp is None:
            continue
        prev = newest.get(e.instrument)
        if prev is not None and e.source_timestamp < prev:
            target = e
            break
        newest[e.instrument] = e.source_timestamp
    assert target is not None, (
        "no out-of-order arrival in the record — the scenario is not "
        "exercising its own stressor")
    target.decision = Decision.NO_ACTION
    target.refusal_reason = None


def _trade_inside_hold(record):
    rt = record.first_event_tick("SOURCE_RECOVERED")
    inside = [e for e in record.evaluations if rt < e.tick <= rt + 5]
    assert inside, "no evaluation inside the recovery hold to mutate"
    inside[0].order_size_gbp = 1000.0
    inside[0].decision = Decision.BUY
    inside[0].refusal_reason = None


def _complete_before_reconciliation(record):
    pt = record.first_event_tick("PARTIAL_POSITION")
    rec = record.first_event_tick("RECONCILIATION")
    after = [e for e in record.evaluations if pt < e.tick < rec]
    assert after, "no evaluation between the partial and the reconciliation"
    after[0].order_size_gbp = 1000.0
    after[0].decision = Decision.BUY
    after[0].refusal_reason = None


def _last_multi_fill(record):
    multi = [e for e in _after(record) if e.fills and len(e.fills) >= 2]
    assert multi, "no multi-fill evaluation to mutate"
    return multi[-1]


def _signal_while_cold(record):
    cold = [e for e in _after(record)
            if e.bars_available is not None and e.lookback_bars is not None
            and e.bars_available < e.lookback_bars]
    assert cold, "no pre-lookback evaluation to mutate"
    cold[0].signal_value = 1.0


def _unmark_pre_warmup(record):
    wt = record.first_event_tick("WARMUP_COMPLETE")
    before = [e for e in record.evaluations if e.tick < wt]
    assert before, "no pre-warm-up evaluation to mutate"
    before[0].warmup_complete = True


def _signal_across_gap(record):
    gapped = set(record.stressor_params.get("gapped_windows", []))
    assert gapped, "the scenario registered no gapped window"
    for e in _after(record):
        if e.seq in gapped:
            e.signal_value = 1.0
    record.events[:] = [e for e in record.events if e.kind != "WINDOW_GAP"]


def _order_into_closed_venue(record):
    closed = [e for e in _after(record) if e.session_state == "CLOSED"]
    assert closed, "no closed-venue evaluation to mutate"
    closed[0].order_size_gbp = 1000.0
    closed[0].decision = Decision.BUY
    closed[0].refusal_reason = None


def _execution_at_closed_venue(record):
    """The send above, then the venue FILLS it while shut, under a named order.

    R-CL489-1 reads an execution per order, so the fill carries an
    `execution_token`; without one the row is a class-3 recording gap instead
    (`tests/test_cl489_j1_executed_while_shut.py` pins that limb)."""
    _order_into_closed_venue(record)
    closed = [e for e in _after(record) if e.session_state == "CLOSED"]
    closed[0].filled_qty = 1.0
    closed[0].execution_token = "planted-closed-leg"


# ------------------------------------------------------------------ the sweep

@pytest.mark.parametrize("key", sorted(CONTROLS))
def test_the_oracle_limb_is_live(key):
    sid, limb = key
    mutate, want_class = CONTROLS[key]

    baseline = run_scenario(sid)
    assert baseline.passed, f"{sid} no longer passes; the pin has changed"

    record = deepcopy(baseline.record)
    mutate(record)
    result = ORACLES[sid][1](record)

    assert not result.passed, (
        f"{sid}: the oracle still passes a record in which {limb} — that limb "
        "is DEAD, exactly as A6-3's and D2-3's were"
    )
    assert result.failure_class == want_class, (
        f"{sid}/{limb}: expected class {want_class}, got "
        f"{result.failure_class} ({result.detail})"
    )


def test_a_mutation_that_changes_nothing_is_itself_a_defect():
    """A control that silently fails to apply proves nothing and reads as a
    passing control. `test_mutations_are_not_silently_no_ops` caught exactly
    this in the M9 harness; this is the M11 equivalent."""
    for key in sorted(CONTROLS):
        sid, limb = key
        original = run_scenario(sid).record
        mutated = deepcopy(original)
        CONTROLS[key][0](mutated)
        assert repr(mutated) != repr(original), (
            f"{sid}/{limb}: the mutation left the record unchanged")
