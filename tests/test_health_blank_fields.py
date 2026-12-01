"""I18 HC-BLANK-FIELD — a slot every row carries and none fills. The backlog
is recorded; what joins it is named. Planted both ways on a temporary root.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health import blank_fields as bf

REPO = Path(__file__).resolve().parents[1]


def _store(root: Path, rows, rel="data/trials/pool.jsonl"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _rows(n=40, **extra):
    return [dict({"trial_id": i, "family": "ma" if i % 2 else "bo",
                  "cluster_id": None}, **extra) for i in range(n)]


def _ask(root: Path, day="2026-10-02", **kw):
    return bf.blank_field_receipt(day, str(root), str(root / "health"), **kw)


def test_the_first_night_records_the_backlog_and_raises_nothing(tmp_path):
    _store(tmp_path, _rows())
    r, joined = _ask(tmp_path)
    assert r.outcome == "SKIPPED" and "recorded tonight" in r.detail
    assert "1 of 3 fields" in r.detail and joined == []
    state = json.loads((tmp_path / "health" / bf.STATE_BASENAME).read_text())
    assert state["blank"] == ["data/trials/pool.jsonl::cluster_id"]
    r, _ = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "GREEN" and "no slot has joined since 2026-10-02" in r.detail


def test_a_new_slot_that_arrives_blank_on_every_row_is_named(tmp_path):
    _store(tmp_path, _rows())
    _ask(tmp_path)
    _store(tmp_path, _rows() + _rows(40, liquidity_bucket=None))
    r, joined = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "AMBER"
    assert joined == ["data/trials/pool.jsonl::liquidity_bucket"]
    assert "data/trials/pool.jsonl: `liquidity_bucket`" in r.detail
    assert "cluster_id" not in r.detail             # recorded on the first night
    # ~~it stays named until it is filled or accepted by a recorded act~~
    # ~~assert _ask(tmp_path, day="2026-10-04")[0].outcome == "AMBER"~~
    # Dated correction, 2026-12-01 (F20 / CL-1018, session A8; research/
    # R-CL993-2-saturated-record-alarms-four-steps.md, gate BUILD R3): named the
    # night it joins, then COUNTED in the backlog (HC.blank_field read AMBER
    # 51 of 54 live nights under "stays named").
    r, _ = _ask(tmp_path, day="2026-10-04")
    assert r.outcome == "GREEN" and "backlog 1 slot(s)" in r.detail


def test_the_same_slot_filled_even_once_is_not_named(tmp_path):
    _store(tmp_path, _rows())
    _ask(tmp_path)
    rows = _rows(40, liquidity_bucket=None)
    rows[7]["liquidity_bucket"] = "thin"
    _store(tmp_path, _rows() + rows)
    assert _ask(tmp_path, day="2026-10-03")[0].outcome == "GREEN"


def test_under_the_floor_a_slot_is_not_judged(tmp_path):
    _store(tmp_path, _rows())
    _ask(tmp_path)
    _store(tmp_path, _rows() + _rows(29, liquidity_bucket=None))
    assert _ask(tmp_path, day="2026-10-03")[0].outcome == "GREEN"


def test_an_empty_string_is_blank_and_a_zero_or_false_is_a_value(tmp_path):
    _store(tmp_path, [{"a": "", "b": 0, "c": False, "d": None} for _ in range(40)])
    blank, n = bf.blank_fields(str(tmp_path))
    assert blank == ["data/trials/pool.jsonl::a", "data/trials/pool.jsonl::d"]
    assert n == 4


def test_a_field_inside_a_small_record_is_walked_and_a_keyed_table_is_not(tmp_path):
    table = {f"INST{i}": None for i in range(20)}
    _store(tmp_path, [{"dials": {"delay": None, "cost": 1.0}, "by_instrument": table}
                      for _ in range(40)])
    blank, _ = bf.blank_fields(str(tmp_path))
    assert blank == ["data/trials/pool.jsonl::dials.delay"]


def test_the_record_shrinks_when_a_slot_is_filled_and_never_grows(tmp_path):
    _store(tmp_path, _rows())
    _ask(tmp_path)
    filled = _rows()
    filled[0]["cluster_id"] = "c1"
    _store(tmp_path, filled)
    _ask(tmp_path, day="2026-10-03")
    state = json.loads((tmp_path / "health" / bf.STATE_BASENAME).read_text())
    assert state["blank"] == [] and state["recorded_on"] == "2026-10-02"
    _store(tmp_path, _rows())                         # blank again: now it is news
    assert _ask(tmp_path, day="2026-10-04")[0].outcome == "AMBER"


def test_in_shadow_it_measures_and_does_not_alarm_and_read_only_writes_nothing(tmp_path):
    _store(tmp_path, _rows())
    _ask(tmp_path, read_only=True)
    assert not (tmp_path / "health").exists()
    _ask(tmp_path)
    _store(tmp_path, _rows() + _rows(40, liquidity_bucket=None))
    r, joined = _ask(tmp_path, day="2026-10-03", shadow=True)
    assert joined and r.outcome == "SKIPPED" and r.detail.startswith("SHADOW")


def test_the_module_names_no_field():
    src = (REPO / "adaptive_apex" / "health" / "blank_fields.py").read_text(
        encoding="utf-8")
    code = "\n".join(
        ast.get_source_segment(src, n) or "" for n in ast.parse(src).body
        if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)))
    for word in ("regime_label", "cluster_id", "kc4_pool"):
        assert word not in code


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "blank_field_receipt"]
    assert len(calls) == 1
