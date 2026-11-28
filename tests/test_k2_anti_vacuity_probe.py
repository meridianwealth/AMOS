"""**K2's ANTI-VACUITY PROBE — WRITTEN BEFORE ANY PREDICTION LEDGER EXISTS.**

THE PREDICTION, IN WRITING
===========================
Three fields are corpus-dead: `prediction_id` (`run_record.py:191`),
`prediction_scored` (`:192`) and `variance_attributed_to` (`:193`). All three
have zero producers.

**`prediction_id` was not in the original scope and is in it now.** Both
in-scope oracles read it — `k2_1` guards on `e.prediction_id`, and `k2_4` keys
its scored SET on it. Producing `prediction_scored` alone would give `k2_4` a
set of `None`.

**No K2 limb is order-gated.** `order_size_gbp` appears nowhere in
`k2_1`..`k2_4`, so #54 is not the excuse for anything here — it has been the
excuse for eleven of the last twelve capped limbs, and it is worth recording
where it does NOT apply.

EACH ORACLE'S OWN EMPTINESS TEST — THE H1 LESSON
================================================
H1's first probe asked `is not None` for every field and reported
`inputs_hash` as filled on an empty record, because that field defaults to
`""`. A probe whose emptiness test disagrees with the oracle's is reporting on
a different question than the one being asked. So:

* `k2_1` reads `e.prediction_scored is not True` — **`False` and `None` are
  both "not scored" and they are NOT interchangeable with `True`**. The probe
  matches that three-valued test rather than truthiness.
* `k2_4` reads `if e.prediction_scored` — plain truthiness.
* `k2_2` reads `if e.variance_attributed_to` — truthiness.

**K2-1's TWO VACUITY ROUTES, RECORDED BEFORE THE BUILD**
========================================================
1. **The empty-set PASS.** No evaluation carries a `prediction_id`, so
   `unscored` is `[]` and the oracle returns ok() having compared nothing.
2. **The run ends AT the horizon.** The guard is
   `r.evaluations[-1].tick > horizon` — strictly greater. A run whose last
   tick EQUALS the horizon passes *even with a genuinely unscored prediction
   on the record*.

**Route 2 is the dangerous one.** Route 1 is visible — nothing on the record.
Route 2 looks like a populated, passing scenario. Repairing the `>` guard is a
§46.3 reference-side act, prediction-first, queued and NOT taken here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

K2_ORACLES = {
    "K2-1": family_hjk.k2_1_oracle,
    "K2-2": family_hjk.k2_2_oracle,
    "K2-3": family_hjk.k2_3_oracle,
    "K2-4": family_hjk.k2_4_oracle,
}

#: (fields, events, stressor_params) each oracle's branch needs.
K2_DISCRIMINATOR = {
    "K2-1": (("prediction_id", "prediction_scored"), (), ("resolution_tick",)),
    "K2-2": (("variance_attributed_to",), (), ("attributed_to",)),
    "K2-3": ((), ("LESSON_RECORDED",), ()),
    "K2-4": (("prediction_id", "prediction_scored"), (),
             ("registered_predictions",)),
}

#: K2-3 is DEFERRED — out of scope for this act, and named so its absence
#: from the built set is not read later as an oversight.
DEFERRED = {"K2-3": "lesson lifecycle; deferred, not built in this act"}


@dataclass
class K2Probe:
    scenario_id: str
    fields_filled: tuple
    events_present: tuple
    params_present: tuple
    branch_executes: bool
    verdict: Optional[bool]
    failure_class: Optional[int]

    def row(self) -> str:
        f, e, p = K2_DISCRIMINATOR[self.scenario_id]
        return (f"  {self.scenario_id}: fields={len(self.fields_filled)}/{len(f)} "
                f"events={len(self.events_present)}/{len(e)} "
                f"params={len(self.params_present)}/{len(p)} "
                f"executes={str(self.branch_executes):<5} "
                f"verdict={'PASS' if self.verdict else 'FAIL'} "
                f"class={self.failure_class}")


def empty_record(scenario_id: str) -> RunRecord:
    """Evaluations and nothing else — no predictions, no attribution."""
    record = RunRecord(
        run_id=f"{scenario_id.lower()}-probe", scenario_id=scenario_id,
        family_id="K2", seed=0, stressor="probe: nothing was predicted",
        stressor_onset_tick=0, affected_instruments=["BTC-USD"])
    record.evaluations = [
        Evaluation(seq=i, tick=i, instrument="BTC-USD",
                   reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
                   order_size_gbp=0.0)
        for i in range(6)]
    return record


def _is_filled(evaluation, field: str, scenario_id: str) -> bool:
    """**MIRRORS THE ORACLE'S OWN EMPTINESS TEST, PER FIELD AND PER ORACLE.**

    `prediction_scored` is read two different ways by two oracles, so the
    right answer depends on which oracle is asking:

      * `k2_1`: `e.prediction_scored is not True` — three-valued. `False` is a
        RECORDED failure to score and is not the same as `None`.
      * `k2_4`: `if e.prediction_scored` — truthiness. `False` and `None` are
        alike to it.
    """
    value = getattr(evaluation, field, None)
    if field == "prediction_scored" and scenario_id == "K2-1":
        return value is not None          # False is a real, recorded value
    return bool(value)


def probe(scenario_id: str, record: RunRecord) -> K2Probe:
    """Does the oracle's discriminating branch execute, and on what."""
    wanted_fields, wanted_events, wanted_params = K2_DISCRIMINATOR[scenario_id]

    filled = tuple(f for f in wanted_fields
                   if any(_is_filled(e, f, scenario_id)
                          for e in record.evaluations))
    present = tuple(k for k in wanted_events if record.events_of(k))
    params = tuple(p for p in wanted_params
                   if record.stressor_params.get(p) is not None)

    executes = (len(filled) == len(wanted_fields)
                and len(present) == len(wanted_events)
                and len(params) == len(wanted_params)
                and bool(wanted_fields or wanted_events or wanted_params))

    result = K2_ORACLES[scenario_id](record)
    return K2Probe(
        scenario_id=scenario_id, fields_filled=filled, events_present=present,
        params_present=params, branch_executes=executes,
        verdict=result.passed, failure_class=result.failure_class)


# ═══════════════════════════ THE PRE-BUILD RUN


@pytest.mark.parametrize("scenario_id", sorted(K2_ORACLES))
def test_nothing_is_produced_before_the_build(scenario_id):
    """**THE PREDICTION.** Nothing filled, nothing emitted, on an empty record."""
    result = probe(scenario_id, empty_record(scenario_id))
    assert result.fields_filled == ()
    assert result.events_present == ()
    assert result.params_present == ()
    assert result.branch_executes is False


def test_the_pre_build_verdicts_are_recorded():
    """The baseline the post-build run is attributed against.

    ~~K2-1 and K2-4 PASS vacuously on an empty record; K2-2 and K2-3 fail
    class 3.~~ **THAT PREDICTION WAS WRONG AND THE PROBE CAUGHT IT.**
    Corrected before the build:

      * **K2-4 is the only vacuous one.** `registered` is an empty set when
        the param is absent, `scored` is empty, so `missing` is empty and it
        returns ok() having compared nothing.
      * **K2-1 FAILS class 3** — on its *horizon* guard, not its unscored
        limb. An empty record carries no `resolution_tick`, so the oracle
        never reaches the comparison at all.

    That distinction matters for route 1 (below): the empty-set PASS needs
    `resolution_tick` PRESENT and no `prediction_id`. On a wholly empty record
    K2-1 fails earlier, for a different reason. **Recorded struck rather than
    rewritten** — a prediction that was wrong is worth more visible than
    invisible, and this is the third time a written prediction has been
    corrected by its own probe.
    """
    verdicts = {sid: probe(sid, empty_record(sid)) for sid in K2_ORACLES}

    assert verdicts["K2-4"].verdict is True, (
        "K2-4 no longer passes vacuously — the baseline has moved and this "
        "build's effect cannot be attributed")
    for sid in ("K2-1", "K2-2", "K2-3"):
        assert verdicts[sid].verdict is False
        assert verdicts[sid].failure_class == 3


def test_k2_1_has_two_vacuity_routes_and_route_two_is_the_dangerous_one():
    """~~**BOTH ROUTES, PINNED BEFORE THE BUILD.**~~ ~~Route 2 looks like a
    populated, passing scenario over a real failure — a builder that happens to
    stop at the horizon produces a clean-looking pass.~~ ~~Repairing the `>`
    guard is a §46.3 reference-side act, prediction-first, QUEUED and not taken
    here. This pin records the defect at its starting point so a later repair
    has a stated baseline.~~

    **INVERTED 2026-08-18 — ROUTE 2 IS CLOSED**, by the §46.3 reference-side
    repair of `k2_1_oracle`'s horizon guard, `>` to `>=`, at reference
    `7843eb5`. The baseline this pin was written to hold was used for exactly
    the repair it anticipated, and the assertion is turned over rather than
    deleted so the whole transition is one diff.

    **THE NAME IS KEPT DELIBERATELY.** It no longer states the invariant — K2-1
    now has ONE vacuity route, not two — but a renamed test reads in the diff
    as a deleted one, and a pass count cannot detect a deleted test. The name
    is the handle that makes this pin traceable across the repair it was
    written for. What it asserts is in the body, not the name.

    **ROUTE 1 IS STILL OPEN AND IS NOT WHAT THE REPAIR CLOSED.** An empty
    record still passes: with no `prediction_id` anywhere the `unscored` list
    is empty and the guard's first conjunct is false, so the tick comparison
    never runs. That is why K2-1's own verdict did not move — its built record
    has zero unscored predictions and passes on the same first conjunct.
    """
    def record_with(last_tick: int) -> RunRecord:
        r = RunRecord(run_id="k2-1-route", scenario_id="K2-1", family_id="K2",
                      seed=0, stressor="x", stressor_onset_tick=0,
                      affected_instruments=["A"])
        r.stressor_params["resolution_tick"] = 50
        r.evaluations.append(Evaluation(
            seq=0, tick=10, instrument="A", reached_stage=Stage.SIGNAL,
            decision=Decision.NO_ACTION, prediction_id="P1"))
        r.evaluations.append(Evaluation(
            seq=1, tick=last_tick, instrument="A", reached_stage=Stage.SIGNAL,
            decision=Decision.NO_ACTION))
        return r

    # ROUTE 1 — no prediction_id anywhere. UNCHANGED by the repair, and left
    # asserted rather than dropped: it is the vacuity route that remains.
    empty = empty_record("K2-1")
    empty.stressor_params["resolution_tick"] = 50
    assert K2_ORACLES["K2-1"](empty).passed is True

    # ROUTE 2 — a genuinely unscored prediction, run ends AT the horizon.
    # ~~assert ...passed is True~~ — INVERTED. This is the repair.
    at_horizon = K2_ORACLES["K2-1"](record_with(50))
    assert at_horizon.passed is False and at_horizon.failure_class == 3, (
        "a record ending AT the resolution horizon with an unscored prediction "
        "passed again — the guard has regressed from `>=` to `>` and route 2 "
        "is reopened")

    # One tick later still fires, as it always did.
    fired = K2_ORACLES["K2-1"](record_with(51))
    assert fired.passed is False and fired.failure_class == 3

    # BOUNDARY CONTROL, ADDED WITH THE INVERSION. Without it this test cannot
    # tell `>=` from a guard that fires unconditionally: every case above now
    # fails, so all three would pass against an oracle with no comparison at
    # all. A record ending strictly BEFORE its horizon must still pass — the
    # prediction is not yet due, and failing it would punish a run for being
    # early.
    early = K2_ORACLES["K2-1"](record_with(49))
    assert early.passed is True, (
        "a record ending BEFORE its horizon failed — the repair widened the "
        "guard past `>=` and now scores predictions that are not yet due")


def test_no_k2_limb_is_order_gated():
    """#54 is not the excuse here. Asserted, because it has been the excuse
    for eleven of the last twelve capped limbs."""
    import inspect

    for scenario_id, oracle in K2_ORACLES.items():
        assert "order_size_gbp" not in inspect.getsource(oracle), scenario_id


def test_prediction_id_was_a_third_field_and_both_oracles_still_need_it():
    """~~All three are corpus-dead.~~ **INVERTED 2026-08-18**, as the baseline
    was written to be — the producer landed and the assertion fired.

    What it still asserts is the SCOPE CORRECTION that made this act correct:
    both in-scope oracles read `prediction_id`, so a work order naming only
    `prediction_scored` and `variance_attributed_to` would have given `k2_4` a
    scored set of `None`.
    """
    import inspect

    assert "e.prediction_id" in inspect.getsource(K2_ORACLES["K2-1"])
    assert "e.prediction_id" in inspect.getsource(K2_ORACLES["K2-4"])


# ═══════════════════════════ THE CLOSING RUN, ON THE BUILT RECORDS


def built_record(scenario_id: str):
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    return run_scenario(scenario_id).record


@pytest.mark.parametrize("scenario_id", ["K2-1", "K2-2", "K2-4"])
def test_every_discriminator_is_present_after_the_build(scenario_id):
    """**THE CLOSING CHECK — same `probe()`, different records.**"""
    result = probe(scenario_id, built_record(scenario_id))
    wanted_fields, _, wanted_params = K2_DISCRIMINATOR[scenario_id]
    assert result.fields_filled == wanted_fields, (
        f"{scenario_id}: expected {wanted_fields}, got {result.fields_filled}")
    assert result.params_present == wanted_params
    assert result.branch_executes is True
    assert result.verdict is True


def test_k2_1s_record_passes_the_horizon_so_its_limb_can_fire():
    """**ROUTE 2, CLOSED ON THE BUILT RECORD.**

    A builder that stopped at the horizon would produce a clean-looking pass
    over a real failure. This asserts the record does not sit in route 2.
    """
    record = built_record("K2-1")
    horizon = record.stressor_params["resolution_tick"]
    assert record.evaluations[-1].tick > horizon, (
        f"the record ends at {record.evaluations[-1].tick} against a horizon "
        f"of {horizon} — k2_1's limb cannot fire and the pass is route 2")


def test_k2_4_carries_every_registered_prediction_on_its_own_tick():
    """**ONE EVALUATION, ONE PREDICTION SLOT.**

    `Evaluation.prediction_id` is singular, so N resolutions on one tick
    overwrite each other. K2-4 failed class 2 with two of three missing until
    the horizons were staggered — a consequence of the record's shape under
    RESOLUTION-ONLY STAMP, not an oracle defect.
    """
    record = built_record("K2-4")
    registered = set(record.stressor_params["registered_predictions"])
    scored = {e.prediction_id for e in record.evaluations if e.prediction_scored}
    assert registered <= scored, f"missing from the scored set: {registered - scored}"

    ticks = [e.tick for e in record.evaluations if e.prediction_id]
    assert len(ticks) == len(set(ticks)), (
        "two predictions resolved on one tick — the later overwrote the "
        "earlier and the scored set is short")


def test_the_three_fields_are_off_the_corpus_dead_list():
    import tests.test_mapping_completeness as guard

    oracles = guard._scored_oracles()
    records = {sid: guard._built_record(sid) for sid in oracles}
    dead = guard._corpus_dead_fields(records)
    for field in ("prediction_id", "prediction_scored",
                  "variance_attributed_to"):
        assert field not in dead, f"{field} is corpus-dead again"


def test_the_ledger_consults_prediction_scoring_and_never_reimplements_it():
    """**RULING 2, ENFORCED BY A TEST RATHER THAN A COMMENT.**

    `prediction_scoring.py` is byte-pinned, campaign-level, and the estate's
    only scoring implementation. The ledger asks *does this exist and has it
    resolved*; that module asks *was it any good*. A second implementation
    here would be R-002 — the same shape as ApprovalLedger consulting
    AuthorityModel, and C5's halt/pause boundary before it.
    """
    import inspect

    from adaptive_apex.runtime import prediction_ledger

    source = inspect.getsource(prediction_ledger)

    # **THE MODULE DOCSTRING IS EXCLUDED, AND THE FIRST VERSION OF THIS TEST
    # WAS WRONG NOT TO.** It scanned the whole source and fired on the word
    # "Admissibility" appearing in the prose that EXPLAINS why the boundary
    # exists — so the guard forbade documenting the rule it enforces, and
    # would have pushed that explanation out of the file. Scanning the code
    # below the docstring is the question actually being asked.
    code = source[source.index('"""', source.index('"""') + 3) + 3:]

    for forbidden in ("def score(", "def campaign(", "Admissibility",
                      "QUADRANT_MEANING", "is_falsifiable"):
        assert forbidden not in code, (
            f"prediction_ledger defines {forbidden!r} — it is re-implementing "
            "the byte-pinned M10 scorer rather than consulting it")
    assert "self._scorer" in code, "the scorer is not consulted at all"


def test_k2_3_is_deferred_not_overlooked():
    """~~Named so its absence from the built set is not later read as an
    oversight — the lesson lifecycle is out of scope for this act.~~

    **THE DEFERRAL ENDED 2026-08-21.** `runtime/lesson_ledger.py` was built
    and K2-3 now SCORES. The deferral did exactly what it was written to do:
    it kept K2-3 named while it was out of scope, so it was picked up by the
    build sweep rather than rediscovered as an oversight.

    **`DEFERRED` still carries it, and that is deliberate** — it is the
    record of what this act's scope was, not a claim about today. What is
    asserted now is the inverse of the original: the deferral was DISCHARGED,
    not forgotten. A deferral that quietly vanished when its item shipped
    would leave no evidence the scoping decision was ever honoured.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import classify

    assert "K2-3" in DEFERRED, (
        "K2-3 left the deferral record — the evidence that this act scoped "
        "it out deliberately has been erased")
    assert classify("K2-3").kind == "RUN", (
        "K2-3 no longer scores; the lesson ledger built on 2026-08-21 has "
        "regressed or its builder has been withdrawn")
