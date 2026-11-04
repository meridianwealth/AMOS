"""F129 / CL-540: a page only for a loop the manager could not bring back; a failed read never
makes a healthy loop a ghost. Hussain: "all the self resolved ones why is it reporting to me if
nothing's needed from me. it makes a real problem get missed"."""
import os

import pytest

from adaptive_apex.alerts import outbox as ob
from adaptive_apex.alerts import rules as R
from scripts import daemon_manager as DM
from scripts import loop_alerts as LA
from scripts import mc_cl540_daemon_pages as G

DAY = "2026-11-04"
NOW = 1793800000.0


class _Sender:
    chat_id = "1"

    def __init__(self):
        self.sent = []

    def send(self, text, silent=False, buttons=None):
        self.sent.append(text)
        return {"ok": True, "message_id": len(self.sent)}


def _cycle(root, t, alive, sender):
    return LA.cycle(root, now=t, day=DAY, hour=12, sender=sender, configured=True, sleep=lambda s: None,
                    secrets=[], poll=False, liveness=alive)


@pytest.fixture
def root(tmp_path):
    r = str(tmp_path)
    R._DOWN_SINCE.pop(os.path.abspath(r), None)
    ob.append(r, {"kind": "sent", "at": NOW - 9000, "day": DAY, "key": "seed", "tier": "P1"})
    return r


def _pages(sender):
    return [t for t in sender.sent if "URGENT" in t and "tester loop has stopped" in t]


def test_a_loop_back_inside_the_window_is_never_paged_and_reaches_the_digest(root):
    s = _Sender()
    _cycle(root, NOW, {"tester": False}, s)
    _cycle(root, NOW + 300, {"tester": True}, s)
    assert not _pages(s)
    rows = ob.rows_of_kind(ob.read(root), "self_healed", DAY)
    assert [r["loop"] for r in rows] == ["tester"] and rows[0]["down_s"] == 300
    lines, _ = R.digest(root, day=DAY)
    assert any("came back by themselves" in ln and "tester 1" in ln for ln in lines)


def test_a_loop_still_down_past_the_window_is_paged(root):
    s = _Sender()
    for k in range(13):
        _cycle(root, NOW + k * 60, {"tester": False}, s)
    assert len(_pages(s)) == 1
    assert not ob.rows_of_kind(ob.read(root), "self_healed", DAY)


def test_the_window_is_the_pre_registered_one():
    assert R.DAEMON_PAGE_AFTER_S == 660


def test_the_rule_itself_still_pages_what_it_is_shown():
    """CL-123: registration in the table IS the alarm. The window sits in front of the rule."""
    cands, _ = R.daemons_down({"tester": False})
    assert [c.key for c in cands] == ["daemon:tester"]


def test_a_failed_read_is_not_a_dead_process(monkeypatch):
    monkeypatch.setattr(DM, "_proc_create_time", lambda pid: DM.UNREAD)
    assert DM._alive({"pid": 5, "create_time": 1.0}) is True


def test_a_gone_process_still_reads_dead(monkeypatch):
    monkeypatch.setattr(DM, "_proc_create_time", lambda pid: None)
    assert DM._alive({"pid": 5, "create_time": 1.0}) is False


def test_a_reused_pid_still_reads_dead(monkeypatch):
    monkeypatch.setattr(DM, "_proc_create_time", lambda pid: 500.0)
    assert DM._alive({"pid": 5, "create_time": 1.0}) is False


def test_the_probe_reports_a_read_failure_as_unread(monkeypatch):
    import psutil

    class Boom:
        def __init__(self, pid):
            raise psutil.AccessDenied(pid)
    monkeypatch.setattr(psutil, "Process", Boom)
    assert DM._proc_create_time(5) is DM.UNREAD


def test_the_probe_reports_a_gone_process_as_none(monkeypatch):
    import psutil

    class Gone:
        def __init__(self, pid):
            raise psutil.NoSuchProcess(pid)
    monkeypatch.setattr(psutil, "Process", Gone)
    assert DM._proc_create_time(5) is None


def test_the_walker_kills_no_managed_loop_and_still_kills_a_stray():
    i4, i5 = G._walker(None)
    assert i4 and i5


@pytest.mark.parametrize("plant,idx", [("timeout-dead", 0), ("kill-named", 1)])
def test_the_walker_plants_go_red(plant, idx):
    assert not G._walker(plant)[idx]


def test_the_gate_reads_green_on_a_small_run(monkeypatch):
    monkeypatch.setattr(G, "N_WORLDS", 10)
    inv = G.run([20261104])["invariants"]
    assert inv["I1"] and inv["I2"] and inv["I3"]


def test_the_at_once_plant_goes_red(monkeypatch):
    monkeypatch.setattr(G, "N_WORLDS", 10)
    assert not G.run([20261104], "at-once")["invariants"]["I1"]
