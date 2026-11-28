"""F193 / CL-781 (I57 HC-LENS-RECORD) — the break-test lens's two rates are
read every night beside their ratified thresholds, and a §25-inadmissible row
is refused at write time and never counted.

Every store here is PLANTED in tmp_path; the one live read is the pin that the
thresholds come from the ratified file.
"""
import json
from pathlib import Path

import pytest

from adaptive_apex.health import lens_record as LR
from adaptive_apex.research import breaktest_record as BR

REPO = Path(__file__).resolve().parents[1]
LIMITS = (0.06, 0.20)


def _write(path: Path, rows) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _test_rows(tid: str, seq: int, *, skip: int = 0, caught=(), claim_type="BUILD"):
    items = list(BR.prescribed_items(claim_type))
    rows = [{"kind": BR.PRESCRIBED, "test_id": tid, "claim": "x" * 30,
             "claim_type": claim_type, "items": items, "seq": seq},
            {"kind": BR.PERFORMED, "test_id": tid, "items": items[skip:], "seq": seq + 1}]
    for i, c in enumerate(caught):
        rows.append({"kind": BR.CAUGHT, "test_id": tid, "caught_by": c, "seq": seq + 2 + i})
    return rows


# ---------------------------------------------------------------- RED plants
def test_the_nightly_asks_the_lens_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert 'lens_receipt(\n        run_on, ".", shadow="HC.governance.lens_record" in in_shadow)' in src


def test_a_performed_row_above_its_prescription_is_named_and_never_counted():
    """CL-781's plant: §25's order, applied when the store is READ. A
    PERFORMED written before its own prescription is a prediction registered
    after the run; it was counted on the unchanged code."""
    items = list(BR.prescribed_items("BUILD"))
    rows = [{"kind": BR.PERFORMED, "test_id": "T", "items": [], "seq": 1},
            {"kind": BR.PRESCRIBED, "test_id": "T", "claim": "x" * 30,
             "claim_type": "BUILD", "items": items, "seq": 2}]
    r = BR.rates(rows)
    assert r.tests == 0 and r.prescribed_items == 0
    assert r.inadmissible == ("seq 1 performed T",)
    assert "NOT COUNTED" in r.summary()


def test_record_refuses_an_inadmissible_row_and_writes_nothing(tmp_path):
    store = tmp_path / "break_tests.jsonl"
    with pytest.raises(BR.BreakTestRecordMisuse):
        BR.record(store, {"kind": BR.PERFORMED, "test_id": "T", "items": [], "seq": 1})
    assert not store.exists() or store.read_text(encoding="utf-8") == ""
    p = BR.prescribe("T", claim="the rate is a measurement, not a guess", claim_type="BUILD", seq=1)
    BR.record(store, p.row())
    with pytest.raises(BR.BreakTestRecordMisuse):
        BR.record(store, p.row())              # a second prescription
    BR.record(store, {"kind": BR.PERFORMED, "test_id": "T", "items": list(p.items), "seq": 2})
    assert len(store.read_text(encoding="utf-8").splitlines()) == 2


def test_both_rates_print_with_denominators_thresholds_and_the_lower_bound(tmp_path):
    store = tmp_path / "s.jsonl"
    rows = []
    for k in range(5):                       # 5 BUILD tests x 7 items = 35 prescribed
        rows += _test_rows(f"T{k}", 10 * k, skip=1 if k == 0 else 0)
    _write(store, rows)
    out, note, detail = LR.reading_for(str(tmp_path), store=str(store), limits=LIMITS)
    # skim 1/35 = 2.9% < 6%: the record says the fixed list is better
    assert out == "AMBER"
    assert "skim 2.9% is below 6%" in detail
    assert "(1 skipped of 35 prescribed, 5 tests)" in detail
    assert "against 20%" in detail and "LOWER BOUND" in detail
    assert "misclassification UNMEASURED (0 of 30 needed)" in detail


def test_misclassification_above_its_threshold_is_amber(tmp_path):
    store = tmp_path / "s.jsonl"
    rows = []
    for k in range(10):                      # 30 faults found; 9 outside the prescription
        caught = ["vary the world size"] * 2 + ["an item nobody prescribed" if k < 9
                                                else "vary the world size"]
        rows += _test_rows(f"T{k}", 10 * k, skip=1, caught=caught)
    _write(store, rows)
    out, _n, detail = LR.reading_for(str(tmp_path), store=str(store), limits=LIMITS)
    assert out == "AMBER" and "misclassification 30.0% is above 20%" in detail


# ---------------------------------------------------------------- GREEN twins
def test_rates_inside_both_bounds_read_green(tmp_path):
    store = tmp_path / "s.jsonl"
    rows = []
    for k in range(10):                      # 70 prescribed, 10 skipped = 14.3%
        rows += _test_rows(f"T{k}", 10 * k, skip=1,
                           caught=["vary the world size"] * 3)
    _write(store, rows)
    out, _n, detail = LR.reading_for(str(tmp_path), store=str(store), limits=LIMITS)
    assert out == "GREEN", detail
    assert "skim 14.3%" in detail and "misclassification 0.0%" in detail


def test_an_ordered_store_has_nothing_inadmissible():
    rows = _test_rows("T", 1, caught=["vary the world size"])
    assert BR.admissible(rows) == (rows, ())


def test_below_both_floors_is_unmeasured_never_a_number(tmp_path):
    store = tmp_path / "s.jsonl"
    _write(store, _test_rows("T", 1))
    out, _n, detail = LR.reading_for(str(tmp_path), store=str(store), limits=LIMITS)
    assert out == "SKIPPED" and detail.startswith("UNMEASURED")
    assert "skim UNMEASURED (7 of 30 needed)" in detail


def test_a_missing_store_is_unmeasured(tmp_path):
    out, _n, detail = LR.reading_for(str(tmp_path), store=str(tmp_path / "none.jsonl"),
                                     limits=LIMITS)
    assert out == "SKIPPED" and "does not exist" in detail


def test_shadow_caps_amber_and_says_what_it_would_have_read(tmp_path):
    store = tmp_path / "data" / "research" / "break_tests.jsonl"
    store.parent.mkdir(parents=True)
    _write(store, [{"kind": BR.CAUGHT, "test_id": "X", "caught_by": "a", "seq": 1}])
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "delegation_interval.yaml").write_text(
        "break_test_lens:\n  skim_threshold: 0.06\n  misclass_threshold: 0.20\n", encoding="utf-8")
    loud = LR.lens_receipt("2026-11-19", str(tmp_path))
    quiet = LR.lens_receipt("2026-11-19", str(tmp_path), shadow=True)
    assert loud.outcome == "AMBER" and "NOT counted" in loud.detail
    assert quiet.outcome == "SKIPPED" and quiet.detail.startswith("SHADOW")


def test_unreadable_thresholds_are_an_error_never_a_default(tmp_path):
    r = LR.lens_receipt("2026-11-19", str(tmp_path))
    assert r.outcome == "ERROR"


# ------------------------------------------------- pins against the owners
def test_the_thresholds_are_the_ratified_files():
    assert LR.thresholds(str(REPO)) == (0.06, 0.20)


def test_the_store_is_named_once():
    assert BR.STORE_REL.replace("\\", "/") == "data/research/break_tests.jsonl"
