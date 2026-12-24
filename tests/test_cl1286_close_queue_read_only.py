"""F296 / CL-1286: `tools/close_queue.py status` and `report` are reads. Neither starts the close runner nor writes
a file; each says whether a runner is alive and, when work waits with none alive, names the one act that starts it,
`tools/close_queue.py start`. The recovery a read used to carry stays with the acts: `submit`, `wait` (the armed
finish notice) and `start`. Note: `research/R-CL1286-status-read-only.md`."""
from __future__ import annotations

import json
import os
import types

import pytest

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import session_binding as SB
from tools import close_queue as TCQ

NODE = "tests/test_x.py::test_y"


def _rec(tmp_path):
    return tmp_path / CQ.RECORD_REL


def _queued(path, jid="F1-x-1", cluster="F1-X"):
    CQ.write(path, {"event": "submitted", "id": jid, "cluster": cluster, "session": "S", "at_head": "abc",
                    "t": "2026-11-10T00:00:00Z"})


def _done_red(path, jid="F2-y-1"):
    _queued(path, jid, "F2-Y")
    CQ.write(path, {"event": "started", "id": jid, "pid": 1, "output": "o", "t": "2026-11-09T23:00:00Z"})
    CQ.write(path, {"event": "finished", "id": jid, "outcome": CQ.NOT_CLOSED, "lines": [],
                    "causes": [{"label": "PEER", "red": NODE, "evidence": "e", "session": "S-P"}],
                    "attempt": 1, "t": "2026-11-10T00:00:00Z"})


@pytest.fixture
def launched(tmp_path, monkeypatch):
    """Every start the tool would make, recorded instead of made; the live root is the tmp tree."""
    calls = []
    monkeypatch.setattr(TCQ, "_live", lambda: tmp_path)
    monkeypatch.setattr(TCQ, "launch", lambda home, script: calls.append((str(home), script)))
    return calls


def _files(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def _status(**kw):
    return types.SimpleNamespace(session=kw.get("session"), all=kw.get("all", False))


# ------------------------------------------------------------------ RED plants: a read must not act
def test_status_never_starts_the_runner_while_work_waits_and_the_lock_is_free(tmp_path, launched):
    _queued(_rec(tmp_path))
    assert TCQ.cmd_status(_status()) == 0
    assert launched == []


def test_report_never_starts_the_runner_while_work_waits_and_the_lock_is_free(tmp_path, launched):
    _queued(_rec(tmp_path))
    assert TCQ.cmd_report(types.SimpleNamespace(ack=False, by=None)) == 0
    assert launched == []


def test_status_and_report_write_no_file_at_all(tmp_path, launched):
    path = _rec(tmp_path)
    _queued(path)
    _done_red(path)
    before = {p: (tmp_path / p).read_bytes() for p in _files(tmp_path)}
    TCQ.cmd_status(_status(all=True))
    TCQ.cmd_report(types.SimpleNamespace(ack=False, by=None))
    after = {p: (tmp_path / p).read_bytes() for p in _files(tmp_path)}
    assert after == before                                      # no lock file, no peer draft, no record row


def test_status_names_a_down_runner_with_work_waiting_and_the_act_that_starts_it(tmp_path, launched, capsys):
    _queued(_rec(tmp_path))
    _queued(_rec(tmp_path), "F3-z-1", "F3-Z")
    assert TCQ.cmd_status(_status()) == 0
    out = capsys.readouterr().out
    assert "RUNNER: DOWN, 2 close(s) waiting" in out and "tools/close_queue.py start" in out


def test_report_without_ack_names_the_peer_draft_it_has_not_written(tmp_path, launched, capsys):
    _done_red(_rec(tmp_path))
    TCQ.cmd_report(types.SimpleNamespace(ack=False, by=None))
    out = capsys.readouterr().out
    assert "PEER draft for" in out and "--ack" in out
    assert not list(tmp_path.joinpath(CQ.RUNS_REL).glob("*-peer1.json"))


def test_the_runner_handover_failure_names_the_acts_that_start_one_not_any_command():
    import inspect
    src = inspect.getsource(TCQ.run_runner)
    assert "the next command starts one" not in src
    assert "close_queue.py start" in src


def test_status_help_and_the_module_doc_say_it_is_a_read():
    ap_help = TCQ.__doc__
    assert "Every command but `cancel` starts the runner" not in ap_help
    assert "start" in ap_help and "never starts the runner" in ap_help


# ------------------------------------------------------------------ GREEN twins: the acts still recover the queue
def test_start_starts_the_runner_when_work_waits_and_the_lock_is_free(tmp_path, launched, capsys):
    _queued(_rec(tmp_path))
    assert TCQ.cmd_start(types.SimpleNamespace()) == 0
    assert len(launched) == 1
    assert "STARTED" in capsys.readouterr().out


def test_start_starts_nothing_when_no_work_waits(tmp_path, launched, capsys):
    assert TCQ.cmd_start(types.SimpleNamespace()) == 0
    assert launched == []
    assert "nothing waits" in capsys.readouterr().out


def test_start_starts_nothing_while_a_runner_holds_the_lock(tmp_path, launched, capsys):
    _queued(_rec(tmp_path))
    held = TCQ._try_runner_lock(tmp_path)
    try:
        assert TCQ.cmd_start(types.SimpleNamespace()) == 0
    finally:
        held.close()
    assert launched == []
    assert "already holds the lock" in capsys.readouterr().out


def test_wait_still_starts_a_runner_for_waiting_work(tmp_path, launched):
    _queued(_rec(tmp_path))
    assert TCQ.cmd_wait(types.SimpleNamespace(by="amos-assistant"), poll=0, max_polls=1) == 3
    assert len(launched) == 1


def test_report_ack_writes_the_relay_and_the_peer_draft_and_still_starts_nothing(tmp_path, launched, capsys):
    path = _rec(tmp_path)
    _queued(path)
    _done_red(path)
    assert TCQ.cmd_report(types.SimpleNamespace(ack=True, by="amos-assistant")) == 0
    assert CQ.fold(CQ.read(path))["F2-y-1"].reported
    assert list(tmp_path.joinpath(CQ.RUNS_REL).glob("F2-y-1-peer1.json"))
    assert launched == []


def test_status_reads_a_live_stamped_runner_as_up(tmp_path, launched, capsys):
    _queued(_rec(tmp_path))
    stamp = tmp_path / SB.RUNNER_STAMP_REL
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(json.dumps({"pid": os.getpid(), "create_time": TCQ._create_time(os.getpid())}))
    TCQ.cmd_status(_status())
    assert f"RUNNER: UP (pid {os.getpid()})" in capsys.readouterr().out


def test_status_reads_a_stale_stamp_as_down_and_an_empty_queue_as_idle(tmp_path, launched, capsys):
    stamp = tmp_path / SB.RUNNER_STAMP_REL
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(json.dumps({"pid": os.getpid(), "create_time": 1.0}))     # a pid reused since
    TCQ.cmd_status(_status())
    assert "RUNNER: IDLE, nothing waiting" in capsys.readouterr().out
    _queued(_rec(tmp_path))
    TCQ.cmd_status(_status())
    assert "RUNNER: DOWN, 1 close(s) waiting" in capsys.readouterr().out


def test_an_unreadable_stamp_reads_as_unknown_never_as_up(tmp_path, launched, capsys):
    _queued(_rec(tmp_path))
    stamp = tmp_path / SB.RUNNER_STAMP_REL
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text("{not json")
    TCQ.cmd_status(_status())
    out = capsys.readouterr().out
    assert "RUNNER: UNKNOWN" in out and "UP" not in out.split("RUNNER:")[1].split("\n")[0]
