"""CL-883 (F119, session A10): the SessionStart hook's NAME COLLISION line and
the route's identity reading are two owners of one question -- does another
live session run under this name? -- and they must give one answer.

CL-767 taught the route (`session_identity.reading`) that a terminal parked on
a background job is a VIEWER, not a second session doing work. The hook
(`tools/hooks/session_start.py` `collision_lines`) kept its own copy of the
count and still called the viewer a collision. The shape is MEASURED, from the
register row: 2026-11-19 ~15:10Z, the bg A1 was pid 22324 on job 8d7b92a1's
successor, and pid 14088 was an interactive "A1" with parkedJobId 025363e5.
`live_reading('A1', refuse_namesakes=True)` read DETECTED with no refusal,
while `collision_lines` named pid 14088 a collision.

The registry entries below use this process and its parent so that the hook's
own liveness test (`is_alive`, pid plus creation time) passes on any machine.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.governance import session_identity as SI
from tools.hooks import session_start as H


def _entry(reg, pid, name, sid, **extra):
    reg.mkdir(exist_ok=True)
    body = {"pid": pid, "name": name, "nameSource": "user", "sessionId": sid,
            "procStart": SI.creation_time(pid), "entrypoint": "cli"}
    body.update(extra)
    (reg / f"{pid}.json").write_text(json.dumps(body), encoding="utf-8")


def _lines(reg, sid, name="A1"):
    return H.collision_lines({"session_id": sid}, name, str(reg))


def _route(reg, actor_pid, name="A1"):
    es, _ = SI.read_registry(str(reg))
    return SI.reading(name, es, [actor_pid], refuse_namesakes=True)


# ------------------------------------------------------------------ the plants
def test_plant_the_row_a_parked_viewer_is_not_printed_a_collision(tmp_path):
    """The row's shape: the bg session starts while an interactive terminal of
    the same name is parked on a job. HEAD prints 'NAME COLLISION: 1 other live
    session(s) also run as A1 (pid <viewer>)'."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-bg", kind="bg", jobId="025363e5")
    _entry(reg, os.getppid(), "A1", "sid-view", kind="interactive", parkedJobId="025363e5")
    out = _lines(reg, "sid-bg")
    assert not any(l.startswith("NAME COLLISION") for l in out), out


def test_plant_a_viewer_parked_on_a_respawned_job_is_not_a_collision(tmp_path):
    """CL-767's second measured shape: the parked id names a job the daemon
    has since respawned under another id."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-bg", kind="bg", jobId="4d40a3f0")
    _entry(reg, os.getppid(), "A1", "sid-view", kind="interactive", parkedJobId="a8cd58dd")
    assert not any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-bg"))


def test_plant_the_hook_and_the_route_give_one_answer(tmp_path):
    """R4 (a): two owners of one question. Whatever the route counts against
    the actor, the hook prints, and nothing else."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-bg", kind="bg", jobId="025363e5")
    _entry(reg, os.getppid(), "A1", "sid-view", kind="interactive", parkedJobId="025363e5")
    r = _route(reg, os.getpid())
    collides = any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-bg"))
    assert collides == (r.refusal is not None), (r.word, r.refusal, r.detections)


# ------------------------------------------------------------------- the twins
def test_twin_a_viewer_is_still_named_so_the_operator_sees_it(tmp_path):
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-bg", kind="bg", jobId="025363e5")
    _entry(reg, os.getppid(), "A1", "sid-view", kind="interactive", parkedJobId="025363e5")
    out = _lines(reg, "sid-bg")
    named = [l for l in out if str(os.getppid()) in l]
    assert named and "viewer" in named[0] and "025363e5" in named[0] and "CL-767" in named[0], out


def test_twin_two_working_windows_are_still_a_collision(tmp_path):
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-a", kind="interactive")
    _entry(reg, os.getppid(), "A1", "sid-b", kind="interactive")
    out = _lines(reg, "sid-a")
    assert out and out[0].startswith(f"NAME COLLISION: 1 other live session(s) also run as A1 (pid {os.getppid()})")


def test_twin_a_bg_session_beside_a_working_window_is_still_a_collision(tmp_path):
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-bg", kind="bg", jobId="025363e5")
    _entry(reg, os.getppid(), "A1", "sid-w", kind="interactive")
    assert any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-bg"))


def test_twin_the_viewer_itself_starting_sees_the_bg_session_as_a_collision(tmp_path):
    """The exemption is for the OTHER entry only, as in the route: a parked
    terminal that starts work while the bg session lives is a second writer."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-view", kind="interactive", parkedJobId="025363e5")
    _entry(reg, os.getppid(), "A1", "sid-bg", kind="bg", jobId="025363e5")
    out = _lines(reg, "sid-view")
    assert out and out[0].startswith(f"NAME COLLISION: 1 other live session(s) also run as A1 (pid {os.getppid()})")
    assert _route(reg, os.getpid()).refusal is not None


def test_twin_a_bg_entry_carrying_a_parked_id_is_not_a_viewer(tmp_path):
    reg = tmp_path / "sessions"
    _entry(reg, os.getpid(), "A1", "sid-1", kind="bg", jobId="j1")
    _entry(reg, os.getppid(), "A1", "sid-2", kind="bg", jobId="j2", parkedJobId="j1")
    assert any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-1"))


def test_twin_own_entry_not_yet_registered_counts_working_windows_only(tmp_path):
    """At a start whose own registry file is not written yet, the hook cannot
    see whether it is itself parked. It reads as the route reads an actor that
    is not parked: a working namesake collides, a viewer does not."""
    reg = tmp_path / "sessions"
    _entry(reg, os.getppid(), "A1", "sid-view", kind="interactive", parkedJobId="025363e5")
    assert not any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-unregistered"))
    _entry(reg, os.getpid(), "A1", "sid-w", kind="interactive")
    assert any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-unregistered"))


@pytest.mark.parametrize("own_kind,own_parked,other_kind,other_parked", [
    (ok, op, xk, xp)
    for ok in ("bg", "interactive") for op in (None, "j1")
    for xk in ("bg", "interactive") for xp in (None, "j1")])
def test_the_hook_agrees_with_the_route_on_every_cell(tmp_path, own_kind, own_parked, other_kind, other_parked):
    """Every cell of actor kind x actor parking x other kind x other parking:
    the hook's collision line exists exactly when the route refuses."""
    reg = tmp_path / "sessions"
    own = {"kind": own_kind, **({"parkedJobId": own_parked} if own_parked else {})}
    oth = {"kind": other_kind, **({"parkedJobId": other_parked} if other_parked else {})}
    _entry(reg, os.getpid(), "A1", "sid-own", **own)
    _entry(reg, os.getppid(), "A1", "sid-oth", **oth)
    r = _route(reg, os.getpid())
    collides = any(l.startswith("NAME COLLISION") for l in _lines(reg, "sid-own"))
    assert collides == (r.refusal is not None), (own, oth, r.word)
