"""F191 / CL-730: ONE HAND PER SESSION, enforced where every hand is written.

Hussain's rule (CL-692 / R-CL667-1, ledger 1e4cc20b): one cluster per context. Before CL-730 only the
dispatcher's `freedom` read it; `assignments.hand` (the CLI, the fault door, `ruling_record.assign`) wrote a
second hand to a busy session silently, and nothing reported a session already holding two.

"Busy" is the dispatcher's own per-hand reading (`dispatcher.hand_busy`): an OPEN hand whose close is not
submitted, or came back red. A hand whose close is QUEUED, RUNNING or CLOSED frees its session.

PLANTS (RED on 977f2f47): a second hand to a busy session is written; the door's draft passes it; the nightly
has no line for a session holding two. TWINS (GREEN on both): the same hand once the first close is queued;
a hand to another session; one hand alone.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D
from adaptive_apex.health import assignment_health as AH

ON = "2026-11-16"


def _hand(root, cluster, session, **kw):
    return AS.hand(cluster, session, by="planted", on=ON, rows=[], root=root, **kw)


def _queue(root, cluster, session, hand_key):
    """A real close-queue submit, at the path `hand` reads under the same root."""
    return CQ.submit(CQ.record_path(root), cluster=cluster, session=session, owner=session, state="OPEN",
                     at_head="abc", t=f"{ON}T10:00:00Z", preflight=[], hand=hand_key)


# --------------------------------------------------------------------------- the writer refuses

def test_plant_second_hand_to_a_busy_session_is_refused(tmp_path):
    """PLANT: s1 holds F1-A with no close submitted; a hand of F2-B to s1 is refused and nothing written."""
    _hand(tmp_path, "F1-A", "s1")
    before = AS.ledger_path(tmp_path).read_bytes()
    with pytest.raises(AS.AssignmentRefused) as exc:
        _hand(tmp_path, "F2-B", "s1")
    assert "F1-A" in str(exc.value) and "CL-692" in str(exc.value)
    assert AS.ledger_path(tmp_path).read_bytes() == before


def test_plant_a_red_close_keeps_the_session_busy(tmp_path):
    """PLANT: a close that came back NOT_CLOSED is the owner's to act on, so the session is not free."""
    _hand(tmp_path, "F1-A", "s1")
    jobs = {"j": CQ.Job("F1-J1", "F1-A", "s1", None, f"{ON}T10:00:00Z", state=CQ.DONE,
                        outcome=CQ.NOT_CLOSED, hand="F1-A#1")}
    with pytest.raises(AS.AssignmentRefused):
        _hand(tmp_path, "F2-B", "s1", jobs=jobs)


def test_twin_second_hand_after_the_first_close_is_queued(tmp_path):
    """TWIN: once F1-A's close is QUEUED (read from the queue under the same root), s1 is free."""
    _hand(tmp_path, "F1-A", "s1")
    _queue(tmp_path, "F1-A", "s1", "F1-A#1")
    row = _hand(tmp_path, "F2-B", "s1")
    assert row["cluster"] == "F2-B" and row["session"] == "s1"


def test_twin_another_session_takes_the_cluster(tmp_path):
    _hand(tmp_path, "F1-A", "s1")
    assert _hand(tmp_path, "F2-B", "s2")["session"] == "s2"


def test_twin_first_hand_alone(tmp_path):
    assert _hand(tmp_path, "F1-A", "s1")["session"] == "s1"


def test_passed_jobs_are_the_ones_read(tmp_path):
    """The dispatcher passes the queue it already read under its lock: a QUEUED job in `jobs` frees s1 even
    though no queue file exists under `root`."""
    _hand(tmp_path, "F1-A", "s1")
    jobs = {"j": CQ.Job("F1-J1", "F1-A", "s1", None, f"{ON}T10:00:00Z", state=CQ.QUEUED, hand="F1-A#1")}
    assert _hand(tmp_path, "F2-B", "s1", jobs=jobs)["cluster"] == "F2-B"


# --------------------------------------------------------------------------- the door's draft

def test_plant_door_draft_names_a_busy_session(tmp_path):
    """PLANT: the door's owner rule refuses an `assign_to` naming a session that holds a busy hand."""
    _hand(tmp_path, "F1-A", "s1")
    codes = [c for c, _ in AS.owner_check("F9-NEW", {"session": "s1", "handed_by": "x"}, tmp_path)]
    assert codes == ["OWNER_BUSY"]


def test_twin_door_draft_names_a_free_session(tmp_path):
    _hand(tmp_path, "F1-A", "s1")
    assert AS.owner_check("F9-NEW", {"session": "s2", "handed_by": "x"}, tmp_path) == []


# --------------------------------------------------------------------------- the reading, one owner

def test_busy_hands_is_freedoms_reading(tmp_path):
    """`freedom` and `busy_hands` cannot disagree: freedom is busy_hands being empty."""
    _hand(tmp_path, "F1-A", "s1")
    state = AS.load(tmp_path)
    assert [k for k, _ in D.busy_hands("s1", state, {})] == ["F1-A#1"]
    assert D.freedom("s1", state, {})[0] is False
    assert D.busy_hands("s2", state, {}) == [] and D.freedom("s2", state, {})[0] is True


# --------------------------------------------------------------------------- the nightly

def _legacy_board(tmp_path):
    """Two busy hands to s1 written straight to the ledger, as before CL-730 (A2 held three on 2026-11-16)."""
    p = AS.ledger_path(tmp_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    import json
    rows = [{"event": "handed", "cluster": c, "session": s, "by": "legacy", "rows": [], "on": ON}
            for c, s in (("F1-A", "s1"), ("F2-B", "s1"), ("F3-C", "s2"))]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return AS.load(tmp_path)


def test_plant_nightly_names_a_session_holding_two_busy_hands(tmp_path):
    state = _legacy_board(tmp_path)
    found = AH.extra_hands_findings(state, {})
    assert [(f["kind"], f["session"]) for f in found] == [("EXTRA_HANDS", "s1")]
    assert "F1-A#1" in found[0]["detail"] and "F2-B#1" in found[0]["detail"]
    assert "EXTRA_HANDS" in AH.KINDS


def test_twin_nightly_quiet_when_the_extra_close_is_queued(tmp_path):
    state = _legacy_board(tmp_path)
    jobs = {"j": CQ.Job("F1-J1", "F1-A", "s1", None, f"{ON}T10:00:00Z", state=CQ.QUEUED, hand="F1-A#1")}
    assert AH.extra_hands_findings(state, jobs) == []
    assert D.extra_hands(state, jobs) == {}
