"""F250 / CL-926 parts (1) and (2), ruled (R) by Hussain (ledger 199f1283): every turn ends declared, an undeclared
end is refused once, and a RUNNABLE end is re-prompted at most twice on one prompt, then named to amos-assistant.
`adaptive_apex/governance/session_state.py`, `tools/hooks/turn_state.py`."""
from __future__ import annotations

import json

from adaptive_apex.governance import session_state as SS
from tools.hooks import turn_state as TS

AT = "2026-11-20T15:00:00Z"


def stop(msg, *, sid="s-1", pid="p-1"):
    return {"hook_event_name": "Stop", "session_id": sid, "prompt_id": pid, "last_assistant_message": msg,
            "stop_hook_active": False}


def rows(live):
    return [json.loads(x) for x in SS.states_path(live).read_text(encoding="utf-8").splitlines()]


# ---------------------------------------------------------------- the declaration line

def test_parse_reads_the_last_declaration_and_its_detail():
    msg = "did things\nSTATE: WAITING-CLEAR\nmore\n**STATE: RUNNABLE** land the addendum, then hand-off"
    assert SS.parse(msg) == ("RUNNABLE", "land the addendum, then hand-off")
    assert SS.parse("STATE: WAITING-HUSSAIN R-CL926-3") == ("WAITING-HUSSAIN", "R-CL926-3")
    assert SS.parse("STATE: DONE") == ("DONE", "")
    assert SS.parse("STATE: WAITING-CLEAR") == ("WAITING-CLEAR", "")


def test_a_state_that_must_name_its_step_or_wait_is_undeclared_without_it():
    assert SS.parse("STATE: RUNNABLE") is None
    assert SS.parse("STATE: WAITING-HUSSAIN   ") is None
    assert SS.parse("STATE: WAITING-EVENT") is None
    assert SS.parse("no state here") is None
    assert SS.parse("STATE: SLEEPING forever") is None


# ---------------------------------------------------------------- part (1): undeclared refused once

def test_plant_an_undeclared_turn_end_is_refused(tmp_path):
    """RED plant: the fault is a turn that ends with no declared state and is let stop."""
    out = SS.on_stop(stop("all done, bye"), session="A15", live=tmp_path, at=AT)
    assert out.get("decision") == "block"
    assert "STATE: RUNNABLE" in out["reason"]
    assert rows(tmp_path)[-1]["act"] == SS.REFUSED_UNDECLARED


def test_twin_a_declared_waiting_turn_stops_and_is_recorded(tmp_path):
    """GREEN twin: same path, healthy: a declared wait stops with no block and its state is on the record."""
    out = SS.on_stop(stop("STATE: WAITING-HUSSAIN R-CL926-3"), session="A15", live=tmp_path, at=AT)
    assert out == {}
    r = rows(tmp_path)[-1]
    assert (r["act"], r["state"], r["detail"], r["session"], r["on"]) == (
        SS.DECLARED, "WAITING-HUSSAIN", "R-CL926-3", "A15", "2026-11-20")


def test_an_undeclared_end_is_refused_once_then_let_stop_never_held(tmp_path):
    SS.on_stop(stop("no state"), session="A15", live=tmp_path, at=AT)
    out = SS.on_stop(stop("still no state"), session="A15", live=tmp_path, at=AT)
    assert out == {}
    assert [r["act"] for r in rows(tmp_path)] == [SS.REFUSED_UNDECLARED, SS.UNDECLARED_LET_STOP]
    # a NEW prompt is refused afresh
    assert SS.on_stop(stop("none", pid="p-2"), session="A15", live=tmp_path, at=AT).get("decision") == "block"


# ---------------------------------------------------------------- part (2): RUNNABLE re-prompted at most twice

def test_plant_a_runnable_turn_end_is_sent_back_to_its_step(tmp_path):
    """RED plant: the fault is a session that declares a next step of its own and is let stop."""
    out = SS.on_stop(stop("STATE: RUNNABLE write the addendum"), session="A15", live=tmp_path, at=AT)
    assert out.get("decision") == "block"
    assert "write the addendum" in out["reason"]


def test_runnable_is_reprompted_twice_then_named_to_the_assistant(tmp_path):
    msg = "STATE: RUNNABLE write the addendum"
    acts = [SS.on_stop(stop(msg), session="A15", live=tmp_path, at=AT) for _ in range(3)]
    assert [a.get("decision") for a in acts] == ["block", "block", None]
    assert [r["act"] for r in rows(tmp_path)] == [SS.REPROMPTED, SS.REPROMPTED, SS.CAP_REACHED]
    notes = SS.pending(tmp_path, SS.ASSISTANT)
    assert len(notes) == 1 and notes[0]["kind"] == "loop" and notes[0]["from"] == "A15"
    assert "write the addendum" in notes[0]["text"]


def test_the_cap_counts_per_prompt_so_a_new_prompt_starts_again(tmp_path):
    msg = "STATE: RUNNABLE next"
    for _ in range(3):
        SS.on_stop(stop(msg, pid="p-1"), session="A15", live=tmp_path, at=AT)
    assert SS.on_stop(stop(msg, pid="p-2"), session="A15", live=tmp_path, at=AT).get("decision") == "block"
    # and another session's count is its own
    assert SS.on_stop(stop(msg, sid="s-2", pid="p-1"), session="A9", live=tmp_path, at=AT).get("decision") == "block"


def test_an_undeclared_refusal_and_a_runnable_reprompt_share_one_prompt_without_looping(tmp_path):
    seq = ["nothing", "STATE: RUNNABLE x", "STATE: RUNNABLE x", "STATE: RUNNABLE x", "nothing"]
    outs = [SS.on_stop(stop(m), session="A15", live=tmp_path, at=AT).get("decision") for m in seq]
    assert outs == ["block", "block", "block", None, None]


# ---------------------------------------------------------------- the hook edge

def test_hook_leaves_unnamed_sessions_and_other_events_alone(tmp_path):
    assert TS.handle(stop("nothing"), session=None, live=tmp_path, at=AT) == {}
    assert TS.handle(dict(stop("nothing"), hook_event_name="SubagentStop"), session="A15", live=tmp_path, at=AT) == {}
    assert not SS.states_path(tmp_path).exists()


def test_hook_entry_is_a_plain_synchronous_stop_command():
    e = TS.HOOK_ENTRY
    assert e["args"][-1].endswith("tools/hooks/turn_state.py") and "asyncRewake" not in e and "async" not in e
