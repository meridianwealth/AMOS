"""Step 35 planted worlds — H72 blind-space, H73 maturity + twelve
questions, H74 traversal, H75 compounding.

DoD: maturity labels render on class charts; a planted front-end
question traverses past a healthy component to the true divergence and
does not adopt the planted wrong user diagnosis; a planted no-gain
investigation series flags the process.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.class_maturity import (
    DURABLE_GAINS, MATURITY_LABELS, QUARTERLY_QUESTION, TWELVE_QUESTIONS,
    add_blind_space, compounding_check, maturity_label,
    sufficiency_at_creation, traverse)
from adaptive_apex.health.finding import Finding, FindingMalformed


# ---- H73 ------------------------------------------------------------------

def test_dod_maturity_labels_render_monotone():
    assert maturity_label(observed=False, explained=False,
                          predicted=False, prevented=False) == "UNKNOWN"
    assert maturity_label(observed=True, explained=True,
                          predicted=False, prevented=False) == "EXPLAINED"
    assert maturity_label(observed=True, explained=True,
                          predicted=True, prevented=True) == "PREVENTED"
    assert MATURITY_LABELS == ("UNKNOWN", "OBSERVED", "EXPLAINED",
                               "PREDICTED", "PREVENTED")


def test_twelve_questions_at_creation_cut_gap_objects():
    answers = {q: True for q in TWELVE_QUESTIONS}
    answers["observe"] = False
    answers["predict"] = False
    gaps = sufficiency_at_creation("fabric_stall", answers)
    assert len(gaps) == 2
    by_q = {g["question"]: g["gap_class"] for g in gaps}
    assert by_q["observe"] == "G8" and by_q["predict"] == "G7"


def test_unanswered_question_refused_at_creation():
    with pytest.raises(FindingMalformed, match="unanswered"):
        sufficiency_at_creation("c", {"observe": True})


# ---- H72 ------------------------------------------------------------------

def test_blind_space_fields_join_the_one_register(tmp_path):
    row = add_blind_space(
        "2026-09-11", area="cross-venue fill divergence",
        searched="kraken fills vs paper", not_searched="ibkr vs paper",
        why_not="no ibkr fill volume yet",
        what_would_make_searchable="10 live ibkr fills",
        expected_information_gain="fill-model bias bound",
        next_search_date="2026-10-01", root=str(tmp_path))
    assert row["kind"] == "blind_space"
    assert "never looked" in QUARTERLY_QUESTION


def test_blind_space_without_next_date_is_malformed(tmp_path):
    with pytest.raises(FindingMalformed, match="next_search_date"):
        add_blind_space("2026-09-11", area="a", searched="s",
                        not_searched="n", why_not="w",
                        what_would_make_searchable="x",
                        expected_information_gain="g",
                        next_search_date="  ", root=str(tmp_path))


# ---- H74 ------------------------------------------------------------------

def test_dod_traversal_passes_healthy_components_and_ignores_wrong_diagnosis():
    """The planted world: the user says 'the front end is broken'; the
    front end reports healthy; the true divergence is two components
    upstream of the symptom. The walk must pass THROUGH healthy
    components, find the EARLIEST divergence, and record the human
    statement as trigger only."""
    diverging = {"data_feed": False, "cache": True, "front_end": False}
    r = traverse(["data_feed", "cache", "front_end"],
                 diverges=lambda c: diverging[c],
                 human_stated_diagnosis="the front end is broken")
    assert r.earliest_divergence == "cache"
    assert r.components_walked == ("data_feed", "cache", "front_end")
    assert "data_feed" in r.healthy_passed_through
    assert r.human_diagnosis_adopted is False
    assert "never the conclusion" in r.detail


def test_traversal_walks_the_whole_chain_even_after_divergence():
    seen = []
    def probe(c):
        seen.append(c)
        return c == "b"
    r = traverse(["a", "b", "c"], diverges=probe)
    assert seen == ["a", "b", "c"]        # no early stop, either way
    assert r.earliest_divergence == "b"


def test_h74_fields_ride_the_finding_record_amend_forward():
    f = Finding(
        finding_id="F-1", run_on="2026-09-11", seed=None, component_no=50,
        component_label="Harness itself", loop="CREATION",
        lens="CORRECT", symptom="s", question_ids=["Q1"], evidence=["e"],
        likely_cause="c", fix_class="C", safe_change_envelope="none",
        verification_required=["failing test green", "pinning tests green",
                               "dependents' contract tests green",
                               "full suite", "raw git verification"],
        do_not=["nothing"],
        external_reality="venue reported maintenance window",
        pit_context="maintenance notice arrived AFTER the decision bar",
        expected_vs_actual=[{"transition": "feed->cache",
                             "expected": "fresh bar", "actual": "stale"}],
        candidate_causes=[{"cause": "stale cache",
                           "for": ["age header"], "against": []}])
    assert f.external_reality.startswith("venue")
    f_old_shape = Finding(
        finding_id="F-2", run_on="2026-09-11", seed=None, component_no=50,
        component_label="Harness itself", loop="CREATION",
        lens="CORRECT", symptom="s", question_ids=["Q1"], evidence=["e"],
        likely_cause="c", fix_class="C", safe_change_envelope="none",
        verification_required=f.verification_required, do_not=["nothing"])
    assert f_old_shape.external_reality is None   # old rows replay


# ---- H75 ------------------------------------------------------------------

def test_dod_no_gain_series_flags_the_investigation_process():
    line = compounding_check(
        "fabric_stall",
        [["knowledge"], [], [], []])
    assert line is not None and "INVESTIGATION PROCESS" in line


def test_gaining_series_does_not_flag():
    assert compounding_check(
        "fabric_stall",
        [["knowledge"], ["detection"], [], ["prediction"]]) is None
    assert "search_efficiency" in DURABLE_GAINS


def test_unknown_gain_kind_is_malformed():
    with pytest.raises(FindingMalformed, match="unknown gain"):
        compounding_check("c", [["vibes"]])
