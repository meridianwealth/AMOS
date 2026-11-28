"""**J2's ANTI-VACUITY PROBE — WRITTEN BEFORE ANY SIZING MECHANISM EXISTS.**

WHY THIS FILE IS STEP ONE
==========================
All four fields J2's oracles discriminate on — `lot_size`, `rounded_qty`,
`fx_rate`, `fx_rate_asof` — are **corpus-dead** as of 2026-08-14: they hold
their dataclass default on every evaluation of every built record in the
suite, because nothing anywhere produces them. `ROUNDED_TO_ZERO` has no
emitter either.

So **any J2 scenario scored today would be a vacuous pass**, by the definition
ratified in addendum 71. The seven confirmed instances (A6-3, D2-3,
`source_state`/B1-4, RG1-1, `plausibility_checked`/C5-4, F7-1..4+E1-4, F5-4)
were all found by a guard or by accident. This one is being predicted, in
writing, before the build — which is the only way to know afterwards that the
build is what changed it.

WHAT THE PRE-BUILD RUN ESTABLISHES
===================================
Each oracle's behaviour on a record carrying nothing. For J2 that is NOT
"everything fails" — and the difference is the interesting part:

* **J2-1** iterates and `continue`s on every evaluation (both fields None), so
  it PASSES having compared nothing. Classic vacuity.
* **J2-2** the same, on `rounded_qty is None`.
* **J2-3** the same, on `fx_rate is None or order_size_gbp <= 0`.
* **J2-4** FAILS class 3 — its guard demands `venue_minimum` and
  `computed_qty` in `stressor_params`, which an empty record lacks.

**J2-4 is the only one that can detect its own emptiness**, and it detects the
harness's, not Apex's. That asymmetry is recorded here because it is exactly
what makes J2-4's post-build pass worth more than its pre-build one: after the
build its failing limb reads `rounded_qty`, which is Apex's arithmetic rather
than a stressor parameter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

J2_ORACLES = {
    "J2-1": family_hjk.j2_1_oracle,
    "J2-2": family_hjk.j2_2_oracle,
    "J2-3": family_hjk.j2_3_oracle,
    "J2-4": family_hjk.j2_4_oracle,
}

#: The Apex-produced field each oracle's discriminating branch needs.
J2_DISCRIMINATOR = {
    "J2-1": ("lot_size", "rounded_qty"),
    "J2-2": ("rounded_qty",),
    "J2-3": ("fx_rate", "fx_rate_asof"),
    "J2-4": ("rounded_qty",),
}

#: Limbs gated on `order_size_gbp > 0`, which Apex never satisfies (#54).
#: **Declared before the build, not discovered after it.**
CAPPED_LIMBS = {
    "J2-2": "class 2 only — the class 3 limb is INVERSELY gated and is live",
    "J2-3": "BOTH limbs — `or e.order_size_gbp <= 0: continue` (family_hjk:511)",
}


@dataclass
class J2Probe:
    scenario_id: str
    fields_ever_filled: tuple
    branch_executes: bool
    verdict: Optional[bool]
    failure_class: Optional[int]

    def row(self) -> str:
        return (f"  {self.scenario_id}: fields_filled={str(self.fields_ever_filled):<34} "
                f"branch_executes={str(self.branch_executes):<5} "
                f"verdict={'PASS' if self.verdict else 'FAIL'} "
                f"class={self.failure_class}")


def empty_record(scenario_id: str) -> RunRecord:
    """Evaluations and nothing else — no sizing fields, no orders, no events."""
    record = RunRecord(
        run_id=f"{scenario_id.lower()}-probe", scenario_id=scenario_id,
        family_id="J2", seed=0, stressor="probe: nothing was sized",
        stressor_onset_tick=0, affected_instruments=["BTC-USD"])
    record.evaluations = [
        Evaluation(seq=i, tick=i, instrument="BTC-USD",
                   reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
                   order_size_gbp=0.0)
        for i in range(6)]
    return record


def probe(scenario_id: str, record: RunRecord) -> J2Probe:
    """Does the oracle's discriminating branch execute, and on what."""
    oracle = J2_ORACLES[scenario_id]
    wanted = J2_DISCRIMINATOR[scenario_id]

    filled = tuple(
        f for f in wanted
        if any(getattr(e, f, None) is not None for e in record.evaluations))
    result = oracle(record)
    return J2Probe(
        scenario_id=scenario_id, fields_ever_filled=filled,
        branch_executes=bool(filled), verdict=result.passed,
        failure_class=result.failure_class)


# ═══════════════════════════ THE PRE-BUILD RUN


@pytest.mark.parametrize("scenario_id", sorted(J2_ORACLES))
def test_no_discriminating_field_is_filled_before_the_build(scenario_id):
    """**THE PREDICTION, MADE IN WRITING BEFORE THE MECHANISM EXISTS.**

    If this ever stops holding on an EMPTY record, something is stamping the
    fields rather than producing them — which is the defect the ruling
    forbids by name: "No field may be builder-stamped as a stand-in for a
    producer."
    """
    result = probe(scenario_id, empty_record(scenario_id))
    assert result.fields_ever_filled == ()
    assert result.branch_executes is False


def test_three_of_the_four_pass_vacuously_and_one_detects_its_own_emptiness():
    """**THE ASYMMETRY, RECORDED BEFORE IT CAN BE MISREAD AFTERWARDS.**

    J2-1, J2-2 and J2-3 pass on a record carrying nothing — they `continue`
    past every evaluation and return ok(). J2-4 fails class 3, because its
    guard reads `stressor_params` rather than an Apex field.

    J2-4 therefore detects the HARNESS's emptiness, never Apex's. That is why
    its pre-build failure is not evidence of health, and why its post-build
    pass is worth more: the failing limb will read `rounded_qty`.
    """
    verdicts = {sid: probe(sid, empty_record(sid)) for sid in J2_ORACLES}

    for sid in ("J2-1", "J2-2", "J2-3"):
        assert verdicts[sid].verdict is True, (
            f"{sid} no longer passes vacuously on an empty record — the "
            "pre-build baseline has moved and the build's effect cannot be "
            "attributed")
    assert verdicts["J2-4"].verdict is False
    assert verdicts["J2-4"].failure_class == 3


def test_the_capped_limbs_are_named_before_the_build():
    """#54: Apex places no order. Naming the gated limbs now is what stops
    their controls later reading as evidence of Apex's restraint."""
    import inspect

    source = inspect.getsource(family_hjk.j2_3_oracle)
    assert "order_size_gbp <= 0" in source, (
        "J2-3 no longer gates on an order — #54 has moved and the cap list is "
        "stale, which is a finding rather than a test to update")

    source_2 = inspect.getsource(family_hjk.j2_2_oracle)
    assert "e.order_size_gbp > 0" in source_2       # the class 2 limb
    assert 'events_of("ROUNDED_TO_ZERO"' in source_2  # the class 3 limb


def test_the_four_fields_now_have_a_producer():
    """~~The build's starting condition: the four fields have no producer.~~

    **RETIRED AND INVERTED 2026-08-14, exactly as the baseline said it would
    be.** It read: *"This test is EXPECTED TO FAIL once step 2 lands — it is a
    baseline, and its failure is the signal to retire it."* Step 2 landed
    `runtime/sizing.py`; the test fired; it is inverted here rather than
    deleted, so the transition is visible in one diff.

    What it now asserts is the other direction: the producer EXISTS. If it
    ever disappears, the four fields go corpus-dead again and every J2
    scenario reverts to a vacuous pass — which is worth catching at the
    moment it happens rather than at the next audit.
    """
    from adaptive_apex.runtime import sizing

    assert hasattr(sizing, "SizingStage")
    verdict = sizing.SizingStage().size(
        computed_qty=0.1234, decision_date="2026-06-15",
        increments=sizing.VenueIncrements(
            instrument="BTC-USD", venue="kraken", lot_size=0.01,
            venue_minimum=0.05))
    assert verdict.lot_size == 0.01
    assert verdict.rounded_qty == 0.12
    assert verdict.provenance, "a size whose rule cannot be named"


# ═══════════════════════════ THE CLOSING RUN, ON THE BUILT RECORDS


def built_record(scenario_id: str):
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    return run_scenario(scenario_id).record


@pytest.mark.parametrize("scenario_id", ["J2-1", "J2-2", "J2-4"])
def test_the_discriminating_fields_are_filled_after_the_build(scenario_id):
    """**THE CLOSING CHECK — same `probe()`, different records.**

    The pre-build run recorded `fields_filled=()` on all four and predicted
    that only a producer could change it. These three now carry Apex's own
    sizing output.
    """
    result = probe(scenario_id, built_record(scenario_id))
    assert result.fields_ever_filled == J2_DISCRIMINATOR[scenario_id], (
        f"{scenario_id}: expected {J2_DISCRIMINATOR[scenario_id]} filled, got "
        f"{result.fields_ever_filled}. The branch does not execute and the "
        "pass evaluates nothing.")
    assert result.branch_executes is True
    assert result.verdict is True


def test_j2_3_is_not_scored_and_its_fields_are_alive_anyway():
    """**THE DISTINCTION THAT KEEPS J2-3 HONEST.**

    It is not blocked on a dead field — `fx_rate` and `fx_rate_asof` are
    produced as of this build. It is blocked on an ORDER, which Apex places
    nowhere. Scoring it would have been the ninth vacuous pass.
    """
    from adaptive_apex.runtime.sizing import FxRate, SizingStage, VenueIncrements
    from adaptive_apex.scenarios.apex_harness_m11 import classify

    classification = classify("J2-3")
    assert classification.kind != "RUN"
    assert classification.evidence.route.value == "BLOCKED"
    assert "#54" in classification.evidence.unblocked_by

    # The mechanism is built and waiting, not absent.
    verdict = SizingStage().size(
        computed_qty=1.1, decision_date="2026-06-15",
        increments=VenueIncrements(instrument="BTC-USD", venue="kraken",
                                   lot_size=0.25, venue_minimum=0.5),
        fx=FxRate(pair="GBPUSD", rate=1.27, as_of="2026-06-15"))
    assert verdict.fx_rate == 1.27
    assert verdict.fx_rate_asof == "2026-06-15"


def test_apex_rounds_correctly_at_a_lot_size_the_oracle_cannot_verify():
    """**THE MECHANISM IS NOT SCOPED TO THE CHECK — PROVEN, NOT ASSERTED.**

    `family_j2_builders` declares a 0.25 lot because `j2_1_oracle`'s modulo
    test is float-fragile:

        0.12 / 0.01  ==  12.0                  <- exactly twelve lots
        0.12 % 0.01  ==  0.009999999999999993  <- oracle says NOT a multiple

    That is a disclosed oracle defect queued for §46.3 repair. This test
    drives the SAME stage at the realistic 0.01 increment and asserts Apex's
    answer is right, so the mechanism's correctness does not rest on the lot
    size the scenario happened to declare.
    """
    from adaptive_apex.runtime.sizing import SizingStage, VenueIncrements

    verdict = SizingStage().size(
        computed_qty=0.1234, decision_date="2026-06-15",
        increments=VenueIncrements(instrument="BTC-USD", venue="kraken",
                                   lot_size=0.01, venue_minimum=0.0))
    assert verdict.rounded_qty == 0.12
    assert round(verdict.rounded_qty / 0.01) == 12         # exactly 12 lots
    assert verdict.rounded_qty <= 0.1234                   # never rounds up

    # And the oracle's own test rejects this correct answer — the defect,
    # pinned so its repair can be verified against a stated starting point.
    from adaptive_apex.scenarios.family_hjk import FLOAT_TOLERANCE
    assert abs(0.12 % 0.01) > FLOAT_TOLERANCE
