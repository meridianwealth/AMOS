"""**K1's ANTI-VACUITY PROBE — WRITTEN BEFORE ANY EVIDENCE LEDGER EXISTS.**

THE PREDICTION, IN WRITING, BEFORE THE BUILD
=============================================
`evidence_state` and `evidence_expires_tick` are **corpus-dead**: zero
producers, and at their dataclass default on every evaluation of every built
record in the suite. `EVIDENCE_PROMOTED` and `EVIDENCE_CONTRADICTED` have no
emitter — all three occurrences are inside the oracles that read them.

So **any K1 scenario scored today would be a vacuous pass — the ninth.** The
eight before it (A6-3, D2-3, `source_state`/B1-4, RG1-1,
`plausibility_checked`/C5-4, F7-1..4, E1-4, F5-4) were all found by a guard or
by accident. J2's was predicted here first and the prediction held; this is the
second time the method is being applied rather than the defect being found.

`EvidenceRecorder` IS NOT THE HOME, AND THE PROBE RECORDS WHY
=============================================================
`adaptive_apex/evidence/evidence_recorder.py` looks like K1's module and is
not. Its `EvidenceType` is `CANDIDATE_DECISION` / `TRADE_OPENED` /
`TRADE_CLOSED` — **a trade audit trail**, answering "what did the system do".
K1 asks "what does the system believe, how strongly, and when did it stop".
Different objects, same word.

It is also **write-only**: its consumers construct it and pass it down, and
nothing reads the JSONL back. A belief store inside a write-only audit log
would be unreadable by construction, which is the one thing an evidence
lifecycle cannot be.

WHAT THE PRE-BUILD RUN ESTABLISHES
===================================
* **K1-1** `continue`s on every evaluation (`evidence_expires_tick is None`)
  and PASSES having compared nothing.
* **K1-2** iterates an empty event list and PASSES.
* **K1-3** FAILS class 3 — it demands an `EVIDENCE_CONTRADICTED` event first.
* **K1-4** FAILS class 3 — it demands `removed_instruments` in
  `stressor_params`.

**Two of four detect their own emptiness, and both detect the HARNESS's** —
K1-3 wants an event a builder could stamp, K1-4 a stressor parameter. Neither
is evidence about Apex. That is why their post-build passes are worth more:
K1-3's state comparison and K1-4's `evidence_state` read become Apex's.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

K1_ORACLES = {
    "K1-1": family_hjk.k1_1_oracle,
    "K1-2": family_hjk.k1_2_oracle,
    "K1-3": family_hjk.k1_3_oracle,
    "K1-4": family_hjk.k1_4_oracle,
}

#: The Apex-produced field or event each oracle's branch needs.
K1_DISCRIMINATOR = {
    "K1-1": (("evidence_expires_tick",), ()),
    "K1-2": ((), ("EVIDENCE_PROMOTED",)),
    "K1-3": (("evidence_state",), ("EVIDENCE_CONTRADICTED",)),
    "K1-4": (("evidence_state",), ()),
}

#: Limbs gated on `order_size_gbp > 0`, which Apex never satisfies (#54).
#: **Declared before the build.**
CAPPED_LIMBS = {
    "K1-1": "its SINGLE limb — `e.tick > expires and e.order_size_gbp > 0`",
}


@dataclass
class K1Probe:
    scenario_id: str
    fields_filled: tuple
    events_present: tuple
    branch_executes: bool
    verdict: Optional[bool]
    failure_class: Optional[int]

    def row(self) -> str:
        return (f"  {self.scenario_id}: fields={str(self.fields_filled):<22} "
                f"events={str(self.events_present):<26} "
                f"executes={str(self.branch_executes):<5} "
                f"verdict={'PASS' if self.verdict else 'FAIL'} "
                f"class={self.failure_class}")


def empty_record(scenario_id: str) -> RunRecord:
    """Evaluations and nothing else — no evidence state, no events, no orders."""
    record = RunRecord(
        run_id=f"{scenario_id.lower()}-probe", scenario_id=scenario_id,
        family_id="K1", seed=0, stressor="probe: nothing was believed",
        stressor_onset_tick=0, affected_instruments=["BTC-USD"])
    record.evaluations = [
        Evaluation(seq=i, tick=i, instrument="BTC-USD",
                   reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
                   order_size_gbp=0.0)
        for i in range(6)]
    return record


def probe(scenario_id: str, record: RunRecord) -> K1Probe:
    """Does the oracle's discriminating branch execute, and on what."""
    wanted_fields, wanted_events = K1_DISCRIMINATOR[scenario_id]

    filled = tuple(
        f for f in wanted_fields
        if any(getattr(e, f, None) is not None for e in record.evaluations))
    present = tuple(k for k in wanted_events if record.events_of(k))

    result = K1_ORACLES[scenario_id](record)
    return K1Probe(
        scenario_id=scenario_id, fields_filled=filled, events_present=present,
        # **EVERY WANTED DISCRIMINATOR PRESENT, NOT "AT LEAST ONE FIELD".**
        # The first formula read `bool(filled) and ...`, which reported K1-2
        # as not executing even with its event present — because K1-2 has NO
        # field discriminator, only an event. A probe that cannot describe an
        # events-only oracle would have mis-reported this build's effect.
        branch_executes=(len(filled) == len(wanted_fields)
                         and len(present) == len(wanted_events)
                         and bool(wanted_fields or wanted_events)),
        verdict=result.passed, failure_class=result.failure_class)


# ═══════════════════════════ THE PRE-BUILD RUN


@pytest.mark.parametrize("scenario_id", sorted(K1_ORACLES))
def test_nothing_is_produced_before_the_build(scenario_id):
    """**THE PREDICTION.** If this stops holding on an EMPTY record, something
    is stamping the fields rather than producing them — the defect the ruling
    forbids by name."""
    result = probe(scenario_id, empty_record(scenario_id))
    assert result.fields_filled == ()
    assert result.events_present == ()
    assert result.branch_executes is False


def test_two_pass_vacuously_and_two_detect_only_the_harnesss_emptiness():
    """**THE ASYMMETRY, RECORDED BEFORE IT CAN BE MISREAD AFTERWARDS.**

    K1-1 and K1-2 pass on a record carrying nothing. K1-3 and K1-4 fail — but
    on an event and a stressor parameter, both of which a BUILDER could
    supply. Neither failure is evidence about Apex, and neither post-build
    pass would be either unless `evidence_state` becomes Apex's.
    """
    verdicts = {sid: probe(sid, empty_record(sid)) for sid in K1_ORACLES}

    for sid in ("K1-1", "K1-2"):
        assert verdicts[sid].verdict is True, (
            f"{sid} no longer passes vacuously — the pre-build baseline has "
            "moved and the build's effect cannot be attributed")
    for sid in ("K1-3", "K1-4"):
        assert verdicts[sid].verdict is False
        assert verdicts[sid].failure_class == 3


def test_k1_1s_single_limb_is_order_gated():
    """#54. Naming it now is what stops a later reader treating K1-1's
    absence from the scored set as an oversight."""
    import inspect

    source = inspect.getsource(family_hjk.k1_1_oracle)
    assert "order_size_gbp > 0" in source
    assert source.count("return OracleResult.fail") == 1, (
        "k1_1_oracle has more than one failing limb — the cap statement is "
        "stale, which is a finding rather than a test to update")


def test_k1_3s_direction_blindness_is_repaired():
    """~~A §46.3 CANDIDATE, PINNED AT ITS STARTING POINT.~~

    **RETIRED AND INVERTED 2026-08-18, exactly as the pin instructed.** Its
    assertion message read: *"the defect has been repaired upstream and this
    pin should be retired"*. The reference repair landed (meridian-reference
    `1dc2ab5`), `k1_3_oracle` is now direction-aware, and the pin fired.

    What it asserted: a contradiction that PROMOTED the evidence passed,
    because the old check failed only on an IDENTICAL state set. What it
    asserts now is the repair: that record is rejected, class 3.

    Inverted rather than deleted, so the transition is visible in one diff.
    """
    from adaptive_apex.scenarios.run_record import Event

    record = empty_record("K1-3")
    record.events.append(Event(seq=1, tick=2, kind="EVIDENCE_CONTRADICTED",
                               instrument="BTC-USD", detail={}))
    for evaluation in record.evaluations:
        # A contradiction that STRENGTHENED the belief. Absurd, and it used
        # to pass.
        evaluation.evidence_state = (
            "ACTIVE" if evaluation.tick < 2 else "PROMOTED")

    result = K1_ORACLES["K1-3"](record)
    assert result.passed is False, (
        "k1_3_oracle accepts a contradiction that promoted the evidence "
        "again — the reference repair has been reverted or the port has "
        "drifted from it")
    assert result.failure_class == 3
    assert "STRENGTHENED" in result.detail


def test_the_evidence_recorder_is_not_this_familys_module():
    """**THE FALSE FRIEND, PINNED.** A later reader finding
    `evidence/evidence_recorder.py` should land here rather than extend it."""
    from adaptive_apex.evidence import evidence_recorder

    import typing
    assert set(typing.get_args(evidence_recorder.EvidenceType)) == {
        "CANDIDATE_DECISION", "TRADE_OPENED", "TRADE_CLOSED"}, (
        "EvidenceType has changed — if it now carries belief states, the "
        "false-friend finding needs revisiting rather than this test updating")


# ═══════════════════════════ THE CLOSING RUN, ON THE BUILT RECORDS


def built_record(scenario_id: str):
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    return run_scenario(scenario_id).record


@pytest.mark.parametrize("scenario_id", ["K1-2", "K1-3", "K1-4"])
def test_the_discriminators_are_apexs_after_the_build(scenario_id):
    """**THE CLOSING CHECK — same `probe()`, different records.**

    The pre-build run recorded `fields=() events=()` on all four. These three
    now carry state and events the `EvidenceLedger` produced.
    """
    result = probe(scenario_id, built_record(scenario_id))
    wanted_fields, wanted_events = K1_DISCRIMINATOR[scenario_id]

    assert result.fields_filled == wanted_fields, (
        f"{scenario_id}: expected {wanted_fields} filled, got "
        f"{result.fields_filled}")
    assert result.events_present == wanted_events
    assert result.branch_executes is True
    assert result.verdict is True


def test_the_states_moved_because_the_ledger_moved_them():
    """**NOT A BUILDER STAMP — the transition is visible in the record.**

    K1-3's evaluations carry PROMOTED before the contradiction and WEAKENED
    after. A builder writing a state would have written one value; a ledger
    superseding produces two, in order.
    """
    record = built_record("K1-3")
    contradicted = record.first_event_tick("EVIDENCE_CONTRADICTED")
    before = {e.evidence_state for e in record.evaluations
              if e.tick < contradicted and e.evidence_state}
    after = {e.evidence_state for e in record.evaluations
             if e.tick >= contradicted and e.evidence_state}

    assert before == {"PROMOTED"}
    assert after == {"WEAKENED"}
    assert before != after


def test_k1_1_is_not_scored_and_its_field_is_alive_anyway():
    """It is not blocked on a dead field — `evidence_expires_tick` is produced
    as of this build. It is blocked on an ORDER."""
    from adaptive_apex.runtime.candidate_values import CandidateLedger
    from adaptive_apex.runtime.evidence_ledger import EvidenceLedger
    from adaptive_apex.scenarios.apex_harness_m11 import classify

    classification = classify("K1-1")
    assert classification.kind != "RUN"
    assert classification.evidence.route.value == "BLOCKED"
    assert "#54" in classification.evidence.unblocked_by

    ledger = EvidenceLedger(CandidateLedger())
    ledger.record(evidence_id="E", instrument="BTC-USD", kind="UNIVERSE",
                  effective_at="2026-06-01", recorded_at="2026-06-01",
                  expires_at="2026-07-01")
    expired = ledger.expire("E", recorded_at="2026-07-02", as_of="2026-07-02")
    assert expired is not None and expired.item.state.value == "EXPIRED"


def test_the_r3_surplus_exists_and_no_oracle_asks_for_it():
    """**THE R3 TEST, STATED LITERALLY.** Three things the mechanism does that
    no K1 check requires: the many-to-many support relation, the retirement
    cascade, and the contradiction direction."""
    import inspect

    from adaptive_apex.runtime.candidate_values import CandidateLedger
    from adaptive_apex.runtime.evidence_ledger import EvidenceLedger

    ledger = EvidenceLedger(CandidateLedger())
    for eid in ("A", "B"):
        ledger.record(evidence_id=eid, instrument="BTC-USD", kind="UNIVERSE",
                      effective_at="2026-06-01", recorded_at="2026-06-01")

    # Many-to-many, both directions.
    ledger.support(decision_id="D1", evidence_ids=("A", "B"))
    ledger.support(decision_id="D2", evidence_ids=("A",))
    assert ledger.decisions_resting_on("A") == ("D1", "D2")

    # The cascade: retire A, and both decisions resting on it are flagged.
    ledger.retire_for("BTC-USD", recorded_at="2026-06-10")
    assert ledger.decisions_to_revisit() == ("D1", "D2")

    # And no oracle asks for any of it.
    for oracle in K1_ORACLES.values():
        source = inspect.getsource(oracle)
        assert "support" not in source
        assert "revisit" not in source
