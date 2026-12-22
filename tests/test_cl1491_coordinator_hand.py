"""F160 / CL-1491 — the dispatcher never hands a build to a session that builds nothing
(`adaptive_apex/governance/dispatcher.py` `not_a_builder`, `hand_on_submit`, `dispatch`;
`tools/close_queue.py` `submit_hand`; note `research/R-CL1491-coordinator-hand.md`).

The fault: `hand_on_submit` refused only a submitter who was not the owner. amos-assistant becomes the
owner when it takes a hand close-only, so its accepted submit read it as a free builder and handed it the
batch's next cluster (F22 at F76's submit, F128 at F204's, F28 at F14's on 2026-12-22).

* C1 a close-only submit hands the submitter nothing: the build it closes was another session's.
* C2 the coordinator (`BATCH_WRITER`) is never handed a build by the dispatcher, at a submit or by the verb,
  whatever its board binding says (the board reads it `engineering`; R-F119-1, addendum 960, confines it to
  the governance record).
* Twins: a builder's own (not close-only) submit is still handed; a builder's verb still hands.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D

REPO = Path(__file__).resolve().parents[1]


def _tool(name, rel):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _batch(keys):
    return D.Batch("B-1", "2026-12-22", tuple(keys), "approved", D.BATCH_WRITER)


def _job(jid, cluster, session, state):
    return CQ.Job(jid, cluster, session, None, "2026-12-22T10:00:00Z", state=state)


def _reader(batch_keys, jobs, board):
    """`read_world` over the REAL board, the REAL `freedom` and the REAL `pick_next`."""
    batch = _batch(batch_keys)

    def read(session, *, live=None, assign_root=None):
        state = AS.fold(AS._rows(AS.ledger_path(board)))
        free, why = D.freedom(session, state, jobs)
        held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}
        keys = list(batch_keys)
        pick = D.pick_next(batch, [keys], blocked={}, finished=set(), held=held, known=set(keys))
        return D.Reading(session, free, why, batch, pick, rows=["CL-1"], jobs=jobs)
    return read


def _board_act(session, *, by, on, main, live, assign_root, line, reading):
    AS.hand(reading.pick.cluster, session, by=by, on=on, rows=reading.rows, root=assign_root,
            why=D.hand_why(reading.batch, reading.pick), tree=f"wt-{session}", jobs=reading.jobs)
    return {"cluster": reading.pick.cluster, "tree": f"wt-{session}", "done": [], "reading": reading}


@pytest.fixture
def board(tmp_path, monkeypatch):
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    return b


def _handed(board):
    return [r for r in AS._rows(AS.ledger_path(board)) if r["event"] == "handed"]


def _row(board, **row):
    """A board row written as the board holds it. A close-only hand needs a builder's five-section report on
    record (`assignments.builder_of`); the rows are written straight, carrying the builder, as the board does."""
    import json
    p = AS.ledger_path(board)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _built(board, key, builder, closer=D.BATCH_WRITER):
    """A builder's hand, released, then a close-only hand of the same cluster to `closer`, as on the board."""
    _row(board, event="handed", cluster=key, session=builder, by=D.BATCH_WRITER, rows=["CL-9"], on="2026-12-21")
    _row(board, event="closed", cluster=key, session=builder, by=builder, on="2026-12-21", why="released")
    _row(board, event="handed", cluster=key, session=closer, by=D.BATCH_WRITER, rows=["CL-9"], on="2026-12-22",
         close_only=True, built_by=builder, built_on="2026-12-21", why="this hand only submits the close")


def _submit(board, session, key, **kw):
    cur = AS.current(key, state=AS.fold(AS._rows(AS.ledger_path(board))))
    jobs = {"j": _job("j", key, session, CQ.QUEUED)}
    return D.hand_on_submit(session, owner=cur.session, job_id="F1-J1", on="2026-12-22", main=board, live=board,
                            assign_root=board, read=_reader(["F2-NEXT"], jobs, board), act=_board_act,
                            close_only=kw.pop("close_only", bool(cur.close_only)),
                            built_by=cur.built_by, **kw)


def _not_handed_next(board, session):
    return not [r for r in _handed(board) if r["session"] == session and r["cluster"] == "F2-NEXT"]


# ------------------------------------------------------------------ C1 a close-only submit
def test_c1_a_close_only_submit_hands_nothing_and_names_the_builder(board):
    _built(board, "F1-DONE", "A6", closer="A7")
    lines = _submit(board, "A7", "F1-DONE")
    assert _not_handed_next(board, "A7"), lines
    assert lines[0].startswith("NEXT: nothing handed") and "close-only" in lines[0] and "A6" in lines[0], lines


def test_c1_twin_a_builders_own_submit_is_still_handed(board):
    AS.hand("F1-DONE", "A6", by=D.BATCH_WRITER, on="2026-12-21", rows=["CL-9"], root=board)
    lines = _submit(board, "A6", "F1-DONE")
    hands = [r for r in _handed(board) if r["session"] == "A6" and r["cluster"] == "F2-NEXT"]
    assert len(hands) == 1, lines
    assert lines[-2].startswith(f"NEXT: {D.NEXT_STEP}: your next cluster is F2-NEXT"), lines


# ------------------------------------------------------------------ C2 the coordinator
def test_c2_the_coordinators_close_only_submit_hands_it_nothing(board):
    _built(board, "F1-DONE", "A6")
    lines = _submit(board, D.BATCH_WRITER, "F1-DONE")
    assert _not_handed_next(board, D.BATCH_WRITER), lines
    assert lines[0].startswith("NEXT: nothing handed"), lines


def test_c2_the_coordinators_own_hand_submit_hands_it_nothing(board):
    """A hand the coordinator holds that is NOT close-only (named at the door, held for a pool) still hands
    it no build at its submit."""
    AS.hand("F1-DONE", D.BATCH_WRITER, by="A1", on="2026-12-22", rows=["CL-9"], root=board)
    lines = _submit(board, D.BATCH_WRITER, "F1-DONE")
    assert _not_handed_next(board, D.BATCH_WRITER), lines
    assert "builds nothing" in lines[0] and "R-F119-1" in lines[0], lines


def test_c2_the_verb_refuses_the_coordinator_before_any_tree_is_added(board, monkeypatch):
    from adaptive_apex.governance import worktrees as WT

    def no_tree(*a, **k):
        raise AssertionError("a tree was added for the coordinator")
    monkeypatch.setattr(WT, "add", no_tree)
    monkeypatch.setattr(WT, "sync", no_tree)
    read = _reader(["F2-NEXT"], {}, board)
    with pytest.raises(D.DispatchRefused, match="builds nothing"):
        D.dispatch(D.BATCH_WRITER, by=D.BATCH_WRITER, on="2026-12-22", main=board, live=board,
                   assign_root=board, reading=read(D.BATCH_WRITER, assign_root=board))
    assert not _handed(board)


def test_c2_twin_the_verb_still_reaches_a_builder(board, monkeypatch):
    """The same reading for a builder passes the new refusal and goes on to the act (stopped at the tree)."""
    from adaptive_apex.governance import worktrees as WT

    class Reached(Exception):
        pass

    def reached(*a, **k):
        raise Reached()
    monkeypatch.setattr(WT, "add", reached)
    monkeypatch.setattr(WT, "sync", reached)
    read = _reader(["F2-NEXT"], {}, board)
    with pytest.raises(Reached):
        D.dispatch("A6", by="A6", on="2026-12-22", main=board, live=board, assign_root=board,
                   reading=read("A6", assign_root=board))


def test_c2_not_a_builder_reads_the_name_not_the_binding():
    assert D.not_a_builder(D.BATCH_WRITER) and "R-F119-1" in D.not_a_builder(D.BATCH_WRITER)
    assert D.not_a_builder("A6") is None


# ------------------------------------------------------------------ the tool passes the flag
def test_the_tool_passes_the_close_only_flag_to_the_hand(monkeypatch):
    tool = _tool("close_queue_tool_cl1491", "tools/close_queue.py")
    seen = {}

    def fake(session, **kw):
        seen.update(kw)
        return ["NEXT: stub"]
    monkeypatch.setattr(D, "hand_on_submit", fake)
    tool.submit_hand("A7", owner="A7", job_id="J", live=REPO, close_only=True, built_by="A6")
    assert seen.get("close_only") is True and seen.get("built_by") == "A6", seen
