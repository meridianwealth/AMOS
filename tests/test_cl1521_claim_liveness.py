"""F247 / CL-1521: the claims board reads when each holder and waiter last ACTED.

The gap: a claim row carried only a date (`on`) and nothing read when the session behind a hold or a wait last
did anything, so a dead holder or waiter read exactly like a live one until a person noticed. The estate already
records liveness in two places the board never read: the PreToolUse hook's heartbeat (one row per Claude Code
window per UTC hour, `hook_liveness.RECORD_REL`) and the turn-end declarations (`session_state.STATES_REL`).

Plants (RED on HEAD 3d00e78cd): a claim row carries no time of day; nothing reads a silent holder as silent, a
dead waiter as silent, or a key with no evidence as UNMEASURED. Twins: rows without `at` still fold and decide
exactly as before; a session acting now reads ACTING.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

NOW = "2026-12-22T19:30:00Z"


def _write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")


def _live(tmp_path):
    """A live-shaped root: the claims ledger at LEDGER_REL, the two liveness stores beside it."""
    from adaptive_apex.governance import hook_liveness as HL, session_state as SS
    live = tmp_path / "live"
    ledger = str(live / FCL.LEDGER_REL)
    beats = str(live / HL.RECORD_REL)
    states = str(live / SS.STATES_REL)
    return str(live), ledger, beats, states


def _beat(sid, at):
    return {"at": at, "class": "shell", "hour": at[:13], "kind": "hook_heartbeat", "session_id": sid,
            "tool": "Bash"}


def _state(session, sid, at, state="RUNNABLE"):
    return {"act": "declared", "at": at, "on": at[:10], "session": session, "session_id": sid, "state": state,
            "detail": "x", "prompt_id": "p"}


# ----------------------------------------------------------------------------------------------------------
# PLANT 1 (RED on HEAD): a claim row carries the time of day it was written, threaded in from the CLI edge
# ----------------------------------------------------------------------------------------------------------

def test_plant_claim_and_release_rows_carry_their_time(tmp_path):
    led = str(tmp_path / "claims.jsonl")
    FCL.claim(led, "S1", "F1", ["a.py"], on="2026-12-22", at="2026-12-22T09:15:00Z", context="ctx-1")
    FCL.claim(led, "S2", "F2", ["a.py"], on="2026-12-22", at="2026-12-22T09:20:00Z", context="ctx-2")
    FCL.release(led, "S1", "F1", on="2026-12-22", at="2026-12-22T10:00:00Z")
    rows = FCL.load(led)
    assert [r["verb"] for r in rows] == ["claim", "wait", "release"]
    assert [r.get("at") for r in rows] == ["2026-12-22T09:15:00Z", "2026-12-22T09:20:00Z",
                                           "2026-12-22T10:00:00Z"]
    st = FCL.fold(rows)
    # the fold keeps, per key, the newest row's time and window: what a liveness reader starts from
    assert st.acted[("S2", "F2")] == {"at": "2026-12-22T09:20:00Z", "on": "2026-12-22", "context": "ctx-2"}
    assert ("S1", "F1") not in st.acted


# ----------------------------------------------------------------------------------------------------------
# PLANT 2 (RED on HEAD): a holder silent for ten hours and a dead waiter read as SILENT, with the hours
# ----------------------------------------------------------------------------------------------------------

def _fixture(tmp_path):
    live, ledger, beats, states = _live(tmp_path)
    _write(ledger, [
        {"verb": "claim", "session": "DEAD", "cluster": "FD", "units": ["a.py"], "on": "2026-12-22",
         "context": "w-dead", "head": "", "researched_at": "", "alone": False},
        {"verb": "claim", "session": "LIVE", "cluster": "FL", "units": ["b.py"], "on": "2026-12-22",
         "context": "w-live-old", "head": "", "researched_at": "", "alone": False},
        {"verb": "wait", "session": "GONE", "cluster": "FG", "units": ["a.py"], "on": "2026-12-21",
         "holders": [["DEAD", "FD"]], "alone": False},
        {"verb": "claim", "session": "NOBODY", "cluster": "FN", "units": ["c.py"], "on": "2026-12-20",
         "head": "", "researched_at": "", "alone": False},
    ])
    _write(beats, [
        _beat("w-dead", "2026-12-22T09:05:00+00:00"),
        _beat("w-gone", "2026-12-21T08:00:00+00:00"),
        # LIVE cleared: its new window is unknown to the claim row but known to its declarations
        _beat("w-live-new", "2026-12-22T19:02:00+00:00"),
    ])
    _write(states, [
        _state("DEAD", "w-dead", "2026-12-22T09:30:00Z", "WAITING-EVENT"),
        _state("GONE", "w-gone", "2026-12-21T08:10:00Z", "WAITING-EVENT"),
        _state("LIVE", "w-live-new", "2026-12-22T19:10:00Z", "RUNNABLE"),
    ])
    return live, ledger


def test_plant_silent_holder_and_dead_waiter_read_silent(tmp_path):
    from adaptive_apex.governance import claim_liveness as CLV
    live, ledger = _fixture(tmp_path)
    st = FCL.fold(FCL.load(ledger))
    got = {(r.session, r.cluster): r for r in CLV.read_live(live, st, now=NOW)}
    dead = got[("DEAD", "FD")]
    assert dead.role == "HELD" and dead.verdict == CLV.SILENT
    assert dead.last_seen == "2026-12-22T09:30:00Z" and dead.source == "turn"
    assert dead.silent_h == pytest.approx(10.0)
    assert dead.declared == "WAITING-EVENT"
    gone = got[("GONE", "FG")]
    assert gone.role == "WAITING" and gone.verdict == CLV.SILENT and gone.silent_h > 24
    nobody = got[("NOBODY", "FN")]
    assert nobody.verdict == CLV.UNMEASURED and nobody.last_seen is None


def test_plant_status_prints_each_keys_last_act(tmp_path, capsys):
    from tools import fold_claim as TOOL
    live, ledger = _fixture(tmp_path)
    rc = TOOL.main(["status"], repo=live, ledger=ledger, now=NOW)
    out = capsys.readouterr().out
    assert rc == 0
    assert "last acted 2026-12-22T09:30:00Z (turn end), silent 10.0h, declared WAITING-EVENT" in out
    assert "UNMEASURED: no heartbeat, turn end or timed row" in out


# ----------------------------------------------------------------------------------------------------------
# TWINS (green on HEAD and after): old rows fold as before; a session acting now reads ACTING
# ----------------------------------------------------------------------------------------------------------

def test_twin_rows_without_at_fold_and_decide_as_before(tmp_path):
    rows = [
        {"verb": "claim", "session": "S1", "cluster": "F1", "units": ["a.py"], "on": "2026-10-01",
         "head": "", "researched_at": "", "alone": False},
        {"verb": "wait", "session": "S2", "cluster": "F2", "units": ["a.py"], "on": "2026-10-01",
         "holders": [["S1", "F1"]], "alone": False},
    ]
    st = FCL.fold(rows)
    assert set(st.active) == {("S1", "F1")} and set(st.waiting) == {("S2", "F2")}
    d = FCL.decide(st, "S3", "F3", ["a.py"])
    assert d.verb == "wait" and ["S1", "F1"] in d.holders


def test_twin_acting_session_reads_acting(tmp_path):
    from adaptive_apex.governance import claim_liveness as CLV
    live, ledger = _fixture(tmp_path)
    st = FCL.fold(FCL.load(ledger))
    got = {(r.session, r.cluster): r for r in CLV.read_live(live, st, now=NOW)}
    lv = got[("LIVE", "FL")]
    # the claim row named an old window; the session's NEWEST window is found through its declarations
    assert lv.verdict == CLV.ACTING and lv.last_seen == "2026-12-22T19:10:00Z"
    assert lv.declared == "RUNNABLE"


def test_reader_reads_no_clock(tmp_path):
    """S8: `now` is an argument; the same stores and the same `now` give the same reading."""
    from adaptive_apex.governance import claim_liveness as CLV
    live, ledger = _fixture(tmp_path)
    st = FCL.fold(FCL.load(ledger))
    a = CLV.read_live(live, st, now=NOW)
    b = CLV.read_live(live, st, now=NOW)
    assert a == b
    later = {(r.session, r.cluster): r for r in CLV.read_live(live, st, now="2026-12-22T21:30:00Z")}
    assert later[("DEAD", "FD")].silent_h == pytest.approx(12.0)


def test_a_declaration_from_an_earlier_window_is_not_the_sessions_state():
    """A session that cleared: its last turn end (WAITING-CLEAR) was made in the OLD window, and the new window
    has beaten since without ending a turn. The reading is ACTING with no declared state, never WAITING-CLEAR
    (seen on the live board 2026-12-22 for A14 itself)."""
    from adaptive_apex.governance import claim_liveness as CLV
    st = FCL.fold([{"verb": "claim", "session": "S", "cluster": "F", "units": ["a.py"], "on": "2026-12-22",
                    "context": "w-old", "head": "", "researched_at": "", "alone": False}])
    r, = CLV.read(st, now=NOW, beats=[_beat("w-new", "2026-12-22T19:12:00+00:00")],
                  states=[_state("S", "w-old", "2026-12-22T18:17:00Z", "WAITING-CLEAR"),
                          _state("S", "w-new", "2026-12-22T19:00:00Z", "RUNNABLE")][:1]
                  + [{"act": "declared", "at": "2026-12-22T18:00:00Z", "session": "S", "session_id": "w-new",
                      "state": "RUNNABLE"}])
    assert r.verdict == CLV.ACTING and r.source == "beat" and r.declared is None
    assert "declared" not in CLV.words(r)
