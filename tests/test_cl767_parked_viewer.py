"""CL-767 (F119, session A10): a terminal only DISPLAYING a background session
is not a second session doing work under its name.

The registry shapes are MEASURED, not invented:
  * 2026-11-17 13:36Z (the register row): ~/.claude/sessions/11548.json
    {"name":"amos-assistant","kind":"interactive","parkedJobId":"3d7fb0eb"},
    80476.json {"kind":"bg","jobId":"3d7fb0eb"}; the parked id EQUALS the job.
  * 2026-11-18 17:20Z (this build): 25584.json {"kind":"interactive",
    "parkedJobId":"a8cd58dd"}, 45420.json {"kind":"bg","jobId":"4d40a3f0"};
    the daemon respawned the job 30 s after the terminal parked, so the parked
    id names a job that no longer exists. A fix keyed on equality misses this.
"""
from __future__ import annotations

import json

from adaptive_apex.governance import session_identity as SI


def _ent(pid, name, *, kind, job=None, parked=None, start=1000):
    return SI.Entry(f"{pid}.json", pid, name, "user", f"sid-{pid}", start,
                    "cli", kind=kind, job_id=job, parked_job_id=parked)


def _alive(*pids):
    return lambda e: e.pid in pids


def _read(actor_pid, es, session="amos-assistant"):
    return SI.reading(session, es, [9, actor_pid, 1], _alive(*(e.pid for e in es)),
                      refuse_namesakes=True)


# ------------------------------------------------------------------ the plants
def test_plant_the_row_a_viewer_parked_on_the_actors_own_job_does_not_refuse_it():
    es = [_ent(80476, "amos-assistant", kind="bg", job="3d7fb0eb"),
          _ent(11548, "amos-assistant", kind="interactive", parked="3d7fb0eb")]
    r = _read(80476, es)
    assert r.refusal is None, r.refusal
    assert r.word == "DETECTED" and "pid 11548" in r.detections[0] and "parked" in r.detections[0]


def test_plant_today_a_viewer_parked_on_a_respawned_job_does_not_refuse_it():
    es = [_ent(45420, "amos-assistant", kind="bg", job="4d40a3f0"),
          _ent(25584, "amos-assistant", kind="interactive", parked="a8cd58dd")]
    r = _read(45420, es)
    assert r.refusal is None, r.refusal
    assert "pid 25584" in r.detections[0] and "a8cd58dd" in r.detections[0]


# ------------------------------------------------------------------- the twins
def test_twin_two_working_windows_under_one_name_are_still_refused():
    es = [_ent(100, "A1", kind="interactive"), _ent(300, "A1", kind="interactive")]
    r = _read(100, es, "A1")
    assert r.word == "REFUSED" and "pid 300" in r.refusal


def test_twin_a_bg_session_beside_a_working_window_is_still_refused():
    es = [_ent(45420, "amos-assistant", kind="bg", job="4d40a3f0"),
          _ent(25584, "amos-assistant", kind="interactive")]
    assert _read(45420, es).word == "REFUSED"


def test_twin_the_parked_viewer_itself_acting_is_still_refused():
    """The exemption is for the OTHER entry only. A parked terminal that does
    work while the bg session also lives is two writers: the viewer is refused."""
    es = [_ent(45420, "amos-assistant", kind="bg", job="4d40a3f0"),
          _ent(25584, "amos-assistant", kind="interactive", parked="a8cd58dd")]
    r = _read(25584, es)
    assert r.word == "REFUSED" and "pid 45420" in r.refusal


def test_twin_two_parked_viewers_acting_still_refuse_each_other():
    es = [_ent(1, "A3", kind="interactive", parked="j1"), _ent(2, "A3", kind="interactive", parked="j2")]
    assert _read(1, es, "A3").word == "REFUSED"


def test_a_bg_entry_carrying_a_parked_id_is_not_a_viewer():
    """Only an interactive terminal displays; a field on a bg entry is not read as parking."""
    es = [_ent(1, "A3", kind="bg", job="j1"), _ent(2, "A3", kind="bg", job="j2", parked="j1")]
    assert _read(1, es, "A3").word == "REFUSED"


def test_the_registry_reads_kind_job_and_parked_job(tmp_path):
    reg = tmp_path / "sessions"
    reg.mkdir()
    (reg / "25584.json").write_text(json.dumps({"pid": 25584, "name": "amos-assistant", "nameSource": "user",
        "sessionId": "s", "procStart": "1", "kind": "interactive", "parkedJobId": "a8cd58dd"}), encoding="utf-8")
    (reg / "45420.json").write_text(json.dumps({"pid": 45420, "name": "amos-assistant", "nameSource": "user",
        "sessionId": "t", "procStart": "2", "kind": "bg", "jobId": "4d40a3f0"}), encoding="utf-8")
    es, unread = SI.read_registry(str(reg))
    by = {e.pid: e for e in es}
    assert unread == []
    assert (by[25584].kind, by[25584].parked_job_id, by[25584].parked) == ("interactive", "a8cd58dd", True)
    assert (by[45420].kind, by[45420].job_id, by[45420].parked) == ("bg", "4d40a3f0", False)


def test_plant_end_to_end_the_measured_registry_files_do_not_refuse_the_bg_session(tmp_path):
    """The 2026-11-18 files, as read from disk: HEAD refuses the bg session
    ('1 other live session(s) also run as ...'), which is the defect."""
    reg = tmp_path / "sessions"
    reg.mkdir()
    (reg / "25584.json").write_text(json.dumps({"pid": 25584, "name": "amos-assistant", "nameSource": "user",
        "sessionId": "0855f23c", "procStart": "134394906551460686", "kind": "interactive",
        "entrypoint": "cli", "parkedJobId": "a8cd58dd"}), encoding="utf-8")
    (reg / "45420.json").write_text(json.dumps({"pid": 45420, "name": "amos-assistant", "nameSource": "user",
        "sessionId": "4310ea77", "procStart": "134394906856859820", "kind": "bg", "entrypoint": "cli",
        "jobId": "4d40a3f0"}), encoding="utf-8")
    es, _ = SI.read_registry(str(reg))
    r = SI.reading("amos-assistant", es, [9, 45420, 1], lambda e: True, refuse_namesakes=True)
    assert r.refusal is None, r.refusal
