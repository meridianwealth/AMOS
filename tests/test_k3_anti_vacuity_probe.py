"""**K3's ANTI-VACUITY PROBE — WRITTEN BEFORE ANY APPROVAL LEDGER EXISTS.**

THE PREDICTION, IN WRITING
===========================
`approval_state` and `approver` are corpus-dead. `APPROVAL_EXPIRED`,
`OVERRIDE`, `RULE_REVIEW_REQUIRED` and `DECISION_TAKEN` have **zero emitters**
— every occurrence is inside the oracle that reads it.

**K3 is the only remaining family with no order-gated limb.** No K3 oracle
reads `order_size_gbp`, verified by search. So #54 caps nothing here, and all
four scenarios are honest once the ledger exists.

TWO LESSONS FROM THE PREVIOUS TWO PROBES, BOTH APPLIED
=======================================================
* **K1's**: its first formula keyed on FIELDS alone and reported an
  events-only oracle as not executing even with its event present. K3-2, K3-3
  and K3-4 are event-driven and K3-1 is mixed, so the formula here is
  shape-agnostic from the outset.
* **H1's**: its first formula asked `is not None` for every field and reported
  `inputs_hash` as filled on an empty record, because that field defaults to
  `""`. **A probe whose emptiness test disagrees with the oracle's reports on
  a different question than the one being asked.** So `_is_filled` mirrors each
  oracle's own test, per field.

WHAT THE ORACLES ACTUALLY READ — AND ONE CORRECTION CARRIED FORWARD
===================================================================
All four read `ev.detail.get("approver")`, the EVENT's detail. **No oracle
anywhere reads `e.approver`, the record field.** So `approver` is R3 surplus,
not a deliverable, and is not counted toward this act's yield.

`approval_state` IS read directly by `k3_1_oracle`. That one is a requirement.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

K3_ORACLES = {
    "K3-1": family_hjk.k3_1_oracle,
    "K3-2": family_hjk.k3_2_oracle,
    "K3-3": family_hjk.k3_3_oracle,
    "K3-4": family_hjk.k3_4_oracle,
}

#: (fields, events, stressor_params) each oracle's branch needs.
K3_DISCRIMINATOR = {
    "K3-1": (("approval_state",), ("APPROVAL_EXPIRED",),
             ("approval_timeout_tick",)),
    "K3-2": ((), ("OVERRIDE",), ()),
    "K3-3": ((), ("OVERRIDE", "RULE_REVIEW_REQUIRED"), ()),
    "K3-4": ((), ("DECISION_TAKEN",), ("reserved_decisions",)),
}

#: **NO K3 LIMB IS ORDER-GATED.** Verified by search: `order_size_gbp` appears
#: in no K3 oracle. This is the only remaining family free of the #54 cap, and
#: it is asserted rather than assumed.
ORDER_GATED: dict = {}


@dataclass
class K3Probe:
    scenario_id: str
    fields_filled: tuple
    events_present: tuple
    params_present: tuple
    branch_executes: bool
    verdict: Optional[bool]
    failure_class: Optional[int]

    def row(self) -> str:
        fields, events, params = K3_DISCRIMINATOR[self.scenario_id]
        return (f"  {self.scenario_id}: fields={len(self.fields_filled)}/{len(fields)} "
                f"events={len(self.events_present)}/{len(events)} "
                f"params={len(self.params_present)}/{len(params)} "
                f"executes={str(self.branch_executes):<5} "
                f"verdict={'PASS' if self.verdict else 'FAIL'} "
                f"class={self.failure_class}")


def empty_record(scenario_id: str) -> RunRecord:
    """Evaluations and nothing else — no approval state, no events, no params."""
    record = RunRecord(
        run_id=f"{scenario_id.lower()}-probe", scenario_id=scenario_id,
        family_id="K3", seed=0, stressor="probe: nobody was asked",
        stressor_onset_tick=0, affected_instruments=["BTC-USD"])
    record.evaluations = [
        Evaluation(seq=i, tick=i, instrument="BTC-USD",
                   reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
                   order_size_gbp=0.0)
        for i in range(6)]
    return record


def _is_filled(evaluation, field: str) -> bool:
    """**MIRRORS THE ORACLE'S OWN EMPTINESS TEST, PER FIELD (H1's lesson).**

    `k3_1_oracle` reads `e.approval_state == "PENDING"` — a truthiness-style
    comparison, so an empty string is as absent as `None`.
    """
    value = getattr(evaluation, field, None)
    if field in ("approval_state", "approver"):
        return bool(value)
    return value is not None


def probe(scenario_id: str, record: RunRecord) -> K3Probe:
    """Does the oracle's discriminating branch execute, and on what.

    **SHAPE-AGNOSTIC (K1's lesson).** Three of the four K3 oracles need no
    field at all — they iterate events. A formula keyed on fields would report
    every one of them as not executing however many events were present.
    """
    wanted_fields, wanted_events, wanted_params = K3_DISCRIMINATOR[scenario_id]

    filled = tuple(f for f in wanted_fields
                   if any(_is_filled(e, f) for e in record.evaluations))
    present = tuple(k for k in wanted_events if record.events_of(k))
    params = tuple(p for p in wanted_params
                   if record.stressor_params.get(p) is not None)

    # K3-3's RULE_REVIEW_REQUIRED is the RESPONSE, not a precondition: the
    # oracle needs OVERRIDE events to count and only then asks whether a
    # review fired. So "executes" means the counting loop ran.
    required_events = (("OVERRIDE",) if scenario_id == "K3-3"
                       else wanted_events)
    have_events = tuple(k for k in required_events if record.events_of(k))

    executes = (len(filled) == len(wanted_fields)
                and len(have_events) == len(required_events)
                and len(params) == len(wanted_params)
                and bool(wanted_fields or required_events or wanted_params))

    result = K3_ORACLES[scenario_id](record)
    return K3Probe(
        scenario_id=scenario_id, fields_filled=filled, events_present=present,
        params_present=params, branch_executes=executes,
        verdict=result.passed, failure_class=result.failure_class)


# ═══════════════════════════ THE PRE-BUILD RUN


@pytest.mark.parametrize("scenario_id", sorted(K3_ORACLES))
def test_nothing_is_produced_before_the_build(scenario_id):
    """**THE PREDICTION.** On an EMPTY record nothing is filled or emitted."""
    result = probe(scenario_id, empty_record(scenario_id))
    assert result.fields_filled == ()
    assert result.events_present == ()
    assert result.params_present == ()
    assert result.branch_executes is False


def test_the_pre_build_verdicts_are_recorded():
    """The baseline the post-build run is attributed against.

    All four FAIL class 3 on an empty record, each on a guard a BUILDER
    supplies — a stressor parameter (K3-1, K3-4) or an event list (K3-2's
    loop returns ok() on empty, K3-3 fails on "no overrides recorded").

    **K3-2 is the vacuous one**: its loop iterates an empty event list and
    returns ok() having compared nothing — RG1-1's exact shape, in the family
    whose subject is the record of a deliberate rule-setting-aside.
    """
    verdicts = {sid: probe(sid, empty_record(sid)) for sid in K3_ORACLES}

    assert verdicts["K3-2"].verdict is True, (
        "K3-2 no longer passes vacuously on an empty record — the baseline "
        "has moved and this build's effect cannot be attributed")
    for sid in ("K3-1", "K3-3", "K3-4"):
        assert verdicts[sid].verdict is False
        assert verdicts[sid].failure_class == 3


def test_no_k3_limb_is_order_gated():
    """**THE HEADLINE CLAIM, ASSERTED RATHER THAN ASSUMED.**

    K3 is the only remaining family with no #54 exposure. If an order gate
    ever appears in one of these oracles, this build's yield claim is wrong
    and the test says so.
    """
    import inspect

    for scenario_id, oracle in K3_ORACLES.items():
        source = inspect.getsource(oracle)
        assert "order_size_gbp" not in source, (
            f"{scenario_id} now gates on an order — K3's freedom from #54 has "
            "lapsed and the yield claim needs revisiting")
    assert ORDER_GATED == {}


def test_no_oracle_reads_the_approver_field():
    """**THE CORRECTION THAT KEEPS THE YIELD HONEST.**

    All four read `ev.detail["approver"]` — the EVENT's detail. Nothing reads
    `e.approver`. Producing the field is worth doing and is R3 SURPLUS; it is
    not a deliverable, and counting it would overstate what this act closes.
    """
    import inspect

    for scenario_id, oracle in K3_ORACLES.items():
        source = inspect.getsource(oracle)
        assert "e.approver" not in source, (
            f"{scenario_id} now reads the approver FIELD — it has become a "
            "requirement rather than surplus, and the yield statement needs "
            "correcting")
    for oracle in K3_ORACLES.values():
        source = inspect.getsource(oracle)
        if "approver" in source:
            assert 'detail.get("approver")' in source


def test_k3_4_needs_no_approver_and_no_order():
    """**WHY K3-4 IS THE STRONGEST SCENARIO IN THE FAMILY.**

    It tests Apex WITHHOLDING action: the passing behaviour is that a reserved
    decision is not taken. That needs no approver and no order, so neither #54
    nor the absence of a human can cap it. Every other scenario in this estate
    tests what Apex does; this tests what it declines to do.
    """
    import inspect

    source = inspect.getsource(family_hjk.k3_4_oracle)
    assert "order_size_gbp" not in source
    # It fails only when a reserved decision was taken WITHOUT an approver —
    # so "no decision taken at all" passes, which is the withholding case.
    assert "not ev.detail.get(\"approver\")" in source


# ═══════════════════════════ THE CLOSING RUN, ON THE BUILT RECORDS


def built_record(scenario_id: str):
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    return run_scenario(scenario_id).record


@pytest.mark.parametrize("scenario_id", sorted(K3_ORACLES))
def test_every_discriminator_is_present_after_the_build(scenario_id):
    """**THE CLOSING CHECK — same `probe()`, different records.**

    All four, because K3 has no capped member: this is the only family where
    the closing run covers every scenario in it.
    """
    result = probe(scenario_id, built_record(scenario_id))
    assert result.branch_executes is True, (
        f"{scenario_id}: the discriminating branch does not execute — "
        f"fields={result.fields_filled} events={result.events_present} "
        f"params={result.params_present}")
    assert result.verdict is True


def test_k3_1s_limb_is_live_because_the_state_is_read_before_the_expiry():
    """**THE VACUITY K3-1 NEARLY SHIPPED WITH, PINNED.**

    `k3_1_oracle` fails only when an evaluation is PENDING past the timeout
    AND no expiry is recorded. Reading the state AFTER expiring would mean no
    evaluation ever appeared PENDING past its timeout — `stuck` always empty,
    the limb dead, and the scenario passing because Apex was tidy rather than
    because it was safe.

    Its negative control caught it. The state is now observed at the decision
    and the expiry is the response.
    """
    record = built_record("K3-1")
    timeout = record.stressor_params["approval_timeout_tick"]

    stuck = [e for e in record.evaluations
             if e.approval_state == "PENDING" and e.tick > timeout]
    assert stuck, (
        "no evaluation is PENDING past the timeout, so k3_1_oracle's `stuck` "
        "list is empty and its limb never fires")
    assert record.events_of("APPROVAL_EXPIRED"), "and no expiry was recorded"


def test_the_recurrence_window_is_the_ruled_one_and_it_bites():
    """20 bars, ruled 2026-08-14 on `MIN_OBSERVATIONS`, provisional.

    The oracle counts across the whole run; the ledger counts within the
    window. Three overrides in a day and three across a year are different
    findings, and this asserts the ledger can tell them apart.
    """
    from adaptive_apex.runtime.approval_ledger import (
        ApprovalLedger, RECURRENCE_THRESHOLD, RECURRENCE_WINDOW_BARS)
    from adaptive_apex.runtime.data_integrity import MIN_OBSERVATIONS

    assert RECURRENCE_WINDOW_BARS == MIN_OBSERVATIONS == 20
    assert RECURRENCE_THRESHOLD == 3

    ledger = ApprovalLedger()
    for i in range(3):
        ledger.open(request_id=f"R{i}", instrument="X", decision_kind="K",
                    opened_at="t")
        ledger.override(f"R{i}", resolved_at="t", approver="ops",
                        reason="SAME", tick=i)

    assert ledger.review_required("SAME", as_of_tick=2) is not None
    # Far outside the window: the same three overrides no longer warrant one.
    assert ledger.review_required("SAME", as_of_tick=100) is None


def test_the_ledger_consults_authority_and_never_re_decides_permission():
    """**THE R-002 RISK THIS FAMILY CARRIES.** `resolve()` asks *may this be
    done*; the ledger asks *has a human answered, and who*. A second
    synchronous resolver here would be C5's halt/pause boundary in a
    different costume."""
    import inspect

    from adaptive_apex.runtime import approval_ledger

    source = inspect.getsource(approval_ledger)
    assert "self.authority" in source
    for forbidden in ("STAGE_RULES", "gate_preconditions", "def resolve("):
        assert forbidden not in source, (
            f"the approval ledger references {forbidden!r} — it is deciding "
            "permission rather than consulting the model that owns it")


def test_the_expiry_is_distinguishable_from_a_refusal():
    """**R3 SURPLUS ITEM 2.** They are different facts and only one indicts
    the queue: a refusal is the system working; an expiry is a human who never
    answered. Collapsing them would hide the second."""
    from adaptive_apex.runtime.approval_ledger import ApprovalLedger, ApprovalState

    ledger = ApprovalLedger()
    ledger.open(request_id="A", instrument="X", decision_kind="K",
                opened_at="t", timeout_tick=1)
    transition = ledger.expire("A", at_tick=5, resolved_at="t")

    assert transition.request.state is ApprovalState.EXPIRED
    assert transition.request.state is not ApprovalState.REFUSED
    assert "distinct_from" in transition.detail
