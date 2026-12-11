"""F332 / CL-1413: the family-coverage quota (P-R37) owes a look only where a
queued member of the row's bucket may be created.

Measured 2026-12-10/11 (research/R-CL1413-family-quota.md section 8): every
2026-Q4 plan carried pending quota rows on bucket ebkt-000, whose one member
IEF.US is screened FAIL (riba), so creation refuses it before any look and the
quota was never spent (184 of 184 Q4 sweep ends, quota_spent []).

Plants (RED on HEAD 6916e7b4): a row on a bucket with no creatable queued
member is OWED; a refused member is chosen to carry a look. Twins (GREEN on
HEAD and after): a bucket with a creatable member keeps its row; the planner's
spend set is unchanged.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from adaptive_apex.research import hunt_allocation as ha

REPO = Path(__file__).resolve().parents[1]

ROWS = [{"family": "ma_crossover", "bucket": "ebkt-000", "odds": 0.5},
        {"family": "lead_lag", "bucket": "ebkt-001", "odds": 0.6}]
BUCKET_OF = {"IEF.US": "ebkt-000", "SPY.US": "ebkt-001", "GSG.US": "ebkt-001"}


def _split(queued):
    return ha.split_quota((list(ROWS), {"queue": 2, "already_spent_this_phase": 0}),
                          bucket_of=BUCKET_OF, queued=queued)


def test_plant_a_row_whose_only_member_is_refused_is_not_owed():
    rows, rep = _split([("IEF.US", False), ("SPY.US", True)])
    assert [(r["family"], r["bucket"]) for r in rows] == [("lead_lag", "ebkt-001")]
    un = rep["unreachable"]
    assert [(r["family"], r["bucket"]) for r in un] == [("ma_crossover", "ebkt-000")]
    assert un[0]["refused_members"] == ["IEF.US"]
    assert "refused at creation" in un[0]["why"]
    assert rep["owed"] == 1 and rep["unreachable_count"] == 1


def test_plant_a_bucket_with_no_queued_member_is_named_unreachable():
    rows, rep = _split([("SPY.US", True)])
    un = {(r["family"], r["bucket"]): r for r in rep["unreachable"]}
    assert ("ma_crossover", "ebkt-000") in un
    assert un[("ma_crossover", "ebkt-000")]["refused_members"] == []
    assert "no member" in un[("ma_crossover", "ebkt-000")]["why"]


def test_plant_a_refused_member_never_carries_the_look():
    members = ha.quota_members("ebkt-001", bucket_of=BUCKET_OF,
                               queued=[("GSG.US", False), ("SPY.US", True),
                                       ("SPY.US", True)])
    assert members == ["SPY.US"]


def test_plant_unbucketed_members_match_the_spend_site_default():
    # the spend site keys a cell by bucket_of.get(sym, "unbucketed"); the
    # member list must use the same default or an unbucketed row has no member
    members = ha.quota_members("unbucketed", bucket_of=BUCKET_OF,
                               queued=[("ZZZ.US", True)])
    assert members == ["ZZZ.US"]


def test_twin_a_creatable_member_keeps_every_row():
    rows, rep = _split([("IEF.US", True), ("SPY.US", True)])
    assert [(r["family"], r["bucket"]) for r in rows] == [
        ("ma_crossover", "ebkt-000"), ("lead_lag", "ebkt-001")]
    assert rep["unreachable"] == [] and rep["owed"] == 2


def test_twin_an_errored_quota_passes_through_unchanged():
    q = ([], {"error": "CoverageMisuse: no cell ledger"})
    assert ha.split_quota(q, bucket_of=BUCKET_OF, queued=[]) == q


def test_twin_spend_set_reads_only_sweep_end_rows():
    plans = [{"kind": "sweep_end", "phase": "2026-Q4",
              "quota_spent": [["lead_lag", "ebkt-001"]]},
             {"kind": "plan", "phase": "2026-Q4",
              "quota": {"unreachable": [{"family": "ma_crossover",
                                         "bucket": "ebkt-000"}]}}]
    assert ha.quota_spent_in_phase(plans, "2026-Q4") == {("lead_lag", "ebkt-001")}


def _hunt_plan_calls():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "hunt_plan")
    names = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            names.add(n.func.attr)
    return names


def test_plant_hunt_plan_splits_the_quota_and_picks_creatable_members():
    calls = _hunt_plan_calls()
    assert "split_quota" in calls
    assert "quota_members" in calls
    assert "resolve" in calls  # screening_stage.resolve: creation's own test
