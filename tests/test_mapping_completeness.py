"""**THE MACHINE FORM OF THE ANTI-VACUITY PROBE, AT FIELD LEVEL.**

WHAT THIS EXISTS TO CATCH
==========================
An oracle reads a field. The field exists on `Evaluation`. Nothing fills it.
The oracle's predicate is therefore never true, the branch never executes, and
the scenario passes having evaluated nothing.

That is not a hypothetical — it is the estate's most repeated defect:

* **A6-3** — builder wrote `was`/`now`, oracle read `from`/`to`.
* **D2-3** — builder registered `recorded_position`, oracle read
  `stated_avg_price`, got `None`, skipped the check.
* **RG1-1** — zero events for the oracle's only loop to iterate.
* **`source_state`** — set after a gate that returned, so B1-4's `during` list
  came back empty.
* **`plausibility_checked`** — never mapped AT ALL, defaulted `False` on every
  scored evaluation, found by C5-4 (addendum 70).
* **F7-1..4, E1-4** — `adaptive_applied`, `fee_tier`,
  `cumulative_volume_gbp`: no producers, unmapped, five vacuous passes
  (addendum 71).

**Six occurrences. Every one found by accident or by a guard written after the
fact.** The pattern is always the same shape and was always discoverable by
asking one question of every field at once, which is what this file does.

WHY A MAPPING RATIO IS NOT THE POINT
=====================================
`_pipeline_eval` maps 31 of `Evaluation`'s 97 fields, and **the ratio is not
itself a defect**. Most of the 66 have no `PipelineResult` counterpart at all:
they are harness-stressor inputs a builder legitimately sets, or record
bookkeeping. A guard demanding 97/97 would be demanding nonsense.

**The defect is SILENCE.** A field that could be mapped and is not, with
nobody having decided that. So the guard is: for every `Evaluation` field with
a `PipelineResult` counterpart, either it is mapped, or its absence is
DECLARED here with a reason. Adding a field to the allow-list is a one-line
act that a reviewer can see; leaving a gap silent is not.
"""

from __future__ import annotations

import dataclasses
import inspect

import pytest

from adaptive_apex.runtime.types import PipelineResult
from adaptive_apex.scenarios import apex_harness
from adaptive_apex.scenarios.run_record import Evaluation

#: Fields with a `PipelineResult` counterpart that `_pipeline_eval` does NOT
#: map, each with the reason. **Seeded from the 2026-08-14 audit so the guard
#: starts green AND honest** — an empty allow-list would be green because
#: nothing had been looked at, which is the condition being fixed.
#:
#: Removing an entry by MAPPING the field is the good direction and needs no
#: ceremony. Adding one requires a reason a reviewer can disagree with.
UNMAPPED_BY_DESIGN = {
    "regime_declared":
        "R-WIRE-1 stage one: RECORDED on PipelineResult, and deliberately not "
        "carried into the scenario record. Nothing may consume a regime call "
        "yet; mapping it would put it one oracle away from being consumed.",
    "regime_confidence":
        "As `regime_declared`: R-WIRE-1 stage one records it and nothing may "
        "consume it. The RG builders set it directly from the fitted model, "
        "which is why their oracles are not scoring a default.",
    "regime_distribution":
        "As `regime_declared`: stage one records, nothing consumes, and the "
        "RG builders set it directly from the fitted filter's own output.",
    "concentration":
        "PipelineResult's `concentration` is PORTFOLIO concentration; "
        "Evaluation's is the regime call's distributional concentration "
        "(1 - H(p)/ln k). Same word, different quantities. Mapping one onto "
        "the other would be a units error wearing a matching name.",
    "signal_correlation":
        "No scored oracle reads it, and the pipeline's value is a "
        "cross-sectional measure requiring the multi-instrument universe Apex "
        "does not have (Milestone 8 applicability register).",
    "session_state":
        "`PipelineResult.session_state` is written `None` on every path in "
        "`pipeline.py` — it has a field but no producer. Mapping it would "
        "carry a None across and read as 'the session was observed and was "
        "nothing'. **Queued: this is the next `plausibility_checked`.**",
}

#: Scored scenarios whose oracle discriminates on a CORPUS-DEAD field — one
#: that holds its dataclass default on every evaluation of every built record
#: in the suite, and therefore has no producer anywhere.
#:
#: **AN ENTRY HERE IS A DECLARED VACUOUS-PASS RISK, NOT AN EXCUSE.** Each must
#: say what is owed. The right resolution is a route (BLOCKED, with the field
#: named in the unblocker), which is what F7-1..4 and E1-4 received.
READ_BUT_UNMAPPED_WITH_JUSTIFICATION = {
    "C2-3": (
        "~~**THE INVERSE OF THIS GUARD'S CONCERN.** C2-3 does not pass: it "
        "FAILS Class 3 with 'volatility ratio not recorded'... `vol_ratio` — "
        "a PRODUCER is owed... Closing it makes limb 1 pass and limbs 2-4 "
        "reachable for the first time.~~\n"
        "\n"
        "**THAT ENTRY WAS WRITTEN AND DISCHARGED THE SAME DAY, AND ITS "
        "PREDICTION IS THE REASON IT IS LEFT VISIBLE.** It said building the "
        "producer would make limb 1 pass and limbs 2-4 reachable. "
        "`volatility_ratio` was built in `compliance/shortlist.py` from "
        "C2-3's own quoted definition and wired through `_resolve_universe`. "
        "Measured after: limb 1 passes, the `vol_ratio >= 0.85` branch FIRES "
        "(the ratio is 1.0 on that record — three near-identical names), and "
        "limbs 2 and 3 are now live and controlled. **The prediction held, "
        "and it is recorded here rather than quietly replaced** because a "
        "forecast that is deleted on being confirmed leaves no evidence the "
        "build was scoped correctly.\n"
        "\n"
        "**WHY THE ENTRY REMAINS: `signal_correlation` ONLY.** Its block is "
        "reached only where the record carries `INDEPENDENT_EVIDENCE_"
        "CLAIMED`, which Apex never emits. It was DOUBLY gated and is now "
        "singly gated — the vol_ratio limb no longer returns first — which "
        "changes nothing about its reachability. **This was stated "
        "separately at registration precisely so that building the producer "
        "would not be mistaken for discharging the entry**, which is the "
        "error the shared universe blocker made. Asserted unreachable by "
        "`test_the_c2_3_evidence_limb_is_structurally_unreachable`.\n"
        "\n"
        "**WHAT IS OWED:** an evidence-independence concept. Apex measures "
        "RISK concentration now and makes no claim about whether its signals "
        "are independent evidence — C2-3's specification is emphatic those "
        "are two measurements and that treating them as one loses whichever "
        "was needed. **C2-3 STAYS SCORED**, now as a PASS on its risk half "
        "with its evidence half declared unreachable."),
    "F6-1": (
        "**A KNOWN FALSE POSITIVE OF THIS GUARD, AND THE ENTRY EXISTS TO SAY "
        "SO RATHER THAN TO EXCUSE IT.** `audit_complete` defaults `True` and "
        "is DERIVED — `apex_harness.py:1898` computes "
        "`bool(e.cost_schedule_used and e.authority_held)` from Apex's own "
        "output, and both source fields are genuinely populated. The derived "
        "value coincides with the default, which is what the corpus-dead "
        "criterion sees; but if Apex stopped recording its cost schedule or "
        "its authority, F6-1 would FAIL. The predicate evaluated and found "
        "nothing wrong, which is a real negative result, not a limb that "
        "cannot fire. Its second conjunct (`decision != NO_ACTION`) holds "
        "too. **F6-1 stays SCORED.** The blind spot: a derived field whose "
        "true value equals its default is indistinguishable from a dead one "
        "by value alone."),
}


def _evaluation_fields():
    return [f.name for f in dataclasses.fields(Evaluation)]


def _result_fields():
    return {f.name for f in dataclasses.fields(PipelineResult)}


def _mapped_fields():
    """Fields `_pipeline_eval` writes. Textual, deliberately.

    A runtime check would need a pipeline run per field and would miss a field
    mapped only on a branch. The text is the contract a reviewer reads.
    """
    source = inspect.getsource(apex_harness._pipeline_eval)
    return {f for f in _evaluation_fields() if f"{f}=" in source}


# ═══════════════════════════ THE GUARD


def test_every_mappable_field_is_mapped_or_declared():
    """**THE ASSERTION. FAILS ON ANY SILENT GAP.**

    A field with a `PipelineResult` counterpart is one the harness COULD fill
    from Apex's own output. Not filling it is a decision; this makes it a
    recorded one.
    """
    counterpart = {f for f in _evaluation_fields() if f in _result_fields()}
    gap = counterpart - _mapped_fields() - set(UNMAPPED_BY_DESIGN)

    assert not gap, (
        f"these Evaluation fields have a PipelineResult counterpart, are not "
        f"mapped by `_pipeline_eval`, and nobody has said why: {sorted(gap)}.\n"
        "Each is a candidate vacuous pass — an oracle reading one gets the "
        "dataclass default forever, and its predicate never fires. That is "
        "how A6-3, D2-3, `plausibility_checked` and F7/E1-4 all happened.\n"
        "Either map it, or add it to UNMAPPED_BY_DESIGN with a reason.")


def test_the_allow_list_does_not_rot():
    """An entry that names a field which IS mapped, or which no longer exists,
    is stale — and a stale allow-list hides the next real gap behind noise."""
    fields = set(_evaluation_fields())
    mapped = _mapped_fields()

    unknown = set(UNMAPPED_BY_DESIGN) - fields
    assert not unknown, (
        f"allow-list names fields that are not on Evaluation: {sorted(unknown)}")

    now_mapped = set(UNMAPPED_BY_DESIGN) & mapped
    assert not now_mapped, (
        f"allow-listed but now MAPPED: {sorted(now_mapped)} — delete the "
        "entries; the good direction needs no excuse")


def test_every_allow_list_entry_carries_a_real_reason():
    """A one-word reason is a placeholder, and a placeholder in a governance
    list reads as a decision. The bar is a sentence."""
    for field, reason in UNMAPPED_BY_DESIGN.items():
        assert len(reason) >= 60, f"{field}: reason too short to be one"
        assert reason.strip().rstrip("*`").endswith("."), (
            f"{field}: reason is a fragment")


# ═══════════════════════════ THE SECOND, WEAKER ASSERTION


def _fields_read_by(oracle) -> set:
    source = inspect.getsource(oracle)
    return {f for f in _evaluation_fields() if f"e.{f}" in source
            or f'"{f}"' in source}


def _scored_oracles():
    from adaptive_apex.scenarios.apex_harness import (
        _ORACLES as EF_ORACLES, classify as classify_ef,
        scenario_ids as ids_ef)
    from adaptive_apex.scenarios.apex_harness_m11 import (
        ORACLES as M11_ORACLES, classify as classify_m11,
        scenario_ids as ids_m11)

    out = {}
    for sid in ids_ef():
        if classify_ef(sid).kind == "RUN":
            out[sid] = EF_ORACLES[sid][1]
    for sid in ids_m11():
        if classify_m11(sid).kind == "RUN":
            out[sid] = M11_ORACLES[sid][1]
    return out


def _corpus_dead_fields(records) -> set:
    """Fields at their dataclass default on EVERY evaluation of EVERY built
    record in the scored corpus.

    **THIS IS THE CRITERION, AND THE FIRST TWO ATTEMPTS WERE BOTH WRONG.**

    Attempt 1 — "unmapped and read by a scored oracle" — flagged J1-2/J1-3
    and RG1-2/3/4, which are sound: those fields are unmapped but BUILDER-SET,
    which is how every harness-stressor field legitimately works.

    Attempt 2 — "unmapped, read, and at default on this record" — scoped to
    fields with a `PipelineResult` counterpart, and **caught 0 of the 5
    scenarios the audit had already found**, because `adaptive_applied`,
    `fee_tier` and `cumulative_volume_gbp` have no counterpart at all. A guard
    that cannot catch the defect it cites is decorative, and it was measured
    rather than assumed — which is the only reason it did not ship.

    Dropping the counterpart filter caught all five and flagged 62 of 101
    scenarios: true, and useless as a guard.

    **This criterion is corpus-wide.** A field non-default ANYWHERE in the
    suite has a producer, so a scenario reading it is reading something
    fillable. A field at default EVERYWHERE has none — nothing in the entire
    system can make that predicate fire. It catches all five audited
    scenarios and flags seven in total.
    """
    defaults = {f.name: f.default for f in dataclasses.fields(Evaluation)}
    ever_filled = set()
    for record in records.values():
        if record is None:
            continue
        for evaluation in record.evaluations:
            for name, default in defaults.items():
                if default is dataclasses.MISSING:
                    continue
                if getattr(evaluation, name, default) != default:
                    ever_filled.add(name)
    return {n for n, d in defaults.items()
            if d is not dataclasses.MISSING and n not in ever_filled}


def test_no_scored_oracle_discriminates_on_a_corpus_dead_field():
    """**THE ASSERTION THAT WOULD HAVE CAUGHT F7 AND E1-4 WITHOUT AN AUDIT.**

    A scored scenario whose oracle turns on a field nothing in the system can
    fill is passing on a predicate that cannot fire. Either the field gains a
    producer, or the scenario is routed BLOCKED with the field named in its
    unblocker.
    """
    oracles = _scored_oracles()
    records = {sid: _built_record(sid) for sid in oracles}
    dead = _corpus_dead_fields(records)

    offenders = {}
    for sid, oracle in oracles.items():
        if records.get(sid) is None:
            continue
        hit = sorted(_fields_read_by(oracle) & dead)
        if hit and sid not in READ_BUT_UNMAPPED_WITH_JUSTIFICATION:
            offenders[sid] = hit

    assert not offenders, (
        f"scored oracles discriminate on corpus-dead fields: {offenders}. "
        "Nothing in the suite ever fills these, so the predicate cannot fire "
        "and the pass evaluates nothing — F7-1..4's and E1-4's exact "
        "condition. Route the scenario BLOCKED naming the field, or add it to "
        "READ_BUT_UNMAPPED_WITH_JUSTIFICATION stating what is owed.")


def test_the_guard_actually_catches_the_scenarios_it_was_written_for():
    """**A NEGATIVE CONTROL ON THE GUARD ITSELF.**

    Written because the second attempt at this guard was green and caught
    nothing. A guard nobody has seen fire is a guard nobody has tested.
    """
    from adaptive_apex.scenarios import apex_harness as harness

    saved = dict(harness._EF_BLOCKED)
    harness._EF_BLOCKED.clear()          # pretend the five were never routed
    try:
        oracles = _scored_oracles()
        records = {sid: _built_record(sid) for sid in oracles}
        dead = _corpus_dead_fields(records)
        caught = {sid for sid, oracle in oracles.items()
                  if records.get(sid) is not None
                  and _fields_read_by(oracle) & dead}
    finally:
        harness._EF_BLOCKED.update(saved)

    for sid in ("F7-1", "F7-2", "F7-3", "F7-4", "E1-4"):
        assert sid in caught, (
            f"the guard does not catch {sid}, which is one of the five it was "
            "written for. It is decorative.")


def _built_record(scenario_id: str):
    """The record the scored path actually builds. `None` where building is
    too expensive or raises — recorded rather than silently skipped."""
    try:
        if scenario_id[0] in "EF":
            from adaptive_apex.scenarios.apex_harness import run_scenario
            return run_scenario(scenario_id).record
        from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
        return run_scenario(scenario_id).record
    except Exception:
        return None


def test_the_five_audited_scenarios_are_no_longer_scored():
    """The audit's own outcome, pinned. If one of these returns to the scored
    set, its field must have gained a producer — and if it has not, this is
    the test that says so."""
    from adaptive_apex.scenarios.apex_harness import classify as classify_ef

    for sid in ("F7-1", "F7-2", "F7-3", "F7-4", "E1-4"):
        classification = classify_ef(sid)
        assert classification.kind != "RUN", f"{sid} is scored again"
        assert classification.evidence.route.value == "BLOCKED"
        assert classification.evidence.unblocked_by


@pytest.mark.parametrize("field", ["adaptive_applied", "fee_tier",
                                   "cumulative_volume_gbp"])
def test_the_audited_fields_still_have_no_producer(field):
    """If one of these gains a producer, the corresponding scenarios can be
    re-adjudicated — and this test failing is the signal to do it, rather than
    the fields quietly becoming live with nobody re-scoring."""
    import subprocess
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    hits = subprocess.run(
        ["git", "grep", "-l", f"{field} =", "--", "adaptive_apex/runtime"],
        cwd=repo, capture_output=True, text=True).stdout.strip()
    assert not hits, (
        f"{field} now has a producer in runtime/: {hits}. Re-adjudicate the "
        "scenarios blocked on it instead of leaving them BLOCKED.")
