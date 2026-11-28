"""F2 / Q1 (charter build order addendum 21, 2026-09-20; B-026): a task is
emitted for an OPEN work order whose newest closure-chain row is runbook
fix class I (input from Hussain) - never for D / R / C / G, never for a
closed order, never from an absent store; the contract triple is kept."""

import json
import os

from adaptive_apex.reporting import owner_tasks as ot
from adaptive_apex.reporting import l_emitter as e


def _w(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _row(oid, cls, fid="F-1", evidence="finding F-1: REVIEW DEBT: 358 instruments pending", state="DIAGNOSED"):
    return {"order_id": oid, "fix_class": cls, "finding_id": fid, "state": state,
            "history": [{"to": "DETECTED", "evidence": evidence}]}


def test_only_class_i_on_an_open_order_becomes_a_task():
    chain = [_row("WO-1", "I"), _row("WO-2", "R"), _row("WO-3", "D"), _row("WO-4", "C"),
             _row("WO-5", "G"), _row("WO-6", "I")]
    orders = [{"order_id": "WO-%d" % i, "status": "OPEN"} for i in range(1, 6)] \
        + [{"order_id": "WO-6", "status": "CLOSED"}]
    t = ot.input_tasks(chain, orders)
    assert len(t) == 1 and t[0]["do"].startswith("Give your input on WO-1 — F-1: REVIEW DEBT")
    assert set(t[0]) == {"do", "wy", "t"} and t[0]["t"] == "a ruling"
    assert "fix class I" in t[0]["wy"] and ot.CLOSURE_CHAIN in t[0]["wy"]


def test_the_newest_chain_row_per_order_decides_the_class():
    chain = [_row("WO-1", "I"), _row("WO-1", "R", state="REMEDIATION_DETERMINED")]
    assert ot.input_tasks(chain, [{"order_id": "WO-1", "status": "OPEN"}]) == []
    chain2 = [_row("WO-1", "R"), _row("WO-1", "I")]
    assert len(ot.input_tasks(chain2, [{"order_id": "WO-1", "status": "OPEN"}])) == 1


def test_absent_stores_emit_nothing_and_invent_nothing():
    assert ot.input_tasks(None, [{"order_id": "WO-1", "status": "OPEN"}]) == []
    assert ot.input_tasks([_row("WO-1", "I")], None) == []


def test_emitter_composes_input_tasks_beside_the_cr_tasks(tmp_path):
    root = str(tmp_path)
    _w(root, ot.CLOSURE_CHAIN, [_row("WO-9", "I", fid="F-9", evidence="finding F-9: pin the envelope")])
    _w(root, ot.WORK_ORDERS, [{"order_id": "WO-9", "status": "OPEN"}])
    tasks = e._tasks(root)
    assert any("WO-9" in t["do"] and "pin the envelope" in t["do"] for t in tasks)
    assert e._tasks() == [t for t in tasks if "WO-9" not in t["do"]]     # no root: CR tasks only
    assert {ot.CLOSURE_CHAIN, ot.WORK_ORDERS} <= set(e.SECTION_SOURCES["tasks"])
