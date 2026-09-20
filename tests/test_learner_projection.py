"""C3 (charter build order, 2026-09-19; B-053): the learner report cards
fold the H32 receipts - newest heavy day per learner, last receipt per
question in ledger order, SKIPPED and absent are UNMEASURED never fine,
the word is the estate's lesson_word, and the contract's binary
`learners` rows come from the same fold (all five measured or nothing)."""

import json
import os

from adaptive_apex.reporting import learner_projection as lp
from adaptive_apex.reporting import l_emitter as e


def _r(group, q, outcome, run_on, detail="d", note="n", label="Attention index"):
    return {"run_on": run_on, "checker": "DOUBLE_LOOP", "component_no": 8,
            "component_label": label, "question_id": f"H32.{group}.{q}",
            "outcome": outcome, "seed": None, "inputs_note": note,
            "detail": detail, "finding_id": None}


def _card(obj, key):
    return [c for c in obj["cards"] if c["key"] == key][0]


def test_newest_heavy_day_only_and_last_receipt_wins_in_ledger_order():
    rows = [_r("fabric", "improving", "RED", "2026-09-06"),        # older RED
            _r("fabric", "improving", "GREEN", "2026-09-13"),
            _r("fabric", "improving", "AMBER", "2026-09-13",
               note="manual H32 measurement")]                    # same day, later
    obj = lp.fold(rows)
    c = _card(obj, "fabric")
    assert c["day"] == "2026-09-13" and obj["day"] == "2026-09-13"
    assert c["answers"]["improving"]["st"] == "watch"
    assert c["answers"]["improving"]["manual"] is True
    assert c["word"] == "watch"


def test_skipped_and_absent_are_unmeasured_and_distinguishable():
    rows = [_r("tester", "disciplined", "GREEN", "2026-09-13"),
            _r("tester", "improving", "SKIPPED", "2026-09-13",
               detail="UNMEASURED - waiting on: matured verdicts")]
    c = _card(lp.fold(rows), "tester")
    assert c["answers"]["improving"]["st"] == "unmeasured"
    assert "waiting on" in c["answers"]["improving"]["detail"]
    assert c["answers"]["not_frozen"]["st"] == "unmeasured"
    assert "does not name" in c["answers"]["not_frozen"]["detail"]
    assert c["measured"] == 1 and c["unmeasured"] == 4
    assert c["word"] == "fine"          # the estate's fold over what was measured


def test_stage_receipts_never_answer_and_never_date_a_card():
    rows = [_r("creation", "forgets_correctly", "RED", "2026-09-13"),
            _r("creation", "stage3_filling", "GREEN", "2026-09-19")]
    c = _card(lp.fold(rows), "creation")
    assert c["day"] == "2026-09-13" and c["word"] == "failing"
    assert set(c["answers"]) == set(lp.QUESTIONS)


def test_uncovered_spec_learners_are_listed_by_name_never_as_cards():
    obj = lp.fold([])
    names = {u["name"] for u in obj["unmeasured_learners"]}
    assert "edge map regime weights" in names and "goal contract versions" in names
    assert "tester channel authority" not in names
    # 2026-09-20 (F4): one card per GROUP, never a literal count - the allocator joined the groups
    assert len(obj["cards"]) == len(lp.GROUPS) and all(c["word"] == "not graded" for c in obj["cards"])
    assert obj["questions"] == list(e._lq())      # CR-015 order, one source


def test_binary_rows_only_when_all_five_measured_and_one_iff_fine():
    day = "2026-09-13"
    full = [_r("fabric", q, o, day) for q, o in zip(
        lp.QUESTIONS, ("GREEN", "AMBER", "GREEN", "RED", "GREEN"))]
    partial = [_r("tester", "disciplined", "GREEN", day)]
    obj = lp.fold(full + partial)
    rows = lp.binary(obj)
    assert rows == [["the fabric's learners", [1, 0, 1, 0, 1]]]
    assert lp.binary(None) == [] and lp.binary({"cards": []}) == []


def test_absent_ledger_is_a_stated_absence_and_the_emitter_declares_the_key(tmp_path):
    obj = lp.project(str(tmp_path))
    assert obj["cards"] == [] and "absent" in obj["note"]
    assert len(obj["unmeasured_learners"]) == 9
    assert "learnerCards" in e.SLICE
    assert e.SECTION_SOURCES["learnerCards"] == ["data/health/harness_ledger.jsonl"]
    assert e.SECTION_SOURCES["learners"] == []     # derived, declares no store of its own
    src = open(os.path.join("adaptive_apex", "reporting", "l_emitter.py"),
               encoding="utf-8").read()
    assert "analyze_creation_learning" not in src   # no live analyzer in the emit path


def test_live_ledger_folds_without_inventing_a_grade():
    obj = lp.project(".")
    for c in obj["cards"]:
        for q, a in c["answers"].items():
            assert a["st"] in ("fine", "watch", "failing", "unmeasured")
            if a["st"] == "unmeasured":
                assert a["detail"]
    assert json.dumps(obj)     # serialisable as emitted
