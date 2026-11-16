"""F190 / CL-728: the ask tier's per-run budget is a stop TRIGGER, not a ceiling.

The CLI checks `--max-budget-usd` after each model response arrives; the
response that reaches the cap still completes, so spend can pass the cap by
up to that one response's cost (Claude Code docs, agent-loop "Budget
headroom", grade A; research/R-F190-budget-trigger.md). A budget stop is
signalled by the result's `subtype` `error_max_budget_usd`; `stop_reason`
carries the model's last stop reason and is never `max_budget`.

Each RED plant below is the fault as it stood at 690782cd, with a GREEN twin
on the same path. No test runs a model: the runner is a fake.
"""
from __future__ import annotations

import json

from adaptive_apex.alerts import ask, ask_plants

DAY = "2026-11-16"
NOW = 1_794_800_000.0


def _runner(payload: dict):
    def runner(argv, **kw):
        class R:
            stdout = json.dumps(payload); stderr = ""; returncode = 0
        if not ask.is_claude_argv(argv):
            R.stdout = "pre-run output"
        return R()
    return runner


def _answer(root):
    return [r for r in ask.asks(root) if r.get("kind") == "answer"][-1]


# ---------------------------------------------------- the asks ledger record --

def test_plant_a_budget_stop_with_overshoot_is_recorded_as_one(tmp_path):
    """RED at 690782cd: the CLI's own budget stop (subtype, stop_reason
    'tool_use' as the 2026-11 plant rows show) was recorded cut=False, and
    the ledger could not say by how much the run passed its trigger."""
    root = str(tmp_path)
    payload = {"subtype": "error_max_budget_usd", "is_error": True, "stop_reason": "tool_use",
               "total_cost_usd": 1.40, "num_turns": 5, "session_id": "s-1"}
    res = ask.run_ask(root, "a long question", now=NOW, day=DAY, runner=_runner(payload), preruns=False)
    row = _answer(root)
    assert res.cut is True and row["cut"] is True
    assert row["stop"] == "budget" and row["subtype"] == "error_max_budget_usd"
    assert row["run_budget_usd"] == ask.RUN_BUDGET_USD
    assert abs(row["over_trigger_usd"] - 0.40) < 1e-9


def test_twin_a_run_that_ends_inside_its_trigger_records_no_overshoot(tmp_path):
    root = str(tmp_path)
    payload = {"subtype": "success", "is_error": False, "stop_reason": "end_turn", "result": "fine",
               "total_cost_usd": 0.60, "num_turns": 4, "session_id": "s-2"}
    res = ask.run_ask(root, "a short question", now=NOW, day=DAY, runner=_runner(payload), preruns=False)
    row = _answer(root)
    assert res.cut is False and row["cut"] is False
    assert row["stop"] == "end" and row["over_trigger_usd"] == 0.0


def test_a_resumed_run_is_held_to_its_own_increment(tmp_path):
    """The CLI does not count totals restored by --resume toward the cap, and
    reports the session's cumulative cost; the ledger records the increment
    (98c35a96) and the overshoot is measured on that increment."""
    root = str(tmp_path)
    first = {"subtype": "success", "result": "Which one?\n", "total_cost_usd": 0.88, "num_turns": 9, "session_id": "s-3"}
    ask.run_ask(root, "q", now=NOW, day=DAY, runner=_runner(first), preruns=False)
    again = {"subtype": "error_max_budget_usd", "is_error": True, "stop_reason": "tool_use",
             "total_cost_usd": 1.95, "num_turns": 7, "session_id": "s-3"}
    ask.run_ask(root, "the first", now=NOW + 60, day=DAY, runner=_runner(again), preruns=False,
                resume="s-3", resume_ask_id="A-1")
    row = _answer(root)
    assert abs(row["cost_usd"] - 1.07) < 1e-9 and abs(row["over_trigger_usd"] - 0.07) < 1e-9
    assert row["stop"] == "budget"


def test_stop_kind_reads_the_subtype_first():
    assert ask.stop_kind({"subtype": "error_max_budget_usd", "is_error": True}) == "budget"
    assert ask.stop_kind({"subtype": "error_max_turns", "is_error": True}) == "turns"
    assert ask.stop_kind({"subtype": "error_during_execution", "is_error": True}) == "error"
    assert ask.stop_kind({"subtype": "success"}) == "end"
    assert ask.stop_kind({"stop_reason": "max_turns"}) == "turns"      # the older fake shape stays read


# ------------------------------------------------------- the weekly plant --

def test_plant_live_budget_cut_reads_a_crash_as_a_catch(monkeypatch):
    """RED at 690782cd: `bool(d.get("is_error"))` alone counted ANY error as
    the cap having stopped the run, so a crashed run read RED (caught)."""
    monkeypatch.setattr(ask_plants, "_live", lambda *a, **k: {
        "subtype": "error_during_execution", "is_error": True, "stop_reason": None,
        "total_cost_usd": 0.0, "num_turns": 0})
    res, detail, cost = ask_plants.live_budget_cut(".")
    assert res == "GREEN", detail


def test_twin_live_budget_cut_reads_the_cli_budget_stop_and_records_the_overshoot(monkeypatch):
    monkeypatch.setattr(ask_plants, "_live", lambda *a, **k: {
        "subtype": "error_max_budget_usd", "is_error": True, "stop_reason": "tool_use",
        "total_cost_usd": 0.3727, "num_turns": 1})
    res, detail, cost = ask_plants.live_budget_cut(".")
    assert res == "RED", detail
    assert "subtype error_max_budget_usd" in detail and "over the trigger by 0.3527" in detail


def test_unit_plant_budget_overshoot_recorded_is_red_and_swept():
    assert "budget_overshoot_recorded" in ask_plants.UNIT
    res, detail = ask_plants.plant_budget_overshoot_recorded(None)
    assert res == "RED", detail


def test_the_docstring_says_trigger_not_ceiling():
    doc = ask.__doc__
    assert "TRIGGER" in doc and "error_max_budget_usd" in doc and "CL-728" in doc
