"""I10 HC-OUTCOME — a false alarm is found from the records that already
carry it, charged once, and the ladder moves on it; the fault log is on
the H63 ledger. Planted both ways on temporary roots.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

from adaptive_apex.health.authority import (QUARANTINE_STRIKES, QUARANTINED,
                                            STORM_BUDGET_PER_WEEK, AuthorityLadder)
from adaptive_apex.health.closure_chain import RESOLVED_GREEN_DAYS
from adaptive_apex.health.false_alarms import (FALSE_ALARMS_BASENAME, QUESTION_ID,
                                               apply_to_ladder, false_alarm_receipt,
                                               record_false_alarms, week_count)

REPO = Path(__file__).resolve().parents[1]


def _jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _ledger_rows(days, qid, outcome, checker="ALIVE"):
    return [{"run_on": d, "question_id": qid, "outcome": outcome, "checker": checker}
            for d in days]


def _chain(root: Path, oid, qids, filed, history=()):
    _jsonl(root / "closure_chain.jsonl", [{
        "order_id": oid, "state": "DIAGNOSED", "question_ids": qids,
        "recorded_on": filed, "history": [{"to": s} for s in history]}])


def test_a_do_nothing_act_whose_reason_says_the_alarm_was_wrong_is_charged_once(tmp_path):
    _chain(tmp_path, "WO-1", ["Q16.A1"], "2026-10-01")
    _jsonl(tmp_path / "closure_acts.jsonl", [{
        "order_id": "WO-1", "kind": "DO_NOTHING", "reason": "insufficient evidence",
        "detail": "the stall was the venue's maintenance window", "run_on": "2026-10-02",
        "by": "operator"}])
    rows = _ledger_rows(["2026-10-01"], "Q16.A1", "AMBER", checker="ALIVE")
    new = record_false_alarms("2026-10-03", rows, health_root=str(tmp_path))
    assert [r["order_id"] for r in new] == ["WO-1"]
    assert new[0]["suite"] == "alive.deadlines" and "DISPOSITIONED" in new[0]["basis"]
    # once: the next night finds it on the ledger and charges nothing
    assert record_false_alarms("2026-10-04", rows, health_root=str(tmp_path)) == []
    assert len((tmp_path / FALSE_ALARMS_BASENAME).read_text().splitlines()) == 1


def test_declining_a_real_fix_is_not_a_false_alarm(tmp_path):
    _chain(tmp_path, "WO-2", ["Q16.A1"], "2026-10-01")
    _jsonl(tmp_path / "closure_acts.jsonl", [{
        "order_id": "WO-2", "kind": "DO_NOTHING", "reason": "risk over benefit",
        "detail": "real, deferred", "run_on": "2026-10-02", "by": "operator"}])
    rows = _ledger_rows(["2026-10-01"], "Q16.A1", "AMBER")
    assert record_false_alarms("2026-10-03", rows, health_root=str(tmp_path)) == []


def test_an_order_cleared_with_no_remediation_is_h10s_red_without_code_change(tmp_path):
    _chain(tmp_path, "WO-3", ["Q16.A1"], "2026-09-28")
    greens = ["2026-09-29", "2026-09-30", "2026-10-01"][:RESOLVED_GREEN_DAYS]
    rows = (_ledger_rows(["2026-09-28"], "Q16.A1", "AMBER")
            + _ledger_rows(greens, "Q16.A1", "GREEN"))
    new = record_false_alarms("2026-10-03", rows, health_root=str(tmp_path))
    assert [r["order_id"] for r in new] == ["WO-3"] and "CLEARED" in new[0]["basis"]
    # the same order with a remediation applied is a FIX that worked, not a false alarm
    _chain(tmp_path / "b", "WO-4", ["Q16.A1"], "2026-09-28", history=("DETECTED", "REMEDIATION_APPLIED"))
    assert record_false_alarms("2026-10-03", rows, health_root=str(tmp_path / "b")) == []
    # one GREEN day short is still open, not cleared
    _chain(tmp_path / "c", "WO-5", ["Q16.A1"], "2026-09-28")
    short = (_ledger_rows(["2026-09-28"], "Q16.A1", "AMBER")
             + _ledger_rows(greens[:-1], "Q16.A1", "GREEN"))
    assert record_false_alarms("2026-10-03", short, health_root=str(tmp_path / "c")) == []


def test_a_checker_with_no_drill_suite_is_recorded_without_a_suite(tmp_path):
    _chain(tmp_path, "WO-6", ["Q7.CAP1"], "2026-10-01")
    _jsonl(tmp_path / "closure_acts.jsonl", [{
        "order_id": "WO-6", "kind": "DO_NOTHING", "reason": "preferable current state",
        "detail": "the orphan is designed-absent", "run_on": "2026-10-02", "by": "operator"}])
    rows = _ledger_rows(["2026-10-01"], "Q7.CAP1", "AMBER", checker="CAPABILITY")
    new = record_false_alarms("2026-10-03", rows, health_root=str(tmp_path))
    assert new[0]["checker"] == "CAPABILITY" and new[0]["suite"] is None
    ladder = AuthorityLadder(root=str(tmp_path))
    assert apply_to_ladder(ladder, "2026-10-03", new, {"alive.deadlines": 1.0},
                           health_root=str(tmp_path)) == {}
    r = false_alarm_receipt("2026-10-03", new, ladder, health_root=str(tmp_path))
    assert r.outcome == "AMBER" and "no drill suite" in r.detail


def test_the_ladder_moves_two_charged_nights_quarantine_and_the_week_is_derived(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    recalls = {"alive.deadlines": 1.0}
    row = {"order_id": "WO-7", "suite": "alive.deadlines", "basis": "DISPOSITIONED", "checker": "ALIVE"}
    _jsonl(tmp_path / FALSE_ALARMS_BASENAME, [{**row, "recorded_on": "2026-10-02"}])
    apply_to_ladder(ladder, "2026-10-02", [row], recalls, health_root=str(tmp_path))
    rec = ladder.suite("alive.deadlines")
    assert rec.false_alarms == 1 and rec.rung != QUARANTINED
    _jsonl(tmp_path / FALSE_ALARMS_BASENAME, [{**row, "order_id": "WO-8", "recorded_on": "2026-10-03"}])
    apply_to_ladder(ladder, "2026-10-03", [{**row, "order_id": "WO-8"}], recalls,
                    health_root=str(tmp_path))
    assert rec.consecutive_false_alarms == QUARANTINE_STRIKES and rec.rung == QUARANTINED
    assert ladder.week_false_alarms == 2 == week_count("2026-10-03", health_root=str(tmp_path))
    # a quiet night resets the streak but not the week; a row eight days old leaves the week
    apply_to_ladder(ladder, "2026-10-04", [], recalls, health_root=str(tmp_path))
    assert rec.consecutive_false_alarms == 0 and ladder.week_false_alarms == 2
    assert week_count("2026-10-09", health_root=str(tmp_path)) == 1
    # storm: over the budget in a week suspends freeze authority estate-wide
    for i in range(STORM_BUDGET_PER_WEEK):
        _jsonl(tmp_path / FALSE_ALARMS_BASENAME, [{**row, "order_id": f"WO-S{i}", "recorded_on": "2026-10-04"}])
    apply_to_ladder(ladder, "2026-10-04", [], recalls, health_root=str(tmp_path))
    assert ladder.storm and ladder.estate_outcome("alive.deadlines", "RED") == "AMBER"
    assert "STORM" in false_alarm_receipt("2026-10-04", [], ladder, health_root=str(tmp_path)).detail


def test_two_alarms_charged_in_one_night_are_two_strikes_not_one(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    rows = [{"order_id": f"WO-{i}", "suite": "productive.charts", "basis": "CLEARED",
             "checker": "PRODUCTIVE"} for i in range(2)]
    apply_to_ladder(ladder, "2026-10-03", rows, {"productive.charts": 1.0},
                    health_root=str(tmp_path))
    rec = ladder.suite("productive.charts")
    assert rec.runs == 1 and rec.false_alarms == 2 and rec.rung == QUARANTINED


def test_a_superseded_duplicate_order_is_not_charged_twice(tmp_path):
    for oid in ("WO-9", "WO-10"):
        _chain(tmp_path, oid, ["Q16.A1"], "2026-09-28")
    _jsonl(tmp_path / "work_orders.jsonl", [
        {"order_id": "WO-9", "status": "SUPERSEDED"}, {"order_id": "WO-10", "status": "OPEN"}])
    rows = (_ledger_rows(["2026-09-28"], "Q16.A1", "AMBER")
            + _ledger_rows(["2026-09-29", "2026-09-30", "2026-10-01"], "Q16.A1", "GREEN"))
    new = record_false_alarms("2026-10-03", rows, health_root=str(tmp_path))
    assert [r["order_id"] for r in new] == ["WO-10"]


def test_a_quiet_night_is_green_with_the_standing_figures_not_a_vacuous_tick(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    apply_to_ladder(ladder, "2026-10-03", [], {"alive.deadlines": 1.0}, health_root=str(tmp_path))
    r = false_alarm_receipt("2026-10-03", [], ladder, health_root=str(tmp_path))
    assert r.outcome == "GREEN" and r.question_id == QUESTION_ID
    assert "alive.deadlines 0/1 runs" in r.detail and "ledger 0 row(s)" in r.detail


def test_the_nightly_records_the_measured_value_not_a_constant():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    consts = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
              and getattr(n.func, "attr", "") == "record_run"
              and any(k.arg == "false_alarm" and isinstance(k.value, ast.Constant)
                      for k in n.keywords)]
    assert consts == [], "record_run(false_alarm=<constant>) is the unmeasured zero"
    names = [getattr(n.func, "id", "") for n in ast.walk(tree) if isinstance(n, ast.Call)]
    assert names.count("record_false_alarms") == 1 and names.count("apply_to_ladder") == 1


def test_the_fault_log_is_on_the_h63_ledger_and_the_self_detected_one_is_not():
    """The live ledger carries every CL row the checker did not raise
    itself (estate-level: the backfill was applied once, 2026-10-03)."""
    path = REPO / "data" / "health" / "external_discoveries.jsonl"
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    cls = {r["what_was_missed"].split(":")[0] for r in rows if r["what_was_missed"].startswith("CL-")}
    assert len(cls) >= 87 and "CL-01" in cls and "CL-88" not in cls
    assert all(r.get("required_new") and r.get("why_system_missed_it") for r in rows)


def test_the_backfill_is_idempotent_and_excludes_self_detected(tmp_path):
    import subprocess, sys
    vault = tmp_path / "vault" / "05-build"
    vault.mkdir(parents=True)
    (vault / "open-items.md").write_text(
        "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n"
        "| **CL-02** | `drawdown_envelope` cannot fail | `a.py` | tests `p95 <= p95` | 0 FAILED | one door | H | YES | I01 | OPEN |\n"
        "| **CL-88** | pool digest | `b.py` | reads RED | — | — | eng | no | I07 | OPEN |\n",
        encoding="utf-8")
    root = tmp_path / "health"
    cmd = [sys.executable, str(REPO / "scripts" / "backfill_external_discoveries.py"),
           "--vault", str(tmp_path / "vault"), "--on", "2026-10-03", "--root", str(root)]
    out1 = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    out2 = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    assert "added 1, already on the ledger 0, self-detected (excluded) 1" in out1
    assert "added 0, already on the ledger 1, self-detected (excluded) 1" in out2
    rows = [json.loads(l) for l in (root / "external_discoveries.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1 and rows[0]["what_was_missed"].startswith("CL-02:")
    assert "K01" in rows[0]["required_new"] and rows[0]["was_observable"] is True
