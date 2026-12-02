"""F119 / CL-1031: the SessionStart hook must not name a RESUMED session's own
process as another live session under its name.

The shape is MEASURED (the register row, 2026-12-02 ~16:55Z): after a restart
every resumed builder was told "NAME COLLISION: 1 other live session(s) also
run as <name> (pid <its own pid>)". A resume gives the hook event a NEW
session id, while the registry entry (one file per claude.exe pid) keeps the
ORIGINAL one, so `collision_lines` matched no entry as its own and counted
itself. The commit route finds its actor by process ancestry
(`session_identity.observed`) and was not fooled; the hook now does the same.

The registry entries use this process's parent (an ancestor, standing in for
the session's claude.exe) and a child process (alive, NOT an ancestor,
standing in for a real second window), so the liveness test passes on any
machine. Research note `research/R-CL1031-resumed-session-collision.md`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from adaptive_apex.governance import session_identity as SI
from tools.hooks import session_start as H


def _entry(reg, pid, name, sid, **extra):
    reg.mkdir(exist_ok=True)
    body = {"pid": pid, "name": name, "nameSource": "user", "sessionId": sid,
            "procStart": SI.creation_time(pid), "entrypoint": "cli", "kind": "interactive"}
    body.update(extra)
    (reg / f"{pid}.json").write_text(json.dumps(body), encoding="utf-8")


@pytest.fixture
def other_window():
    """A live process that is not an ancestor of this one: a second window."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    try:
        yield p.pid
    finally:
        p.kill()
        p.wait()


def _collisions(out):
    return [l for l in out if l.startswith("NAME COLLISION")]


def test_red_plant_a_resumed_session_is_not_its_own_namesake(tmp_path):
    """The row's shape: the registry entry is this session's ancestor and
    carries the ORIGINAL session id; the resumed hook event carries a new one.
    HEAD prints 'NAME COLLISION: 1 other live session(s) also run as A14 (pid
    <own>)'."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A14", "sid-original")
    out = H.collision_lines({"session_id": "sid-resumed", "source": "resume"}, "A14", str(reg))
    assert _collisions(out) == [], out


def test_green_twin_a_fresh_start_matched_by_session_id_prints_nothing(tmp_path):
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A14", "sid-same")
    out = H.collision_lines({"session_id": "sid-same"}, "A14", str(reg))
    assert _collisions(out) == [], out


def test_a_real_second_window_is_still_named_after_a_resume(tmp_path, other_window):
    """The mechanism must not silence a REAL collision: a live namesake that is
    not this session's ancestor is printed, and only that one."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A14", "sid-original")
    _entry(reg, other_window, "A14", "sid-other")
    out = _collisions(H.collision_lines({"session_id": "sid-resumed", "source": "resume"}, "A14", str(reg)))
    assert len(out) == 1 and f"pid {other_window})" in out[0], out
    assert str(os.getppid()) not in out[0].split("(pid ")[1], out


def test_the_hook_and_the_route_give_one_answer_after_a_resume(tmp_path, other_window):
    """R4 (a), as CL-883 pinned for viewers: whatever the route counts against
    the actor found by ancestry, the hook prints."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A14", "sid-original")
    for with_other in (False, True):
        if with_other:
            _entry(reg, other_window, "A14", "sid-other")
        es, _ = SI.read_registry(str(reg))
        r = SI.reading("A14", es, SI.ancestors(os.getpid(), SI.process_table()),
                       refuse_namesakes=True)
        hook = bool(_collisions(H.collision_lines({"session_id": "sid-resumed", "source": "resume"}, "A14", str(reg))))
        assert hook == (r.refusal is not None), (with_other, r.word, r.refusal)


@pytest.mark.parametrize("source", ["resume", "clear", "compact"])
def test_every_source_of_a_session_that_already_ran_finds_itself(tmp_path, source):
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A14", "sid-original")
    out = H.collision_lines({"session_id": "sid-new", "source": source}, "A14", str(reg))
    assert _collisions(out) == [], (source, out)


@pytest.mark.parametrize("source", ["startup", None])
def test_a_fresh_start_does_not_take_an_ancestor_entry_as_itself(tmp_path, source):
    """At a fresh start the session's own file may not be written yet, and the
    nearest ancestor entry may be an OUTER session that launched this one. Its
    namesake is a real collision, read as before (CL-883's twin)."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A14", "sid-outer")
    ev = {"session_id": "sid-new"} if source is None else {"session_id": "sid-new", "source": source}
    assert len(_collisions(H.collision_lines(ev, "A14", str(reg)))) == 1
