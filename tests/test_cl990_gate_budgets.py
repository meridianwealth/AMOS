"""F118 / CL-990: CL-423's ruled trigger ("the first TIMEOUT under a three-times budget re-opens CL-423") is read.

`adaptive_apex/health/gate_budgets.py`, HC.gates.budget_breach. The plant is a budgeted gate that timed out UNDER
its budget after the budget was recorded; its green twin is the same gate on the same path finishing inside it.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from adaptive_apex.governance import release_gates as rg
from adaptive_apex.health import gate_budgets as gb

ROOT = Path(__file__).resolve().parents[1]
G = "scripts/mc_planted_gate.py"
SRC = f'    "{G}": 3000,     # measured 1000.0 s, recorded 2026-11-10\n'
BUDGETS = {G: 3000}


def _row(day, verdict, seconds, side="head", source="close", gate=G, digest="d1"):
    return {"gate": gate, "on": day, "date": day, "verdict": verdict, "seconds": seconds, "side": side,
            "source": source, "gate_digest": digest}


def _estate(tmp_path, rows):
    p = tmp_path / gb.RECORD_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(tmp_path)


def _ask(tmp_path, rows, run_on="2026-11-30", budgets=BUDGETS, source=SRC, shadow=False):
    return gb.budget_breach_receipt(run_on, _estate(tmp_path, rows), shadow=shadow, budgets=budgets, source=source)


def test_plant_a_timeout_under_the_budget_reads_breached(tmp_path):
    """RED plant: the fault CL-990 names. A budgeted gate ran its whole budget and timed out."""
    rows = [_row("2026-11-12", "GREEN", 900.0), _row("2026-11-20", "TIMEOUT", 3001.2, side="base"),
            _row("2026-11-21", "TIMEOUT", 3002.0, source="release_gate"), _row("2026-11-22", "GREEN", 2400.0)]
    rec, readings = _ask(tmp_path, rows)
    assert rec.outcome == "AMBER"
    assert rec.question_id == "HC.gates.budget_breach"
    (r,) = readings
    assert (r.state, r.timeouts, r.first, r.last) == (gb.BREACHED, 2, "2026-11-20", "2026-11-21")
    assert r.where == {"close/base": 1, "release_gate/head": 1}
    assert (r.min_before, r.min_after) == (900.0, 2400.0)
    assert "re-opens CL-423" in rec.detail and G in rec.detail and "2.40 x the recorded measurement" in rec.detail


def test_twin_the_same_gate_finishing_inside_its_budget_reads_green(tmp_path):
    """GREEN twin, same path: every run finished."""
    rows = [_row("2026-11-12", "GREEN", 900.0), _row("2026-11-20", "RED", 2990.0), _row("2026-11-21", "GREEN", 1500)]
    rec, readings = _ask(tmp_path, rows)
    assert rec.outcome == "GREEN"
    assert readings[0].state == gb.HOLDS


def test_a_timeout_short_of_the_budget_ran_under_a_smaller_limit_and_is_no_breach(tmp_path):
    """A base side on an older commit, or the 900 s default, stops short of the budget (12 rows on the record)."""
    rows = [_row("2026-11-20", "TIMEOUT", 900.4, side="base"), _row("2026-11-20", "GREEN", 1200.0)]
    rec, readings = _ask(tmp_path, rows)
    assert rec.outcome == "GREEN"
    assert (readings[0].state, readings[0].short) == (gb.HOLDS, 1)
    assert "1 short TIMEOUT(s)" in rec.detail


def test_a_timeout_before_the_recorded_date_is_not_read(tmp_path):
    """The entry is the rule from its recorded date on; an earlier TIMEOUT is what produced the entry."""
    rec, readings = _ask(tmp_path, [_row("2026-11-09", "TIMEOUT", 5000.0)])
    assert rec.outcome == "GREEN" and readings[0].state == gb.HOLDS


def test_a_row_after_run_on_is_not_read(tmp_path):
    """S8: the run date is a parameter; a later row cannot reach an earlier night's receipt."""
    rows = [_row("2026-12-02", "TIMEOUT", 3005.0)]
    assert _ask(tmp_path, rows, run_on="2026-12-01")[0].outcome == "GREEN"
    assert _ask(tmp_path, rows, run_on="2026-12-02")[0].outcome == "AMBER"


def test_a_budget_widened_off_the_984_rule_reads_off_rule(tmp_path):
    """A budget is never widened to pass one run: an entry that is not ceil(3 x measured) is raised."""
    rec, readings = _ask(tmp_path, [_row("2026-11-20", "GREEN", 1200.0)], budgets={G: 3600},
                         source=SRC.replace("3000", "3600"))
    assert rec.outcome == "AMBER"
    assert readings[0].entry.on_rule is False and "OFF_RULE" in rec.detail


def test_an_entry_with_no_readable_date_is_named_undated_and_still_read(tmp_path):
    rec, readings = _ask(tmp_path, [_row("2026-11-20", "TIMEOUT", 3001.0)], source=f'    "{G}": 3000,\n')
    e = readings[0].entry
    assert e.undated and e.on_rule is None
    assert rec.outcome == "AMBER" and "UNDATED entry" in rec.detail and "1 UNDATED entries" in rec.detail


def test_a_row_with_no_date_is_counted_apart(tmp_path):
    row = _row("", "TIMEOUT", 3001.0)
    rec, readings = _ask(tmp_path, [row])
    assert rec.outcome == "GREEN" and readings[0].state == gb.HOLDS
    assert "1 budgeted row(s) carry no date" in rec.detail


def test_shadow_files_nothing_and_says_what_it_would_read(tmp_path):
    rec, _ = _ask(tmp_path, [_row("2026-11-20", "TIMEOUT", 3001.0)], shadow=True)
    assert rec.outcome == "SKIPPED" and "would read AMBER" in rec.detail


def test_no_store_reads_skipped(tmp_path):
    rec, readings = gb.budget_breach_receipt("2026-11-30", str(tmp_path), budgets=BUDGETS, source=SRC)
    assert rec.outcome == "SKIPPED" and readings == []


def test_every_live_budget_entry_is_dated_and_on_the_984_rule():
    """The parse is pinned against release_gates as it is: a new entry without its "measured ... s, recorded DATE"
    comment, or off the 3x rule, fails here before the nightly reads it UNDATED or OFF_RULE."""
    src = (ROOT / gb.GATES_REL).read_text(encoding="utf-8")
    es = gb.entries(rg.GATE_BUDGETS_S, src, rg.GATE_BUDGETS_MEASURED_ON)
    assert len(es) == len(rg.GATE_BUDGETS_S)
    assert [e.gate for e in es if e.undated] == []
    assert [e.gate for e in es if e.on_rule is False] == []
    assert gb.MULTIPLE == rg.BUDGET_MULTIPLE == 3
    for e in es:
        assert e.budget == math.ceil(round(e.measured * 3, 6))


def test_the_nightly_asks_the_question_and_the_detector_gate_registers_it():
    run = (ROOT / "scripts/run_health_checker.py").read_text(encoding="utf-8")
    assert "budget_breach_receipt(" in run and 'shadow="HC.gates.budget_breach" in in_shadow)' in run
    from adaptive_apex.health import detector_changes as dc
    qs = {q for r in dc.CHANGES for q in r.questions}
    assert "HC.gates.budget_breach" in qs
    assert "HC.gates.budget_breach" in (ROOT / "amos_health_checker_v10.yaml").read_text(encoding="utf-8")
