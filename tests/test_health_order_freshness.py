"""I24 HC-WORK-ORDERS — freshness resolves the real HEAD and the files a
locator names; the cap spans the open set; an H41 escalation becomes a
finding.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from adaptive_apex.governance import git_env
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.order_freshness import (files_changed_since, freshness_of,
                                                  head_commit, head_reading,
                                                  mechanical_receipt_keeps)
from adaptive_apex.health.receipt_findings import mechanical_findings
from adaptive_apex.health.work_orders import WIP_CAP, WorkOrder, WorkOrderQueue

REPO = Path(__file__).resolve().parents[1]


def _git(repo: Path, *args):
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, check=True, env=git_env.scrubbed()).stdout.strip()


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "root")
    (repo / "a.py").write_text("x = 1\n")
    (repo / "b.py").write_text("y = 1\n")
    _git(repo, "add", "a.py", "b.py")
    _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "one")
    return repo


def test_a_locator_whose_files_did_not_move_is_fresh_and_one_whose_file_moved_is_stale(tmp_path):
    repo = _repo(tmp_path)
    # CL-644 (F22, 2026-11-11): when git cannot answer, the red says WHY (the
    # machine could not start a process, or git timed out), so a red caused by
    # the machine never reads as a wrong freshness verdict.
    old, why = head_reading(str(repo))
    assert old, why
    (repo / "a.py").write_text("x = 2\n")
    _git(repo, "add", "a.py")
    _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "two")
    head, why = head_reading(str(repo))
    assert head and head != old, why
    assert files_changed_since(old, ["a.py:1"], str(repo)) is True
    assert files_changed_since(old, ["b.py:3"], str(repo)) is False
    assert freshness_of(old, ["a.py:1"], head, str(repo))[0] == "STALE"
    assert freshness_of(old, ["b.py:3"], head, str(repo))[0] == "FRESH"
    assert freshness_of(head, ["a.py:1"], head, str(repo))[0] == "FRESH"
    assert freshness_of("full-assurance", [], head, str(repo))[0] == "NO_LOCATOR"
    assert freshness_of(old, [], head, str(repo))[0] == "NO_LOCATOR"
    assert freshness_of("deadbeef", ["a.py"], head, str(repo))[0] == "UNMEASURED"
    assert freshness_of(old, ["a.py"], None, str(repo))[0] == "UNMEASURED"


def _order(oid, status="OPEN", sev=2.0, commit="abc1234"):
    return WorkOrder(order_id=oid, origin_component_no=1, finding_ids=[f"F-{oid}"], lenses=["ALIVE"],
                     severity=sev, money_path=False, locator_commit=commit, status=status)


def test_the_queue_blocks_stale_reopens_fresh_and_caps_the_open_set():
    states = {"WO-stale": "STALE", "WO-blocked-now-fresh": "FRESH", "WO-none": "NO_LOCATOR"}
    orders = [_order("WO-stale"), _order("WO-blocked-now-fresh", status="BLOCKED_STALE_LOCATOR"),
              _order("WO-none", commit="full-assurance")]
    orders += [_order(f"WO-{i}", sev=3.0) for i in range(WIP_CAP + 4)]
    q = WorkOrderQueue(orders, head_commit="h", freshness=lambda o: states.get(o.order_id, "FRESH"))
    by = {o.order_id: o.status for o in q.orders}
    assert by["WO-stale"] == "BLOCKED_STALE_LOCATOR" and by["WO-blocked-now-fresh"] == "OPEN"
    assert by["WO-none"] == "OPEN"
    assert len(q.open_slots()) == WIP_CAP and len(q.waiting()) == (WIP_CAP + 4 + 2) - WIP_CAP
    # without a rule the old commit comparison still governs
    q2 = WorkOrderQueue([_order("WO-x", commit="old")], head_commit="h")
    assert q2.orders[0].status == "BLOCKED_STALE_LOCATOR"


def test_persist_only_writes_the_changed_rows(tmp_path):
    orders = [_order("WO-a"), _order("WO-b")]
    q = WorkOrderQueue(orders, head_commit="h", freshness=lambda o: "FRESH")
    q.persist(root=str(tmp_path), only=[o for o in q.orders if o.order_id == "WO-b"])
    rows = (tmp_path / "work_orders.jsonl").read_text().splitlines()
    assert len(rows) == 1 and "WO-b" in rows[0]


def _r(qid, checker, outcome="AMBER"):
    return CheckReceipt(run_on="2026-10-03", checker=checker, component_no=50, component_label="x",
                        question_id=qid, outcome=outcome, seed=None, inputs_note="planted", detail="planted")


def test_an_h41_escalation_on_the_capability_lens_reaches_the_inlet_and_the_rest_do_not():
    esc = _r("H41.L3.G7", "CAPABILITY")
    cap = _r("Q7.CAP1", "CAPABILITY")
    assert mechanical_receipt_keeps(esc) and not mechanical_receipt_keeps(cap)
    hist = [_r("H41.L3.G7", "CAPABILITY") for _ in range(2)]
    for i, h in enumerate(hist):
        object.__setattr__(h, "run_on", f"2026-10-0{i + 1}")
    found, tally = mechanical_findings([esc, cap], hist)
    assert len(found) == 1 and "H41.L3.G7" in found[0].question_ids
    assert tally["conditions"] == 1


def test_the_machine_resolves_the_real_head_and_judges_the_open_set():
    src = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert 'WorkOrderQueue(orders, head_commit="full-assurance")' not in src
    assert "head = head_commit(root)" in src and "freshness=_freshness" in src
    assert "standing" in src and 'v9_lines["work_orders_new"] = "none new this run"' in src
