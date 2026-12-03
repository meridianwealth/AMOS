"""F160 / CL-1046: the dispatcher read a queued close's `stale` snapshot as live.

`close_queue.Job.stale` is the runner's record of the rows it found OPEN when the close's turn came (`staled`), and
it is cleared (`unstaled`) only when that close's turn comes again. `dispatcher.hand_busy` (F265 / CL-1001 R1) read
that snapshot alone, so a hand whose rows had since folded still read REOPENED and busy: on 2026-12-03 A5 (F160,
close -269, rows CL-1025 and CL-1035 folded) and A3 (F142, close -274) were refused every hand, while
`close_queue.cancel_refusal` read the same closes as "no longer stale".

The fix: `hand_busy` takes `open_of` (cluster -> its rows OPEN now, None unread), and where the record is read it
decides REOPENED from the rows open NOW: busy while a close of its own is active and a row is open, free once they
fold. Unread (None, or no `open_of`) keeps the snapshot reading, fail-closed, as before.

PLANTS (RED on 78c2374d): the -269 case reads free; a row that joined after the snapshot reads busy; the hand writer
and the dispatcher's reading take and use `open_of`. TWINS (the same paths, healthy): a genuinely reopened close
reads busy; an unread register keeps the snapshot; no `open_of` reads as before.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D

ON = "2026-12-03"


@dataclass
class _Hand:
    cluster: str
    session: str
    number: int = 6
    state: str = "OPEN"
    handed_on: str = "2026-11-18"
    events: List[dict] = field(default_factory=list)
    closed_on: Optional[str] = None
    all_rows: List[str] = field(default_factory=list)

    @property
    def key(self):
        return f"{self.cluster}#{self.number}"


def _jobs(stale=("1025", "1035"), state=CQ.QUEUED, cluster="F160-LIVE-DISPATCHER"):
    """The -269 shape: a QUEUED close of hand #6 that the runner staled on rows CL-1025 and CL-1035."""
    return {"J269": CQ.Job(id="F160-20261118T200456Z-269", cluster=cluster, session="A5", at_head="x",
                           submitted="2026-11-18T20:04:56Z", state=state, hand=f"{cluster}#6", stale=list(stale))}


def _hand_and_state():
    a = _Hand("F160-LIVE-DISPATCHER", "A5")
    return a, {a.cluster: [a]}


# ------------------------------------------------------------------ plants

def test_plant_the_269_case_rows_folded_since_the_snapshot_reads_free():
    """PLANT: the snapshot names CL-1025 and CL-1035, both folded now: the hand is NOT busy, the session is free."""
    a, state = _hand_and_state()
    jobs = _jobs()
    open_of = lambda k: []                                  # noqa: E731 - every row folded now
    assert D.hand_busy(a, [a], jobs, open_of=open_of) is None
    assert D.busy_hands("A5", state, jobs, open_of=open_of) == []
    assert D.freedom("A5", state, jobs, open_of=open_of)[0] is True
    assert D.building(state, jobs, open_of=open_of) == set()
    assert D.extra_hands(state, jobs, open_of=open_of) == {}


def test_plant_a_row_joined_after_the_snapshot_reads_busy_and_is_named():
    """PLANT: the rows NOW decide, not the snapshot: CL-1046 joined after the runner last looked (no `staled` row
    yet, or a snapshot naming other rows), so the close is certain to fail R and the hand is its owner's work."""
    a, _state = _hand_and_state()
    for stale in ((), ("1025", "1035")):
        why = D.hand_busy(a, [a], _jobs(stale=stale), open_of=lambda k: ["1046"])
        assert why is not None and D.REOPENED in why and "CL-1046" in why
        assert "CL-1025" not in why and "CL-1035" not in why


def test_plant_the_hand_writer_reads_the_rows_now(tmp_path):
    """PLANT: `assignments.hand` (the CLI's and the dispatcher's one writer) refused A5 on the snapshot. Given the
    rows open now, a free owner is handed the next cluster."""
    AS.hand("F160-LIVE-DISPATCHER", "A5", by="planted", on="2026-11-18", rows=[], root=tmp_path)
    key = AS.current("F160-LIVE-DISPATCHER", tmp_path).key
    jobs = {"J": CQ.Job(id="F160-J", cluster="F160-LIVE-DISPATCHER", session="A5", at_head="x",
                        submitted="2026-11-18T20:04:56Z", state=CQ.QUEUED, hand=key, stale=["1025", "1035"])}
    with pytest.raises(AS.AssignmentRefused):                        # the snapshot alone: refused, as before
        AS.hand("F5-NEXT", "A5", by="planted", on=ON, rows=[], root=tmp_path, jobs=jobs)
    assert AS.busy_hands("A5", tmp_path, jobs, open_of=lambda k: []) == []
    row = AS.hand("F5-NEXT", "A5", by="planted", on=ON, rows=[], root=tmp_path, jobs=jobs,
                  open_of=lambda k: [])
    assert row["cluster"] == "F5-NEXT" and row["session"] == "A5"


def test_plant_the_dispatchers_reading_carries_its_open_rows_reader():
    """PLANT: `read_world` reads the rows now (`open_rows_reader`) for its REOPENED readings; the same reader is
    kept on the Reading, so `freedom` and `dispatch`'s one-hand re-check read the rows the readings read."""
    assert "open_of" in {f.name for f in D.Reading.__dataclass_fields__.values()}
    import inspect
    src = inspect.getsource(D.read_world)
    assert "freedom(session, state, jobs, open_of=" in src
    assert "building(state, jobs, open_of=" in src
    assert "open_of=r.open_of" in inspect.getsource(D.dispatch)


def test_plant_the_live_reader_answers_rows_now_less_the_noted():
    """PLANT: `live_open_of` is the reader the CLI's hand passes: the register read once, lazily; a cluster not on
    the board or an unread register answers None (the snapshot then stands); rows a fold note disposes are not
    open (check R's reading, CL-1019)."""
    calls = []

    def read():
        calls.append(1)
        return {"F160-LIVE-DISPATCHER": ["1046", "1025"], "F1-A": []}

    open_of = D.live_open_of(read=read, noted=lambda k, rows: {"1025"})
    assert calls == []                                               # lazy: nothing read until asked
    assert open_of("F160-LIVE-DISPATCHER") == ["1046"]
    assert open_of("F1-A") == [] and open_of("F9-NOT-ON-BOARD") is None
    assert len(calls) == 1
    assert D.live_open_of(read=lambda: None)("F1-A") is None
    bad_note = D.live_open_of(read=read, noted=lambda k, rows: 1 / 0)
    assert bad_note("F160-LIVE-DISPATCHER") is None                  # an unread note never frees a hand


# ------------------------------------------------------------------ twins

def test_twin_a_genuinely_reopened_close_still_reads_busy():
    """TWIN: the snapshot's row is still open now: REOPENED, busy, no second hand (CL-1001 R1 holds)."""
    a, state = _hand_and_state()
    jobs = _jobs(stale=("1025",))
    why = D.hand_busy(a, [a], jobs, open_of=lambda k: ["1025"])
    assert why is not None and D.REOPENED in why and "CL-1025" in why and "F160-20261118T200456Z-269" in why
    assert D.freedom("A5", state, jobs, open_of=lambda k: ["1025"])[0] is False


def test_twin_an_unread_register_keeps_the_snapshot_reading():
    """TWIN: unread is never read as folded: `open_of` answering None leaves the snapshot's REOPENED standing."""
    a, _state = _hand_and_state()
    jobs = _jobs()
    assert D.hand_busy(a, [a], jobs, open_of=lambda k: None) == D.hand_busy(a, [a], jobs)
    assert D.REOPENED in D.hand_busy(a, [a], jobs)


def test_twin_without_a_reader_every_caller_reads_as_before():
    """TWIN: no `open_of` (the pure callers, the nightly's EXTRA_HANDS): the snapshot reading, unchanged."""
    a, state = _hand_and_state()
    assert D.REOPENED in D.hand_busy(a, [a], _jobs())
    assert D.hand_busy(a, [a], _jobs(stale=())) is None
    assert D.freedom("A5", state, _jobs())[0] is False


def test_twin_no_active_close_is_untouched_by_the_rows_now():
    """TWIN: a hand with no close of its own active reads by its closes alone, rows open or not: the rows now
    decide only whether an ACTIVE close is certain to fail R."""
    a, _state = _hand_and_state()
    done = _jobs(stale=(), state=CQ.DONE)
    next(iter(done.values())).outcome = CQ.NOT_CLOSED
    assert "came back" in D.hand_busy(a, [a], done, open_of=lambda k: [])
    assert "no close submitted" in D.hand_busy(a, [a], {}, open_of=lambda k: ["1046"])
