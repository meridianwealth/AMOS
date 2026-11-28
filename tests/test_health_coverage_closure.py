"""Step 30 planted worlds — H64 missed-opportunity taxonomy, H65 layer
map / API status / ownership questions / crossing metadata.

DoD pinned here: a planted missed opportunity is classified into the
taxonomy with fix class; the layer map consumed by G9 checks; a planted
two-owner function answers all six ownership questions; a planted
unauthorised crossing is flagged on the new metadata.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.health.capability import Capability
from adaptive_apex.health.coverage_closure import (
    ApiStatusAnswer, CrossingMetadata, MISS_CAUSES, OWNERSHIP_QUESTIONS,
    api_status_questions, audit_crossing, classify_miss, derive_layer,
    derive_layer_map, g9_placement_questions, ownership_answers,
    ratification_state, write_layer_map)
from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.opportunity_replay import Trace, StageState


def _trace(first_lost="detection"):
    return Trace(opportunity_id="OPP-1",
                 states=[StageState("universe", True, "in", "planted"),
                         StageState("data", True, "fresh", "planted"),
                         StageState("detection", False, "no signal",
                                    "planted")],
                 first_lost=first_lost, gap_class="G7")


# ---- H64 ------------------------------------------------------------------

def test_dod_planted_miss_classifies_with_fix_class():
    m = classify_miss(_trace(), "data_delayed",
                      basis="vendor bar arrived T+2 on the planted day")
    assert m.fix_class_or_route == "D"
    assert m.first_lost_stage == "detection"
    assert "grade E" in m.mapping_basis and "re-rulable" in m.mapping_basis
    assert m.non_event is None


def test_veto_causes_route_to_wasnt_allowed_not_failure():
    m = classify_miss(_trace(), "compliance_block",
                      basis="instrument failed the Sharia screen")
    assert m.fix_class_or_route == "WASNT_ALLOWED"
    assert m.non_event is not None
    assert m.non_event.classification == "WASNT_ALLOWED"


def test_taxonomy_is_closed_and_unknown_is_honest():
    with pytest.raises(FindingMalformed, match="ruled taxonomy"):
        classify_miss(_trace(), "bad_luck", basis="x")
    m = classify_miss(_trace(), "unknown", basis="no evidence either way")
    assert m.fix_class_or_route == "UNKNOWN"
    assert len(MISS_CAUSES) == 19


def test_classification_without_basis_is_malformed():
    with pytest.raises(FindingMalformed, match="basis"):
        classify_miss(_trace(), "latency", basis="  ")


# ---- H65 layer map --------------------------------------------------------

def _caps():
    return [
        Capability(name="req: assurance ledger", status="current",
                   requirement_refs=["s1"],
                   implementation_refs=["adaptive_apex/health/ledger.py"],
                   owners=[], consumed_by=[]),
        Capability(name="req: cost registry", status="current",
                   requirement_refs=["s2"],
                   implementation_refs=[
                       "adaptive_apex/execution/cost_registry.py"],
                   owners=[], consumed_by=[]),
        Capability(name="req: spans layers", status="current",
                   requirement_refs=["s3"],
                   implementation_refs=[
                       "adaptive_apex/health/watcher.py",
                       "adaptive_apex/prospecting/sentinel.py"],
                   owners=[], consumed_by=[]),
        Capability(name="req: novel thing", status="current",
                   requirement_refs=["s4"],
                   implementation_refs=["somewhere/else.py"],
                   owners=[], consumed_by=[]),
    ]


def test_layer_map_is_derived_and_stamped_provisional(tmp_path):
    # 2026-09-09 (addendum 239): ratification landed the same day; the
    # UN-ratified path stays pinned because the stamp must still say
    # PROVISIONAL wherever no ratification cite is supplied.
    lm = derive_layer_map(_caps())
    assert lm["status"].startswith("PROVISIONAL")
    assert lm["rows"]["req: assurance ledger"] == "ASSURANCE_KERNEL"
    assert lm["rows"]["req: cost registry"] == "BODY"
    path = write_layer_map(lm, root=str(tmp_path))
    on_disk = json.loads(open(path, encoding="utf-8").read())
    assert on_disk["status"].startswith("PROVISIONAL")


def test_dod_g9_checks_consume_the_map():
    # 2026-09-09 (addendum 239): pin updated with the ratification —
    # un-ratified spans stay AMBER-only; ratified spans with an
    # unambiguous home resolve by the s3 home-spec rule, and genuine
    # straddles become normal G9 findings.
    qs = g9_placement_questions(derive_layer_map(_caps()))
    assert any("req: spans layers" in q and "G9_QUESTION" in q
               for q in qs)
    assert any("req: novel thing" in q and "unmapped" in q for q in qs)
    assert all("AMBER-only" in q or "unanswerable" in q for q in qs)


def test_ratified_map_resolves_home_spans_and_grades_g9_normal():
    """Addendum 239: with the ratification cite supplied, a span whose
    capability name carries an unambiguous home package resolves to the
    home layer with the resolution recorded on the row; a straddle with
    no derivable home stays G9 and now grades as a normal finding."""
    caps = _caps() + [Capability(
        name="health.ledger", status="current", requirement_refs=["s9"],
        implementation_refs=["adaptive_apex/health/ledger.py",
                             "adaptive_apex/prospecting/sentinel.py"],
        owners=[], consumed_by=[])]
    lm = derive_layer_map(caps, ratification="RATIFIED 2026-09-09 by "
                          "Hussain (ledger addendum 239)")
    assert lm["status"].startswith("RATIFIED 2026-09-09")
    assert lm["rows"]["health.ledger"].startswith(
        "ASSURANCE_KERNEL (span resolved by home spec")
    assert lm["rows"]["req: spans layers"].startswith("G9_QUESTION")
    qs = g9_placement_questions(lm)
    assert any("req: spans layers" in q and "ratified map - G9 finding"
               in q for q in qs)
    assert not any("AMBER-only" in q for q in qs)


def test_ratification_state_reads_the_one_pager(tmp_path):
    """The ruling lives in the ratified document, never duplicated in
    code (R-002's lesson): DRAFT or absent -> None; RATIFIED -> cite."""
    assert ratification_state(str(tmp_path)) is None
    page = tmp_path / "LAYER_MAP_RATIFICATION_ONE_PAGER.md"
    page.write_text("# x\n\n**Status: DRAFT FOR RATIFICATION**\n",
                    encoding="utf-8")
    assert ratification_state(str(tmp_path)) is None
    page.write_text("# x\n\n**Status: RATIFIED 2026-09-09 by Hussain "
                    "(ledger addendum 239).**\n", encoding="utf-8")
    cite = ratification_state(str(tmp_path))
    assert cite is not None and "RATIFIED 2026-09-09" in cite


def test_layer_rules_longest_prefix_wins():
    assert derive_layer("adaptive_apex/health/ledger.py") == \
        "ASSURANCE_KERNEL"
    assert derive_layer("scripts/run_full_assurance.py") == "BODY"
    assert derive_layer("unrelated/path.py") is None


# ---- H65 API status -------------------------------------------------------

def test_api_status_questions_answered_or_unmeasured_never_defaulted():
    answers = [ApiStatusAnswer(api="kraken_rest", status="required",
                               evidence="every fill route uses it"),
               ApiStatusAnswer(api="kraken_rest", status="unreliable",
                               evidence="3 timeouts this week in the "
                               "vendor ledger")]
    q = api_status_questions("kraken_rest", answers)
    assert q["required"].startswith("every fill")
    assert q["unreliable"].startswith("3 timeouts")
    assert q["broken"] == "UNMEASURED - no evidence recorded"
    assert len(q) == 8


def test_api_status_without_evidence_is_malformed():
    with pytest.raises(FindingMalformed, match="vibe"):
        ApiStatusAnswer(api="x", status="broken", evidence="  ")


# ---- H65 ownership --------------------------------------------------------

def test_dod_planted_function_answers_all_six_ownership_questions():
    a = ownership_answers("promotion verdict", {
        "decides": "promotion judge", "executes": "tester loop",
        "verifies": "health checker", "vetoes": "risk gate",
        "learns": "verdict scorer", "escalates": "H33 escalator"})
    assert set(a) == set(OWNERSHIP_QUESTIONS)
    assert a["vetoes"] == "risk gate"


def test_undeclared_ownership_answers_unanswered_never_inherits():
    a = ownership_answers("orphan function", {"executes": "loop"})
    assert a["decides"].startswith("UNANSWERED")
    assert "G5-shaped" in a["decides"]


# ---- H65 crossing metadata ------------------------------------------------

def test_dod_planted_unauthorised_crossing_is_flagged():
    flags = audit_crossing(CrossingMetadata(
        joint="fabric->creation targeting hand-off",
        authorised_by="  ", sensitivity="targeting priorities",
        time_validity="one fabric tick"))
    assert any("UNAUTHORISED" in f for f in flags)


def test_complete_crossing_metadata_passes_clean():
    flags = audit_crossing(CrossingMetadata(
        joint="tester->judge verdict hand-off",
        authorised_by="T-R19 (ratified)", sensitivity="verdict channel",
        time_validity="until the next matured scoring"))
    assert flags == []
