"""F160 / CL-911, CL-897 (session A5, 2026-11-20; research/R-CL911-CL897-pooled-and-stale-holds.md).

CL-911: a cluster Hussain pulled back to the pool was recorded only as a RELEASE, and a release reads as "free to
hand", so the dispatcher handed F19-LOOP-MAIN-REFACTOR again at six close submits in a day; each re-hand of that
ALONE cluster held every other build to research only. The fix is a board event of its own (`pooled`, ended only
by `unpooled`), read by the pick and refused by the one hand writer.

CL-897: the start text replayed the words a hand row was WRITTEN with: a build-order hold stayed printed after
its holder was released, and a hand whose close was already queued was printed as YOUR NEXT CLUSTER. The fix reads
each line against the board, the close queue and the ruled record as they stand.

Each fault has a RED plant (HEAD's shape, asserted to fail the invariant) and a GREEN twin (the shipped path
through the same assertion).
"""
from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D

REPO = Path(__file__).resolve().parents[1]
F19 = "F19-LOOP-MAIN-REFACTOR"
RULING = "60393503"
ONE = {F19: 1, "C-1": 1, "C-2": 1, "OUT-1": 1}


def _tool(name, rel):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _batch(keys, bid="B-7"):
    return D.Batch(bid, "2026-11-19", tuple(keys), "yes", D.BATCH_WRITER)


def _pick(batch_keys, waves, *, blocked=None, held=None, alone=(), building=(), **kw):
    return D.pick_next(_batch(batch_keys), waves, blocked=dict(blocked or {}), finished=set(),
                       held=dict(held or {}), known=set(ONE), tiers=ONE, alone=set(alone),
                       building=set(building), gate={3: (1, 2)}, **kw)


def _job(jid, cluster, session, state, outcome=None, t="2026-11-19T10:00:00Z", hand=None):
    return CQ.Job(jid, cluster, session, None, t, state=state, outcome=outcome, hand=hand)


@pytest.fixture
def board(tmp_path, monkeypatch):
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    return b


def _pool(board, key=F19, **kw):
    args = dict(ruling=RULING, quote="yes", by="amos-assistant", on="2026-11-19",
                why="an ALONE wave held every other build to research only", actor="amos-assistant", root=board)
    args.update(kw)
    return AS.pool(key, **args)


# ====================================================================== CL-911: the pick
def _assert_pooled_never_handed(pick, pooled):
    assert pick.cluster not in pooled, pick


def test_cl911_plant_a_release_is_all_head_reads_so_the_pooled_cluster_is_handed_again():
    """HEAD's shape: the pooling is a release, the cluster is in nobody's `held`, and it is first in build order."""
    p = _pick([F19, "C-1"], [[F19], ["C-1"]], alone={F19})
    assert p.cluster == F19 and "the first approved cluster in build order" in p.why
    with pytest.raises(AssertionError):
        _assert_pooled_never_handed(p, {F19})


def test_cl911_twin_a_pooled_cluster_is_skipped_and_the_next_ready_cluster_is_handed_to_build():
    p = _pick([F19, "C-1"], [[F19], ["C-1"]], alone={F19}, pooled={F19: f"{RULING}, 2026-11-19"})
    _assert_pooled_never_handed(p, {F19})
    assert p.cluster == "C-1" and not p.research_only
    why = dict(p.skipped)[F19]
    assert "POOLED by his ruling" in why and RULING in why and "unpool" in why


def test_cl911_a_pooled_cluster_is_not_offered_for_research_either():
    p = _pick([F19], [], blocked={F19: ["CL-19"]}, pooled={F19: RULING})
    assert p.cluster is None and not p.research_only
    assert F19 in p.why and "POOLED by his ruling and waiting on his word" in p.why


def test_cl911_plant_a_pooled_alone_cluster_still_open_holds_every_build_at_head():
    """The live case between the pooling and the release: F19's hand is OPEN, so it reads as building."""
    p = _pick([F19, "C-1"], [[F19], ["C-1"]], held={F19: "A12"}, alone={F19}, building={F19})
    assert p.cluster == "C-1" and p.research_only and p.hold == "order"


def test_cl911_twin_a_pooled_alone_cluster_still_open_holds_nothing_back():
    p = _pick([F19, "C-1"], [[F19], ["C-1"]], held={F19: "A12"}, alone={F19}, building={F19},
              pooled={F19: RULING})
    assert p.cluster == "C-1" and not p.research_only
    assert "still OPEN to A12 and its release is owed" in dict(p.skipped)[F19]


def test_cl911_an_unpooled_alone_cluster_building_still_holds_the_batch():
    """What must NOT move (CL-822): the build-order hold of a cluster nobody pooled."""
    p = _pick(["C-1"], [["C-1"]], held={F19: "A3"}, alone={F19}, building={F19}, pooled={"OUT-1": RULING})
    assert p.cluster == "C-1" and p.research_only and p.hold == "order"


def test_cl911_a_pooled_cluster_outside_the_batch_is_not_named_ready_outside():
    waves = [["C-1"], ["OUT-1"]]
    assert _pick(["C-1"], waves).outside == ["OUT-1"]
    assert _pick(["C-1"], waves, pooled={"OUT-1": RULING}).outside == []


def test_cl911_read_world_gives_the_pick_the_boards_pooled_clusters():
    src = inspect.getsource(D.read_world)
    assert "AS.fold_pooled(events)" in src and "pooled=pooled" in src


# ====================================================================== CL-911: the board
def test_cl911_only_unpooled_ends_a_pooling_and_the_fold_of_hands_does_not_read_it(board):
    AS.hand(F19, "A3", by="amos-assistant", on="2026-11-19", rows=["CL-19"], root=board, jobs={})
    _pool(board)
    assert AS.current(F19, board).state == "OPEN"            # a pooling ends no hand
    AS.release(F19, by="amos-assistant", on="2026-11-19", why="pooled by his yes", root=board)
    assert F19 in AS.load_pooled(board)                       # and a release ends no pooling
    st = AS.load(board)[F19]
    assert len(st) == 1 and st[-1].state == "CLOSED" and st[-1].released
    AS.unpool(F19, ruling="addendum 1400", quote="run it tonight", by="amos-assistant", on="2026-11-21",
              why="the only work left", actor="amos-assistant", root=board)
    assert AS.load_pooled(board) == {}
    events = [r["event"] for r in AS._rows(AS.ledger_path(board))]
    assert events == ["handed", "pooled", "closed", "unpooled"]


def test_cl911_the_one_hand_writer_refuses_a_pooled_cluster_to_everyone_until_unpooled(board):
    _pool(board)
    for by in ("amos-assistant", D.SUBMIT_BY.format(session="A14", job="F82-J1")):
        with pytest.raises(AS.AssignmentRefused, match="POOLED by Hussain's ruling"):
            AS.hand(F19, "A14", by=by, on="2026-11-20", rows=["CL-19"], root=board, jobs={})
    AS.unpool(F19, ruling=RULING, quote="yes, run it", by="amos-assistant", on="2026-11-21", why="his word",
              actor="amos-assistant", root=board)
    assert AS.hand(F19, "A14", by="amos-assistant", on="2026-11-21", rows=["CL-19"], root=board,
                   jobs={})["cluster"] == F19


def test_cl911_replay_six_close_submits_after_the_pooling_hand_f19_to_nobody(board):
    """The live sequence of 2026-11-19/20, on a real board through the real submit trigger: after the pooling,
    six owners submit a close in turn; none is handed F19, and each is handed real work to BUILD."""
    AS.hand(F19, "A3", by="amos-assistant", on="2026-11-19", rows=["CL-19"], root=board, jobs={})
    _pool(board)
    AS.release(F19, by="amos-assistant", on="2026-11-19", why="pooled by his yes", root=board)
    work = [f"W-{i}" for i in range(6)]
    keys = [F19] + work
    batch = _batch(keys)

    def read(session, *, live=None, assign_root=None):
        events = AS._rows(AS.ledger_path(board))
        state = AS.fold(events)
        held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}
        pooled = {k: str(e.get("ruling")) for k, e in AS.fold_pooled(events).items()}
        pick = D.pick_next(batch, [[k] for k in keys], blocked={}, finished=set(), held=held, known=set(keys),
                           tiers={k: 1 for k in keys}, alone={F19}, building=set(), pooled=pooled)
        return D.Reading(session, True, "free", batch, pick, rows=["CL-1"], jobs={})

    def act(session, *, by, on, main, live, assign_root, line, reading):
        AS.hand(reading.pick.cluster, session, by=by, on=on, rows=reading.rows, root=board,
                why=D.hand_why(reading.batch, reading.pick), tree=f"wt-{session}", jobs={})
        return {"cluster": reading.pick.cluster, "tree": f"wt-{session}", "done": [], "reading": reading}

    for i, s in enumerate(["A12", "A14", "A5", "A13", "A6", "A9"]):
        lines = D.hand_on_submit(s, owner=s, job_id=f"J-{i}", on="2026-11-20", main=board, live=board,
                                 assign_root=board, read=read, act=act)
        assert f"your next cluster is W-{i}" in lines[-2] and "RESEARCH ONLY" not in lines[-2], lines
    handed = [r for r in AS._rows(AS.ledger_path(board)) if r["event"] == "handed"]
    assert [r["cluster"] for r in handed] == [F19] + work
    assert all(D.ORDER_HOLD not in (r.get("why") or "") for r in handed)


@pytest.mark.parametrize("kw, words", [
    (dict(actor="A5"), "recorded by amos-assistant alone"),
    (dict(ruling="Hussain said yes on the 19th"), "--ruling names where his word is on the record"),
    (dict(ruling="603"), "--ruling names where his word is on the record"),
    (dict(quote="  "), "VERBATIM"),
    (dict(why=""), "a reason"),
    (dict(known=["C-1"]), "no cluster"),
])
def test_cl911_a_pooling_without_its_writer_its_ruling_or_his_word_is_refused(board, kw, words):
    with pytest.raises(AS.AssignmentRefused, match=words):
        _pool(board, **kw)
    assert not AS.ledger_path(board).exists() or AS.load_pooled(board) == {}


def test_cl911_hussains_own_terminal_may_pool_and_a_second_pooling_or_a_stray_unpool_is_refused(board):
    row = _pool(board, actor=None, by="Hussain", ruling="Addendum  1400")
    assert row["ruling"] == "addendum 1400" and row["quote"] == "yes"
    with pytest.raises(AS.AssignmentRefused, match="already POOLED"):
        _pool(board)
    with pytest.raises(AS.AssignmentRefused, match="is not pooled"):
        AS.unpool("C-1", ruling=RULING, quote="yes", by="amos-assistant", on="2026-11-20", why="x",
                  actor="amos-assistant", root=board)


def test_cl911_a_board_with_pooled_rows_folds_as_it_did_without_them(board):
    """Code that does not know the event (an older release, the nightly) must read the same hands."""
    _pool(board, key="C-9")                                   # a pooling before any hand of the cluster
    AS.hand("C-1", "A3", by="amos-assistant", on="2026-11-19", rows=["CL-1"], root=board, jobs={})
    _pool(board, key="C-1")
    rows = AS._rows(AS.ledger_path(board))
    plain = [r for r in rows if r["event"] not in ("pooled", "unpooled")]
    a, b = AS.fold(rows), AS.fold(plain)
    assert {k: [(x.session, x.state, x.rows) for x in v] for k, v in a.items()} == \
           {k: [(x.session, x.state, x.rows) for x in v] for k, v in b.items()}
    assert "C-9" not in a and set(AS.EVENTS) >= {"pooled", "unpooled"}


def test_cl911_the_tool_refuses_a_session_and_a_ruling_that_is_not_on_the_record(board, monkeypatch, capsys):
    tool = _tool("assignments_tool_cl911", "tools/assignments.py")
    argv = ["pool", F19, "--ruling", RULING, "--quote", "yes", "--by", "amos-assistant", "--why", "w"]
    monkeypatch.setattr(tool, "_pool_actor", lambda: (None, "A5"))
    monkeypatch.setattr(tool, "_ruling_missing", lambda r: None)
    monkeypatch.setattr(AS, "_board_keys", lambda: {F19})
    assert tool.main(argv) == 1 and "amos-assistant alone" in capsys.readouterr().out
    monkeypatch.setattr(tool, "_pool_actor", lambda: (None, "amos-assistant"))
    monkeypatch.setattr(tool, "_ruling_missing", lambda r: f"--ruling {r}: no such commit")
    assert tool.main(argv) == 1 and "no such commit" in capsys.readouterr().out
    assert AS.load_pooled(board) == {}
    monkeypatch.setattr(tool, "_ruling_missing", lambda r: None)
    assert tool.main(argv) == 0 and "POOLED F19" in capsys.readouterr().out
    assert F19 in AS.load_pooled(board)
    assert tool.main(["status", F19]) == 0 and "POOLED" in capsys.readouterr().out


def test_cl911_the_tools_ruling_check_reads_the_ledger_for_an_addendum():
    tool = _tool("assignments_tool_cl911b", "tools/assignments.py")
    assert tool._ruling_missing("addendum 411") is None
    assert "no heading" in tool._ruling_missing("addendum 99999999")
    assert tool._ruling_missing("free text") is None          # the form is `pool_refusal`'s to refuse


# ====================================================================== CL-897: the start lines
def _hand_row(cluster, session, why, on="2026-11-19", rows=("CL-805",)):
    return {"event": "handed", "cluster": cluster, "session": session, "on": on,
            "by": D.SUBMIT_BY.format(session=session, job="J-1"), "rows": list(rows), "tree": "C:/dev/x",
            "why": f"{D.DISPATCH_TAG} B-7, {why}"}


def _order_why(holder=F19):
    pick = D.Pick("F82-X", research_only=True, hold="order")
    return (f"no approved cluster may be built now; {D.ORDER_HOLD}: {holder} is ALONE and building: "
            f"a wave to itself; {D.hold_words(pick)}")


def _f19(session="A12", ended=True):
    rows = [{"event": "handed", "cluster": F19, "session": session, "on": "2026-11-19", "by": "x",
             "rows": ["CL-19"]}]
    if ended:
        rows.append({"event": "closed", "release": True, "cluster": F19, "session": session, "by": "amos-assistant",
                     "on": "2026-11-20", "why": "POOLED", "verdict": {"passed": False,
                                                                        "missing": [AS.RELEASE_MARK]}})
    return rows


def _assert_no_stale_hold(line):
    assert D.ORDER_HOLD not in line and D.RESEARCH_ONLY not in line and D.CARRY_WORDS not in line, line


def test_cl897_plant_head_replays_the_hold_after_its_holder_was_released():
    """The F82 line of 2026-11-20, measured by A14: F19 released, the hand still told RESEARCH ONLY."""
    events = _f19() + [_hand_row("F82-X", "A14", _order_why())]
    line = D.start_lines(events, "A14")[0]                    # HEAD's call: no close queue, nothing re-read
    assert D.ORDER_HOLD in line
    with pytest.raises(AssertionError):
        _assert_no_stale_hold(line)


def test_cl897_twin_a_released_holder_releases_the_hold_and_the_line_says_what_was_read():
    events = _f19() + [_hand_row("F82-X", "A14", _order_why())]
    line = D.start_lines(events, "A14", jobs={})[0]
    _assert_no_stale_hold(line)
    assert line.startswith("YOUR NEXT CLUSTER: F82-X") and "NO LONGER STANDS" in line and F19 in line
    assert "may be BUILT" in line and "the claim taken at build start decides any wait" in line


def test_cl897_a_hold_whose_holder_is_still_building_stands_with_the_carry_words():
    events = _f19(ended=False) + [_hand_row("F82-X", "A14", _order_why())]
    line = D.start_lines(events, "A14", jobs={})[0]
    assert D.ORDER_HOLD in line and D.CARRY_WORDS in line and "still building" in line


def test_cl897_a_holder_whose_own_close_is_submitted_no_longer_holds():
    events = _f19(ended=False) + [_hand_row("F82-X", "A14", _order_why())]
    jobs = {"J-9": _job("J-9", F19, "A12", CQ.QUEUED, hand=f"{F19}#1")}
    _assert_no_stale_hold(D.start_lines(events, "A14", jobs=jobs)[0])


def test_cl897_a_tier_gate_hold_never_stands_since_the_gate_became_a_priority():
    why = (f"no approved cluster may be built now; {D.RESEARCH_ONLY} by the tier gate (Hussain 2026-10-06): "
           f"tier 3 waits on F140-CLOSE-COST (tiers 1-2) unfinished; {D.RESEARCH_ONLY}")
    line = D.start_lines([_hand_row("F82-X", "A14", why)], "A14", jobs={})[0]
    _assert_no_stale_hold(line)
    assert "tier-gate hold" in line and "addendum 1169" in line


def _ruling_why(rows):
    return f"no approved cluster is ready; {D.RESEARCH_ONLY} by {', '.join(rows)}; {D.RESEARCH_ONLY}"


def _ruled(row, on, addendum="1251"):
    return {"event": "ruled", "cluster": "F82-X", "row": row, "addendum": addendum, "by": "amos-assistant",
            "on": on}


def test_cl897_a_ruling_hold_is_released_only_when_every_named_row_is_ruled_since_the_hand():
    hand = _hand_row("F82-X", "A14", _ruling_why(["CL-683", "CL-684"]), on="2026-11-16")
    none = D.start_lines([hand], "A14", jobs={})[0]
    assert D.RESEARCH_ONLY in none and D.CARRY_WORDS in none and "CL-683, CL-684" in none.split("read now")[1]
    part = D.start_lines([hand, _ruled("CL-683", "2026-11-16")], "A14", jobs={})[0]
    assert D.RESEARCH_ONLY in part and "no ruling on the board's record for CL-684" in part
    both = D.start_lines([hand, _ruled("CL-683", "2026-11-16"), _ruled("CL-684", "2026-11-17", "1260")],
                         "A14", jobs={})[0]
    _assert_no_stale_hold(both)
    assert "CL-683 RULED (addendum 1251, 2026-11-16)" in both and "CL-684 RULED (addendum 1260" in both


def test_cl897_a_ruling_recorded_before_the_hand_does_not_release_its_hold():
    """The row was ruled once and was STILL ruling-blocked at the hand: an older ruling answers another question."""
    hand = _hand_row("F82-X", "A14", _ruling_why(["CL-683"]), on="2026-11-16")
    line = D.start_lines([_ruled("CL-683", "2026-11-10"), hand], "A14", jobs={})[0]
    assert D.RESEARCH_ONLY in line and D.CARRY_WORDS in line


@pytest.mark.parametrize("hold", [D.ORDER_HOLD, D.RESEARCH_ONLY])
def test_cl897_a_hold_that_names_nothing_readable_stands_as_written_and_says_so(hold):
    line = D.start_lines([_hand_row("F82-X", "A14", f"first in build order; {hold}")], "A14", jobs={})[0]
    assert hold in line and D.CARRY_WORDS in line and "as written at the hand" in line


def _assert_not_printed_as_next(lines, cluster):
    assert not any(ln.startswith(f"YOUR NEXT CLUSTER: {cluster}") for ln in lines), lines


def test_cl897_plant_head_prints_a_hand_whose_close_is_queued_as_the_next_cluster():
    events = [_hand_row("F173-X", "A14", "the first approved cluster in build order (wave 2)")]
    lines = D.start_lines(events, "A14")
    with pytest.raises(AssertionError):
        _assert_not_printed_as_next(lines, "F173-X")


@pytest.mark.parametrize("state, outcome", [(CQ.QUEUED, None), (CQ.RUNNING, None), (CQ.DONE, CQ.CLOSED)])
def test_cl897_twin_a_hand_whose_close_is_submitted_goes_on_the_one_closing_line(state, outcome):
    events = [_hand_row("F173-X", "A14", "the first approved cluster in build order (wave 2)"),
              _hand_row("F82-X", "A14", "the first approved cluster in build order (wave 3)", on="2026-11-20")]
    jobs = {"F173-J": _job("F173-J", "F173-X", "A14", state, outcome, hand="F173-X#1")}
    lines = D.start_lines(events, "A14", jobs=jobs)
    _assert_not_printed_as_next(lines, "F173-X")
    assert len(lines) == 2 and lines[0].startswith("YOUR NEXT CLUSTER: F82-X")
    assert lines[1].startswith("CLOSE SUBMITTED, nothing to begin there") and "F173-X (F173-J" in lines[1]


def test_cl897_a_close_that_came_back_red_keeps_the_hand_printed():
    events = [_hand_row("F173-X", "A14", "the first approved cluster in build order (wave 2)")]
    jobs = {"F173-J": _job("F173-J", "F173-X", "A14", CQ.DONE, CQ.NOT_CLOSED, hand="F173-X#1")}
    lines = D.start_lines(events, "A14", jobs=jobs)
    assert len(lines) == 1 and lines[0].startswith("YOUR NEXT CLUSTER: F173-X")


def test_cl897_a_row_that_joined_after_the_submit_puts_the_hand_back_with_that_row():
    """F160's own case on 2026-11-20: close queued on the 18th, CL-897 and CL-911 logged into it on the 20th."""
    events = [_hand_row("F160-X", "A5", "the first approved cluster in build order (wave 2)", on="2026-11-18",
                        rows=("CL-751", "CL-822")),
              {"event": "row_added", "cluster": "F160-X", "session": "A5", "row": "CL-897", "by": "door",
               "on": "2026-11-19"},
              {"event": "row_added", "cluster": "F160-X", "session": "A5", "row": "CL-911", "by": "door",
               "on": "2026-11-20"}]
    jobs = {"J": _job("J", "F160-X", "A5", CQ.QUEUED, t="2026-11-19T20:04:56Z", hand="F160-X#1")}
    lines = D.start_lines(events, "A5", jobs=jobs)
    assert len(lines) == 1 and lines[0].startswith("YOUR NEXT CLUSTER: F160-X, rows CL-911, CL-897,")
    assert "after that submit: CL-911" in lines[0]
    assert "on the submit's own day, which the board (a date, no time) cannot order: CL-897" in lines[0]
    assert "CL-751" not in lines[0]


def test_cl897_without_the_queue_every_hand_prints_as_it_was_handed():
    """Unread is never read as released: the fallback is HEAD's line, word for word."""
    events = _f19() + [_hand_row("F82-X", "A14", _order_why())]
    line = D.start_lines(events, "A14", jobs=None)[0]
    assert f"; {D.ORDER_HOLD}; {D.CARRY_WORDS}; tree C:/dev/x." in line and "NO LONGER" not in line


def test_cl897_both_printers_of_the_start_lines_give_the_close_queue():
    for rel in ("tools/build_method.py", "tools/hooks/session_start.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        call = src[src.index("DSP.start_lines("):]
        assert "jobs=jobs" in call[:400], rel


def test_cl897_the_board_file_is_never_written_by_a_read(board):
    AS.hand("F82-X", "A14", by="amos-assistant", on="2026-11-19", rows=["CL-805"], root=board, jobs={},
            why=f"{D.DISPATCH_TAG} B-7, {_order_why()}")
    before = AS.ledger_path(board).read_bytes()
    D.start_lines(AS._rows(AS.ledger_path(board)), "A14", jobs={})
    assert AS.ledger_path(board).read_bytes() == before
    assert json.loads(before.decode("utf-8").splitlines()[0])["event"] == "handed"
