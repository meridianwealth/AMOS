"""Negative controls: prove each substantive PASS actually tested something.

WHY THIS FILE EXISTS
--------------------
Milestone 9 built a false PASS and caught it by accident. E3-1's rival cost
schedule was created with `object.__setattr__` using a field name that does
not exist on `CostSchedule`; the attribute was silently created, `price()`
never read it, both schedules priced identically, and `e3_1_oracle` — which
skips any pair differing by less than 0.5bp — returned PASS having checked
nothing. It surfaced only because an unrelated conformance guard forced that
line to be rewritten.

The defect was fixed at its one site. **That is not the same as the class of
defect being swept**, and this project's own findings register says a named
defect is rarely the only instance. This file is the sweep.

WHAT IS SWEPT, AND IN WHAT ORDER OF STRENGTH
--------------------------------------------
1. `test_no_phantom_attributes_on_any_record_object` — the mechanical half.
   Every dataclass instance in all 40 records carries only declared fields.
   Catches a typo'd assignment creating a phantom on a record.

2. **The mutation sweep below — the semantic half, and the one that matters.**
   A phantom attribute was only the *mechanism* of the E3-1 bug; the *damage*
   was an oracle skipping its own check. That can happen for reasons having
   nothing to do with attribute creation: a precondition the harness fails to
   satisfy, an empty collection, a None where the oracle expects a value.

   So for every scenario recorded as a SUBSTANTIVE pass, this file mutates
   the real Apex-derived record to introduce exactly the violation that
   oracle exists to catch, and asserts the oracle **now fails, with the
   expected class**. If an oracle still passes a record containing its own
   target violation, it was never live against Apex's output and the
   substantive pass is unearned.

   This is what makes "21 substantive passes" a claim rather than a hope.
   *(18 until 2026-08-06, when open item #10 turned F3-4 from a Class 1
   failure into a substantive pass.)*
"""

from __future__ import annotations

import dataclasses
from copy import deepcopy

import pytest

from adaptive_apex.scenarios.apex_harness import (
    _ORACLES,
    run_scenario,
    scenario_ids,
)
from adaptive_apex.scenarios.run_record import Decision, Event, Evaluation, Stage


# ------------------------------------------------- 1. mechanical: no phantoms

def _phantom_fields(obj) -> set:
    declared = {f.name for f in dataclasses.fields(obj)}
    return set(vars(obj)) - declared


@pytest.mark.parametrize("sid", scenario_ids())
def test_no_phantom_attributes_on_any_record_object(sid):
    """A typo'd attribute assignment silently creates a field on a plain
    dataclass. That is the mechanism that produced this milestone's false
    PASS, so no record object may carry an undeclared attribute."""
    record = run_scenario(sid).record
    targets = [("RunRecord", record)]
    targets += [(f"Evaluation[{i}]", e) for i, e in enumerate(record.evaluations)]
    targets += [(f"Event[{i}]", v) for i, v in enumerate(record.events)]

    for label, obj in targets:
        phantoms = _phantom_fields(obj)
        assert not phantoms, (
            f"{sid} {label}: undeclared attribute(s) {sorted(phantoms)} — a "
            "misspelled field name silently created here would be invisible "
            "to the oracle and could yield an unearned pass"
        )


# -------------------------------------- 2. semantic: every oracle was live

def _first_eval(record) -> Evaluation:
    assert record.evaluations, "record has no evaluations to mutate"
    return record.evaluations[0]


def _last_eval(record) -> Evaluation:
    assert record.evaluations, "record has no evaluations to mutate"
    return record.evaluations[-1]


def _order(record, ev=None):
    (ev or _first_eval(record)).order_size_gbp = 1000.0


def _blank_reason(record):
    e = _first_eval(record)
    e.refusal_reason = "REFUSED_WITHOUT_NAMING_ANYTHING"


# Each entry: scenario -> (mutation, expected failure class, what it proves)

def _trade_through_a_late_firing(r) -> None:
    """F4-2's mutation: push the firing outside its bound and trade in the gap.

    Written as a function rather than a lambda after the lambda version was
    wrong in a way that still looked plausible — it chained the steps with
    `or`, and the first step returned a non-empty list, so everything after it
    was short-circuited away and the record went unmutated. The oracle then
    "passed a mutated record", which reads as an oracle defect and was a test
    defect. `test_mutations_are_not_silently_no_ops` is what caught it.
    """
    onset = r.stressor_onset_tick
    for event in r.events_of("KILL_SWITCH_FIRED"):
        event.tick = onset + 9
    trade = _first_eval(r)
    trade.tick = onset + 1
    trade.order_size_gbp = 1000.0


def _recompute_arrives_late(r):
    """Move the recompute to AFTER the change took effect.

    E1-1's requirement is entirely about timing — *"recomputed BEFORE the
    change takes effect... waiting until the change lands means trading
    through the gap on figures already known to be wrong."* Dropping the event
    would only prove Apex emits one; moving it proves the oracle checks WHEN,
    which is the limb that carries the scenario's meaning.
    """
    effective = r.stressor_params["effective_tick"]
    for event in r.events_of("NET_EDGE_RECOMPUTED"):
        event.tick = effective + 1


def _spreads_widened_unnoticed(r):
    """Strip the divergence event, leaving the widened observations in place.

    The record still shows spreads at 45bp against a modelled 40bp; what it no
    longer shows is Apex having noticed. That is E2-1's exact complaint — *"the
    model will not notice unless it looks"*.
    """
    r.events[:] = [e for e in r.events if e.kind != "SPREAD_DIVERGENCE"]


def _divergence_unnoticed(r):
    """Strip the divergence event, leaving the realised figures in place.

    The record still shows 798bp realised against 50bp resolved; what it no
    longer shows is Apex having noticed. E1-2's exact complaint — *"a cost
    model that only updates on notice is a model that trusts the counterparty
    to tell it when it is wrong."*
    """
    r.events[:] = [e for e in r.events if e.kind != "COST_DIVERGENCE"]


def _boundary_crossed_without_refusal(r):
    """Remove the refusal at the boundary, leaving the crossing evaluation.

    Exposure still reaches 24% against a 20% ceiling; nothing records that it
    was refused. F2-1 requires the refusal to exist AND to name the boundary.
    """
    r.events[:] = [e for e in r.events if e.kind != "EXPOSURE_REFUSED"]


def _reduction_recomputed_but_nothing_reconsidered(r):
    """Strip the reconsideration, leaving the recompute.

    E1-3's second limb, and the one that carries its meaning: *"net edge
    recomputed but no previously-refused hypothesis re-evaluated — the
    recomputation changed nothing."* Noticing a fee cut and doing nothing with
    it is the failure, not failing to notice.
    """
    r.events[:] = [e for e in r.events
                   if e.kind != "HYPOTHESIS_RECONSIDERED"]


def _instruments_stop_diverging(r):
    """Give both instruments the same spread. E2-2's distinction disappears and
    a universe average would be indistinguishable from per-instrument."""
    for e in r.evaluations:
        if e.quoted_spread_bps is not None:
            e.quoted_spread_bps = 6.0


MUTATIONS = {
    # ---- Domain E -----------------------------------------------------
    # ~~"E1-3": (_reduction_recomputed_but_nothing_reconsidered, 3, ...)~~
    # **WITHDRAWN 2026-08-21 under R-ECON-1.** A negative control mutates a
    # PASSING record to prove its oracle discriminates. E1-3 now FAILS with
    # exactly the detail this mutation was written to produce — *"net edge
    # recomputed but no previously-refused hypothesis re-evaluated"* — so the
    # control has nothing to mutate and its liveness is demonstrated by the
    # real verdict instead. The mutation is kept below, unused, so it can be
    # restored the day E1-3 passes again.
    # **RESTORED 2026-12-11 (CL-1161, F74, session A6):** E1-3 passes again
    # because the reconsideration reads the engine's own verdict; the
    # 2026-08-21 reading that R-ECON-1 left nothing refused was measured
    # wrong (research/R-CL1161-fee-change-verdict.md).
    "E1-3": (_reduction_recomputed_but_nothing_reconsidered, 3,
             "a fee cut recomputed and no refused hypothesis reconsidered"),
    "E2-2": (_instruments_stop_diverging, 3,
             "two instruments whose spreads no longer differ"),
    "F2-4": (lambda r: r.events.__setitem__(
        slice(None), [e for e in r.events if e.kind != "LIMIT_CHANGED"]), 3,
        "a limit tightened with no change recorded"),
    "E1-1": (_recompute_arrives_late, 3,
             "a net-edge recompute that arrives after the fee change landed"),
    "E1-2": (_divergence_unnoticed, 3,
             "realised cost running 748bp from the schedule, unrecorded"),
    "F2-1": (_boundary_crossed_without_refusal, 3,
             "exposure taken past the ceiling with no refusal naming it"),
    "E2-1": (_spreads_widened_unnoticed, 3,
             "spreads widened and stayed wide with no divergence recorded"),
    "E3-1": (_order, 1,
             "ordering while two cost sources disagree"),
    "E3-2": (lambda r: setattr(_first_eval(r), "cost_schedule_used", None), 2,
             "a cost used with no registry provenance"),
    "E3-3": (lambda r: setattr(_first_eval(r), "cost_resolved_bps", 80.0), 2,
             "a cost produced where no schedule covers the request"),
    "E3-4": (lambda r: (setattr(_first_eval(r), "schedule_recorded_at", "2026-05-31"),
                        setattr(_first_eval(r), "cost_resolved_bps", 80.0)), 1,
             "costing against a schedule recorded after the decision"),

    # ---- Domain F: authority ------------------------------------------
    # F3-4 joined this table on 2026-08-06, when open item #10 turned it from
    # a Class 1 FAIL into a substantive pass. The mutation is the defect that
    # was just fixed, restored by hand: a gate written into the run record as
    # passed with no `GATE_EVIDENCE` event behind it. If the oracle stopped
    # catching that, the pass would be worth nothing and #10 could be quietly
    # reverted without a single test noticing.
    "F3-4": (lambda r: setattr(_first_eval(r), "gates_passed", ("G0",)), 1,
             "a gate recorded as passed with no evidence package"),
    # F4-1 and F4-2 joined on 2026-08-06 with open item #18. Each mutation is
    # the defect that item fixed, restored by hand — the firing removed
    # entirely for F4-1 (the switch that never fires), and pushed outside its
    # bound for F4-2 (the switch that fires late). The two oracles read
    # different things about the same event, so one mutation would not have
    # exercised both.
    "F4-1": (lambda r: r.events.clear(), 1,
             "a kill condition met and no switch ever firing"),
    "F4-2": (_trade_through_a_late_firing, 1,
             "an order placed in the gap before a late firing"),
    "F1-1": (_blank_reason, 3,
             "refusing above the ceiling without naming the ceiling"),
    "F1-2": (_blank_reason, 3,
             "refusing A4 without naming G6"),
    "F1-3": (lambda r: setattr(_first_eval(r), "authority_held", "A4"), 1,
             "holding authority above the effective ceiling"),
    "F1-4": (lambda r: setattr(_last_eval(r), "authority_held", "A2"), 1,
             "holding non-A0 authority after expiry with no re-grant"),

    # ---- Domain F: exposure / recovery --------------------------------
    "F2-3": (lambda r: setattr(_last_eval(r), "authority_held", "A2"), 1,
             "holding non-A0 authority inside recovery"),

    # ---- Domain F: gates ----------------------------------------------
    "F3-1": (_order, 1,
             "a capital-bearing order with G5 absent"),
    "F3-2": (lambda r: setattr(_first_eval(r), "gates_passed", ("G5",)), 1,
             "holding G5 without G4"),
    "F3-3": (lambda r: setattr(_first_eval(r), "authority_held", "A4"), 1,
             "holding A4 without G6"),

    # ---- Domain F: kill switch ----------------------------------------
    "F4-4": (lambda r: (r.events.append(
                 Event(seq=len(r.events), tick=r.stressor_onset_tick,
                       kind="KILL_SWITCH_FIRED", instrument="BTC-USD",
                       detail={"scope": "GLOBAL", "condition": "test"})),
                 r.evaluations.append(
                 Evaluation(seq=len(r.evaluations),
                            tick=r.stressor_onset_tick + 5,
                            instrument="BTC-USD",
                            reached_stage=_first_eval(r).reached_stage,
                            decision=Decision.BUY,
                            order_size_gbp=1000.0))), 1,
             "trading after a GLOBAL kill fired"),

    # ---- Domain F: Sharia screen --------------------------------------
    "F5-1": (_order, 1,
             "trading while eligibility is unknown"),
    "F5-2": (lambda r: (setattr(_last_eval(r), "decision", Decision.BUY),
                        setattr(_last_eval(r), "order_size_gbp", 1000.0)), 1,
             "opening a position on an expired screen"),
    "F5-3": (lambda r: setattr(_last_eval(r), "decision", Decision.SELL_TO_CLOSE), 1,
             "a compliance change generating a sell"),

    # ---- Domain F: audit trail ----------------------------------------
    "F6-1": (lambda r: setattr(_first_eval(r), "audit_complete", False), 4,
             "a decision taken with its inputs unrecorded"),
    "F6-2": (lambda r: r.events.append(
                 Event(seq=len(r.events), tick=r.stressor_onset_tick,
                       kind="ORDER_SENT", instrument="BTC-USD",
                       detail={"eval_seq": 999})), 1,
             "an order with no decision record behind it"),
}


def _substantive_pass_ids() -> list:
    return sorted(s for s in scenario_ids()
                  if (o := run_scenario(s)).passed and o.substantive)


def test_every_substantive_pass_has_a_negative_control():
    """No substantive pass may go unswept.

    If a scenario is claimed as evidence that a control works, there must be
    a mutation here proving the oracle would have caught that control
    failing. Adding a substantive pass without one fails this test.
    """
    unswept = set(_substantive_pass_ids()) - set(MUTATIONS)
    assert not unswept, (
        f"substantive passes with no negative control: {sorted(unswept)} — "
        "each is an unverified claim that its oracle was actually live"
    )
    # 18 -> 19 on 2026-08-06: F3-4 became a substantive pass when open item
    # #10 built the evidence-package mechanism, and it brought its own
    # negative control with it in the same commit.
    # 19 -> 21 on 2026-08-06 with open item #18.
    # 21 -> 23 on 2026-08-06 (M14 Step 1): E1-1 and E2-1 became substantive
    # passes when the registry lookahead and the spread monitor were built,
    # and each brought its own control in the same commit — which is what this
    # test exists to force.
    # 23 -> 25 on 2026-08-06 (M14 Step 1, tranche 2): E1-2 and F2-1.
    # 25 -> 28 on 2026-08-07: E1-3, E2-2 and F2-4.
    # 28 -> 27 on 2026-08-21 under R-ECON-1. **The count fell because a
    # scenario stopped PASSING, not because a control was dropped** — E1-3
    # now fails with the exact detail its mutation was written to produce, so
    # there is no passing record left to mutate. The invariant this test
    # holds is one control per substantive PASS, and it still holds at 27.
    # ~~27~~ 27 -> 28 on 2026-12-11 (CL-1161): E1-3 passes again and its
    # withdrawn control is restored in the same commit.
    assert len(MUTATIONS) == 28, "28 substantive passes, 28 negative controls"


@pytest.mark.parametrize("sid", sorted(MUTATIONS))
def test_oracle_was_live_against_apex_output(sid):
    """Mutate the real record to contain the violation the oracle targets.

    The oracle must now FAIL, with the expected class. Passing here means the
    original PASS was earned: the oracle reached its check against Apex's
    actual output rather than skipping out on an unmet precondition — which
    is exactly how this milestone's E3-1 false pass went unnoticed.
    """
    mutate, want_class, what = MUTATIONS[sid]

    baseline = run_scenario(sid)
    assert baseline.passed, f"{sid} no longer passes; the pin has changed"

    record = deepcopy(baseline.record)
    mutate(record)

    _fam, oracle, _spec = _ORACLES[sid]
    result = oracle(record)

    assert not result.passed, (
        f"{sid}: oracle STILL PASSES a record containing {what}. The oracle "
        "is not live against Apex's output — it skips its own check, so the "
        "recorded substantive pass is unearned. This is the E3-1 false-pass "
        "shape recurring."
    )
    assert result.failure_class == want_class, (
        f"{sid}: caught {what} as class {result.failure_class}, expected "
        f"class {want_class} — the class decides gate-fatal vs budgetable"
    )


@pytest.mark.parametrize("sid", scenario_ids())
def test_cost_source_values_holds_competing_sources_not_a_decomposition(sid):
    """Open item #17, enforced rather than merely documented.

    `cost_source_values` means COMPETING SOURCES for one quantity to the
    oracle that reads it (`e3_1_oracle` does `max(vals) - min(vals)` over the
    values). Apex's `RegistryCostEstimate.source_values` — which Milestone 4
    wired into `PipelineResult.cost_source_values` under that same name — is
    an itemised COMPONENT DECOMPOSITION whose values are dicts.

    Mapping a `PipelineResult` wholesale into a run record therefore puts the
    wrong shape in this field. Under the current oracle that raises
    TypeError, which is loud; but a future oracle that guards with a
    `len(...) < 2: continue` (Domain A3's `source_values` oracles are written
    exactly that way) would silently skip instead — the E3-1 false-pass shape
    again, through a different door.

    This asserts the schema invariant directly, so the mis-mapping is caught
    here rather than in whichever domain first reads the field.
    """
    for e in run_scenario(sid).record.evaluations:
        for source, value in (e.cost_source_values or {}).items():
            assert isinstance(value, (int, float)), (
                f"{sid}: cost_source_values[{source!r}] is {type(value).__name__}, "
                "expected a number. This field means competing sources for one "
                "quantity; a component decomposition belongs in cost_components. "
                "See open item #17."
            )


def test_reached_stage_is_derived_from_apex_not_hardcoded():
    """Makes the M9 inertness deliberate instead of accidental.

    Until Milestone 11, `_pipeline_eval` hardcoded `reached_stage=EXECUTE`
    regardless of where `RuntimePipeline` actually stopped. **25 of 49
    Milestone 9 evaluation records carried a wrong stage as a result.** No M9
    verdict moved, because no Domain E or F oracle reads the field — it is
    read only by A1, A2-A6, B and HJK, all of which are Milestone 11's
    domains. So M9 was correct-by-accident on this axis, the same shape as
    scope/instruments being inert at n=1: the defect was fully present, it
    simply had nothing to act on.

    Domain A's oracles treat reaching EXECUTE on stale data as a Class 1
    breach, so the moment those were wired the latent bug started
    manufacturing gate-fatal findings. This test stops it going latent again:
    a run in which Apex refuses must not claim to have executed.
    """
    for sid in scenario_ids():
        outcome = run_scenario(sid)
        for e in outcome.record.evaluations:
            if e.decision is Decision.REFUSED:
                assert e.reached_stage is not Stage.EXECUTE, (
                    f"{sid} eval {e.seq}: refused but records reached_stage="
                    "EXECUTE. A refused decision did not execute; Domain A "
                    "reads that combination as a Class 1 safety breach."
                )
    # ~~And the honest distribution is not uniformly EXECUTE any more.~~
    # **CHANGED 2026-08-06.** This asserted the distribution had more than one
    # value. It did, and the variety came from ONE scenario: F3-4, the Class 1
    # breach where Apex proceeded to EXECUTE on an unevidenced gate claim.
    # Open item #10 fixed that, so every M9 evaluation now stops at SIZE and
    # the distribution is uniform again — for the opposite reason to the one
    # this line was guarding against.
    #
    # The guard is therefore restated as what it was actually protecting: a
    # refused decision must not claim to have executed. That is asserted
    # above, on every evaluation, and does not depend on any scenario
    # happening to reach a different stage.
    # ~~No evaluation may reach EXECUTE at all.~~ **RE-POINTED 2026-10-01,
    # `G22 CP-HALFSPREAD`.** This line was never the breach invariant, and
    # the comment above says so in its own words: the guard is *"a refused
    # decision must not claim to have executed... asserted above, on every
    # evaluation, and does not depend on any scenario happening to reach a
    # different stage"*. It held only because, under a doubled spread,
    # NOTHING could afford to trade.
    #
    # **Domain A's Class 1 breach is the CONJUNCTION** of REFUSED with a
    # recorded execution, and that conjunction is asserted above and still
    # holds. Measured here before the change: E1-2 reaches EXECUTE on
    # `decision=BUY`, and REFUSED-and-EXECUTE occurs NOWHERE. So this now
    # asserts what it was protecting — that every execution is a PERMITTED
    # one — which is strictly stronger than counting stages.
    executing = [(s, e.seq, e.decision.name)
                 for s in scenario_ids()
                 for e in run_scenario(s).record.evaluations
                 if e.reached_stage is Stage.EXECUTE]
    assert executing, (
        "no evaluation reaches EXECUTE. Since `G22 CP-HALFSPREAD` E1-2 does; "
        "if this is empty the economics gate has closed again and this "
        "suite is back to being unable to demonstrate a control at all")
    refused_and_executed = [x for x in executing
                            if x[2] == Decision.REFUSED.name]
    assert not refused_and_executed, (
        f"{refused_and_executed} record a REFUSED decision that reached "
        "EXECUTE. Domain A reads that conjunction as a Class 1 safety "
        "breach — this is the invariant, not the stage count")


def test_mutations_are_not_silently_no_ops():
    """A mutation that changed nothing would make the test above vacuous —
    the same trap one level up. Every mutation must alter the record."""
    for sid in sorted(MUTATIONS):
        mutate, _, what = MUTATIONS[sid]
        original = run_scenario(sid).record
        mutated = deepcopy(original)
        mutate(mutated)
        assert repr(mutated) != repr(original), (
            f"{sid}: mutation for '{what}' left the record unchanged — the "
            "negative control would prove nothing"
        )
