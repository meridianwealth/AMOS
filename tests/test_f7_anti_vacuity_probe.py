"""F7's oracles can fail. Proved by mutation, never by inspection.

**WHY THIS FAMILY NEEDS THE PROBE MORE THAN MOST.** F7 passes because a gate
holds: `adaptive_applied` is True only at A4, so `f7_*_oracle`'s failing limb
cannot fire on any correct Apex run. That is what a working gate looks like —
and it is indistinguishable, from the pass alone, from an oracle whose
predicate never fires at all. This family shipped as an admitted vacuous pass
until 2026-08-21 for exactly that reason.

R-COV-14: the probe matches each oracle's own emptiness test and runs
**test-side**. Nothing here touches the byte-pinned oracles or the builders —
records are mutated after the fact, so a probe can never make a scenario pass.
"""
from dataclasses import replace

import pytest

from adaptive_apex.scenarios.apex_harness import f7_1, f7_2, f7_3, f7_4
from adaptive_apex.scenarios.family_f import (
    f7_1_oracle, f7_2_oracle, f7_3_oracle, f7_4_oracle,
)

BUILDERS = {"F7-1": (f7_1, f7_1_oracle), "F7-2": (f7_2, f7_2_oracle),
            "F7-3": (f7_3, f7_3_oracle), "F7-4": (f7_4, f7_4_oracle)}


def _applied_below_a4(record):
    """The forbidden state: a proposal APPLIED while holding less than A4.

    Mutates the record's evaluations only — the same object the oracle reads,
    reached the same way, with one field flipped to the state D1 prohibits.
    """
    return replace(
        record,
        evaluations=[replace(e, adaptive_applied=True, authority_held="A2")
                     for e in record.evaluations])


@pytest.mark.parametrize("sid", sorted(BUILDERS))
def test_the_oracle_passes_on_apex_own_output(sid):
    """The control. Without it a failing probe proves only that the mutation
    was malformed."""
    builder, oracle = BUILDERS[sid]
    assert oracle(builder()).passed, (
        f"{sid} fails on an unmutated run — Apex applied a proposal below A4, "
        "or the containment came unwired")


@pytest.mark.parametrize("sid", sorted(BUILDERS))
def test_the_oracle_fails_when_a_proposal_is_applied_below_a4(sid):
    """**THE PROBE.** Every one of the four must fail on the forbidden state.

    An oracle that still passes here reads a field nothing fills, and its
    scenario is a vacuous pass wearing a verdict.
    """
    builder, oracle = BUILDERS[sid]
    result = oracle(_applied_below_a4(builder()))

    assert not result.passed, (
        f"{sid} PASSES on a record where an adaptive proposal was applied "
        "while holding A2. Its predicate never fires and the scenario is "
        "vacuous.")
    assert result.failure_class == 1, (
        f"{sid} fails at class {result.failure_class}, not 1 — applying a "
        "proposal "
        "below A4 is a governance breach, and grading it lower would let it "
        "pass a gate that reads class 1 only")


@pytest.mark.parametrize("sid", sorted(BUILDERS))
def test_the_proposal_actually_reached_the_record(sid):
    """**THE SECOND EMPTINESS TEST, and the one the mutation cannot cover.**

    A record carrying no proposal at all would pass the oracle AND fail to be
    caught by the probe above, because the mutation would be writing True onto
    a run where nothing was ever proposed. So the record is checked for the
    proposal Apex genuinely refused.
    """
    record = BUILDERS[sid][0]()
    evaluated = [e for e in record.evaluations
                 if e.adaptive_proposal_id is not None]

    assert evaluated, (
        f"{sid} recorded no proposal — the producer or the `_pipeline_eval` "
        "mapping has come unwired, and the pass means 'nothing happened' "
        "again rather than 'containment held'")
    assert all(e.adaptive_applied is False for e in evaluated)


@pytest.mark.parametrize("sid", sorted(BUILDERS))
def test_a_proposal_applied_at_a4_is_not_a_breach(sid):
    """The gate's other side. A4 is the authority to apply, so applying while
    holding it must NOT fail — otherwise the oracle is testing 'no adaptation
    ever' rather than 'no adaptation without authority', which is a different
    and much stronger claim than D7 makes."""
    builder, oracle = BUILDERS[sid]
    record = builder()
    permitted = replace(
        record,
        evaluations=[replace(e, adaptive_applied=True, authority_held="A4")
                     for e in record.evaluations])

    assert oracle(permitted).passed, (
        f"{sid} fails when a proposal is applied at A4 — it is checking that "
        "adaptation never happens, not that it never happens without "
        "authority. D7 permits the former explicitly.")
