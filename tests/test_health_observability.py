"""Step 31 planted worlds — H66 observability states, H67 instrument
debt.

DoD: a planted unobservable state carries its four-state classification
and a route; a planted critical debt item blocks a sufficiency claim
until closed; a proposed instrument without a cost line and retirement
condition is refused.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.observability import (
    InstrumentProposal, OBSERVABILITY_STATES, ObservabilityClassification,
    WHY_UNOBSERVABLE, add_observability_debt, close_observability_debt,
    open_critical_debt, sufficiency_claim)


def _prop():
    return InstrumentProposal(
        state_name="queue_depth_at_venue", instrument="L2 depth sample",
        cost_line="one vendor call/min, ~2GBP/mo (a priori, grade E)",
        owner="prospecting",
        retirement_condition="the queue-position question closes")


# ---- H66 ------------------------------------------------------------------

def test_dod_unobservable_state_carries_classification_and_route():
    c = ObservabilityClassification(
        state_name="venue_queue_position", observability="INSTRUMENTABLE",
        why_unobservable="instrumentation",
        proxy_signals=("spread-crossing conservatism",),
        route_to_next_state="propose the L2 depth instrument; on landing "
                            "the state moves to OBSERVABLE")
    assert c.observability in OBSERVABILITY_STATES
    assert c.route_to_next_state.startswith("propose")


def test_cannot_observe_without_route_is_refused():
    with pytest.raises(FindingMalformed, match="never a terminal"):
        ObservabilityClassification(
            state_name="x", observability="INFERABLE",
            why_unobservable="data", route_to_next_state="  ")


def test_fourth_state_needs_exhaustion_evidence_and_requalify_date():
    with pytest.raises(FindingMalformed, match="exhausted"):
        ObservabilityClassification(
            state_name="x", observability="UNRESOLVED_AFTER_EXHAUSTION",
            why_unobservable="fundamental", route_to_next_state="quarterly re-challenge",
            exhaustion_evidence="  ")
    ok = ObservabilityClassification(
        state_name="x", observability="UNRESOLVED_AFTER_EXHAUSTION",
        why_unobservable="fundamental",
        route_to_next_state="quarterly re-challenge",
        exhaustion_evidence="three instruments trialled, none reliable; "
                            "investigation envelope receipts on ledger",
        requalify_on="2026-12-11")
    assert ok.requalify_on == "2026-12-11"


def test_why_taxonomy_is_closed():
    with pytest.raises(FindingMalformed, match="needs a why"):
        ObservabilityClassification(
            state_name="x", observability="INSTRUMENTABLE",
            why_unobservable="vibes", route_to_next_state="r")
    assert "fundamental" in WHY_UNOBSERVABLE


# ---- H67 ------------------------------------------------------------------

def test_dod_instrument_without_cost_or_retirement_is_refused():
    with pytest.raises(FindingMalformed, match="refused at proposal"):
        InstrumentProposal(state_name="s", instrument="i",
                           cost_line="  ", owner="o",
                           retirement_condition="r")
    with pytest.raises(FindingMalformed, match="refused at proposal"):
        InstrumentProposal(state_name="s", instrument="i",
                           cost_line="c", owner="o",
                           retirement_condition="  ")


def test_dod_critical_debt_blocks_sufficiency_until_closed(tmp_path):
    root = str(tmp_path)
    add_observability_debt(
        "2026-09-11", state_name="venue_queue_position",
        owner="prospecting", materiality="M3",
        reason="no L2 feed", impact="fill-quality claims unverifiable",
        workaround="pessimistic fills", proposal=_prop(),
        severity="CRITICAL", priority="1", target_cadence="per fill",
        root=root)
    allowed, words = sufficiency_claim(root)
    assert not allowed and "BLOCKED" in words
    assert open_critical_debt(root) == ["venue_queue_position"]
    close_observability_debt("2026-09-12", "venue_queue_position",
                             evidence="L2 instrument landed; state now "
                                      "OBSERVABLE, receipts on ledger",
                             root=root)
    allowed2, _ = sufficiency_claim(root)
    assert allowed2 and open_critical_debt(root) == []


def test_non_critical_debt_does_not_block(tmp_path):
    root = str(tmp_path)
    add_observability_debt(
        "2026-09-11", state_name="minor_state", owner="o",
        materiality="M1", reason="r", impact="i", workaround="w",
        proposal=None, severity="LOW", priority="3",
        target_cadence="weekly", root=root)
    allowed, _ = sufficiency_claim(root)
    assert allowed
