"""I10 HC-OUTCOME, the repeat-failure half — a station whose return code is
non-zero cycle after cycle is named. Planted both ways on a temporary root.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.repeat_failure import (
    QUESTION_ID, RUN_FLOOR, repeat_failure_receipt)

REPO = Path(__file__).resolve().parents[1]


def _store(root: Path, rows, rel="data/tester/loop_progress.jsonl"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _cycle(t0=0, t1=0, tail=0):
    return {"cycle_on": "2026-10-02", "t0_rc": t0, "t1_rc": t1,
            "station_tails": {"t1_paper_run.py": {"rc": tail, "tail": "x"}}}


def test_a_healthy_progress_store_reads_green_and_says_what_it_read(tmp_path):
    _store(tmp_path, [_cycle() for _ in range(20)])
    r = repeat_failure_receipt("2026-10-02", str(tmp_path))
    assert r.outcome == "GREEN" and r.question_id == QUESTION_ID
    assert "3 return-code fields in 1 stores read" in r.detail


def test_a_station_failing_on_each_of_the_newest_cycles_is_named(tmp_path):
    _store(tmp_path, [_cycle() for _ in range(20)]
           + [_cycle(t1=1, tail=1) for _ in range(40)])
    r = repeat_failure_receipt("2026-10-02", str(tmp_path))
    assert r.outcome == "AMBER" and "2 station(s)" in r.detail
    assert ("data/tester/loop_progress.jsonl: `t1_rc` is non-zero on each of "
            "the newest 40 cycles (of 60 recorded)") in r.detail
    assert "`station_tails.t1_paper_run.py.rc`" in r.detail
    assert "`t0_rc`" not in r.detail


def test_two_bad_cycles_are_not_yet_a_run_and_three_are(tmp_path):
    base = [_cycle() for _ in range(10)]
    _store(tmp_path, base + [_cycle(t0=2)] * (RUN_FLOOR - 1))
    assert repeat_failure_receipt("2026-10-02", str(tmp_path)).outcome == "GREEN"
    _store(tmp_path, base + [_cycle(t0=2)] * RUN_FLOOR)
    assert repeat_failure_receipt("2026-10-02", str(tmp_path)).outcome == "AMBER"


def test_a_run_that_has_ended_is_history_and_is_not_raised(tmp_path):
    _store(tmp_path, [_cycle(t0=1)] * 11 + [_cycle()])
    assert repeat_failure_receipt("2026-10-02", str(tmp_path)).outcome == "GREEN"


def test_no_return_code_anywhere_is_unmeasured_not_green(tmp_path):
    _store(tmp_path, [{"cycle_on": "2026-10-02", "src": "x"}] * 5)
    r = repeat_failure_receipt("2026-10-02", str(tmp_path))
    assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail


def test_a_field_that_only_ends_in_rc_by_accident_of_its_value_is_not_a_code(tmp_path):
    _store(tmp_path, [{"src": "arc", "source_rc": True, "note_rc": "bad"}] * 5)
    assert repeat_failure_receipt("2026-10-02", str(tmp_path)).outcome == "SKIPPED"


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "repeat_failure_receipt"]
    assert len(calls) == 1
