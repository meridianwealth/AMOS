"""F151 / CL-632: the close finish notice re-arms itself.

PLANT (red on 94fbd730, where nothing ran a wait but a person): in the
assistant's session, with a finished close nobody has noticed and no waiter
armed, the end of a turn runs the wait, prints the relay report on stderr and
exits 2 - the documented asyncRewake wake - and records `noticed`, so the next
arm does not fire on it again.

TWINS: an engineering session never waits; an armed waiter means one is
enough; a session that has ended releases the lock (exit 0); the deadline
ends the arm before the hook's timeout; a quiet record keeps waiting. The
settings entry is one copy (`HOOK_ENTRY`), compared with the managed fold
the install will carry. Every record is a scratch one."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import git_env
from tools import close_queue as TCQ
from tools.hooks import close_rearm as RA


@pytest.fixture
def live(monkeypatch):
    base = Path(tempfile.mkdtemp(prefix="rearm_"))
    repo = base / "live"
    repo.mkdir()
    env = git_env.scratch_env(repo)
    for args in (["init", "-q", "-b", "work"], ["config", "user.name", "t"],
                 ["config", "user.email", "t@example.invalid"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)
    monkeypatch.setattr(TCQ, "_live", lambda: repo)
    monkeypatch.setattr(TCQ, "ensure_runner", lambda live=None: False)
    yield repo
    shutil.rmtree(base, ignore_errors=True)


def _finished(live, jid="F9-a-1", outcome=CQ.NOT_CLOSED):
    path = live / CQ.RECORD_REL
    CQ.write(path, {"event": "submitted", "id": jid, "cluster": "F9-X", "session": "S", "at_head": "abc",
                    "t": "2026-11-11T00:00:00Z"})
    CQ.write(path, {"event": "started", "id": jid, "pid": 1, "output": "o", "t": "2026-11-11T00:01:00Z"})
    CQ.write(path, {"event": "finished", "id": jid, "outcome": outcome, "lines": [], "causes": [],
                    "attempt": 1, "t": "2026-11-11T01:00:00Z"})
    return path


def _run(live, title="amos-assistant", **kw):
    ev = {"session_id": "sid-1", "hook_event_name": "Stop"}
    if title:
        ev["session_title"] = title
    kw.setdefault("alive", lambda: True)
    kw.setdefault("poll", 0)
    return RA.run(ev, project=str(live), live=str(live), sessions_dir=str(live / "no-sessions"), **kw)


def _bounded_wait(polls):
    def wait(a, **kw):
        return TCQ.cmd_wait(a, poll=0, max_polls=polls, **kw)
    return wait


def test_plant_a_finished_close_wakes_the_assistant_and_is_recorded_noticed(live):
    path = _finished(live)
    code, err = _run(live, wait=_bounded_wait(1))
    assert code == 2
    assert "NOT_CLOSED F9-X" in err and "report --ack" in err and "re-arms itself" in err
    assert CQ.fold(CQ.read(path))["F9-a-1"].noticed
    assert not CQ.waiter_alive(live)                               # the lock goes with the process


def test_the_next_arm_does_not_fire_on_the_same_close(live):
    _finished(live)
    assert _run(live, wait=_bounded_wait(1))[0] == 2
    assert _run(live, wait=_bounded_wait(2)) == (0, "")            # polled out: nothing new


def test_twin_an_engineering_session_never_waits(live):
    _finished(live)
    called = []
    assert _run(live, title="A7", wait=lambda *a, **k: called.append(1) or 0) == (0, "")
    assert _run(live, title=None, wait=lambda *a, **k: called.append(1) or 0) == (0, "")
    assert not called


def test_twin_an_armed_waiter_is_enough(live):
    from adaptive_apex.governance.locked_append import _lock
    _finished(live)
    lp = live / CQ.WAITER_LOCK_REL
    lp.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lp, "a+b")
    _lock(fh)
    try:
        called = []
        assert _run(live, wait=lambda *a, **k: called.append(1) or 0) == (0, "")
        assert not called
    finally:
        fh.close()


def test_a_session_that_ended_releases_the_lock_quietly(live):
    assert _run(live, alive=lambda: False, wait=_bounded_wait(5)) == (0, "")
    assert not CQ.waiter_alive(live)


def test_the_wait_returns_session_gone_and_deadline_codes(live):
    a = type("A", (), {"by": "amos-assistant"})()
    assert TCQ.cmd_wait(a, poll=0, max_polls=9, still_wanted=lambda: False) == TCQ.WAIT_SESSION_GONE
    ticks = iter([0.0, 10.0, 20.0])
    assert TCQ.cmd_wait(a, poll=0, max_polls=9, deadline_s=15, clock=lambda: next(ticks)) == TCQ.WAIT_DEADLINE


def test_a_persons_wait_is_unchanged(live):
    _finished(live)
    a = type("A", (), {"by": "amos-assistant"})()
    assert TCQ.cmd_wait(a, poll=0, max_polls=1) == 0


def test_the_arm_ends_itself_before_the_hooks_timeout():
    assert RA.ARM_DEADLINE_S < RA.HOOK_TIMEOUT_S == RA.HOOK_ENTRY["timeout"]
    assert RA.HOOK_ENTRY["asyncRewake"] is True and "async" not in RA.HOOK_ENTRY


def test_the_session_registry_names_the_pid(tmp_path):
    (tmp_path / "123.json").write_text(json.dumps({"sessionId": "sid-1", "pid": 4321, "name": "amos-assistant"}))
    (tmp_path / "9.json").write_text("{torn")
    assert RA.session_pid("sid-1", str(tmp_path)) == 4321
    assert RA.session_pid("sid-2", str(tmp_path)) is None


def test_an_error_of_its_own_exits_zero(monkeypatch):
    import io
    monkeypatch.setattr(RA, "run", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")))
    monkeypatch.setattr("sys.stdin", io.StringIO("{}"))
    assert RA.main() == 0


def test_the_project_settings_carry_the_one_entry_on_both_events():
    d = json.loads((Path(__file__).resolve().parents[1] / ".claude" / "settings.json").read_text(encoding="utf-8"))
    for event, matcher in RA.HOOK_EVENTS.items():
        found = [e for e in d["hooks"].get(event, []) if RA.HOOK_ENTRY in e.get("hooks", [])]
        assert len(found) == 1, event
        assert found[0].get("matcher") == matcher


#: CL-634, RULED by Hussain in ledger addendum 1133 ("a", "a"): exactly these six read-only commands are allowed,
#: written at A7's terminal on his "yes"; the ruling-check override stays his typed act, so no rule may name it.
RULED_ALLOW = ["Bash(py -3.14 tools/fold_clusters.py --status)",
               "Bash(py -3.14 tools/assignments.py status:*)",
               "Bash(py -3.14 tools/close_queue.py status:*)",
               "Bash(py -3.14 tools/fold_claim.py status:*)",
               "Bash(py -3.14 tools/capability_inventory.py --check:*)",
               "Bash(py -3.14 tools/agent_law.py:*)",
               # F164 / CL-679 step 3, RULED by Hussain (ledger notes 0d3eed58 and 680102f8): the lookup
               # the where skill renders, typed into .claude/settings.json by him (landed in 243d1fb3).
               "Bash(py -3.14 tools/where.py:*)"]


def test_the_project_allow_rules_are_exactly_the_ruled_seven():
    """Renamed 2026-11-13 from test_the_project_allow_rules_are_exactly_the_six_ruled_in_1133: the six of
    addendum 1133 and the seventh of F164's ruling (ledger notes 0d3eed58, 680102f8)."""
    d = json.loads((Path(__file__).resolve().parents[1] / ".claude" / "settings.json").read_text(encoding="utf-8"))
    allow = d.get("permissions", {}).get("allow", [])
    assert allow == RULED_ALLOW
    assert not any("ruling-check" in r or "claim" in r.split("fold_claim.py", 1)[-1][:7] for r in allow)
