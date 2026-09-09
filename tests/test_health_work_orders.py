"""Build step 3 DoD: a planted cascading fault produces ONE work order keyed
to its origin; a commit missing its spec node is refused."""

import pytest

from adaptive_apex.health.finding import Finding, Locator, REQUIRED_VERIFICATION
from adaptive_apex.health.graphs import LineageEvent, MeasuredDependencyGraph
from adaptive_apex.health.work_orders import (
    WIP_CAP, WorkOrderMisuse, WorkOrderQueue, group_by_origin, severity_of)
from tools.unified_change_check import judge


def _finding(no, lens="GROUNDED", money=False, fid=None, commit="head1"):
    loc = Locator(files=[f"adaptive_apex/mod{no}.py"], spec_node="n",
                  rulings_in_force=[], tests_that_pin_it=[],
                  tests_to_turn_green=[], dependents=[], lane="measurement",
                  at_commit=commit)
    return Finding(
        finding_id=fid or f"F-{no}-{lens}", run_on="2026-09-04", seed=1,
        component_no=no, component_label=f"comp{no}", loop="CREATION LOOP",
        lens=lens, symptom="planted", question_ids=["Q1.C1"],
        evidence=["line sha=aa"], likely_cause="planted", fix_class="C",
        safe_change_envelope="mod only",
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=[], locator=loc, money_path=money)


def _cascade_graph():
    # gate(17) -> spawn(26) -> judge(30): a fault in gate cascades down.
    events = [LineageEvent(1, "data_gate", "write", "verdicts"),
              LineageEvent(2, "spawn", "read", "verdicts"),
              LineageEvent(2, "spawn", "write", "recipes"),
              LineageEvent(3, "judge", "read", "recipes")]
    return MeasuredDependencyGraph(events)


TASKS = {17: "data_gate", 26: "spawn", 30: "judge"}


def test_dod_planted_cascade_is_one_order_keyed_to_origin():
    findings = [_finding(30, "CORRECT"), _finding(26, "ALIVE"),
                _finding(17, "GROUNDED")]
    orders = group_by_origin(findings, _cascade_graph(), TASKS, "head1")
    assert len(orders) == 1
    assert orders[0].origin_component_no == 17
    assert sorted(orders[0].lenses) == ["ALIVE", "CORRECT", "GROUNDED"]
    assert len(orders[0].finding_ids) == 3


def test_unrelated_findings_stay_separate_orders():
    findings = [_finding(17, "GROUNDED"), _finding(45, "CORRECT")]
    orders = group_by_origin(findings, _cascade_graph(),
                             {17: "data_gate", 45: "netting"}, "head1")
    assert len(orders) == 2


def test_stale_locator_blocks_the_order():
    findings = [_finding(17, commit="old_commit")]
    orders = group_by_origin(findings, _cascade_graph(), TASKS, "head2")
    q = WorkOrderQueue(orders, head_commit="head2")
    assert q.blocked() and not q.open_slots()


def test_wip_cap_holds_and_rest_wait_visibly():
    findings = [_finding(no, fid=f"F-{no}") for no in range(1, WIP_CAP + 4)]
    orders = group_by_origin(findings, MeasuredDependencyGraph([]),
                             {}, "head1")
    q = WorkOrderQueue(orders, head_commit="head1")
    assert len(q.open_slots()) == WIP_CAP
    assert len(q.waiting()) == 3


def test_severity_orders_money_path_grounded_first():
    a = _finding(1, "PRODUCTIVE")
    b = _finding(2, "GROUNDED", money=True)
    assert severity_of(b, 2) > severity_of(a, 2)


def test_close_refuses_partial_verification_and_no_git_evidence():
    orders = group_by_origin([_finding(17)], _cascade_graph(), TASKS, "head1")
    q = WorkOrderQueue(orders, head_commit="head1")
    oid = q.open_slots()[0].order_id
    with pytest.raises(WorkOrderMisuse):
        q.close(oid, git_evidence="abc123", verification_passed=False)
    with pytest.raises(WorkOrderMisuse):
        q.close(oid, git_evidence="", verification_passed=True)
    q.close(oid, git_evidence="abc123 diffstat 1+/1-", verification_passed=True)
    assert q.orders[0].status == "CLOSED"


# ---- H33 unified change template -----------------------------------------

def test_dod_commit_missing_spec_node_is_refused():
    ok, msg = judge(["adaptive_apex/health/ledger.py"])
    assert not ok and "UNIFIED CHANGE TEMPLATE" in msg


def test_complete_act_passes():
    ok, _ = judge(["adaptive_apex/health/ledger.py",
                   "tests/test_health_ledger_and_finding.py",
                   "amos_health_checker_v7.yaml"])
    assert ok


def test_out_of_scope_commit_reports_not_refuses():
    ok, _ = judge(["adaptive_apex/prospecting/emission.py"])
    assert ok  # report-only outside the enforced scope; H33 escalates on
    # measured recurrence, and adoption is a separate act.
