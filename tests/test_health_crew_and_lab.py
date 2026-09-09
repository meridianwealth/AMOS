"""Build step 9 DoD: an I/D/R symptom resolves from the page (runbook entry
with checks, vindication label and fix class present on the page); H14
fences enforced in code; the bank never claims beyond what is wired."""

import pytest

from adaptive_apex.health.crew_page import render_crew_page
from adaptive_apex.health.experiment_gate import (
    EVIDENCE, WAITING, ExperimentGate, ExperimentRefused, PHASE_CAP,
    SUSPEND_AFTER_FAILED)
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.question_bank import (
    COMPONENTS, WIRED_AT_BUILD, build_bank, coverage)
from adaptive_apex.health.runbooks import RUNBOOK, VindicationLedger
from adaptive_apex.health.work_orders import WorkOrder


def test_bank_has_50_components_and_honest_coverage():
    assert len(COMPONENTS) == 50
    bank = build_bank(WIRED_AT_BUILD)
    cov = coverage(bank)
    assert cov["total_questions"] == 200          # 50 x C/A/G/P
    assert cov["monitors"] == len(WIRED_AT_BUILD)
    assert cov["monitors"] + cov["registered_unwired"] == 200
    assert 0 < cov["share_wired"] < 1             # never claims completeness


def test_runbook_carries_all_18_entries_verbatim_ids():
    # v7 pinned 1..18; the v8 fold-in (s4.7, ratified 2026-09-08) added
    # entries 19-21 (first-lost-opportunity, false-closure hard stop,
    # knowledge-boundary violation). The pin follows the ruled spec —
    # updated 2026-09-09 with the step-15..22 build, not silently.
    assert [e.entry_id for e in RUNBOOK] == list(range(1, 22))


def test_vindication_starts_unmeasured_and_demotes_below_floor(tmp_path):
    v = VindicationLedger(root=str(tmp_path))
    assert "unmeasured" in v.label(1)
    v.record(1, resolved=False)
    v.record(1, resolved=False)
    v.record(1, resolved=True)
    assert "possible cause" in v.label(1)         # 1/3 < 0.5 demotes
    for _ in range(5):
        v.record(1, resolved=True)
    assert "likely cause" in v.label(1)


def test_dod_page_lets_idr_resolve_and_shows_honest_words(tmp_path):
    receipts = [CheckReceipt("2026-09-04", "GROUNDED", 17, "Data gate",
                             "Q17.G1", "GREEN", None, "x", "ok"),
                CheckReceipt("2026-09-04", "CORRECT", 30, "Judge gates 1–5",
                             "Q30.C1", "RED", 5, "planted", "missed")]
    orders = [WorkOrder("WO-1", 30, ["F-1"], ["CORRECT"], 10.0, True, "head")]
    path = render_crew_page(receipts, orders, VindicationLedger(str(tmp_path)),
                            "2026-09-04", graded_checkers=("GROUNDED", "CORRECT"),
                            out_root=str(tmp_path))
    text = open(path, encoding="utf-8").read()
    assert "No new spawns this batch" in text          # symptom on page
    assert "Q13 quota" in text                         # checks on page
    assert "I / D / R" in text                         # fix class on page
    assert "failing" in text and "not graded" in text  # honest words
    assert "WO-1" in text                              # C-class -> work order
    assert "monitors wired" in text                    # honest coverage line


def test_h14_evidence_parameter_never_sweepable():
    g = ExperimentGate(8, "phase-1", {"held_out_length": EVIDENCE,
                                      "revisit_cadence": WAITING},
                       count_trial=lambda t: None)
    with pytest.raises(ExperimentRefused):
        g.check_sweepable("held_out_length")
    with pytest.raises(ExperimentRefused):
        g.check_sweepable("never_classified")   # unknown -> conservative


def test_h14_uncounted_sweep_refused_counted_sweep_runs():
    g = ExperimentGate(8, "p1", {"x": WAITING}, count_trial=None)
    with pytest.raises(ExperimentRefused):
        g.run_sweep("x", [1.0], runner=lambda s: s)
    counted = []
    g2 = ExperimentGate(8, "p1", {"x": WAITING},
                        count_trial=counted.append)
    out = g2.run_sweep("x", [1.0, 2.0], runner=lambda s: s * 2)
    assert out == {1.0: 2.0, 2.0: 4.0} and len(counted) == 2


def test_h14_phase_cap_and_suspension():
    g = ExperimentGate(8, "p1", {"x": WAITING}, count_trial=lambda t: None)
    for _ in range(PHASE_CAP):
        g.run_sweep("x", [1.0], runner=lambda s: s)
    with pytest.raises(ExperimentRefused):
        g.run_sweep("x", [1.0], runner=lambda s: s)
    for _ in range(SUSPEND_AFTER_FAILED):
        g.score_proposal(matured_success=False)
    g.runs_this_phase = 0
    with pytest.raises(ExperimentRefused):
        g.run_sweep("x", [1.0], runner=lambda s: s)


def test_h14_proposal_needs_dual_agreement_boundary_and_prediction():
    g = ExperimentGate(8, "p1", {"x": WAITING}, count_trial=lambda t: None)
    with pytest.raises(ExperimentRefused):
        g.propose("x", 1.0, planted_world_agrees=True, in_sample_agrees=False,
                  at_boundary=True, prediction="p")
    with pytest.raises(ExperimentRefused):
        g.propose("x", 1.0, planted_world_agrees=True, in_sample_agrees=True,
                  at_boundary=False, prediction="p")
    with pytest.raises(ExperimentRefused):
        g.propose("x", 1.0, planted_world_agrees=True, in_sample_agrees=True,
                  at_boundary=True, prediction="")
    p = g.propose("x", 1.0, planted_world_agrees=True, in_sample_agrees=True,
                  at_boundary=True, prediction="yield rises 5%")
    assert p["lane"] == "research" and p["status"] == "PROPOSAL"
