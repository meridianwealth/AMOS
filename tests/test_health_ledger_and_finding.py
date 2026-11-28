"""Build step 1 DoD: a synthetic check writes a receipt; a synthetic finding
writes a finding row (locator pending until step 2's graphs exist)."""

import pytest

from adaptive_apex.health import CHECKERS
from adaptive_apex.health.ledger import (
    CheckReceipt, HarnessLedger, LedgerMisuse, component_score)
from adaptive_apex.health.finding import (
    Finding, FindingMalformed, FindingStore, Locator, REQUIRED_VERIFICATION)


def _receipt(**over):
    base = dict(run_on="2026-09-04", checker="GROUNDED", component_no=17,
                component_label="Data gate", question_id="Q17.G1",
                outcome="GREEN", seed=None,
                inputs_note="data/prospecting/screen_buckets.json sha=abc",
                detail="all cited records exist")
    base.update(over)
    return CheckReceipt(**base)


def _finding(**over):
    base = dict(finding_id="F-2026-09-04-0001", run_on="2026-09-04",
                seed=17, component_no=17, component_label="Data gate",
                loop="CREATION LOOP", lens="GROUNDED",
                symptom="output cites a record that does not exist",
                question_ids=["Q50.G1"],
                evidence=["ledger line 41 sha=deadbeef"],
                likely_cause="fabricated or stale projection (runbook 10)",
                fix_class="C",
                safe_change_envelope="emitter only; not the record store",
                verification_required=sorted(REQUIRED_VERIFICATION),
                do_not=["do not widen the register pattern"])
    base.update(over)
    return Finding(**base)


def test_dod_synthetic_check_writes_a_receipt(tmp_path):
    led = HarnessLedger(root=str(tmp_path))
    led.append(_receipt())
    got = led.receipts()
    assert len(got) == 1 and got[0].outcome == "GREEN"
    assert got[0].component_no == 17


def test_ledger_is_append_only_in_shape(tmp_path):
    led = HarnessLedger(root=str(tmp_path))
    led.append(_receipt())
    led.append(_receipt(outcome="RED", detail="planted break"))
    assert [r.outcome for r in led.receipts()] == ["GREEN", "RED"]


def test_receipt_refuses_unattributable_checker():
    with pytest.raises(LedgerMisuse):
        _receipt(checker="VIBES")


def test_receipt_refuses_empty_inputs_note():
    with pytest.raises(LedgerMisuse):
        _receipt(inputs_note="")


def test_score_is_minimum_across_checkers_never_average():
    rs = [_receipt(checker="GROUNDED", outcome="GREEN"),
          _receipt(checker="ALIVE", outcome="GREEN"),
          _receipt(checker="CORRECT", outcome="RED")]
    s = component_score(rs, graded_checkers=("GROUNDED", "ALIVE", "CORRECT"))
    assert s["band"] == 0 and s["word"] == "failing"
    assert s["failing_checker"] == "CORRECT"


def test_unexamined_component_reads_not_graded_not_fine():
    s = component_score([], graded_checkers=CHECKERS)
    assert s["word"] == "not graded" and s["band"] == 0


def test_skipped_is_not_a_pass():
    rs = [_receipt(checker="GROUNDED", outcome="SKIPPED")]
    s = component_score(rs, graded_checkers=("GROUNDED",))
    assert s["word"] == "not graded"


def test_dod_synthetic_finding_writes_a_row_and_roundtrips(tmp_path):
    store = FindingStore(root=str(tmp_path))
    store.append(_finding())
    got = store.findings()
    assert len(got) == 1
    assert got[0].actionable is False  # locator pending until step 2


def test_finding_with_locator_roundtrips_and_is_actionable(tmp_path):
    loc = Locator(files=["adaptive_apex/prospecting/emission.py:emit"],
                  spec_node="checkers.grounded", rulings_in_force=["R-GOV-1"],
                  tests_that_pin_it=["tests/test_prospecting_universe_and_gate.py"],
                  tests_to_turn_green=["tests/test_health_grounded.py::test_x"],
                  dependents=["targeting_table"], lane="measurement",
                  at_commit="d580002")
    store = FindingStore(root=str(tmp_path))
    store.append(_finding(locator=loc))
    got = store.findings()
    assert got[0].actionable and got[0].locator.at_commit == "d580002"


def test_finding_refuses_partial_verification():
    with pytest.raises(FindingMalformed):
        _finding(verification_required=["failing test green"])


def test_finding_refuses_evidence_free_claims():
    with pytest.raises(FindingMalformed):
        _finding(evidence=[])


def test_locator_refuses_missing_lane_or_commit():
    with pytest.raises(FindingMalformed):
        Locator(files=["x.py"], spec_node="n", rulings_in_force=[],
                tests_that_pin_it=[], tests_to_turn_green=[],
                dependents=[], lane="whenever", at_commit="abc")
    with pytest.raises(FindingMalformed):
        Locator(files=["x.py"], spec_node="n", rulings_in_force=[],
                tests_that_pin_it=[], tests_to_turn_green=[],
                dependents=[], lane="measurement", at_commit="")
