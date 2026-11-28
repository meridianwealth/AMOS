"""Step 22 (H44 + H45) — one-touch run, scorecard shape, acceptance
matrix, gate measurement.

DoD: one command produces the full report; all twenty s56 tests runnable
or honestly SKIPped. Plus the ruled scorecard shape: words on top,
percentages reporting-only, NO overall number anywhere; degraded mode
continues with the limitation stated; H45's surface measures and
recommends but cannot change a gate.
"""

from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.health import CHECKERS
from adaptive_apex.health.full_assurance import (
    ACCEPTANCE_MATRIX, REPORT_BASENAME, REPORT_PAGE_BASENAME,
    S56_UNCONFIRMED, run_acceptance, run_full_assurance,
    words_and_percentages)
from adaptive_apex.health.gate_measurement import (
    GATE_MODES, GateObservation, MEASUREMENT_FLOOR, gate_receipt,
    measure_gate, recommend)
from adaptive_apex.health.ledger import CheckReceipt


def _r(checker, outcome, label="Data gate"):
    return CheckReceipt(run_on="2026-09-09", checker=checker,
                        component_no=17, component_label=label,
                        question_id="Q17.C1", outcome=outcome, seed=None,
                        inputs_note="planted", detail="planted")


# ---------------------------------------------------------------------------
# The ruled scorecard shape.
# ---------------------------------------------------------------------------

def test_words_on_top_percentages_beneath_no_overall_number():
    body = words_and_percentages([
        _r("CORRECT", "GREEN"), _r("CORRECT", "AMBER"),
        _r("CAPABILITY", "AMBER", "Harness itself"),
        _r("GROUNDED", "GREEN"),
    ])
    assert body["checker_words"]["CORRECT"] == "watch"
    assert body["checker_words"]["CAPABILITY"] == "watch"
    assert body["checker_words"]["GROUNDED"] == "fine"
    assert body["checker_words"]["HARMONY"] == "not graded"
    assert set(body["checker_words"]) == set(CHECKERS)
    # Percentages exist per domain, as reporting only.
    assert "Data gate" in body["domain_percentages_reporting_only"]
    # NO overall number: no key aggregates across domains.
    assert "no_overall_number" in body
    for key in body:
        assert "overall" not in key or key == "no_overall_number"


def test_dod_one_command_produces_the_full_report(tmp_path):
    report = run_full_assurance("2026-09-09", root=".",
                                health_root=str(tmp_path))
    assert os.path.exists(os.path.join(str(tmp_path), REPORT_BASENAME))
    page_path = os.path.join(str(tmp_path), REPORT_PAGE_BASENAME)
    assert os.path.exists(page_path)
    with open(page_path, encoding="utf-8") as fh:
        page = fh.read()
    # Words on top; the refusal line present; no overall figure rendered.
    assert "REPORTING ONLY" in page
    assert "no overall assurance number" in page
    assert "overall:" not in page.lower()
    # The replay section reported its honest unmeasured state (no ruled
    # list in the tmp health root).
    assert report["receipts"] > 0
    assert isinstance(report["assurance_limitations"], list)


def test_degraded_mode_states_the_limitation_and_continues(tmp_path):
    """A section that cannot run must not abort the run: point the
    capability scan at a nonexistent repo root — its section degrades,
    the rest of the report still lands."""
    report = run_full_assurance("2026-09-09",
                                root=str(tmp_path / "no_such_repo"),
                                health_root=str(tmp_path))
    assert os.path.exists(os.path.join(str(tmp_path), REPORT_BASENAME))
    # Either the section survived (scan of empty dir) or it is named in
    # the limitations — never a crash, never silence.
    lims = report["assurance_limitations"]
    assert lims == ["none"] or any("capability" in l for l in lims)


# ---------------------------------------------------------------------------
# The live work-order inlet (2026-09-10, addendum 247): findings persist,
# orders are cut, re-runs are idempotent.
# ---------------------------------------------------------------------------

def test_live_findings_persist_and_cut_work_orders(tmp_path):
    """The gap this section closed: findings were produced and DROPPED.
    Against the real repo root the run raises real findings (at minimum
    the stats package is register-unclaimed); they must land in
    findings.jsonl and produce a persisted work-order queue."""
    report = run_full_assurance("2026-09-10", root=".",
                                health_root=str(tmp_path))
    v9 = report["v9_surfaces"]
    assert v9["findings_persisted_new"] > 0
    assert os.path.exists(os.path.join(str(tmp_path), "findings.jsonl"))
    assert os.path.exists(os.path.join(str(tmp_path),
                                       "work_orders.jsonl"))
    assert v9["work_orders"]["cut"] >= 1


def test_same_day_rerun_appends_no_duplicate_findings(tmp_path):
    """Idempotency: the second run of the same day sees the same
    findings, recognises every finding_id, persists zero new rows and
    cuts zero new orders — an append-only ledger must not grow by
    repetition."""
    first = run_full_assurance("2026-09-10", root=".",
                               health_root=str(tmp_path))
    n_first = first["v9_surfaces"]["findings_persisted_new"]
    assert n_first > 0
    with open(os.path.join(str(tmp_path), "work_orders.jsonl"),
              encoding="utf-8") as fh:
        orders_after_first = len(fh.readlines())
    second = run_full_assurance("2026-09-10", root=".",
                                health_root=str(tmp_path))
    assert second["v9_surfaces"]["findings_persisted_new"] == 0
    # I24 (2026-10-03): the standing open set is judged every run, so the
    # machine's line is now the dict and "none new" is its own key; the
    # claim here — a same-day rerun cuts nothing and appends nothing — is
    # unchanged.
    assert second["v9_surfaces"]["work_orders_new"] == "none new this run"
    assert second["v9_surfaces"]["work_orders"]["cut"] == 0
    with open(os.path.join(str(tmp_path), "work_orders.jsonl"),
              encoding="utf-8") as fh:
        assert len(fh.readlines()) == orders_after_first


# ---------------------------------------------------------------------------
# DoD: the twenty acceptance cases — runnable or honestly SKIPped.
# ---------------------------------------------------------------------------

def test_dod_matrix_has_twenty_named_cases_each_mapping_marked():
    assert len(ACCEPTANCE_MATRIX) == 20
    assert len({c.case_id for c in ACCEPTANCE_MATRIX}) == 20
    for c in ACCEPTANCE_MATRIX:
        assert c.test_node.startswith("tests/")
        assert c.s56_mapping == S56_UNCONFIRMED
    # All eight lenses appear.
    assert {"CAPABILITY", "GROUNDED", "ALIVE", "CORRECT", "ARCHITECTURE",
            "HARMONY", "DOUBLE_LOOP"} <= {c.lens for c in ACCEPTANCE_MATRIX}


def test_dod_every_mapped_node_exists_in_the_repo():
    """Runnable means the file and the test function both exist — checked
    directly, so a renamed test breaks THIS pin, not the assurance run."""
    for c in ACCEPTANCE_MATRIX:
        path, func = c.test_node.split("::")
        assert os.path.exists(path), f"case {c.case_id}: {path} missing"
        with open(path, encoding="utf-8") as fh:
            assert f"def {func}(" in fh.read(), (
                f"case {c.case_id}: {func} not in {path}")


def test_acceptance_results_pass_fail_or_named_skip():
    """With an injected runner (no subprocess): exit 0 -> PASS, 4 -> SKIP
    with the dependency named, else FAIL. A skip can never read as a
    pass."""
    codes = {c.test_node: (0 if c.case_id % 2 else 1)
             for c in ACCEPTANCE_MATRIX}
    codes[ACCEPTANCE_MATRIX[2].test_node] = 4
    results = run_acceptance(lambda ns: codes[ns[0]])
    assert results[1] == "PASS"
    assert results[2] == "FAIL"
    assert results[3].startswith("SKIP — dependency:")


# ---------------------------------------------------------------------------
# H45: measured gates; recommendations route G; nothing changes a gate.
# ---------------------------------------------------------------------------

def _obs(gate="gate2", n_pos=25, fn=5, n_neg=25, fp=2, regime="calm"):
    obs = []
    for i in range(n_pos):
        obs.append(GateObservation(gate, True, i >= fn, regime,
                                   "planted:world-a"))
    for i in range(n_neg):
        obs.append(GateObservation(gate, False, i < fp, regime,
                                   "counterfactual:allocator"))
    return obs


def test_gate_measurement_quotes_rates_only_at_the_floor():
    m = measure_gate("gate2", _obs())
    assert m.false_negative_rate == pytest.approx(0.2)
    assert m.false_positive_rate == pytest.approx(0.08)
    assert m.regime_dependence["calm"] == pytest.approx(0.2)
    under = measure_gate("gate2", _obs(n_pos=5, n_neg=5))
    assert under.false_negative_rate is None
    assert "unmeasured" in gate_receipt("2026-09-09", under).detail
    assert gate_receipt("2026-09-09", under).outcome == "SKIPPED"


def test_recommendation_is_a_G_finding_with_no_change_path():
    m = measure_gate("gate2", _obs())
    f = recommend("2026-09-09", m, "regime-conditional",
                  "measured FN concentrates in one regime")
    assert f.fix_class == "G"
    assert f.gap_class == "G11"
    assert "NONE here" in f.safe_change_envelope
    assert any("no floor is lowered" in d for d in f.do_not)
    assert any("generate trades" in d for d in f.do_not)


def test_unmeasured_gate_cannot_be_recommended_about():
    under = measure_gate("gate2", _obs(n_pos=5, n_neg=5))
    with pytest.raises(ValueError, match="unmeasured"):
        recommend("2026-09-09", under, "soft", "hunch")
    with pytest.raises(ValueError, match="not one of"):
        recommend("2026-09-09", measure_gate("gate2", _obs()),
                  "weakened", "x")


def test_gate_modes_are_the_ruled_seven():
    assert GATE_MODES == ("hard", "soft", "weighted", "hybrid",
                          "regime-conditional", "shadow", "removed")
