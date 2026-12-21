"""F262 / CL-1400: L01's re-measurement must measure the WIRED loop.

`scripts/measure_pilot_trade_unit.py` is the re-measurement L01's Verified-by
cell names. Before this build a re-run measured the pre-wiring unit as
"today", split the pool by month only (the live loop counted from positions
from 2026-12-08, three weeks after the 2026-11-19 commit), and counted
continues of one of the two forms the pool carries.

Plants (RED before the build): the pool is split by each row's own count
basis; both continue forms are counted; each cell carries the loop's current
window and count. Twins (GREEN before and after): the pre-wiring figures stay
reproducible, field for field.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import scripts.measure_pilot_trade_unit as m


def _row(day, summary, sid="s1"):
    return json.dumps({"event": "RESOLVED", "date": day, "strategy_id": sid,
                       "result_summary": summary})


POOL_ROWS = [
    _row("2026-10-01", "pilot kill: 10 completed trades against a minimum of 30 - x"),
    _row("2026-10-01", "continue: 31 trades over 900 bars spanning 3 regimes"),
    _row("2026-10-02", "pilot continue: 32 trades over 900 bars spanning 3 regimes"),
    _row("2026-11-25", "kill: 20 completed trades against a minimum of 30 - x"
                       " || trades counted from return runs (approximation) || holdout b"),
    _row("2026-12-09", "kill: 27 completed trades against a minimum of 30 - x"
                       " || trades counted from positions (27 completed, 27 opened, 54 f",
         sid="s2"),
    _row("2026-12-10", "pilot continue: 30 trades over 600 bars spanning 3 regimes"
                       " || trades counted from positions (30 completed, 30 opened, 60 f",
         sid="s2"),
    _row("2026-12-11", "pilot continue: 31 trades over 600 bars spanning 3 regimes"
                       " || trades counted from positions (31 completed, 31 opened, 62 f",
         sid="s3"),
]


@pytest.fixture
def pool(tmp_path):
    p = tmp_path / "kc4_pool.jsonl"
    p.write_text("\n".join(POOL_ROWS) + "\n", encoding="utf-8")
    return p


# ---- plants -----------------------------------------------------------------

def test_pool_is_split_by_each_rows_own_count_basis(pool):
    out = m.measure_pool(pool)
    by = out["by_count_basis"]
    assert by["positions"]["kills_on_minimum"] == 1
    assert by["positions"]["continues"] == 2
    assert by["positions"]["first_date"] == "2026-12-09"
    assert by["positions"]["distinct_strategies"] == 2
    assert by["return runs"]["kills_on_minimum"] == 1
    assert by["unstated"]["kills_on_minimum"] == 1
    assert by["unstated"]["continues"] == 2


def test_both_continue_forms_are_counted(pool):
    out = m.measure_pool(pool)
    assert out["continues_both_forms"] == 4
    assert out["kill_share_both_forms"] == round(3 / 7, 4)


def test_a_date_after_the_commit_is_not_read_as_the_new_unit(pool):
    """2026-11-25 is after the 2026-11-19 commit but was counted from return
    runs: it must not land in the positions basis."""
    by = m.measure_pool(pool)["by_count_basis"]
    assert by["positions"]["kills_on_minimum"] == 1      # only the 12-09 row


def test_wired_window_counts_completed_trips_off_development_positions(monkeypatch):
    # a rule that holds 1 for two bars then 0 for two bars: one completed trip
    # per 4 bars from WARMUP on
    def fn(view, i, params, pos):
        return 1 if (i - m.rs.WARMUP) % 4 < 2 else 0
    monkeypatch.setitem(m.rs.SINGLE, "_plant", fn)
    n = m.rs.WARMUP + 4 * 200
    series = [(f"d{i}", 100.0 + i) for i in range(n)]
    dev_n = 4 * 150
    w = m.wired_window(series, "_plant", None, dev_n)
    assert w["dev_unit"]["round_trips_completed"] == 150
    assert w["need_bars"] == 120                     # ceil(30 / 0.25)
    assert w["completed"] == 30 and w["kill_wired"] is False
    assert w["stopped"] is None


def test_wired_window_stops_a_cell_with_no_completed_trip(monkeypatch):
    monkeypatch.setitem(m.rs.SINGLE, "_flat", lambda v, i, p, pos: 0)
    series = [(f"d{i}", 100.0) for i in range(m.rs.WARMUP + 400)]
    w = m.wired_window(series, "_flat", None, 300)
    assert w["stopped"] == "no completed round trip in the development span"
    assert w["kill_wired"] is None


def test_a_run_without_json_writes_a_dated_artifact_and_keeps_the_old_one(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "INSTRUMENTS", ())
    monkeypatch.setattr(m, "_ROOT", tmp_path)
    old = tmp_path / "artifacts" / "measure_pilot_trade_unit.json"
    old.parent.mkdir(parents=True)
    old.write_text("{\"kept\": true}", encoding="utf-8")
    assert m.main(["--no-pool", "--cache", str(tmp_path)]) == 0
    assert json.loads(old.read_text(encoding="utf-8")) == {"kept": True}
    dated = list((tmp_path / "artifacts").glob("measure_pilot_trade_unit_*.json"))
    assert len(dated) == 1


# ---- twins ------------------------------------------------------------------

def test_twin_the_pre_wiring_pool_figures_are_unchanged(pool):
    out = m.measure_pool(pool)
    assert out["kills_on_minimum"] == 3
    assert out["continues"] == 1                     # 'continue:' only, as on 2026-10-22
    assert out["forms"] == {"pilot kill:": 1, "kill:": 2}
    assert out["by_month"]["2026-10"] == [1, 1]


def test_twin_the_pre_wiring_cell_columns_are_unchanged(monkeypatch):
    def fn(series, i, params, pos):
        return 1 if (i - m.rs.WARMUP) % 4 < 2 else 0
    monkeypatch.setitem(m.rs.SINGLE, "_plant", fn)
    n = m.rs.WARMUP + 4 * 200
    series = [(f"d{i}", 100.0 + i) for i in range(n)]
    posmap, flips = m.positions_for(series, "_plant", None)
    assert flips == 400                               # two flips per trip
    assert m.true_trips(posmap, m.rs.WARMUP, n) == (200, 200)
