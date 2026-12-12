"""CL-1342 (F35, session A2): L.json's `tasks`, the surface named for "what waits on Hussain right now", carries the
rulings queue and the provisionals awaiting his word, counted, with the oldest provisional's age; a queue it cannot
read is said, never dropped."""
from __future__ import annotations

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.reporting import l_emitter as LE
from adaptive_apex.reporting import owner_tasks as OT


def _quiet(monkeypatch):
    monkeypatch.setattr(LE, "_cr_counts", lambda: ([], []))
    monkeypatch.setattr(OT, "project", lambda root: [])


def test_plant_the_rulings_queue_is_a_task(monkeypatch, tmp_path):
    _quiet(monkeypatch)
    monkeypatch.setattr(RL, "queue", lambda repo=".", vault=None, **k: [object()] * 244)
    monkeypatch.setattr(RL, "presentation_list", lambda repo=".", vault=None, *, run_on: [
        {"id": "ADD-1100", "age_days": 35}, {"id": "ADD-1650", "age_days": 4}])
    tasks = LE._tasks(str(tmp_path), today="2026-12-11")
    row = [t for t in tasks if "ruling" in t["do"].lower()]
    assert len(row) == 1 and "244" in row[0]["do"] and "2 provisional" in row[0]["do"]
    assert "35 days" in row[0]["do"] and "ADD-1100" in row[0]["do"]


def test_twin_an_unreadable_queue_is_said_never_dropped(monkeypatch, tmp_path):
    _quiet(monkeypatch)

    def boom(*a, **k):
        raise OSError("vault unreadable")
    monkeypatch.setattr(RL, "queue", boom)
    tasks = LE._tasks(str(tmp_path), today="2026-12-11")
    assert any("could not be read" in t["do"] for t in tasks)


def test_twin_without_a_date_the_old_tasks_stand(monkeypatch, tmp_path):
    _quiet(monkeypatch)
    assert LE._tasks(str(tmp_path)) == []
