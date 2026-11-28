"""Step 33 planted worlds — H70 migration re-search, bounded residual.

DoD: a planted migrated fault is caught by the path re-search; the
residual set runs bounded with the weekly sweep separately scheduled.
Plus the co-landed SAS-§10 pins: M2+ closure without its argument line
is FALSE_CLOSED; the defeater register enumerates open doubts.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.closure_migration import (
    BOUNDED_SET, residual_search)
from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.honesty import add_defeater, open_defeaters
from adaptive_apex.health.remediation_controller import CHAIN, ChainedOrder
from adaptive_apex.health.remediation_v9 import (
    ClosureCertificate, Counterfactual, close_with_certificate)


def _search(path_health, adjacent_ok=True, non_events_quiet=True):
    return residual_search(
        closure_id="WO-42",
        original_reprobe=lambda seed: True, fresh_seed=777,
        adjacent_probes={"same_class_case_2":
                         (lambda: adjacent_ok)},
        non_event_probes={"quiet_weekend": (lambda: non_events_quiet)},
        downstream_path=list(path_health),
        path_probe=lambda c: path_health[c])


# ---- H70 ------------------------------------------------------------------

def test_dod_migrated_fault_caught_by_path_research():
    health = {"parser": True, "cache": True, "writer": False}
    r = _search(health)
    assert not r.closed_ok
    assert r.migrated_to == "writer"
    assert "new home" in r.detail and "NEW LOCUS" in r.detail
    assert "path:writer" in r.probes_run


def test_dod_bounded_with_weekly_sweep_named():
    r = _search({"parser": True, "cache": True, "writer": True})
    assert r.closed_ok
    assert set(p.split(":")[0] for p in r.probes_run) <= \
        {"original_fresh_seed", "adjacent", "non_event", "path"}
    assert "weekly heavy tier" in r.deferred_to_weekly


def test_fired_non_event_is_migration_into_quiet_territory():
    r = _search({"parser": True}, non_events_quiet=False)
    assert not r.closed_ok and "quiet territory" in r.detail


def test_empty_adjacent_or_nonevent_legs_are_refused():
    with pytest.raises(FindingMalformed, match="adjacent"):
        residual_search(closure_id="x",
                        original_reprobe=lambda s: True, fresh_seed=1,
                        adjacent_probes={}, non_event_probes={"q": lambda: True},
                        downstream_path=[], path_probe=lambda c: True)
    with pytest.raises(FindingMalformed, match="quiet-world"):
        residual_search(closure_id="x",
                        original_reprobe=lambda s: True, fresh_seed=1,
                        adjacent_probes={"a": lambda: True},
                        non_event_probes={},
                        downstream_path=[], path_probe=lambda c: True)
    assert BOUNDED_SET == ("original_fresh_seed", "adjacent_same_class",
                           "named_non_events")


# ---- SAS-§10 co-landing pins ---------------------------------------------

def _cert(argument=""):
    return ClosureCertificate(
        finding_id="F-1", closure_state="VERIFIED_CLOSED",
        evidence=("failing test green",), remediation="r",
        verification="fresh-seed re-probe", adversarial_result="STANDS",
        residual_uncertainty="one venue unprobed",
        monitoring_condition="stall alarm",
        reopen_trigger="regression",
        reopen_convention_cited="H8 3-sigma",
        argument=argument, assumptions=("lineage records complete",))


def _cf():
    return Counterfactual(
        without_change="recurs weekly", with_change="clears",
        best_alternative="daily restart (masks)", downside="hook latency",
        other_cause_for_improvement="quiet week", hidden_regression_risk="low",
        predicted_outcome="green at close", prediction_confidence=0.8)


def _walked():
    o = ChainedOrder("WO-9", fix_class="D", finding_class="stale",
                     original_seed=42)
    for state in CHAIN[1:]:
        o.advance(state, evidence=f"planted for {state}",
                  applied_via=("owner_page_D"
                               if state == "REMEDIATION_APPLIED" else None))
    return o


def test_m2_closure_without_argument_line_is_false_closed():
    final, receipts, note = close_with_certificate(
        _walked(), "2026-09-11", certificate=_cert(argument="  "),
        counterfactual=_cf(), materiality="M2",
        reprobe=lambda seed: True, fresh_seed=777,
        class_chart_position="1 in window")
    assert final == "FALSE_CLOSED" and "argument line" in note


def test_m2_closure_with_argument_passes_through_the_chain():
    final, receipts, note = close_with_certificate(
        _walked(), "2026-09-11",
        certificate=_cert(argument="the fresh-seed replay is the right "
                          "evidence KIND for a determinism claim; three "
                          "independent legs held"),
        counterfactual=_cf(), materiality="M2",
        reprobe=lambda seed: True, fresh_seed=777,
        class_chart_position="1 in window")
    assert final == "CLOSED"


def test_defeater_register_enumerates_open_doubts(tmp_path):
    root = str(tmp_path)
    add_defeater("2026-09-11", claim_id="C-1",
                 doubt="the quiet week could explain the improvement",
                 status="OPEN", root=root)
    add_defeater("2026-09-11", claim_id="C-1",
                 doubt="sample too small", status="ACCEPTED_RESIDUAL",
                 acceptance_basis="N=40 matured; residual risk priced "
                 "negligible against the position cap", root=root)
    assert open_defeaters("C-1", root=root) == [
        "the quiet week could explain the improvement"]
    add_defeater("2026-09-12", claim_id="C-1",
                 doubt="the quiet week could explain the improvement",
                 status="REFUTED",
                 acceptance_basis="storm-week replay shows the same "
                 "improvement", root=root)
    assert open_defeaters("C-1", root=root) == []


def test_disposition_without_basis_is_summarizing_away(tmp_path):
    with pytest.raises(FindingMalformed, match="summarizing away"):
        add_defeater("2026-09-11", claim_id="C-2", doubt="d",
                     status="REFUTED", root=str(tmp_path))
