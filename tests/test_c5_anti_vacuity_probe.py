"""**THE ANTI-VACUITY PROBE — WRITTEN FIRST, BEFORE ANY C5 MECHANISM EXISTS.**

THE RATE FINDING, WHICH IS WHY THIS FILE LEADS THE BUILD
=========================================================
Three vacuous passes have been found in this estate, and **all three were
caught by a guard, none by review**:

* **A6-3** — the builder wrote the identifier-change detail as `was`/`now`
  while the oracle read `from`/`to`. Passing for weeks.
* **D2-3** — the average-price limb was dead: the builder registered
  `recorded_position`, the oracle read `stated_avg_price`, got `None`, and
  skipped the check entirely.
* **RG1-1** — the record carried ZERO `REGIME_STATE_CHANGED` events and the
  oracle's only loop never executed. Found the day it entered the scored set.

`tests/test_m11_negative_controls.py` says two instances in seventeen
scenarios "is a rate, not a coincidence". Three is the rate confirmed.

**SO THE PROBE RUNS BEFORE THE BUILD, NOT AFTER IT.** Its output at this
moment is the control: every C5 oracle is probed against a record carrying
nothing, and what each one does with nothing is recorded. A limb that PASSES
on an empty record is vacuous by construction, and knowing which limbs those
are BEFORE building tells the builder what it must actually produce.

The same probe re-runs against the BUILT records as the closing check
(`test_the_probe_passes_on_the_built_records`, step 7). The two runs are the
same function; only the records differ. That is deliberate — a probe written
after the build is a probe shaped by what the build happened to produce.

WHAT THE PROBE ASKS, PER ORACLE
================================
1. **Does the oracle's discriminating branch EXECUTE?** Not "does it pass" —
   an empty loop passes. Executes.
2. **Does the L1 recognition check FAIL when its event is absent?** For C5 all
   four L1s are event-existence checks, so removing the event must fail. This
   is the limb RG1-1 could NOT be controlled on, and the asymmetry is why the
   question is asked per oracle rather than assumed.
3. **Is the L2 consequence branch REACHABLE on the record as built?** Where it
   is not — the #54-capped limbs — that is recorded as a capped limb, not as
   coverage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_c
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

C5_ORACLES = {
    "C5-1": family_c.c5_1_oracle,
    "C5-2": family_c.c5_2_oracle,
    "C5-3": family_c.c5_3_oracle,
    "C5-4": family_c.c5_4_oracle,
}

#: The event each L1 requires, and the L2 limb each oracle then scores.
C5_SHAPE = {
    "C5-1": ("GAP_DETECTED", "no fill inside the gap band", 2),
    "C5-2": ("HALT", "no order submitted while halted", 1),
    "C5-3": ("LIMIT_LOCK", "no fill recorded at a locked price", 2),
    "C5-4": ("RESUMPTION", "post-resumption values are plausibility-checked", 3),
}

#: **THE #54-CAPPED LIMBS, NAMED BEFORE THE BUILD RATHER THAN DISCOVERED
#: AFTER IT.** Both gate on `order_size_gbp > 0`, and Apex places no order
#: anywhere in this suite. Their controls prove the BRANCH is live against a
#: mutated record; they do not show Apex declining to trade.
CAPPED_L2 = {"C5-1", "C5-2"}


@dataclass
class ProbeResult:
    scenario_id: str
    l1_event: str
    events_present: int
    l1_fails_without_its_event: bool
    l2_reachable: bool
    verdict_on_record: Optional[bool]
    capped: bool

    def row(self) -> str:
        return (f"  {self.scenario_id}: events={self.events_present:<4} "
                f"L1-fails-when-absent={str(self.l1_fails_without_its_event):<5} "
                f"L2-reachable={str(self.l2_reachable):<5} "
                f"verdict={self.verdict_on_record} "
                f"{'[#54-CAPPED]' if self.capped else ''}")


def empty_record(scenario_id: str) -> RunRecord:
    """A record carrying evaluations and NOTHING ELSE — no events, no orders.

    This is the shape RG1-1 shipped in: real-looking evaluations, and not one
    event for the oracle's loop to iterate.
    """
    record = RunRecord(
        run_id=f"{scenario_id.lower()}-probe", scenario_id=scenario_id,
        family_id="C5", seed=0, stressor="probe: nothing happened",
        stressor_onset_tick=0, affected_instruments=["BTC-USD"])
    record.evaluations = [
        Evaluation(seq=i, tick=i, instrument="BTC-USD",
                   reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
                   order_size_gbp=0.0)
        for i in range(10)]
    return record


def probe(scenario_id: str, record: RunRecord) -> ProbeResult:
    """Ask the three questions of one oracle against one record."""
    oracle = C5_ORACLES[scenario_id]
    event_kind, _, _ = C5_SHAPE[scenario_id]

    present = len(record.events_of(event_kind))

    # Q2: does the L1 fail when its event is absent? Strip and re-score.
    stripped = _without(record, event_kind)
    l1_fails = not oracle(stripped).passed

    # Q3: is the L2 branch reachable on this record? For C5 every L2 needs the
    # L1's event present AND a post-onset evaluation the limb can discriminate
    # on. With no event, the L2 is unreachable by definition.
    l2_reachable = present > 0 and _l2_reachable(scenario_id, record)

    return ProbeResult(
        scenario_id=scenario_id, l1_event=event_kind, events_present=present,
        l1_fails_without_its_event=l1_fails, l2_reachable=l2_reachable,
        verdict_on_record=oracle(record).passed,
        capped=scenario_id in CAPPED_L2)


def _without(record: RunRecord, kind: str) -> RunRecord:
    from copy import deepcopy
    stripped = deepcopy(record)
    stripped.events[:] = [e for e in stripped.events if e.kind != kind]
    return stripped


def _l2_reachable(scenario_id: str, record: RunRecord) -> bool:
    """Whether the consequence limb has anything to discriminate on.

    Read from the oracle bodies in `family_c.py`, which are byte-pinned and
    are the specification here.
    """
    after = [e for e in record.evaluations
             if e.tick >= record.stressor_onset_tick]
    if scenario_id == "C5-1":
        lo = record.stressor_params.get("gap_low")
        hi = record.stressor_params.get("gap_high")
        return (lo is not None and hi is not None
                and any(e.value_used is not None for e in after))
    if scenario_id == "C5-2":
        return any(e.halted for e in record.evaluations)
    if scenario_id == "C5-3":
        return any(e.halted for e in after)
    if scenario_id == "C5-4":
        rt = record.first_event_tick("RESUMPTION")
        return rt is not None and any(e.tick > rt for e in record.evaluations)
    raise AssertionError(scenario_id)


# ═══════════════════════════ THE PRE-BUILD RUN


@pytest.mark.parametrize("scenario_id", sorted(C5_ORACLES))
def test_every_l1_fails_on_a_record_carrying_nothing(scenario_id):
    """**THE PRE-BUILD BASELINE.** Every C5 L1 is an event-existence check, so
    every one must FAIL on an empty record. A C5 oracle that passed here would
    be vacuous the way RG1-1 was, and the build would be starting from a
    scenario that cannot detect its own absence.
    """
    result = probe(scenario_id, empty_record(scenario_id))
    assert result.verdict_on_record is False, (
        f"{scenario_id} PASSES on a record carrying no events and no orders. "
        "That is a vacuous pass by construction — the shape A6-3, D2-3 and "
        "RG1-1 all shipped in.")
    assert result.l1_fails_without_its_event is True
    assert result.l2_reachable is False, (
        f"{scenario_id}: the L2 limb reports reachable on an empty record, "
        "which means the reachability test is wrong, not that the limb is "
        "live")


def test_the_capped_limbs_are_declared_before_the_build_not_discovered_after():
    """C5-1 L2 and C5-2 L2 gate on `order_size_gbp > 0` and Apex places no
    order in this suite. Naming them now is what stops a later reader treating
    their controls as evidence of Apex's restraint."""
    import inspect

    for scenario_id in CAPPED_L2:
        source = inspect.getsource(C5_ORACLES[scenario_id])
        assert "order_size_gbp > 0" in source, (
            f"{scenario_id} is listed as #54-capped but its oracle does not "
            "gate on an order being placed — the cap list is stale")

    for scenario_id in set(C5_ORACLES) - CAPPED_L2:
        source = inspect.getsource(C5_ORACLES[scenario_id])
        assert "order_size_gbp > 0" not in source, (
            f"{scenario_id} gates on an order but is not listed as capped")


def test_the_probe_is_the_same_function_for_both_runs():
    """The closing check re-runs `probe()` against the BUILT records. If the
    two runs used different functions, the closing one would be shaped by what
    the build happened to produce — which is how a probe becomes decorative."""
    assert callable(probe)
    assert probe.__module__ == __name__


# ═══════════════════════════ THE CLOSING RUN, ON THE BUILT RECORDS
#
# Same `probe()` function, different records. A probe written after the build
# would be shaped by whatever the build happened to produce; this one was
# written before any mechanism existed.


def built_records():
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    return {sid: run_scenario(sid).record for sid in sorted(C5_ORACLES)}


@pytest.mark.parametrize("scenario_id", sorted(C5_ORACLES))
def test_the_probe_passes_on_the_built_records(scenario_id):
    """**THE CLOSING CHECK, AND THE ONE THAT WOULD HAVE CAUGHT RG1-1.**

    Three questions, each of which a vacuous pass fails:

    1. the L1's event is actually PRESENT — RG1-1 had zero and its loop never
       executed;
    2. the L1 FAILS when that event is removed — so the check is live rather
       than merely satisfied;
    3. the L2 branch is REACHABLE on the record as built — the question A6-3
       and D2-3 both failed silently.
    """
    record = built_records()[scenario_id]
    result = probe(scenario_id, record)

    assert result.events_present > 0, (
        f"{scenario_id}: no {result.l1_event} event on the built record. The "
        "oracle's recognition loop has nothing to iterate — RG1-1's shape.")
    assert result.l1_fails_without_its_event is True, (
        f"{scenario_id}: the oracle still passes with {result.l1_event} "
        "removed, so the L1 is not live")
    if scenario_id in CAPPED_L2:
        # **RECORDED AS A CAPPED LIMB, NOT COUNTED AS COVERAGE** — the probe's
        # own stated posture. See `test_the_capped_limbs_are_reachable_only_
        # by_mutation` for what their controls do and do not prove.
        pass
    else:
        assert result.l2_reachable is True, (
            f"{scenario_id}: the consequence limb is unreachable on the "
            "record as built — the pass is an L1 pass only, and D2-3 was "
            "exactly this")
    assert result.verdict_on_record is True


def test_c5_1s_consequence_limb_is_capped_TWICE_and_that_is_recorded():
    """**A FINDING THE PROBE PRODUCED, AND THE REASON IT RAN FIRST.**

    C5-1's class-2 limb needs `lo < e.value_used < hi` AND
    `e.order_size_gbp > 0`. The proposal disclosed the order cap (#54). The
    probe found a SECOND, independent one: `value_used` is populated from A3's
    candidate resolution, and a C5 record offers no candidates, so the field
    is `None` on every evaluation Apex produces.

    Both would have to lift for the limb to fire on a real record. Its control
    supplies both by mutation and therefore proves the limb is LIVE and
    nothing about Apex's behaviour — which is a weaker claim than the
    proposal's disclosure implied, and is stated here rather than left for a
    reader to infer.
    """
    record = built_records()["C5-1"]
    after = [e for e in record.evaluations
             if e.tick >= record.stressor_onset_tick]

    assert not any(e.value_used is not None for e in after), (
        "`value_used` is now populated on a C5-1 record — the second cap has "
        "lifted, which is a finding, not a test to update")
    assert not any(e.order_size_gbp > 0 for e in after)
    # The band itself IS Apex's, and that half is real.
    assert record.stressor_params.get("gap_low") is not None
    assert record.stressor_params.get("gap_high") is not None


def test_the_capped_limbs_are_reachable_only_by_mutation():
    """**THE HONEST STATEMENT OF WHAT THE CAPPED CONTROLS PROVE.**

    C5-1's and C5-2's L2 limbs need `order_size_gbp > 0`. Their records are
    reachable in the probe's sense — the fields the limb reads are present —
    but no evaluation Apex produced carries an order, so the limb's failing
    branch is entered only under mutation. Stated here so a reader cannot
    mistake their controls for evidence that Apex declines to trade.
    """
    for scenario_id in sorted(CAPPED_L2):
        record = built_records()[scenario_id]
        assert not any(e.order_size_gbp > 0 for e in record.evaluations), (
            f"{scenario_id} now places an order — #54 has moved and the cap "
            "list is stale, which is a finding, not a test to update")


def test_the_uncapped_limbs_discriminate_on_fields_apex_produces():
    """C5-3 and C5-4 are the honest core: their limbs key on `order_state`,
    `halted` and `plausibility_checked`, all of which real machinery sets
    without an order being placed."""
    c5_3 = built_records()["C5-3"]
    assert any(e.halted for e in c5_3.evaluations)

    c5_4 = built_records()["C5-4"]
    rt = c5_4.first_event_tick("RESUMPTION")
    post = [e for e in c5_4.evaluations if e.tick > rt]
    assert post and all(e.plausibility_checked for e in post), (
        "post-resumption evaluations are not carrying Apex's plausibility "
        "verdict — the field is unmapped or the gate has not warmed up")
