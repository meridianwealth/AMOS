"""I34 HC-ROW-INTEGRITY — every row parses, a store recorded as never
repeating does not repeat, and no date is after the run day. Planted both
ways on a temporary root.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health import row_integrity as ri

REPO = Path(__file__).resolve().parents[1]
DAY = "2026-10-02"


def _rows(n, start=0):
    return [{"telemetry_id": f"T1|S-{i}|2026-09-{1 + i % 28:02d}",
             "date": f"2026-09-{1 + i % 28:02d}", "value": i}
            for i in range(start, start + n)]


def _write(root: Path, rel: str, rows, tail: str = "") -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows) + tail,
                 encoding="utf-8")
    return p


def _ask(root: Path, **kw):
    out = ri.row_integrity_receipts(DAY, str(root), **kw)
    return {r.question_id: r for r in out}


def test_a_clean_estate_reads_green_and_says_what_it_read(tmp_path):
    _write(tmp_path, "data/forward/telemetry.jsonl", _rows(40))
    got = _ask(tmp_path)
    assert [r.outcome for r in got.values()] == ["GREEN"] * 3
    assert "1 stores, 40 rows" in got["HC.row.parse"].detail
    assert "40 dated fields read" in got["HC.row.future"].detail


def test_a_torn_final_row_is_named_with_its_store_and_line(tmp_path):
    _write(tmp_path, "data/forward/telemetry.jsonl", _rows(40),
           tail='{"telemetry_id": "T1|S-99|2026-09')
    r = _ask(tmp_path)["HC.row.parse"]
    assert r.outcome == "AMBER"
    assert "data/forward/telemetry.jsonl: 1 unparsable row(s), line 41" in r.detail
    assert "stops part-way with no line ending" in r.detail


def test_a_bad_row_in_the_middle_is_named_and_is_not_called_a_torn_tail(tmp_path):
    p = _write(tmp_path, "data/tester/state.jsonl", _rows(10))
    p.write_text(p.read_text(encoding="utf-8") + "not json\n"
                 + json.dumps({"date": "2026-09-01"}) + "\n", encoding="utf-8")
    r = _ask(tmp_path)["HC.row.parse"]
    assert r.outcome == "AMBER" and "line 11" in r.detail
    assert "stops part-way" not in r.detail


def test_a_store_recorded_repeat_free_that_repeats_is_named(tmp_path):
    rows = _rows(40)
    _write(tmp_path, "data/forward/telemetry.jsonl", rows)
    assert _ask(tmp_path)["HC.row.repeat"].outcome == "GREEN"     # recorded
    _write(tmp_path, "data/forward/telemetry.jsonl", rows + rows[-5:] * 2)
    r = _ask(tmp_path)["HC.row.repeat"]
    assert r.outcome == "AMBER"
    assert "data/forward/telemetry.jsonl: 10 repeated row(s)" in r.detail
    assert f"recorded repeat-free on {DAY} at 40 rows" in r.detail
    assert "`telemetry_id` repeats on 10 row(s)" in r.detail


def test_a_fault_does_not_teach_the_check_that_it_is_normal(tmp_path):
    rows = _rows(40)
    _write(tmp_path, "data/forward/telemetry.jsonl", rows)
    _ask(tmp_path)
    state = tmp_path / "data" / "health" / ri.STATE_BASENAME
    before = state.read_text(encoding="utf-8")
    _write(tmp_path, "data/forward/telemetry.jsonl", rows + rows[-5:])
    assert _ask(tmp_path)["HC.row.repeat"].outcome == "AMBER"
    assert state.read_text(encoding="utf-8") == before
    assert _ask(tmp_path)["HC.row.repeat"].outcome == "AMBER"     # and stays


def test_an_id_that_was_unique_and_repeats_with_different_content_is_named(tmp_path):
    rows = _rows(40)
    _write(tmp_path, "data/forward/telemetry.jsonl", rows)
    _ask(tmp_path)
    again = dict(rows[3], value=999)             # same id, a different line
    _write(tmp_path, "data/forward/telemetry.jsonl", rows + [again])
    r = _ask(tmp_path)["HC.row.repeat"]
    assert r.outcome == "AMBER" and "`telemetry_id` repeats on 1 row(s)" in r.detail
    assert "repeated row(s)" not in r.detail      # no whole line repeated


def test_a_store_that_repeats_at_first_sight_is_counted_not_alarmed(tmp_path):
    snap = [{"strategy_id": "S-1", "equity": 1.0, "held": False}] * 50
    _write(tmp_path, "data/tester/t1_state.jsonl", snap)
    r = _ask(tmp_path)["HC.row.repeat"]
    assert r.outcome == "GREEN" and "1 repeat by construction" in r.detail
    _write(tmp_path, "data/tester/t1_state.jsonl", snap * 2)
    assert _ask(tmp_path)["HC.row.repeat"].outcome == "GREEN"


def test_a_short_store_is_not_judged_and_is_counted_so(tmp_path):
    _write(tmp_path, "data/runs/runs.jsonl", _rows(5) + _rows(5))
    r = _ask(tmp_path)["HC.row.repeat"]
    assert r.outcome == "GREEN" and "1 are under 30 rows" in r.detail
    assert not (tmp_path / "data" / "health" / ri.STATE_BASENAME).exists()


def test_a_date_after_the_run_day_is_named_and_the_run_day_itself_is_not(tmp_path):
    rows = _rows(40) + [{"telemetry_id": "x", "date": DAY}]
    _write(tmp_path, "data/forward/telemetry.jsonl", rows)
    assert _ask(tmp_path)["HC.row.future"].outcome == "GREEN"
    _write(tmp_path, "data/forward/telemetry.jsonl",
           rows + [{"telemetry_id": "y", "date": "2026-10-04"},
                   {"telemetry_id": "z", "last_date": "2026-10-03T00:00:00"}])
    r = _ask(tmp_path)["HC.row.future"]
    assert r.outcome == "AMBER"
    assert "1 row(s) with `date` after 2026-10-02" in r.detail
    assert "1 row(s) with `last_date` after 2026-10-02" in r.detail


def test_a_field_exempted_by_name_may_hold_a_later_date(tmp_path, monkeypatch):
    _write(tmp_path, "data/forward/telemetry.jsonl",
           _rows(40) + [{"telemetry_id": "y", "expires_on": "2027-01-01"}])
    assert _ask(tmp_path)["HC.row.future"].outcome == "AMBER"
    monkeypatch.setattr(ri, "FUTURE_EXEMPT", ("expires_on",))
    assert _ask(tmp_path)["HC.row.future"].outcome == "GREEN"


def test_read_only_records_nothing(tmp_path):
    _write(tmp_path, "data/forward/telemetry.jsonl", _rows(40))
    assert _ask(tmp_path, read_only=True)["HC.row.repeat"].outcome == "GREEN"
    assert not (tmp_path / "data" / "health" / ri.STATE_BASENAME).exists()


def test_the_store_list_is_derived_and_skips_what_no_loop_fills(tmp_path):
    _write(tmp_path, "data/forward/telemetry.jsonl", _rows(3))
    _write(tmp_path, "data/cache/AAA.jsonl", [], tail="not json")
    _write(tmp_path, "data/newloop/fresh_store.jsonl", _rows(3))
    assert ri.row_stores(str(tmp_path)) == [
        "data/forward/telemetry.jsonl", "data/newloop/fresh_store.jsonl"]
    assert _ask(tmp_path)["HC.row.parse"].outcome == "GREEN"


def test_no_store_at_all_is_unmeasured_not_green(tmp_path):
    got = _ask(tmp_path)
    assert {r.outcome for r in got.values()} == {"SKIPPED"}


def test_the_live_code_exempts_no_field_without_a_reason():
    assert ri.FUTURE_EXEMPT == ()


def test_the_nightly_asks_the_three_questions():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "row_integrity_receipts"]
    assert len(calls) == 1
