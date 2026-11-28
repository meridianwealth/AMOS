"""R-HC-VIS fixes 1 + 2 (2026-09-17): the assurance words grade the
RUN's mechanical receipts, and those receipts become findings and work
orders — RED at once, AMBER on persistence, one condition one order,
CAPABILITY on its own path, same-day re-run idempotent.

Break-test axes from the R-record: lie (a planted RED must read
'failing'; a transient AMBER must NOT cut an order), die (no receipts =>
'not graded' AND the page says nothing ran), drift (re-run adds nothing).
"""

from __future__ import annotations

import json
import os

from adaptive_apex.health.full_assurance import (
    REPORT_BASENAME, REPORT_PAGE_BASENAME, run_full_assurance)
from adaptive_apex.health.ledger import CheckReceipt, HarnessLedger
from adaptive_apex.health.receipt_findings import (
    AMBER_PERSISTENCE_DAYS, defect_key, finding_id_for, mechanical_findings)


def _estate(tmp_path):
    """F241 / CL-900: the estate these runs read is the test's OWN, and empty.
    They passed `root="."`, so a tree whose `data/` is joined onto the live
    stores (every close's linked tree) handed the run the live proposals record
    and the live T2 status; since 52cb439c both report under CORRECT, and
    "no receipts" read `fine`. The health root stays `tmp_path`, as before."""
    d = tmp_path / "_estate"
    d.mkdir(exist_ok=True)
    return str(d)


def _r(checker, outcome, qid="Q34.C1", no=34, label="T0 parity runner",
       run_on="2026-09-17", detail="4/43 parity rows not PARITY_OK"):
    return CheckReceipt(run_on=run_on, checker=checker, component_no=no,
                        component_label=label, question_id=qid,
                        outcome=outcome, seed=None, inputs_note="planted",
                        detail=detail)


# ---------------------------------------------------------------------------
# The adapter.
# ---------------------------------------------------------------------------

def test_a_red_files_at_once_with_the_defect_keyed_id():
    found, tally = mechanical_findings([_r("CORRECT", "RED")], [])
    assert tally["red_filed"] == 1 and len(found) == 1
    f = found[0]
    assert f.finding_id == "F-MECH-CORRECT-Q34.C1"
    assert f.lens == "CORRECT" and f.fix_class == "C"
    assert f.component_no == 34 and f.loop == "TESTING LOOP"
    assert "runbook 11" in f.likely_cause
    assert f.locator is None        # honest: BLOCKED for the agent, order OPEN


def test_a_transient_amber_is_withheld_and_a_persistent_one_files():
    amber = _r("PRODUCTIVE", "AMBER", qid="Q14.P1", no=14,
               label="Condition stamps",
               detail="c14.targeting_rows: 64 outside 3-sigma [36, 59]")
    found, tally = mechanical_findings([amber], [])
    assert found == [] and tally["amber_withheld"] == 1
    # Two earlier nights of the same station => three distinct days.
    history = [_r("PRODUCTIVE", "AMBER", qid="Q14.P1", no=14,
                  run_on=d, detail="c14.targeting_rows: 60 outside 3-sigma")
               for d in ("2026-09-15", "2026-09-16")]
    found, tally = mechanical_findings([amber], history)
    assert tally["amber_filed"] == 1 and len(found) == 1
    assert found[0].fix_class == "R"
    assert found[0].run_on == "2026-09-15"          # first day of the condition
    assert len(found[0].evidence) == AMBER_PERSISTENCE_DAYS + 1


def test_the_same_station_under_several_components_is_one_condition():
    tonight = [_r("PRODUCTIVE", "AMBER", qid=f"Q{n}.P1", no=n,
                  detail="c%02d.telemetry_rows: 3430 outside 3-sigma" % n)
               for n in (37, 38, 40, 42)]
    history = [_r("PRODUCTIVE", "AMBER", qid="Q37.P1", no=37, run_on=d,
                  detail="c37.telemetry_rows: 3000 outside 3-sigma")
               for d in ("2026-09-15", "2026-09-16")]
    assert len({defect_key(r) for r in tonight}) == 1
    found, tally = mechanical_findings(tonight, history)
    assert tally["conditions"] == 1 and len(found) == 1
    assert found[0].question_ids == ["Q37.P1", "Q38.P1", "Q40.P1", "Q42.P1"]
    assert found[0].component_no == 37
    assert "same condition under 4 components" in found[0].symptom


def test_capability_receipts_never_enter_this_path():
    found, tally = mechanical_findings(
        [_r("CAPABILITY", "RED", qid="CAP.G8", no=50, label="Harness itself")],
        [])
    assert found == [] and tally["conditions"] == 0


def test_green_and_skipped_file_nothing():
    found, _ = mechanical_findings([_r("CORRECT", "GREEN"),
                                    _r("ALIVE", "SKIPPED")], [])
    assert found == []


# ---------------------------------------------------------------------------
# The assurance run: words graded from the night's receipts; the inlet
# cuts one order per condition; re-runs add nothing.
# ---------------------------------------------------------------------------

def _earn_red(health_root, suite="correct.mutation_drill"):
    """I26 HC-AUTHORITY (2026-10-03): a RED files at once only from a suite
    that holds RED_TRIGGER. These two tests assert the RED-at-once path, so
    their temp estate carries a suite that has earned it — the claim is
    unchanged; the fixture names the authority it always assumed."""
    from adaptive_apex.health.authority import MIN_RUNS_FOR_RED, AuthorityLadder
    ladder = AuthorityLadder(root=str(health_root))
    rec = ladder.suite(suite)
    rec.mutation_recall = 1.0
    for i in range(MIN_RUNS_FOR_RED):
        rec.record_run(False, "2026-01-01")
    rec.step_at_boundary()
    ladder.persist()


def test_words_grade_the_nights_receipts_and_the_page_says_so(tmp_path):
    _earn_red(tmp_path)
    night = [_r("CORRECT", "RED"), _r("ALIVE", "GREEN", qid="Q26.A1", no=26,
                                      label="Spawn (single-first)"),
             _r("PRODUCTIVE", "AMBER", qid="Q14.P1", no=14,
                detail="c14.targeting_rows: 64 outside 3-sigma")]
    report = run_full_assurance("2026-09-17", root=_estate(tmp_path),
                                health_root=str(tmp_path),
                                night_receipts=night)
    words = report["checker_words"]
    assert words["CORRECT"] == "failing"
    assert words["ALIVE"] == "fine"
    assert words["PRODUCTIVE"] == "watch"
    assert words["HARMONY"] == "not graded"      # nothing ran for it
    assert report["mechanical_receipts"] == 3
    assert report["receipts_graded"] == 3 + report["receipts"]
    with open(os.path.join(str(tmp_path), REPORT_PAGE_BASENAME),
              encoding="utf-8") as fh:
        page = fh.read()
    assert "GRADED FROM: 3 mechanical receipt(s) passed in" in page
    assert "MECHANICAL FINDINGS: 2 condition(s)" in page
    assert "RED/ERROR filed 1" in page and "AMBER withheld" in page
    # The night's receipts are NOT appended by the assurance run (the
    # nightly appends them); only the run's own receipts are.
    rows = HarnessLedger(root=str(tmp_path)).receipts()
    assert not any(r.question_id == "Q34.C1" for r in rows)


def test_no_receipts_reads_not_graded_and_says_nothing_ran(tmp_path):
    report = run_full_assurance("2026-09-17", root=_estate(tmp_path),
                                health_root=str(tmp_path))
    assert report["checker_words"]["CORRECT"] == "not graded"
    assert report["mechanical_receipts"] == 0
    with open(os.path.join(str(tmp_path), REPORT_PAGE_BASENAME),
              encoding="utf-8") as fh:
        page = fh.read()
    assert "NOTHING RAN for it" in page


def test_standalone_run_reads_the_ledger_for_that_day_only(tmp_path):
    ledger = HarnessLedger(root=str(tmp_path))
    ledger.append(_r("CORRECT", "RED", run_on="2026-09-05"))   # history
    ledger.append(_r("CORRECT", "GREEN", run_on="2026-09-17"))
    report = run_full_assurance("2026-09-17", root=_estate(tmp_path),
                                health_root=str(tmp_path))
    # The old RED must not floor today's word (the crew page's defect).
    assert report["checker_words"]["CORRECT"] == "fine"
    assert report["mechanical_receipts"] == 1
    assert "read back from the harness ledger" in report["words_basis"]


def test_a_standing_red_cuts_one_order_and_a_rerun_adds_nothing(tmp_path):
    _earn_red(tmp_path)
    night = [_r("CORRECT", "RED")]
    first = run_full_assurance("2026-09-17", root=_estate(tmp_path),
                               health_root=str(tmp_path),
                               night_receipts=night)
    fid = finding_id_for(night[0])
    with open(os.path.join(str(tmp_path), "findings.jsonl"),
              encoding="utf-8") as fh:
        findings = [json.loads(l) for l in fh if l.strip()]
    mech = [f for f in findings if f["finding_id"] == fid]
    assert len(mech) == 1 and mech[0]["lens"] == "CORRECT"
    with open(os.path.join(str(tmp_path), "work_orders.jsonl"),
              encoding="utf-8") as fh:
        orders = [json.loads(l) for l in fh if l.strip()]
    owned = [o for o in orders if fid in o["finding_ids"]]
    assert len(owned) == 1 and owned[0]["lenses"] == ["CORRECT"]
    assert owned[0]["status"] == "OPEN"
    n_orders = len(orders)
    # Next night, same RED: nothing new.
    again = run_full_assurance("2026-09-18", root=_estate(tmp_path),
                               health_root=str(tmp_path),
                               night_receipts=[_r("CORRECT", "RED",
                                                  run_on="2026-09-18")])
    assert again["v9_surfaces"]["mechanical_findings"]["red_filed"] == 1
    with open(os.path.join(str(tmp_path), "findings.jsonl"),
              encoding="utf-8") as fh:
        assert sum(1 for l in fh if fid in l) == 1
    with open(os.path.join(str(tmp_path), "work_orders.jsonl"),
              encoding="utf-8") as fh:
        later = [json.loads(l) for l in fh if l.strip()]
    assert len([o for o in later if fid in o["finding_ids"]]) == 1
    # The CAPABILITY inlet keeps working beside it (its own findings).
    assert first["v9_surfaces"]["findings_persisted_new"] > 1
    assert len(later) >= n_orders


# ---------------------------------------------------------------------------
# Item 14 part 1b (build order line 10, 2026-09-18): SKIPPED must be able
# to file, and a SILENT lens files. The single-night pin above stands.
# ---------------------------------------------------------------------------

def test_a_skipped_question_files_on_persistence_and_not_before():
    from adaptive_apex.health.receipt_findings import SKIP_PERSISTENCE_DAYS
    hist = [_r("PRODUCTIVE", "SKIPPED", qid="SYS.P7", run_on=d)
            for d in ("2026-09-15", "2026-09-16")]
    tonight = [_r("PRODUCTIVE", "SKIPPED", qid="SYS.P7", run_on="2026-09-17")]
    found, tally = mechanical_findings(tonight, hist[:1])
    assert found == [] and tally["skipped_withheld"] == 1
    found, tally = mechanical_findings(tonight, hist)
    assert tally["skipped_filed"] == 1 and len(found) == 1
    f = found[0]
    assert f.finding_id == "F-MECH-PRODUCTIVE-SYS.P7" and f.fix_class == "D"
    assert "SKIPPED on 3 run day(s)" in f.likely_cause
    assert SKIP_PERSISTENCE_DAYS == AMBER_PERSISTENCE_DAYS


def test_a_silent_lens_files_once_and_a_live_lens_does_not():
    hist = []
    for d in ("2026-09-12", "2026-09-13"):
        hist.append(_r("DOUBLE_LOOP", "GREEN", qid="H32.x", run_on=d))
        hist.append(_r("CORRECT", "GREEN", run_on=d))
    for d in ("2026-09-14", "2026-09-15", "2026-09-16"):
        hist.append(_r("CORRECT", "GREEN", run_on=d))
    tonight = [_r("CORRECT", "GREEN", run_on="2026-09-17")]
    found, tally = mechanical_findings(tonight, hist)
    silent = [f for f in found if f.finding_id.endswith("lens.silent")]
    assert tally["silent_filed"] == 1 and len(silent) == 1
    assert silent[0].lens == "DOUBLE_LOOP" and silent[0].component_no == 50
    assert "last receipt 2026-09-13" in silent[0].symptom
    # the same night again: the same id, nothing new
    again, _ = mechanical_findings(tonight, hist)
    assert [f.finding_id for f in again] == [f.finding_id for f in found]
    # a lens that wrote tonight is not silent, whatever it wrote
    tonight2 = tonight + [_r("DOUBLE_LOOP", "SKIPPED", qid="H32.x", run_on="2026-09-17")]
    found2, tally2 = mechanical_findings(tonight2, hist)
    assert tally2["silent_filed"] == 0


def test_capability_is_never_a_silent_lens():
    hist = [_r("CAPABILITY", "GREEN", run_on=d) for d in ("2026-09-10",)]
    hist += [_r("CORRECT", "GREEN", run_on=d) for d in ("2026-09-14", "2026-09-15", "2026-09-16")]
    found, tally = mechanical_findings([_r("CORRECT", "GREEN", run_on="2026-09-17")], hist)
    assert tally["silent_filed"] == 0
