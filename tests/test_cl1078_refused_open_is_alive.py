"""F118 / CL-1078: a process this session may not OPEN is not a process that is GONE.

`promotion._pid_alive` read OpenProcess's refusal (ERROR_ACCESS_DENIED, 5) as "not running", so a
live attempt or gate-slot holder run by another user, or by an elevated S4U task (CL-1049), read as
dead: the gate-slot wait line said "(PID gone)" of a live holder, `lost_attempt` could record a
running promotion attempt as LOST and `attempt_lock` remove its marker. Measured 2026-12-04 on this
machine: 200 of 694 live pids refused with 5 (34 of them python.exe), every one read as dead; a pid
that does not exist fails with 87 (ERROR_INVALID_PARAMETER). Research note:
research/R-CL1078-refused-open-reads-dead.md.

Plants are RED on HEAD a3a080b5; twins are GREEN on HEAD and after.
"""
import json
import os
import sys
import time

import pytest

from adaptive_apex.governance import gate_slots as G
from adaptive_apex.governance import promotion as P

WIN = sys.platform == "win32"


def _probe(state, code=None, err=0):
    return lambda pid: (state, code, err)


# ---------------------------------------------------------------- plants (RED on HEAD)

@pytest.mark.skipif(not WIN, reason="OpenProcess is Windows")
def test_plant_refused_open_reads_alive(monkeypatch):
    """OpenProcess refused with ACCESS_DENIED: the process EXISTS."""
    monkeypatch.setattr(P, "_open_state", _probe("REFUSED", err=5), raising=False)
    monkeypatch.setattr(P, "_created_at", lambda pid: None, raising=False)
    assert P._pid_alive(54228) is True


@pytest.mark.skipif(not WIN, reason="a live refused pid is found on Windows")
def test_plant_a_real_refused_live_pid_reads_alive():
    """On the real OS: find a live pid this process may not open, and read it."""
    import ctypes
    import ctypes.wintypes as W
    import psutil
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = W.HANDLE
    refused = None
    for pid in psutil.pids():
        if pid in (0,):
            continue
        h = k.OpenProcess(0x1000, False, pid)
        if h:
            k.CloseHandle(h)
            continue
        if ctypes.get_last_error() == 5 and psutil.pid_exists(pid):
            refused = pid
            break
    if refused is None:
        pytest.skip("no live pid refuses this process (it runs with rights to open every one)")
    assert P._pid_alive(refused) is True


def test_plant_attempt_lock_keeps_a_refused_live_holder(tmp_path, monkeypatch):
    """The consumer that matters: a running attempt whose pid we may not open keeps the lock;
    nothing is recorded LOST and the marker stays."""
    live = tmp_path
    marker = P.attempt_path(live)
    marker.parent.mkdir(parents=True)
    marker.write_text(json.dumps({"pid": 54228, "commit": "a" * 40, "on": "2026-12-04",
                                  "session": "elevated"}), encoding="utf-8")
    monkeypatch.setattr(P, "_open_state", _probe("REFUSED", err=5), raising=False)
    monkeypatch.setattr(P, "_created_at", lambda pid: None, raising=False)
    monkeypatch.setattr(P.os, "name", "nt")
    assert P.running_attempt(live) is not None
    assert P.lost_attempt(live) is None
    with pytest.raises(P.AttemptRunning):
        with P.attempt_lock(live, "b" * 40, on="2026-12-04", session="me"):
            pass
    assert marker.exists()


def test_plant_wait_line_does_not_call_a_refused_holder_gone(tmp_path, monkeypatch):
    G._write_holder(tmp_path, 0, "scripts/mc_f21_commit_route.py")
    rec = json.loads(G.holder_path(tmp_path, 0).read_text(encoding="utf-8"))
    rec["pid"] = 54228
    G.holder_path(tmp_path, 0).write_text(json.dumps(rec), encoding="utf-8")
    monkeypatch.setattr(P, "_open_state", _probe("REFUSED", err=5), raising=False)
    monkeypatch.setattr(P, "_created_at", lambda pid: None, raising=False)
    monkeypatch.setattr(P.os, "name", "nt")
    line = G.wait_line(tmp_path, cap=1, label="x", waited_s=5)
    assert "(PID gone)" not in line and "pid 54228" in line


def test_plant_reused_pid_newer_than_the_record_reads_dead(tmp_path, monkeypatch):
    """What the mechanism does that the check does not require: a pid alive NOW but created after
    the record was written is not the record's writer (a reused pid, LWN 794707)."""
    monkeypatch.setattr(P, "_open_state", _probe("REFUSED", err=5), raising=False)
    monkeypatch.setattr(P, "_created_at", lambda pid: 2_000.0, raising=False)
    monkeypatch.setattr(P.os, "name", "nt")
    assert P._pid_alive(54228, written_at=1_000.0) is False
    assert P._pid_alive(54228, written_at=3_000.0) is True


# ---------------------------------------------------------------- twins (GREEN on HEAD and after)

def test_twin_own_pid_reads_alive():
    assert P._pid_alive(os.getpid()) is True


def test_twin_nonexistent_pid_reads_dead():
    assert P._pid_alive(999_996) is False
    assert P._pid_alive(0) is False


def test_twin_dead_marker_is_still_lost(tmp_path):
    """A marker whose pid does not exist is still a LOST attempt, and the lock is taken."""
    live = tmp_path
    marker = P.attempt_path(live)
    marker.parent.mkdir(parents=True)
    marker.write_text(json.dumps({"pid": 999_996, "commit": "a" * 40, "on": "2026-12-04",
                                  "session": "gone"}), encoding="utf-8")
    assert P.running_attempt(live) is None
    assert P.lost_attempt(live) is not None


def test_twin_own_holder_reads_held(tmp_path):
    G._write_holder(tmp_path, 0, "x")
    assert G.holders(tmp_path, 1)[0]["state"] == "HELD"
    assert "(PID gone)" not in G.wait_line(tmp_path, cap=1, label="x", waited_s=1)
