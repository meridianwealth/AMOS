"""F55 / CL-158 — one LIVE work order per condition, as a property of the
queue's admission rather than of a one-off act.

The I25 act (2026-10-03) de-duplicated OPEN orders only; 90 BLOCKED orders
were outside its predicate, I24's freshness rule re-opened them, and 80 came
back as duplicates over 10 conditions. These tests pin the rule where every
filing and every re-open passes: `WorkOrderQueue`.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from adaptive_apex.health import work_orders as wo
from adaptive_apex.health.fix_loop import row_id

REPO = Path(__file__).resolve().parents[1]


def _o(oid, cond="x", status="OPEN", lens="CAPABILITY", dated=True):
    fid = f"F-{oid[3:13]}-CAP-{cond}" if dated else f"F-CAP-{cond}"
    return wo.WorkOrder(order_id=oid, origin_component_no=50, finding_ids=[fid],
                        lenses=[lens], severity=2.0, money_path=False,
                        locator_commit="h", status=status)


def _statuses(q):
    return {o.order_id: o.status for o in q.orders}


def test_a_blocked_twin_is_superseded_and_never_reopened():
    """The CL-158 mechanism: a BLOCKED duplicate that freshness would re-open."""
    a = _o("WO-2026-09-18-0001", status="BLOCKED_STALE_LOCATOR")
    b = _o("WO-2026-09-26-0043")
    q = wo.WorkOrderQueue([a, b], head_commit="h", freshness=lambda o: "FRESH")
    assert _statuses(q) == {"WO-2026-09-18-0001": "SUPERSEDED",
                            "WO-2026-09-26-0043": "OPEN"}
    assert a.closed_by.startswith("superseded by WO-2026-09-26-0043")


def test_all_blocked_twins_leave_exactly_one_live_order():
    rows = [_o(f"WO-2026-09-{d}-0001", status="BLOCKED_STALE_LOCATOR") for d in range(18, 27)]
    q = wo.WorkOrderQueue(rows, head_commit="h", freshness=lambda o: "FRESH")
    live = [o for o in q.orders if o.status in wo.LIVE_STATUSES]
    assert [o.order_id for o in live] == ["WO-2026-09-26-0001"]
    assert len(q.superseded) == 8


def test_a_standing_order_absorbs_one_filed_tonight():
    """Never split a condition's history onto a new id (PagerDuty dedup_key:
    a repeat event is applied to the OPEN alert)."""
    standing = _o("WO-2026-09-26-0043", dated=False)
    tonight = _o("WO-2026-10-08-0001", dated=False)
    q = wo.WorkOrderQueue([tonight, standing], head_commit="h",
                          freshness=lambda o: "FRESH",
                          filed_tonight={"WO-2026-10-08-0001"})
    assert _statuses(q) == {"WO-2026-09-26-0043": "OPEN",
                            "WO-2026-10-08-0001": "SUPERSEDED"}


def test_without_the_tonight_ids_the_newest_stands_as_i25_ruled():
    q = wo.WorkOrderQueue([_o("WO-2026-09-26-0043", dated=False),
                           _o("WO-2026-10-08-0001", dated=False)], head_commit="h")
    assert _statuses(q)["WO-2026-10-08-0001"] == "OPEN"
    assert _statuses(q)["WO-2026-09-26-0043"] == "SUPERSEDED"


def test_a_closed_order_absorbs_nothing():
    """After resolution a new filing stands (PagerDuty: a new incident)."""
    q = wo.WorkOrderQueue([_o("WO-2026-09-26-0043", status="CLOSED", dated=False),
                           _o("WO-2026-10-08-0001", dated=False)], head_commit="h",
                          filed_tonight={"WO-2026-10-08-0001"})
    assert _statuses(q)["WO-2026-10-08-0001"] == "OPEN"
    assert q.superseded == []


def test_different_lenses_or_findings_are_different_conditions():
    q = wo.WorkOrderQueue([_o("WO-2026-09-26-0001", lens="ALIVE"),
                           _o("WO-2026-09-26-0002"),
                           _o("WO-2026-09-26-0003", cond="y")], head_commit="h")
    assert q.superseded == []


def test_the_supersession_is_persisted_as_a_changed_row(tmp_path):
    a = _o("WO-2026-09-18-0001", status="BLOCKED_STALE_LOCATOR")
    b = _o("WO-2026-09-26-0043")
    before = {o.order_id: o.status for o in (a, b)}
    q = wo.WorkOrderQueue([a, b], head_commit="h", freshness=lambda o: "FRESH")
    changed = [o for o in q.orders if before[o.order_id] != o.status]
    path = q.persist(root=str(tmp_path), only=changed)
    rows = [json.loads(x) for x in Path(path).read_text().splitlines()]
    assert [(r["order_id"], r["status"]) for r in rows] == [("WO-2026-09-18-0001", "SUPERSEDED")]


def test_the_condition_partitions_orders_exactly_as_the_fix_loop_keys_rows():
    """One definition: the queue's condition and the fix loop's row key may
    not disagree on which orders are the same defect."""
    orders = [_o("WO-2026-09-18-0001"), _o("WO-2026-09-26-0001", dated=False),
              _o("WO-2026-09-26-0002", cond="y"), _o("WO-2026-10-01-0001", cond="y")]
    by_cond, by_row = {}, {}
    for o in orders:
        by_cond.setdefault(wo.order_condition(o), set()).add(o.order_id)
        by_row.setdefault(row_id({"finding_ids": o.finding_ids}), set()).add(o.order_id)
    assert sorted(map(sorted, by_cond.values())) == sorted(map(sorted, by_row.values()))


def test_the_i25_act_reads_the_live_set_not_open_only(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "supersede_duplicate_orders", REPO / "scripts" / "supersede_duplicate_orders.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    path = tmp_path / "work_orders.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in [
        {"order_id": "WO-2026-09-18-0001", "finding_ids": ["F-2026-09-18-CAP-x"],
         "lenses": ["CAPABILITY"], "status": "BLOCKED_STALE_LOCATOR"},
        {"order_id": "WO-2026-09-19-0001", "finding_ids": ["F-2026-09-19-CAP-x"],
         "lenses": ["CAPABILITY"], "status": "BLOCKED_STALE_LOCATOR"}]), encoding="utf-8")
    assert [(r["order_id"], k) for r, k in m.plan(str(path))] == [
        ("WO-2026-09-18-0001", "WO-2026-09-19-0001")]


def test_the_nightly_filer_passes_tonights_ids_to_the_queue():
    src = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "filed_tonight=new_ids" in src
    assert '"superseded_tonight": len(queue.superseded)' in src


def test_the_live_store_holds_one_live_order_per_condition():
    """The estate-level pin over the LIVE set — the set the queue carries.
    I25's own pin reads OPEN only, which is how 90 blocked twins hid."""
    latest = {}
    with open(REPO / "data" / "health" / "work_orders.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                latest[r["order_id"]] = r
    assert wo.admit_one_per_condition(latest.values()) == []
