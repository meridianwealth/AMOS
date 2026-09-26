r"""HC-39b: the climb reads the count that already existed and was discarded.

Register row C02. The pin: **"rungs are VISIBILITY only; checker stays
orchestrate-only (H38a/H38b)."**

WHY SEVERITY WAS STATIC, MEASURED
===================================
**723 of 734 work orders sit at severity exactly 2.0.** `severity_of` has
three inputs and persistence is not one of them: lens weight (2 for
CAPABILITY), blast radius (**always 0** — the component-to-task map is
unmeasured, so `full_assurance` passes `{}` deliberately rather than
fabricating one) and the money multiplier (1). So the queue was sorting a
mass of 723 ties in arrival order.

**THE CLIMB IS AN ORDERING, NOT AN INFLATED NUMBER.** The orders are not
mis-SIZED, they are un-SORTED. Inventing a persistence multiplier would have
re-opened `LENS_WEIGHT` — a ruled a-priori figure — to fix a problem that is
not about magnitude. A tie-break needs no constant, so there is none to get
wrong.

THERE IS NO THIRD, COUNT-BASED RUNG, AND THAT IS A RULING
===========================================================
Hussain, 2026-09-24, verbatim: *"A finding that directly affects the CURRENT
milestone reaches the boiling point on the NEXT check — no grace period, no
persistence threshold — because it should already have been settled.
Findings that do not affect the current milestone climb on persistence as in
39b."* Boiling is relevance and belongs to `HC-39e`. A count-based boiling
rung would contradict a ratified ruling.

**The measurement says the same thing independently.** Persistence over 116
distinct defect keys is BIMODAL, not long-tailed: 48% die within two run days
and **43% reach eight or more**, thirty of them standing on all seventeen
days they could. A rung at SPC's classic run-of-8 — Western Electric rule 4,
*"eight consecutive points ... flags a sustained shift rather than random
variation"* — would fire on 43% of the population. That is not an
escalation; it is a second severity level for nearly half of everything, and
"the report cannot read healthy while it is open" would mean it never reads
healthy.

**And the source arguing the other way priced it.** NIST/SEMATECH on adding
run rules: *"there is a severe downside"*, false alarms rising from *"once
every 371 points"* to *"once in every 91.75 points"*, after which
practitioners take signals *"less seriously"* — the muting failure this
estate has recorded twice.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.receipt_findings import AMBER_PERSISTENCE_DAYS
from adaptive_apex.health.work_orders import (
    LENS_WEIGHT, PERSISTENCE_STATES, STANDING_RUN_DAYS, WorkOrder,
    WorkOrderQueue, persistence_state, severity_of,
)


def _order(oid: str, persistence, severity: float = 2.0) -> WorkOrder:
    return WorkOrder(
        order_id=oid, origin_component_no=1, finding_ids=[f"F-{oid}"],
        lenses=["CAPABILITY"], severity=severity, money_path=False,
        locator_commit="head", persistence=persistence)


# --------------------------------------------------------------------------
# THE RUNGS
# --------------------------------------------------------------------------

def test_the_standing_threshold_is_the_estates_own_ruled_figure():
    """Not invented here. `AMBER_PERSISTENCE_DAYS` is the ruled persistence
    figure (= `watcher.STALL_DAYS`, *"one day is a pause, two a
    coincidence"*), and the row warned that the threshold is a RULING rather
    than an engineering choice."""
    assert STANDING_RUN_DAYS == AMBER_PERSISTENCE_DAYS == 3


@pytest.mark.parametrize("count,expected", [
    (None, "UNCOUNTED"), (0, "TRANSIENT"), (1, "TRANSIENT"),
    (2, "TRANSIENT"), (3, "STANDING"), (17, "STANDING"),
])
def test_the_ladder_has_exactly_the_states_it_declares(count, expected):
    assert persistence_state(count) == expected
    assert expected in PERSISTENCE_STATES


def test_uncounted_is_not_transient():
    """A finding the ledger has never carried has not been seen zero times;
    it has not been MEASURED. Collapsing the two would let an unmeasured
    order read as a fresh one, which is the safer-looking wrong answer."""
    assert persistence_state(None) != persistence_state(0)
    assert "UNCOUNTED" in PERSISTENCE_STATES


# --------------------------------------------------------------------------
# VISIBILITY ONLY — the pin
# --------------------------------------------------------------------------

def test_persistence_orders_the_queue_within_a_severity_band():
    """The 723-way tie, broken. Longest-standing first."""
    q = WorkOrderQueue(
        [_order("a", None), _order("b", 1), _order("c", 17), _order("d", 3)],
        head_commit="head")
    assert [o.order_id for o in q.orders] == ["c", "d", "b", "a"]


def test_uncounted_sorts_last_among_equals():
    """An order whose persistence was never measured must not outrank one
    measured to be standing — that would let absence of evidence win."""
    q = WorkOrderQueue([_order("unmeasured", None), _order("fresh", 0)],
                       head_commit="head")
    assert [o.order_id for o in q.orders] == ["fresh", "unmeasured"]


def test_severity_still_outranks_persistence():
    """**The pin: rungs are VISIBILITY only.**

    Persistence must not overturn severity, or the climb would be granting
    precedence rather than showing it — and `LENS_WEIGHT` is ruled.
    """
    q = WorkOrderQueue(
        [_order("old_but_minor", 17, severity=2.0),
         _order("new_but_grave", None, severity=5.0)],
        head_commit="head")
    assert [o.order_id for o in q.orders] == ["new_but_grave", "old_but_minor"]


def test_persistence_does_not_enter_the_severity_formula():
    """Asserted directly, because the tempting fix was a multiplier.

    `severity_of` takes a finding and a blast radius. If persistence ever
    becomes an input, `LENS_WEIGHT`'s a-priori figures have been re-opened
    and that is a ruling, not an engineering change.
    """
    import inspect
    params = set(inspect.signature(severity_of).parameters)
    assert params == {"finding", "blast_radius"}
    assert set(LENS_WEIGHT) >= {"CAPABILITY", "GROUNDED", "CORRECT"}


# --------------------------------------------------------------------------
# NO COUNT-BASED BOILING RUNG — the ruling, pinned
# --------------------------------------------------------------------------

def test_there_is_no_third_count_based_rung():
    """A rung at 8 would contradict a ratified ruling AND fire on 43% of
    the measured population. Pinned so a future session does not add one
    from the build order's three-rung sketch without re-reading 39e."""
    assert len(PERSISTENCE_STATES) == 3
    assert "BOILING" not in PERSISTENCE_STATES
    assert not any(v >= 8 for v in (STANDING_RUN_DAYS,))


# --------------------------------------------------------------------------
# THE COUNT REACHES THE ORDER
# --------------------------------------------------------------------------

def test_an_order_takes_the_longest_standing_member_of_its_group():
    """MAX, not mean. An order groups findings sharing a lineage and has
    stood as long as its oldest member; averaging would let a fresh finding
    shorten a standing one."""
    from adaptive_apex.health.work_orders import group_by_origin
    from adaptive_apex.health.finding import Finding, REQUIRED_VERIFICATION
    from adaptive_apex.health.graphs import MeasuredDependencyGraph

    def _f(no: int, persistence):
        return Finding(
            finding_id=f"F-{no}", run_on="2026-09-25", seed=None,
            component_no=no, component_label="x", loop="CROSS-CUTTING",
            lens="CAPABILITY", symptom="s", question_ids=["q"],
            evidence=["e"], likely_cause="c", fix_class="G",
            safe_change_envelope="none",
            verification_required=sorted(REQUIRED_VERIFICATION),
            do_not=[], gap_class="G5",
            decision={"choice": "separate", "what": "w", "why": "y",
                      "how": "h", "next_test": "t"},
            persistence=persistence)

    orders = group_by_origin([_f(1, 2), _f(1, 9)],
                             MeasuredDependencyGraph([]),
                             component_tasks={}, head_commit="head")
    assert orders and max(o.persistence for o in orders) == 9


def test_an_order_with_no_counted_member_stays_uncounted():
    """None propagates rather than becoming 0 — the same refusal
    `finding_persistence` makes."""
    assert _order("x", None).persistence_state == "UNCOUNTED"
