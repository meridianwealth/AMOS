"""Step 25 planted worlds — H52 ranked look-here + human package, H53
causal grading + falsification governor.

DoD pinned here: a planted multi-candidate fault yields a ranked look-here
list whose top entry is the true cause (the sim-validated share is the
SIM's deliverable — this test pins the deterministic planted case the sim
generalises); every emitted root cause carries a falsification line.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.diagnostics import (
    CandidateLocation, CauseLine, HumanPackage, RootCause,
    causal_grade, package_from_ranking, rank_locations,
    survives_falsification)
from adaptive_apex.health.finding import FindingMalformed


def _cand(loc, prior, quality, gain=0.5, cost=1.0, reversible=True,
          risk=0.1, materiality="M2", basis="planted"):
    return CandidateLocation(
        location=loc, causal_prior=prior, evidence_quality=quality,
        information_gain=gain, time_to_test=cost, reversible=reversible,
        risk=risk, materiality=materiality, basis=basis)


# ---- H52 ranking ----------------------------------------------------------

def test_dod_planted_multi_candidate_fault_true_cause_ranks_first():
    """Five candidates; the planted true cause has the strongest
    prior-times-evidence. It must be the look-here entry."""
    ranked = rank_locations([
        _cand("data_gate", 0.2, 0.5),
        _cand("regime_loop", 0.9, 0.8),      # the planted true cause
        _cand("cost_registry", 0.3, 0.4),
        _cand("sentinel", 0.5, 0.3),
        _cand("allocator", 0.1, 0.9),
    ])
    assert ranked[0].location == "regime_loop"


def test_materiality_gates_the_set_it_never_ranks_inside_it():
    """An M1 nuisance with a huge score must be OUT at an M2 floor, not
    merely ranked low."""
    ranked = rank_locations([
        _cand("m1_nuisance", 1.0, 1.0, materiality="M1"),
        _cand("m2_cause", 0.5, 0.5, materiality="M2"),
    ], min_materiality="M2")
    assert [c.location for c in ranked] == ["m2_cause"]


def test_ties_break_by_information_gain_per_unit_cost():
    ranked = rank_locations([
        _cand("slow_probe", 0.6, 0.5, gain=0.9, cost=10.0),
        _cand("fast_probe", 0.6, 0.5, gain=0.6, cost=1.0),
    ])
    assert ranked[0].location == "fast_probe"


def test_irreversible_probe_never_outranks_reversible_in_a_tie():
    ranked = rank_locations([
        _cand("irreversible", 0.6, 0.5, gain=0.99, cost=0.5,
              reversible=False),
        _cand("reversible", 0.6, 0.5, gain=0.4, cost=1.0),
    ])
    assert ranked[0].location == "reversible"


def test_reversibility_is_not_a_scoring_bonus_outside_ties():
    """The veto orders equals; it must not LIFT a weak candidate over a
    clearly stronger irreversible one."""
    ranked = rank_locations([
        _cand("strong_irreversible", 0.9, 0.9, reversible=False),
        _cand("weak_reversible", 0.2, 0.2, reversible=True),
    ])
    assert ranked[0].location == "strong_irreversible"


# ---- H52 human package ----------------------------------------------------

def test_package_from_ranking_top_entry_is_look_here_with_because():
    ranked = rank_locations([_cand("regime_loop", 0.9, 0.8),
                             _cand("data_gate", 0.2, 0.5)])
    pkg = package_from_ranking(
        problem="paper lane stalled on planted world",
        ranked=ranked,
        causes=[CauseLine("regime label frozen",
                          evidence_for=("no label rows for 3 days",),
                          evidence_against=("estimator receipts GREEN",))],
        distinguishing_test="replay one day with a fresh seed",
        expected_signal="label rows resume within one tick",
        recommendation="probe regime_loop first",
        consequence_of_delay="every day unstaffed delays detection a day")
    assert pkg.look_here == "regime_loop"
    assert "0.72" in pkg.look_here_because or "planted" in \
        pkg.look_here_because
    assert pkg.options[0] == "regime_loop"


def test_human_package_with_blank_field_is_malformed():
    with pytest.raises(FindingMalformed, match="may not be blank"):
        HumanPackage(
            problem="p", look_here="x", look_here_because="",
            top_causes=(CauseLine("c", ("f",), ()),),
            distinguishing_test="t", expected_signal="s",
            options=("x",), recommendation="r",
            consequence_of_delay="d", expected_resolution="e",
            authority_required="owner")


# ---- H53 ------------------------------------------------------------------

def test_correlation_alone_never_sets_a_root_cause():
    with pytest.raises(FindingMalformed, match="correlation alone"):
        RootCause(cause="cosmic rays", evidence_kinds=(),
                  falsification_line="a shielded rerun differs")


def test_dod_every_root_cause_carries_a_falsification_line():
    with pytest.raises(FindingMalformed, match="prove it wrong"):
        RootCause(cause="stale locator",
                  evidence_kinds=("temporal_precedence", "mechanism"),
                  falsification_line="   ")
    rc = RootCause(cause="stale locator",
                   evidence_kinds=("temporal_precedence", "mechanism"),
                   falsification_line="regenerating the locator at HEAD "
                   "does NOT clear the failure")
    assert rc.grade == "WEAK"


def test_causal_grades_rise_only_with_causal_evidence():
    assert causal_grade(()) == "CORRELATION_ONLY"
    assert causal_grade(("temporal_precedence", "mechanism")) == "WEAK"
    assert causal_grade(("temporal_precedence", "mechanism",
                         "repetition")) == "MODERATE"
    assert causal_grade(("intervention",)) == "MODERATE"
    assert causal_grade(("intervention", "counterfactual_difference",
                         "repetition")) == "STRONG"


def test_unknown_evidence_kind_is_malformed():
    with pytest.raises(FindingMalformed, match="unknown causal evidence"):
        causal_grade(("vibes",))


def test_unfalsifiable_conclusion_is_marked_so():
    rc = RootCause(cause="the market changed",
                   evidence_kinds=("temporal_precedence", "mechanism"),
                   falsification_line="", falsifiable=False)
    assert "UNFALSIFIABLE" in rc.falsification_line


def test_surviving_falsification_raises_and_disconfirmation_refutes():
    rc = RootCause(cause="c", evidence_kinds=("intervention",),
                   falsification_line="x differs")
    move, _ = survives_falsification(rc, [("fresh-seed replay", False),
                                          ("holdout window", False)])
    assert move == "RAISED"
    move, detail = survives_falsification(rc, [("fresh-seed replay", True)])
    assert move == "REFUTED" and "fresh-seed replay" in detail
    move, detail = survives_falsification(rc, [])
    assert move == "UNCHANGED" and "raises nothing" in detail
