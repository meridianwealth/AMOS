"""CL-1340 (F35, session A2): a session's declared WAITING-HUSSAIN on an ask that no surface he is shown carries
becomes an item on the rulings queue itself, so the ask reaches him; a wait whose ask the queue or the presentation
list already carries, or a session no longer waiting, adds nothing. Ask ids are built at run time (citation census).
"""
from __future__ import annotations

import json

from adaptive_apex.alerts import rulings as RL

ASK = "R-" + "ZZ9" + "-2"
KNOWN = "R-" + "ZZ9" + "-3"


def _states(tmp_path, rows):
    p = tmp_path / "data" / "governance" / "session_states.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _row(session, state, detail, at):
    return {"act": "declared", "at": at, "detail": detail, "on": at[:10], "session": session, "state": state}


def test_plant_a_wait_on_an_ask_no_surface_carries_is_queued(tmp_path):
    _states(tmp_path, [_row("A11", "WAITING-HUSSAIN", f"{ASK} (K6 interpretation)", "2026-12-07T10:26:00Z")])
    got = RL.unjoined_waits(str(tmp_path), [], ())
    assert [i.id for i in got] == [f"WAIT-{ASK}"]
    assert got[0].source == "session_wait" and "A11" in got[0].title and ASK in got[0].waits_on


def test_twin_a_wait_the_queue_carries_adds_nothing(tmp_path):
    _states(tmp_path, [_row("A5", "WAITING-HUSSAIN", KNOWN, "2026-12-08T10:00:00Z")])
    carried = [RL.Item(id="ADD-9001", source="ledger", title="t", waits_on=f"One raised for Hussain: {KNOWN}.")]
    assert RL.unjoined_waits(str(tmp_path), carried, ()) == []
    assert RL.unjoined_waits(str(tmp_path), [], (KNOWN,)) == []


def test_twin_a_session_no_longer_waiting_adds_nothing(tmp_path):
    _states(tmp_path, [_row("A11", "WAITING-HUSSAIN", ASK, "2026-12-07T10:26:00Z"),
                       _row("A11", "RUNNABLE", "building", "2026-12-08T09:00:00Z")])
    assert RL.unjoined_waits(str(tmp_path), [], ()) == []


def test_twin_no_store_reads_nothing(tmp_path):
    assert RL.unjoined_waits(str(tmp_path), [], ()) == []
