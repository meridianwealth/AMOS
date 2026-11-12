"""F160 / CL-667 — the dispatcher hands at the moment an owner's close is accepted
(`adaptive_apex/governance/dispatcher.py` `hand_on_submit`, `hand_lock`, `red_back_lines`;
`tools/close_queue.py` `submit`; note `research/R-CL667-dispatch-on-submit.md`, whose
pre-registration H1-H8 these tests carry by name).

Each defect class has a RED plant run through the same assertion as its GREEN twin:

* H1 a submit with no dispatch step hands nothing; the shipped submit hands one.
* H2 a dispatch placed before the queue's refusal hands on a refused submit; the shipped one does not.
* H3 a dispatch that skips the freedom read hands a session still holding unsubmitted work.
* H5 N processes at once: with the hand lock removed, a hand is lost or doubled; with it, never.
* H6 a start text from `session_lines` alone drops a red once relayed; `red_back_lines` keeps it.
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D
from adaptive_apex.governance import git_env

REPO = Path(__file__).resolve().parents[1]


def _tool(name, rel):
    """A tool script loaded by path, as the estate's other tests load one."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ helpers
def _batch(keys, bid="B-1"):
    return D.Batch(bid, "2026-11-12", tuple(keys), "approved and keep f85", D.BATCH_WRITER)


def _job(jid, cluster, session, state, outcome=None, t="2026-11-12T10:00:00Z", reported=False):
    return CQ.Job(jid, cluster, session, None, t, state=state, outcome=outcome, reported=reported)


def _reader(batch_keys, jobs, *, delay=0.0, board=None):
    """A `read_world` stand-in over the REAL board, the REAL `freedom` and the REAL `pick_next`:
    the batch and the close queue are given, the build waves are the batch's own order."""
    batch = _batch(batch_keys) if batch_keys is not None else None

    def read(session, *, live=None, assign_root=None):
        events = AS._rows(AS.ledger_path(assign_root if assign_root is not None else board))
        state = AS.fold(events)
        free, why = D.freedom(session, state, jobs)
        held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}
        keys = list(batch_keys or [])
        pick = D.pick_next(batch, [keys], blocked={}, finished=set(), held=held, known=set(keys))
        if delay:
            time.sleep(delay)            # widen the read-to-act window, for the twin and the plant alike
        return D.Reading(session, free, why, batch, pick, rows=["CL-1"])
    return read


def _board_act(session, *, by, on, main, live, assign_root, line, reading):
    """The hand without a worktree: the REAL board write, which re-checks OPEN under its own lock."""
    AS.hand(reading.pick.cluster, session, by=by, on=on, rows=reading.rows, root=assign_root,
            why=D.hand_why(reading.batch, reading.pick), tree=f"wt-{session}")
    return {"cluster": reading.pick.cluster, "tree": f"wt-{session}", "done": [], "reading": reading}


@pytest.fixture
def board(tmp_path, monkeypatch):
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    return b


def _hand(board, key, session):
    AS.hand(key, session, by="amos-assistant", on="2026-11-12", rows=["CL-9"], root=board)


def _handed(board):
    return [r for r in AS._rows(AS.ledger_path(board)) if r["event"] == "handed"]


def _submit(board, session, jobs, batch_keys, **kw):
    return D.hand_on_submit(session, owner=kw.pop("owner", session), job_id="F1-J1", on="2026-11-12",
                            main=board, live=board, assign_root=board, read=_reader(batch_keys, jobs, board=board),
                            act=kw.pop("act", _board_act), **kw)


# ------------------------------------------------------------------ H1 hand at submit
def _assert_one_hand(lines, board, session, key):
    hands = [r for r in _handed(board) if r["session"] == session and r["cluster"] == key]
    assert len(hands) == 1, lines
    assert hands[0]["why"].startswith(f"{D.DISPATCH_TAG} B-1"), hands[0]
    assert hands[0]["by"] == D.SUBMIT_BY.format(session=session, job="F1-J1")
    assert lines[-1].startswith(f"NEXT: /clear, your next cluster is {key}"), lines


def test_h1_twin_an_accepted_submit_hands_the_next_batch_cluster_in_the_same_act(board):
    _hand(board, "F1-DONE", "A1")
    lines = _submit(board, "A1", {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, ["F2-NEXT", "F3-LATER"])
    _assert_one_hand(lines, board, "A1", "F2-NEXT")


def test_h1_plant_a_submit_with_no_dispatch_step_hands_nothing(board):
    _hand(board, "F1-DONE", "A1")
    planted = ["QUEUED F1-J1: F1-DONE. This session may clear its context."]   # the submit before CL-667
    with pytest.raises(AssertionError):
        _assert_one_hand(planted, board, "A1", "F2-NEXT")


def test_h1_the_real_one_act_adds_the_sessions_own_tree_and_hands_with_it(board, tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()

    def g(*args):
        r = subprocess.run(["git", "-C", str(main), *args], capture_output=True, text=True,
                           env=git_env.scratch_env(main))
        assert r.returncode == 0, r.stderr
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    g("init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        g("config", k, v)
    (main / "a.txt").write_text("1\n", encoding="utf-8")
    g("add", ".")
    g("commit", "-q", "-m", "base")
    _hand(board, "F1-DONE", "A7")
    t0 = time.perf_counter()
    try:
        lines = D.hand_on_submit("A7", owner="A7", job_id="F1-J1", on="2026-11-12", main=main, live=board,
                                 assign_root=board,
                                 read=_reader(["F2-NEXT"], {"j": _job("j", "F1-DONE", "A7", CQ.QUEUED)},
                                              board=board))
        took = time.perf_counter() - t0
        hand = _handed(board)[-1]
        assert hand["cluster"] == "F2-NEXT" and Path(hand["tree"]).name == "wt-A7", lines
        assert Path(hand["tree"]).is_dir()
        assert any("ADDED and bound" in ln for ln in lines) and lines[-1].startswith("NEXT: /clear"), lines
        assert took < D.HAND_LOCK_TIMEOUT_S / 10, f"one worktree add took {took:.1f}s; the lock's basis is broken"
    finally:
        for p in tmp_path.glob("wt-*"):
            shutil.rmtree(p, ignore_errors=True)
        subprocess.run(["git", "-C", str(main), "worktree", "prune"], capture_output=True,
                       env=git_env.scratch_env(main))


# ------------------------------------------------------------------ H2 a refused submit hands nothing
def _submit_tool(monkeypatch, *, refuse, order="shipped"):
    """`tools/close_queue.py submit` with its outside reads stubbed, the hand recorded."""
    tool = _tool("close_queue_tool_cl667", "tools/close_queue.py")
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import session_binding as SB
    calls = []
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(HC, "verify", lambda *a, **k: {})
    monkeypatch.setattr(HC, "head_commit", lambda: "abc1234def")
    monkeypatch.setattr(AS, "current", lambda *a, **k: SimpleNamespace(session="A1", state="OPEN"))
    monkeypatch.setattr(AS, "load", lambda *a, **k: {})
    monkeypatch.setattr(tool, "ensure_runner", lambda live=None: True)
    monkeypatch.setattr(tool, "_live", lambda: REPO)

    def submit(*a, **k):
        if refuse:
            raise CQ.QueueRefused("only the owner may submit")
        return {"id": "F1-J1"}
    monkeypatch.setattr(CQ, "submit", submit)
    monkeypatch.setattr(tool, "submit_hand", lambda s, **k: calls.append((s, k)) or ["NEXT: stub"])
    if order == "planted":                         # the plant: the hand runs BEFORE the queue decides
        real = tool.cmd_submit

        def planted(a):
            tool.submit_hand(a.session, owner="A1", job_id="?", live=REPO)
            return real(a)
        return planted, calls
    return tool.cmd_submit, calls


def _assert_no_hand_on_refusal(cmd, calls):
    rc = cmd(SimpleNamespace(cluster="F1-DONE", session="A1", at=None))
    assert rc == 1 and calls == [], calls


def test_h2_twin_a_refused_submit_never_reaches_the_hand(monkeypatch, capsys):
    cmd, calls = _submit_tool(monkeypatch, refuse=True)
    _assert_no_hand_on_refusal(cmd, calls)


def test_h2_plant_a_hand_before_the_queue_decides_hands_on_a_refusal(monkeypatch, capsys):
    cmd, calls = _submit_tool(monkeypatch, refuse=True, order="planted")
    with pytest.raises(AssertionError):
        _assert_no_hand_on_refusal(cmd, calls)


def test_h2_an_accepted_submit_hands_once_after_the_queued_line(monkeypatch, capsys):
    cmd, calls = _submit_tool(monkeypatch, refuse=False)
    assert cmd(SimpleNamespace(cluster="F1-DONE", session="A1", at=None)) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("QUEUED F1-J1") and out[1] == "NEXT: stub", out
    assert calls == [("A1", {"owner": "A1", "job_id": "F1-J1", "live": REPO})]


# ------------------------------------------------------------------ H3 a session holding two hands
def test_h3_twin_a_session_with_unsubmitted_work_is_not_handed_and_the_hand_is_named(board):
    _hand(board, "F1-DONE", "A1")
    _hand(board, "F9-OTHER", "A1")
    lines = _submit(board, "A1", {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, ["F2-NEXT"])
    assert [r["cluster"] for r in _handed(board)] == ["F1-DONE", "F9-OTHER"]
    assert lines[-1].startswith("NEXT: no new cluster") and "F9-OTHER (no close submitted)" in lines[-1]


def test_h3_plant_a_dispatch_that_skips_the_freedom_read_hands_it_anyway(board):
    _hand(board, "F1-DONE", "A1")
    _hand(board, "F9-OTHER", "A1")
    jobs = {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}
    real = _reader(["F2-NEXT"], jobs, board=board)

    def blind(session, **kw):
        r = real(session, **kw)
        r.free = True                                  # the plant: freedom never read
        return r
    D.hand_on_submit("A1", owner="A1", job_id="F1-J1", on="2026-11-12", main=board, live=board,
                     assign_root=board, read=blind, act=_board_act)
    assert "F2-NEXT" in [r["cluster"] for r in _handed(board)]


def test_h3_a_session_whose_other_hand_is_also_queued_is_free_and_handed(board):
    _hand(board, "F1-DONE", "A1")
    _hand(board, "F9-OTHER", "A1")
    jobs = {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED), "k": _job("k", "F9-OTHER", "A1", CQ.RUNNING)}
    lines = _submit(board, "A1", jobs, ["F2-NEXT"])
    _assert_one_hand(lines, board, "A1", "F2-NEXT")


# ------------------------------------------------------------------ H4 an empty batch
@pytest.mark.parametrize("keys, words", [(None, "no approved batch stands"), ([], "nothing left to hand"),
                                         (["F1-DONE"], "nothing left to hand")])
def test_h4_no_batch_or_an_exhausted_one_hands_nothing_and_says_who_hands(board, keys, words):
    _hand(board, "F1-DONE", "A1")
    lines = _submit(board, "A1", {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, keys)
    assert len(_handed(board)) == 1
    assert lines[-1].startswith("NEXT: nothing handed") and words in lines[-1] and "amos-assistant" in lines[-1]


# ------------------------------------------------------------------ H5 two sessions at once
_WORKER = textwrap.dedent(r"""
    import json, sys, time
    sys.path.insert(0, sys.argv[1])
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import dispatcher as D
    board, session, keys, locked, go = sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), sys.argv[5] == "1", float(sys.argv[6])
    AS.ledger_path = lambda root=None: AS.store_dir(board) / AS.LEDGER_NAME
    jobs = {"j": CQ.Job("j", "K-" + session, session, None, "t", state=CQ.QUEUED)}
    batch = D.Batch("B-1", "2026-11-12", tuple(keys), "q", D.BATCH_WRITER)
    def read(s, live=None, assign_root=None):
        state = AS.fold(AS._rows(AS.ledger_path()))
        free, why = D.freedom(s, state, jobs)
        held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}
        pick = D.pick_next(batch, [keys], blocked={}, finished=set(), held=held, known=set(keys))
        time.sleep(0.3)
        return D.Reading(s, free, why, batch, pick, rows=["CL-1"])
    def act(s, by, on, main, live, assign_root, line, reading):
        AS.hand(reading.pick.cluster, s, by=by, on=on, rows=reading.rows, root=board, why=D.hand_why(reading.batch, reading.pick))
        return {"cluster": reading.pick.cluster, "tree": "t", "done": [], "reading": reading}
    if not locked:
        import contextlib
        D.hand_lock = lambda live=None, timeout=0: contextlib.nullcontext()
    while time.time() < go:
        time.sleep(0.005)
    print(json.dumps(D.hand_on_submit(session, owner=session, job_id="J", on="2026-11-12", main=board, live=board,
                                      assign_root=board, read=read, act=act)))
""")


def _race(tmp_path, n, m, locked, rep):
    root = tmp_path / f"r{rep}-{n}-{m}-{int(locked)}"
    root.mkdir()
    script = tmp_path / "worker.py"
    script.write_text(_WORKER, encoding="utf-8")
    sessions = [f"S{i}" for i in range(n)]
    for s in sessions:
        AS.hand(f"K-{s}", s, by="amos-assistant", on="2026-11-12", rows=["CL-9"], root=root)
    keys = [f"B{j}" for j in range(m)]
    go = time.time() + 2.0
    procs = [subprocess.Popen([sys.executable, str(script), str(REPO), str(root), s, json.dumps(keys),
                               "1" if locked else "0", str(go)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for s in sessions]
    for p in procs:
        _out, err = p.communicate(timeout=120)
        assert p.returncode == 0, err
    hands = [r for r in AS._rows(AS.ledger_path(root)) if r["event"] == "handed" and r["cluster"] in keys]
    return hands, min(n, m)


def _race_violation(hands, want):
    clusters = [h["cluster"] for h in hands]
    sessions = [h["session"] for h in hands]
    return (len(set(clusters)) != len(clusters) or len(set(sessions)) != len(sessions)
            or len(hands) != want)


@pytest.mark.parametrize("n, m", [(6, 3), (4, 6)])
def test_h5_twin_concurrent_submits_never_double_or_lose_a_hand(tmp_path, monkeypatch, n, m):
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root) / AS.LEDGER_NAME)
    for rep in range(2):
        hands, want = _race(tmp_path, n, m, True, rep)
        assert not _race_violation(hands, want), hands


def test_h5_plant_without_the_hand_lock_a_hand_is_lost_or_doubled(tmp_path, monkeypatch):
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root) / AS.LEDGER_NAME)
    fired = 0
    for rep in range(20):
        hands, want = _race(tmp_path, 6, 3, False, rep)
        if _race_violation(hands, want):
            fired += 1
            break
    assert fired, "the unlocked plant never fired: H5 is UNMEASURED, not passed"


# ------------------------------------------------------------------ H6 the red comes back
def _red_world(reported):
    events = [{"event": "handed", "cluster": k, "session": "A1", "by": "t", "rows": [], "on": "2026-11-12"}
              for k in ("F1-RED", "F2-NEXT")]
    jobs = {"j1": _job("F1-J1", "F1-RED", "A1", CQ.DONE, CQ.NOT_CLOSED, reported=reported)}
    return events, jobs


def _assert_red_shown(lines):
    red = [ln for ln in lines if "F1-RED" in ln]
    assert red and "F1-J1" in red[0] and "NOT_CLOSED" in red[0] and "F2-NEXT" in red[0], lines


@pytest.mark.parametrize("reported", [False, True])
def test_h6_twin_a_red_stays_in_front_of_its_owner_relayed_or_not(reported):
    events, jobs = _red_world(reported)
    _assert_red_shown(D.red_back_lines(events, jobs, "A1"))


def test_h6_plant_the_queue_lines_alone_drop_a_relayed_red():
    events, jobs = _red_world(True)
    with pytest.raises(AssertionError):
        _assert_red_shown(CQ.session_lines(jobs, "A1"))


def test_h6_a_session_with_a_red_back_is_handed_nothing_more(board):
    _hand(board, "F1-RED", "A1")
    jobs = {"j1": _job("F1-J1", "F1-RED", "A1", CQ.DONE, CQ.NOT_CLOSED, reported=True)}
    lines = _submit(board, "A1", jobs, ["F2-NEXT"])
    assert len(_handed(board)) == 1 and lines[-1].startswith("NEXT: no new cluster") and "NOT_CLOSED" in lines[-1]


@pytest.mark.parametrize("outcome, shown", [(CQ.CLOSED, False), (CQ.ALREADY, False), (CQ.DIED, True)])
def test_h6_only_a_close_that_did_not_close_is_a_red_back(outcome, shown):
    events, _ = _red_world(False)
    jobs = {"j1": _job("F1-J1", "F1-RED", "A1", CQ.DONE, outcome)}
    assert bool(D.red_back_lines(events, jobs, "A1")) is shown


def test_h6_a_resubmitted_red_is_no_longer_a_red_back():
    events, jobs = _red_world(True)
    jobs["j2"] = _job("F1-J2", "F1-RED", "A1", CQ.QUEUED, t="2026-11-12T11:00:00Z")
    assert D.red_back_lines(events, jobs, "A1") == []


def test_h6_the_start_hook_carries_the_red_line(tmp_path, monkeypatch):
    hook = _tool("session_start_hook_cl667", "tools/hooks/session_start.py")
    events, jobs = _red_world(True)
    monkeypatch.setattr(AS, "_rows", lambda p: events)
    monkeypatch.setattr(CQ, "read", lambda p: [])
    monkeypatch.setattr(CQ, "fold", lambda rows: jobs)
    lines = hook.dispatch_lines("A1", str(REPO))
    _assert_red_shown(lines)


# ------------------------------------------------------------------ H7 the submit is never failed
@pytest.mark.parametrize("exc", [D.DispatchRefused("no tree for A1, nothing handed"),
                                 AS.AssignmentRefused("rung 2"), RuntimeError("sitting unreadable")])
def test_h7_any_failure_in_the_hand_is_one_line_and_never_raises(board, exc):
    _hand(board, "F1-DONE", "A1")

    def boom(*a, **k):
        raise exc
    lines = _submit(board, "A1", {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, ["F2-NEXT"], act=boom)
    assert lines == [lines[0]] and lines[0].startswith("NEXT: nothing handed") and str(exc) in lines[0]
    assert "the submit stands" in lines[0]


def test_h7_a_hand_in_flight_elsewhere_times_out_into_one_line(board):
    _hand(board, "F1-DONE", "A1")
    held, release = threading.Event(), threading.Event()

    def holder():
        with D.hand_lock(board):
            held.set()
            release.wait(10)
    t = threading.Thread(target=holder)
    t.start()
    try:
        assert held.wait(10)
        lines = _submit(board, "A1", {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, ["F2-NEXT"], timeout=0.05)
    finally:
        release.set()
        t.join()
    assert len(_handed(board)) == 1 and lines[0].startswith("NEXT: nothing handed") and "Timeout" in lines[0]


def test_h7_the_tool_survives_a_dispatcher_that_raises_past_its_own_guard(monkeypatch):
    tool = _tool("close_queue_tool_cl667", "tools/close_queue.py")

    def broken(*a, **k):                 # never the live board: the dispatcher itself is replaced
        raise ImportError("dispatcher unimportable")
    monkeypatch.setattr(D, "hand_on_submit", broken)
    lines = tool.submit_hand("A1", owner="A1", job_id="J", live=REPO)
    assert lines[0].startswith("NEXT: nothing handed") and "the submit stands" in lines[0]


# ------------------------------------------------------------------ H8 kept rulings
def test_h8_a_submit_by_a_non_owner_hands_the_submitter_nothing(board):
    _hand(board, "F1-DONE", "A1")
    lines = _submit(board, "amos-assistant", {}, ["F2-NEXT"], owner="A1")
    assert len(_handed(board)) == 1 and "hands only to the owner" in lines[0]


def test_h8_nothing_outside_the_batch_even_when_the_reading_names_it(board):
    _hand(board, "F1-DONE", "A1")
    real = _reader(["F2-NEXT"], {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, board=board)

    def outside(session, **kw):
        r = real(session, **kw)
        r.pick = D.Pick("F99-OUT", wave=1, why="planted")
        return r
    lines = D.hand_on_submit("A1", owner="A1", job_id="J", on="2026-11-12", main=board, live=board,
                             assign_root=board, read=outside,
                             act=lambda s, **k: D.dispatch(s, **k))
    assert len(_handed(board)) == 1 and "not in batch" in lines[0]


def test_the_assistants_verb_takes_the_same_lock():
    src = (REPO / "tools" / "dispatch.py").read_text(encoding="utf-8")
    hand = src[src.index('if a.cmd == "hand"'):src.index('if a.bcmd == "show"')]
    assert "with D.hand_lock(live):" in hand
    assert hand.index("with D.hand_lock(live):") < hand.index("D.read_world(") < hand.index("D.dispatch(")
