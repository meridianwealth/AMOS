"""F231 / CL-881 (R-CL881-1, PROVISIONAL): the break-test lens record is WRITTEN at step 14,
PERFORMED is read from the note's artefacts, and only later finds count as misclassification.

Research: research/R-CL881-1-breaktest-lens-record-four-steps.md. Each plant is the fault as it
stood at HEAD before the build; each twin is the same path, healthy.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import lens_record as LR  # noqa: E402
from adaptive_apex.research import breaktest_record as BR  # noqa: E402
from tools import breaktest_register as REG  # noqa: E402

LIMITS = (0.06, 0.20)


def _write(path: Path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def _test(tid, seq, items, *, catches=(), found=None):
    rows = [{"kind": BR.PRESCRIBED, "test_id": tid, "claim": "a claim specific enough to be wrong",
             "claim_type": "BUILD", "items": list(items), "seq": seq},
            {"kind": BR.PERFORMED, "test_id": tid, "items": list(items), "seq": seq + 1}]
    for i, c in enumerate(catches):
        row = {"kind": BR.CAUGHT, "test_id": tid, "caught_by": c, "seq": seq + 2 + i}
        if found:
            row["found"] = found
        rows.append(row)
    return rows


ITEMS = BR.prescribed_items("BUILD")


# ---- in-test catches are never counted in the misclassification rate -------------------

def test_plant_in_test_catches_do_not_fill_the_misclassification_floor():
    """RED at HEAD: 30 catches the tests made themselves read 0.0% (GREEN by construction)."""
    rows = []
    for k in range(10):
        rows += _test(f"T{k}", 10 * k, ITEMS, catches=[ITEMS[0]] * 3, found=BR.FOUND_IN_TEST)
    r = BR.rates(rows)
    assert r.faults_found == 0 and r.misclassification_rate is None
    assert r.in_test_catches == 30


def test_twin_later_finds_are_counted_and_measured():
    rows = []
    for k in range(10):
        rows += _test(f"T{k}", 10 * k, ITEMS,
                      catches=[ITEMS[0], "an item outside", ITEMS[1]], found=BR.FOUND_LATER)
    r = BR.rates(rows)
    assert r.faults_found == 30 and r.misclassified == 10
    assert r.misclassification_rate == pytest.approx(1 / 3)
    assert r.unmarked_catches == 0


def test_unmarked_catches_are_still_counted_and_named():
    rows = _test("T", 1, ITEMS, catches=[ITEMS[0]])
    r = BR.rates(rows)
    assert r.faults_found == 1 and r.unmarked_catches == 1


# ---- PERFORMED is read from artefacts, never asserted ----------------------------------

NOTE = """# a note
### Break test F1#1
- attack the check's own claim :: `py -3.14 scripts/mc_x.py` printed RED on the plant
- include files I did not write :: adaptive_apex/x.py:120 read
- vary the world size :: NOT PERFORMED, one world exists
- try the obvious fix and show it is wrong :: I tried it and it was wrong
- run it where I did not write the tests :: 9b1fa9a4
### Next
- reproduce on the unchanged code first :: `git show HEAD~1:x`
"""


def test_plant_an_item_without_an_artefact_is_skipped():
    done = BR.performed_from_note(NOTE, "F1#1", ITEMS)
    assert "try the obvious fix and show it is wrong" not in done      # prose, no artefact
    assert "vary the world size" not in done                            # declared not performed
    assert "reproduce on the unchanged code first" not in done          # outside the section


def test_twin_items_with_an_artefact_are_performed():
    done = BR.performed_from_note(NOTE, "F1#1", ITEMS)
    assert set(done) == {"attack the check's own claim", "include files I did not write",
                         "run it where I did not write the tests"}


def test_a_note_without_the_section_is_refused():
    with pytest.raises(BR.BreakTestRecordMisuse):
        BR.performed_from_note("# nothing here\n", "F1#1", ITEMS)


# ---- the tool writes the record through the §25 door ------------------------------------

def test_round_trip_through_the_tool(tmp_path):
    store = tmp_path / "break_tests.jsonl"
    row = REG.prescribe(str(store), "F1", "BUILD", "the build survives its break test, specifically", "S", "2026-12-02")
    assert row["test_id"] == "F1#1" and row["items"] == list(ITEMS)
    perf, skipped = REG.perform(str(store), "F1#1", NOTE, "S", "2026-12-02")
    assert len(perf["items"]) == 3 and len(skipped) == len(ITEMS) - 3
    REG.caught(str(store), "F1#1", "an item outside", BR.FOUND_LATER, "CL-1", "S", "2026-12-02")
    r = BR.rates(BR._read(str(store)))
    assert r.skipped_items == len(ITEMS) - 3 and r.faults_found == 1 and r.misclassified == 1
    assert REG.prescribe(str(store), "F1", "DEFECT", "a second claim, specific enough", "S", "x")["test_id"] == "F1#2"


def test_perform_without_a_prescription_is_refused(tmp_path):
    with pytest.raises(BR.BreakTestRecordMisuse):
        REG.perform(str(tmp_path / "s.jsonl"), "F9#1", NOTE, "S", "2026-12-02")


def test_caught_with_an_unknown_found_is_refused(tmp_path):
    store = tmp_path / "s.jsonl"
    REG.prescribe(str(store), "F1", "BUILD", "the build survives its break test, specifically", "S", "d")
    with pytest.raises(BR.BreakTestRecordMisuse):
        REG.caught(str(store), "F1#1", "x", "sometime", None, "S", "d")


def test_status_line_names_a_cluster_with_no_test(tmp_path):
    assert "registered NO break test" in REG.status_line([], "F2")
    rows = _test("F2#1", 1, ITEMS)
    assert "registered 1 test(s), each performed" in REG.status_line(rows, "F2")


# ---- the nightly receipt says what it did not count -------------------------------------

def test_receipt_names_in_test_catches(tmp_path):
    store = tmp_path / "s.jsonl"
    _write(store, _test("T", 1, ITEMS, catches=[ITEMS[0]], found=BR.FOUND_IN_TEST))
    _out, _note, detail = LR.reading_for(str(tmp_path), store=str(store), limits=LIMITS)
    assert "1 catch(es) by the break test itself, NOT counted" in detail
