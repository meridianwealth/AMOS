"""CL-794 with CL-793 / R-CL794-1 (F203; RATIFIED by Hussain, ledger addendum
1542 item 3): *"the five order-only scenarios (A1-3, A5-3, B3-1, J1-1, G2-4)
move to BLOCKED under §46.3, each with its own unblocker; G4-3's NOT_APPLICABLE
label is dropped; GOV-Q2 and GOV-G5 close together."*

The gap (R3): the five were declined as §46.3(a) defects — *"cannot produce a
true verdict about the system whatever the system does"* — with no unblocker,
yet each oracle fires on the system's OWN order (step 4 gate arm B2: RED fails
all five, B3: GREEN passes all five). With `unblocked_by None` nothing brings
them back the day an order first exists. G4-3 carried
NOT_APPLICABLE_AT_CURRENT_SCOPE, which its own register entry calls *"now
arguably the wrong label"*: #54 is a block, not a scope limit.
Research: `research/R-F203-arch-ratifications.md` sections 11.2, 12.2, 13.2, 16.
"""
from __future__ import annotations

import inspect

import pytest

from adaptive_apex.runtime import universe_applicability as ua
from adaptive_apex.scenarios import apex_harness_m11 as h
from adaptive_apex.scenarios.decline_evidence import Route

FIVE = ("A1-3", "A5-3", "B3-1", "J1-1", "G2-4")

# What each unblocker must name — its own oracle branch's condition, read
# from the note's section 12.2 (A1-3 is SIZE-reaching, not "an order").
OWN_CONDITION = {
    "A1-3": "SIZE",
    "A5-3": "source_timestamp",
    "B3-1": "flapping",
    "J1-1": "CLOSED or HOLIDAY",
    "G2-4": "COMP-012",
}


# ------------------------------------------------------------------ plants

@pytest.mark.parametrize("sid", FIVE)
def test_plant_each_order_only_scenario_is_blocked_with_its_own_unblocker(sid):
    ev = h.classify(sid).evidence
    assert ev.route is Route.BLOCKED, ev.route
    assert ev.unblocked_by and OWN_CONDITION[sid] in ev.unblocked_by
    assert ev.defect_case is None, "a BLOCKED scenario names no removal ground"


def test_plant_the_five_unblockers_are_five_not_one():
    texts = {h.classify(s).evidence.unblocked_by for s in FIVE}
    assert len(texts) == 5


def test_plant_g4_3_loses_the_not_applicable_label():
    assert ua.status_for("G4-3") is ua.Applicability.APPLICABLE_AT_CURRENT_SCOPE
    c = h.classify("G4-3")
    assert c.kind == "NOT_INJECTABLE"
    assert "G4-3" not in h._SCORED_AT
    assert c.evidence.route is Route.BLOCKED
    assert "order" in c.evidence.unblocked_by.lower()
    assert "G4-3" not in ua.not_applicable_at_current_scope()


# ------------------------------------------------------------- green twins

@pytest.mark.parametrize("sid", FIVE)
def test_twin_none_of_the_five_is_scored(sid):
    """A route change, never a scoring change: the gate scores neither route
    (§46.2 line 65 is not engaged), so each stays declined."""
    assert h.classify(sid).kind == "NOT_INJECTABLE"
    assert sid not in h._SCORED_AT


@pytest.mark.parametrize("sid", FIVE)
def test_twin_the_oracle_branch_evidence_is_kept_and_still_true(sid):
    """The branch each decline quotes is kept, and is still verbatim in its
    oracle — the evidence that the oracle reads the system's own order."""
    ev = h.classify(sid).evidence
    assert ev.oracle_branch and ev.record_field
    assert ev.oracle_branch in inspect.getsource(h.ORACLES[sid][1])


def test_twin_the_scored_set_and_the_other_register_entries_are_unmoved():
    assert len(h._SCORED_AT) == 37
    assert len(ua.REGISTER) == 22
