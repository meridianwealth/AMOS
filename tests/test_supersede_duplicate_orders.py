"""I25 HC-DUPLICATE-ORDERS — the same condition filed again under a dated id
is superseded by the newest order, on the record, never deleted.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location(
        "supersede_duplicate_orders", REPO / "scripts" / "supersede_duplicate_orders.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _order(oid, *fids, status="OPEN", lenses=("CAPABILITY",)):
    return {"order_id": oid, "finding_ids": list(fids), "lenses": list(lenses),
            "status": status, "severity": 2.0}


def _store(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_the_condition_ignores_the_old_run_day_prefix_and_keeps_the_lenses():
    m = _mod()
    a = _order("WO-2026-09-10-0001", "F-2026-09-10-CAP-replay-OPP-2026-09-02-1")
    b = _order("WO-2026-09-25-0003", "F-CAP-replay-OPP-2026-09-02-1")
    assert m.condition_of(a) == m.condition_of(b)
    assert m.condition_of(a)[0] == ("F-CAP-replay-OPP-2026-09-02-1",)
    c = _order("WO-2026-09-25-0004", "F-CAP-replay-OPP-2026-09-02-1", lenses=("ALIVE",))
    assert m.condition_of(c) != m.condition_of(b)


def test_the_newest_order_of_a_condition_stands_and_the_rest_are_superseded(tmp_path):
    m = _mod()
    path = tmp_path / "work_orders.jsonl"
    _store(path, [
        _order("WO-2026-09-10-0001", "F-2026-09-10-CAP-x"),
        _order("WO-2026-09-11-0001", "F-2026-09-11-CAP-x"),
        _order("WO-2026-09-12-0001", "F-CAP-x"),
        _order("WO-2026-09-12-0002", "F-CAP-y"),                     # alone
        _order("WO-2026-09-13-0001", "F-CAP-z"),
        _order("WO-2026-09-13-0001", "F-CAP-z", status="CLOSED"),    # last row rules
    ])
    todo = m.plan(str(path))
    assert [(r["order_id"], keep) for r, keep in todo] == [
        ("WO-2026-09-10-0001", "WO-2026-09-12-0001"),
        ("WO-2026-09-11-0001", "WO-2026-09-12-0001")]


def test_the_act_appends_and_is_idempotent(tmp_path, monkeypatch, capsys):
    m = _mod()
    health = tmp_path / "data" / "health"
    path = health / "work_orders.jsonl"
    rows = [_order("WO-2026-09-10-0001", "F-2026-09-10-CAP-x"),
            _order("WO-2026-09-12-0001", "F-CAP-x")]
    _store(path, rows)
    monkeypatch.setattr(m, "HEALTH_DATA_DIR", str(health))
    monkeypatch.setattr("sys.argv", ["x", "--apply", "--run-on", "2026-10-03",
                                     "--out", str(tmp_path / "kept")])
    assert m.main() == 0
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    assert lines[:2] == rows                                   # nothing rewritten
    assert lines[2]["order_id"] == "WO-2026-09-10-0001"
    assert lines[2]["status"] == "SUPERSEDED"
    assert "superseded by WO-2026-09-12-0001" in lines[2]["closed_by"]
    latest = m.latest_orders(str(path))
    assert [o for o, r in latest.items() if r["status"] == "OPEN"] == ["WO-2026-09-12-0001"]
    rec = json.loads((tmp_path / "kept" / "supersession_record.json").read_text())
    assert (rec["open_before"], rec["open_after"]) == (2, 1)
    capsys.readouterr()
    assert m.main() == 0
    assert "nothing to do" in capsys.readouterr().out
    assert len(path.read_text().splitlines()) == 3


def test_the_live_store_holds_one_open_order_per_condition():
    """The estate-level pin. Before the act of 2026-10-03: 654 open orders,
    100 conditions."""
    m = _mod()
    path = REPO / "data" / "health" / "work_orders.jsonl"
    assert m.plan(str(path)) == []
