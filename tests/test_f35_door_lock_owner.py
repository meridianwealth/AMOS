"""F35 / CL-1570 follow-up (session A12, 2026-12-23): the door's lock has ONE owner,
`adaptive_apex/governance/door_lock.py`, so `ruling_record` serialises with the fault door
without importing the door.

THE FAULT. CL-1570 (a1d0339e) made `ruling_record._door_lock` import
`adaptive_apex.governance.fault_intake` to reach `door_lock`; HC-39d
(`tests/test_fault_intake.py::test_nothing_unattended_can_call_the_door`) forbids anything
under `adaptive_apex/` importing the door, and went RED on every close from then on.

PLANT (RED on HEAD b676cc8e): `test_ruling_record_takes_the_lock_without_importing_the_door`
reads ruling_record's AST and finds the door import. TWIN (green on HEAD and after): the lock
ruling_record takes and the lock the door's writers take are ONE file — holding one blocks the
other. The move must not split the lock in two, which is the failure a naive fix (a second,
private lock in ruling_record) would bring back: CL-1567's lost row.
"""
from __future__ import annotations

import ast
import threading
import time
from pathlib import Path

from adaptive_apex.governance import door_lock as DL
from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            names.add(mod)
            names.update(f"{mod}.{a.name}" for a in node.names)
    return names


def test_ruling_record_takes_the_lock_without_importing_the_door():
    """PLANT: no import of `fault_intake` anywhere in ruling_record (function-level included)."""
    got = _imports(REPO / "adaptive_apex" / "governance" / "ruling_record.py")
    assert not any(n.endswith("fault_intake") for n in got), sorted(n for n in got if "fault_intake" in n)


def test_the_lock_owner_has_no_route_to_the_door():
    got = _imports(REPO / "adaptive_apex" / "governance" / "door_lock.py")
    assert not any("fault_intake" in n or "log_fault" in n for n in got), got


def test_the_door_re_exports_the_one_lock():
    """TWIN (identity): every `FI.door_lock` / `FI.DOOR_LOCK` caller takes the owner's lock."""
    assert FI.door_lock is DL.door_lock
    assert FI.DOOR_LOCK == DL.DOOR_LOCK == DL.door_lock_path(DL.REPO)
    assert FI.DOOR_LOCK_REL == DL.DOOR_LOCK_REL


def test_ruling_record_waits_while_the_door_holds_the_lock(tmp_path, monkeypatch):
    """TWIN (behaviour): the door holding its lock blocks ruling_record's default lock, so the
    two still serialise on one file after the move."""
    lock = tmp_path / "door" / "fault_log.md.lock"
    monkeypatch.setattr(DL, "DOOR_LOCK", lock)          # never the live door lock
    entered = threading.Event()

    def ruling_writer():
        with RR._door_lock():
            entered.set()

    with FI.door_lock(lock):
        t = threading.Thread(target=ruling_writer)
        t.start()
        time.sleep(0.3)
        held_out = not entered.is_set()
    t.join(10)
    assert held_out, "ruling_record entered while the door held the lock: two locks, not one"
    assert entered.is_set()
