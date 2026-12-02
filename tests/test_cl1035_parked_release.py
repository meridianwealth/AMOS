"""F160 / CL-1035 (session A5, 2026-12-02; research/R-CL1035-parked-release.md).

A release recorded WHY a hand was given back only in free text, and the dispatcher's pick reads no free text: a
released cluster whose every open row waits on Hussain (his act, a kept-kind ruling) or on a peer cluster read as
free and was re-handed at the next close submit (F257 five times on 2026-12-02; F85 and F71 as well). The only
stop was a pool, which needs his word (CL-911).

The fix: a release may PARK the cluster, naming what it waits on in a checked form (`R-CLn-k`, `CL-n`, a cluster
key, or `act: TEXT`) with its open rows at that moment. The pick skips a parked cluster, and names it, until the
record moves: any later board event on the cluster, a change in its open rows, a named row closed, a named
cluster finished, or a `ruled` event for a named ruling's row. A park is not a pool: a typed hand is admitted and
ends it.

Plants: RED = HEAD's shape (a release with nothing parked) re-hands the waiting cluster; GREEN twins = the shipped
path through the same assertion, and the cases where a re-hand is WANTED stay handed.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import dispatcher as D

K = "F257-CLOSE-QUEUE-BACKLOG"
OTHER = "F85-US-REALTIME-ENTITLEMENT"
ONE = {K: 1, OTHER: 1, "F118-PEER": 1}


def _batch(keys, bid="B-2026-12-02b"):
    return D.Batch(bid, "2026-12-02", tuple(keys), "yes", D.BATCH_WRITER)


def _pick(batch_keys, waves, **kw):
    return D.pick_next(_batch(batch_keys), waves, blocked={}, finished=set(), held={}, known=set(ONE),
                       tiers=ONE, alone=set(), building=set(), gate={3: (1, 2)}, **kw)


@pytest.fixture
def board(tmp_path, monkeypatch):
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    return b


def _hand_release(board, *, waits=None, rows=("CL-946",), key=K, on="2026-12-02"):
    AS.hand(key, "A11", by="amos-assistant", on=on, rows=list(rows), root=board, jobs={})
    kw = {} if waits is None else {"waits_on": list(waits), "open_rows": list(rows)}
    AS.release(key, by="amos-assistant", on=on, why="nothing buildable", root=board, **kw)
    return AS._rows(AS.ledger_path(board))


def _parked(events, rows=("CL-946",), finished=(), open_now=None):
    rows = set(rows)
    return AS.parked_reading(events, open_of=lambda k: set(rows) if k in (K, OTHER) else set(),
                             finished=set(finished), open_now=open_now if open_now is not None else rows)


# ---- the plant and its twin ------------------------------------------------------------------------------------

def test_red_plant_a_plain_release_is_rehanded_at_once(board):
    """HEAD's shape: the release says why in free text only, so the next pick hands the cluster straight back."""
    _hand_release(board)
    p = _pick([K], [[K]])
    assert p.cluster == K, "a plain release is free to hand (today's behaviour, kept for every unparked release)"


def test_green_twin_a_parked_release_is_not_rehanded_and_is_named(board):
    ev = _hand_release(board, waits=["F118-PEER", "R-CL946-2"])
    parked = _parked(ev)
    assert set(parked) == {K}
    p = _pick([K], [[K]], parked=parked)
    assert p.cluster is None
    assert any(k == K and "PARKED" in why for k, why in p.skipped)
    assert "PARKED" in p.why and K in p.why and "F118-PEER" in p.why


# ---- what lifts a park: the record moving ------------------------------------------------------------------------

def test_a_later_board_event_lifts_the_park(board):
    ev = _hand_release(board, waits=["R-CL946-2"])
    AS.record_ruled(K, "CL-946", addendum=1600, by="amos-assistant", on="2026-12-03", root=board)
    assert _parked(AS._rows(AS.ledger_path(board))) == {}


def test_a_ruled_event_on_another_cluster_for_the_named_row_lifts_it(board):
    ev = _hand_release(board, waits=["R-CL797-1"])
    AS.hand(OTHER, "A4", by="amos-assistant", on="2026-12-02", rows=["CL-797"], root=board, jobs={})
    AS.record_ruled(OTHER, "CL-797", addendum=1601, by="amos-assistant", on="2026-12-03", root=board)
    assert K not in _parked(AS._rows(AS.ledger_path(board)))


def test_a_change_in_the_open_rows_lifts_it(board):
    ev = _hand_release(board, waits=["act: his IBKR account check"], rows=("CL-286", "CL-797"))
    assert K in _parked(ev, rows=("CL-286", "CL-797"))
    assert K not in _parked(ev, rows=("CL-797",))                 # a row folded since the park
    assert K not in _parked(ev, rows=("CL-286", "CL-797", "CL-1040"))   # a row joined since


def test_a_named_row_closed_elsewhere_lifts_it(board):
    ev = _hand_release(board, waits=["CL-990"])
    assert K in _parked(ev, open_now={"CL-946", "CL-990"})
    assert K not in _parked(ev, open_now={"CL-946"})


def test_a_named_cluster_finished_lifts_it(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    assert K in _parked(ev)
    assert K not in _parked(ev, finished={"F118-PEER"})


def test_an_unreadable_register_lifts_it_as_today(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    got = AS.parked_reading(ev, open_of=lambda k: None, finished=set(), open_now=None)
    assert got == {}


def test_a_typed_hand_is_admitted_and_ends_the_park(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    assert K in _parked(ev)
    AS.hand(K, "A9", by="amos-assistant", on="2026-12-03", rows=["CL-946"], root=board, jobs={})
    assert _parked(AS._rows(AS.ledger_path(board))) == {}


def test_a_later_plain_release_does_not_re_park(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    _hand_release(board)                           # handed by a typed route, then released for a session reason
    assert _parked(AS._rows(AS.ledger_path(board))) == {}


# ---- the writer refuses what the pick could not read -------------------------------------------------------------

@pytest.mark.parametrize("bad", ["Hussain", "waits on K1", "R-CL946", "act:", "act:   ", "cl-946"])
def test_a_wait_in_free_text_is_refused(board, bad):
    AS.hand(K, "A11", by="amos-assistant", on="2026-12-02", rows=["CL-946"], root=board, jobs={})
    with pytest.raises(AS.AssignmentRefused):
        AS.release(K, by="amos-assistant", on="2026-12-02", why="x", root=board, waits_on=[bad],
                   open_rows=["CL-946"])


def test_a_park_without_its_open_rows_is_refused(board):
    AS.hand(K, "A11", by="amos-assistant", on="2026-12-02", rows=["CL-946"], root=board, jobs={})
    with pytest.raises(AS.AssignmentRefused):
        AS.release(K, by="amos-assistant", on="2026-12-02", why="x", root=board, waits_on=["F118-PEER"])


def test_the_park_is_written_as_a_release_old_readers_still_read(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    last = ev[-1]
    assert AS.is_release(last) and last["event"] == "closed"
    assert last["parked"] == {"waits_on": ["F118-PEER"], "rows": ["CL-946"]}


# ---- the other readers -------------------------------------------------------------------------------------------

def test_a_parked_cluster_is_not_named_ready_outside_the_batch(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    p = _pick([OTHER], [[OTHER, K]], parked=_parked(ev))
    assert K not in p.outside


def test_a_parked_cluster_is_left_out_of_a_proposed_batch(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    prop = D.propose_batch([K], [[K]], blocked={}, finished=set(), held={}, parked=_parked(ev))
    assert prop.available == []
    assert prop.excluded and prop.excluded[0][0] == K and "PARKED" in prop.excluded[0][1]


def test_a_pooled_cluster_reads_pooled_not_parked(board):
    ev = _hand_release(board, waits=["F118-PEER"])
    p = _pick([K], [[K]], parked=_parked(ev), pooled={K: "addendum 1535, 2026-12-02"})
    assert any(k == K and "POOLED" in why for k, why in p.skipped)
