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
        return D.Reading(session, free, why, batch, pick, rows=["CL-1"], jobs=jobs)   # CL-730: the queue read
    return read


def _board_act(session, *, by, on, main, live, assign_root, line, reading):
    """The hand without a worktree: the REAL board write, which re-checks OPEN under its own lock."""
    AS.hand(reading.pick.cluster, session, by=by, on=on, rows=reading.rows, root=assign_root,
            why=D.hand_why(reading.batch, reading.pick), tree=f"wt-{session}",
            jobs=reading.jobs)           # F191 / CL-730: the writer re-checks against the reading's queue
    return {"cluster": reading.pick.cluster, "tree": f"wt-{session}", "done": [], "reading": reading}


@pytest.fixture
def board(tmp_path, monkeypatch):
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    return b


def _hand(board, key, session):
    AS.hand(key, session, by="amos-assistant", on="2026-11-12", rows=["CL-9"], root=board)


def _hand_unchecked(board, key, session):
    """A `handed` row written straight to the board, as a second busy hand was before F191 / CL-730 made
    `assignments.hand` refuse it: the world the dispatcher's freedom read must still read correctly."""
    import json
    p = AS.ledger_path(board)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"event": "handed", "cluster": key, "session": session, "by": "amos-assistant",
                             "rows": ["CL-9"], "on": "2026-11-12"}) + "\n")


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
    assert lines[-2].startswith(f"NEXT: /clear, then /build-method: your next cluster is {key}"), lines
    assert lines[-1] == D.REPORT_HAND, lines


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
        assert any("ADDED and bound" in ln for ln in lines) and lines[-2].startswith("NEXT: /clear, then /build-method"), lines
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
    monkeypatch.setattr(AS, "current", lambda *a, **k: SimpleNamespace(session="A1", state="OPEN", key="F1-DONE#1"))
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
    # F160 / CL-1491: the hand now carries the submitted hand's close-only flag and builder
    assert calls == [("A1", {"owner": "A1", "job_id": "F1-J1", "live": REPO, "close_only": False,
                             "built_by": None})]


# ------------------------------------------------------------------ H3 a session holding two hands
def test_h3_twin_a_session_with_unsubmitted_work_is_not_handed_and_the_hand_is_named(board):
    _hand(board, "F1-DONE", "A1")
    _hand_unchecked(board, "F9-OTHER", "A1")          # CL-730: a second busy hand, as written before
    lines = _submit(board, "A1", {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}, ["F2-NEXT"])
    assert [r["cluster"] for r in _handed(board)] == ["F1-DONE", "F9-OTHER"]
    assert lines[-1].startswith("NEXT: no new cluster") and "F9-OTHER#1 (no close submitted" in lines[-1]


def test_h3_plant_a_dispatch_that_skips_the_freedom_read_hands_it_anyway(board):
    """The name is CL-667's, kept so the node is not deleted (S2). Until F191 / CL-730 a dispatcher blind to
    `freedom` handed F2-NEXT to a busy A1: the freedom read was the only guard. Since CL-730 the writer
    (`assignments.hand`) reads the same rule (one cluster per context, CL-692 / R-CL667-1) and refuses, so the
    blind dispatch hands NOTHING and says why; the submit still stands (H7)."""
    _hand(board, "F1-DONE", "A1")
    _hand_unchecked(board, "F9-OTHER", "A1")          # a busy second hand, as written before CL-730
    jobs = {"j": _job("j", "F1-DONE", "A1", CQ.QUEUED)}
    real = _reader(["F2-NEXT"], jobs, board=board)

    def blind(session, **kw):
        r = real(session, **kw)
        r.free = True                                  # the plant: freedom never read
        return r
    lines = D.hand_on_submit("A1", owner="A1", job_id="F1-J1", on="2026-11-12", main=board, live=board,
                             assign_root=board, read=blind, act=_board_act)
    assert "F2-NEXT" not in [r["cluster"] for r in _handed(board)]
    assert lines[-1].startswith("NEXT: nothing handed") and "ONE HAND PER SESSION" in lines[-1], lines


def test_h3_a_session_whose_other_hand_is_also_queued_is_free_and_handed(board):
    _hand(board, "F1-DONE", "A1")
    _hand_unchecked(board, "F9-OTHER", "A1")          # CL-730: a second busy hand, as written before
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
        return D.Reading(s, free, why, batch, pick, rows=["CL-1"], jobs=jobs)
    def act(s, by, on, main, live, assign_root, line, reading):
        AS.hand(reading.pick.cluster, s, by=by, on=on, rows=reading.rows, root=board, why=D.hand_why(reading.batch, reading.pick),
                jobs=reading.jobs)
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


# ------------------------------------------------------------------ H9 (CL-668) a close belongs to ONE hand
def _rehanded(close_t="2026-11-11T20:11:30Z", hand=None, outcome=CQ.CLOSED, state=CQ.DONE, second_on="2026-11-12"):
    """The live world of 2026-11-12: F160 handed to A10, closed, handed to A10 again; no close for the re-hand."""
    events = [{"event": "handed", "cluster": "F160-X", "session": "A10", "by": "t", "rows": [], "on": "2026-11-11"},
              {"event": "closed", "cluster": "F160-X", "by": "t", "on": "2026-11-12"},   # as live: written at the finish
              {"event": "handed", "cluster": "F160-X", "session": "A10", "by": "t", "rows": [], "on": second_on}]
    jobs = {"j": CQ.Job("F160-J62", "F160-X", "A10", None, close_t, state=state, outcome=outcome, hand=hand)}
    return AS.fold(events), jobs


def _cluster_key_freedom(session, state, jobs):
    """The plant: CL-658's rule as it shipped, a close matched to a hand by CLUSTER KEY."""
    busy = []
    for key, hist in state.items():
        a = hist[-1]
        if a.state != "OPEN" or a.session != session:
            continue
        mine = [j for j in jobs.values() if j.cluster == key]
        if any(j.state in CQ.ACTIVE for j in mine):
            continue
        last = max(mine, key=lambda j: j.submitted or "", default=None)
        if last is not None and last.state == CQ.DONE and last.outcome in (CQ.CLOSED, CQ.ALREADY):
            continue
        busy.append(key)
    return not busy, ", ".join(busy)


def _assert_rehand_is_busy(freedom_fn):
    state, jobs = _rehanded()
    free, why = freedom_fn("A10", state, jobs)
    assert not free and "F160-X" in why, why


def test_h9_plant_the_cluster_key_match_reads_a_rehanded_cluster_free():
    with pytest.raises(AssertionError):
        _assert_rehand_is_busy(_cluster_key_freedom)


def test_h9_twin_the_shipped_rule_reads_the_rehanded_cluster_busy_and_names_the_hand():
    _assert_rehand_is_busy(D.freedom)
    free, why = D.freedom("A10", *_rehanded())
    assert "F160-X#2" in why


@pytest.mark.parametrize("hand, state, outcome, free", [
    ("F160-X#2", CQ.QUEUED, None, True),
    ("F160-X#2", CQ.RUNNING, None, True),
    ("F160-X#2", CQ.DONE, CQ.CLOSED, True),
    ("F160-X#2", CQ.DONE, CQ.NOT_CLOSED, False),
    ("F160-X#1", CQ.QUEUED, None, False),          # a close of the EARLIER hand never frees the later one
    ("F160-X#1", CQ.DONE, CQ.CLOSED, False),
])
def test_h9_a_close_naming_a_hand_counts_for_that_hand_only(hand, state, outcome, free):
    st, jobs = _rehanded(close_t="2026-11-12T13:00:00Z", hand=hand, state=state, outcome=outcome)
    assert D.freedom("A10", st, jobs)[0] is free


@pytest.mark.parametrize("close_t, free", [
    ("2026-11-13T09:00:00Z", True),     # after the re-hand's date: placed on it
    ("2026-11-11T20:11:30Z", False),    # before it: the earlier hand's
])
def test_h9_an_older_unnamed_close_is_placed_by_date(close_t, free):
    assert D.freedom("A10", *_rehanded(close_t=close_t))[0] is free


def test_h9_a_same_day_unnamed_close_on_a_rehand_cannot_be_placed_and_reads_busy():
    st, jobs = _rehanded(close_t="2026-11-12T08:00:00Z")
    free, why = D.freedom("A10", st, jobs)
    assert not free and "F160-J62" in why and "cannot be placed" in why and "CL-668" in why


def test_h9_a_same_day_unnamed_close_on_a_first_hand_is_its_own():
    events = [{"event": "handed", "cluster": "F1-X", "session": "A1", "by": "t", "rows": [], "on": "2026-11-12"}]
    jobs = {"j": _job("F1-J1", "F1-X", "A1", CQ.QUEUED, t="2026-11-12T10:00:00Z")}
    assert D.freedom("A1", AS.fold(events), jobs)[0] is True


def test_h9_an_older_rerun_is_placed_as_its_original():
    st, jobs = _rehanded()
    jobs["r"] = CQ.Job("F160-J70", "F160-X", "A10", None, "2026-11-12T09:00:00Z", state=CQ.QUEUED,
                       rerun_of="F160-J62")
    assert D.freedom("A10", st, jobs)[0] is False      # the re-run of #1's close does not free #2


def test_h9_a_red_from_the_earlier_hand_is_no_red_back_on_the_rehand():
    st, jobs = _rehanded(outcome=CQ.NOT_CLOSED)
    events = [{"event": "handed", "cluster": "F160-X", "session": "A10", "by": "t", "rows": [], "on": "2026-11-11"},
              {"event": "closed", "cluster": "F160-X", "by": "t", "on": "2026-11-11"},
              {"event": "handed", "cluster": "F160-X", "session": "A10", "by": "t", "rows": [], "on": "2026-11-12"}]
    assert D.red_back_lines(events, jobs, "A10") == []
    jobs["j"].hand = "F160-X#2"
    assert D.red_back_lines(events, jobs, "A10")


def test_h9_submit_records_the_hand_and_a_rerun_carries_it(tmp_path):
    p = tmp_path / "q.jsonl"
    row = CQ.submit(p, cluster="F1-X", session="A1", owner="A1", state="OPEN", at_head="abc", t="2026-11-12T10:00:00Z",
                    preflight=[], hand="F1-X#3")
    assert row["hand"] == "F1-X#3"
    CQ.write(p, {"event": "finished", "id": row["id"], "outcome": CQ.NOT_CLOSED, "t": "2026-11-12T11:00:00Z",
                 "lines": ["BAD T 1 test failed"], "causes": [{"label": "PEER"}]})
    job = CQ.fold(CQ.read(p))[row["id"]]
    assert job.hand == "F1-X#3"
    job.state = CQ.DONE
    rr = CQ.rerun(p, job, head="def", t="2026-11-12T11:30:00Z")
    assert rr["hand"] == "F1-X#3" and CQ.fold(CQ.read(p))[rr["id"]].hand == "F1-X#3"


def test_h9_the_tool_submits_the_owners_current_hand(monkeypatch, capsys):
    cmd, calls = _submit_tool(monkeypatch, refuse=False)
    seen = {}
    monkeypatch.setattr(AS, "current", lambda *a, **k: SimpleNamespace(session="A1", state="OPEN", key="F1-DONE#4"))
    monkeypatch.setattr(CQ, "submit", lambda *a, **k: seen.update(k) or {"id": "F1-J1"})
    assert cmd(SimpleNamespace(cluster="F1-DONE", session="A1", at=None)) == 0
    assert seen["hand"] == "F1-DONE#4"


def _other_owner_world(close_session="A2", close_t="2026-11-11T20:41:24Z"):
    """The live F22 world: #6 held by prod-7a and closed 2026-11-11, #7 handed to A2 the same day."""
    events = [{"event": "handed", "cluster": "F22-X", "session": "prod-7a", "by": "t", "rows": [], "on": "2026-11-03"},
              {"event": "closed", "cluster": "F22-X", "by": "t", "on": "2026-11-11"},
              {"event": "handed", "cluster": "F22-X", "session": "A2", "by": "t", "rows": [], "on": "2026-11-11"}]
    jobs = {"j": CQ.Job("F22-J64", "F22-X", close_session, None, close_t, state=CQ.QUEUED)}
    return AS.fold(events), jobs


def test_h9_a_same_day_unnamed_close_is_placed_by_its_owner_when_only_one_hand_fits():
    assert D.freedom("A2", *_other_owner_world()) == (True, "A2 holds no open hand without a submitted close")


def test_h9_plant_the_date_only_rule_reads_a_working_session_busy():
    """The pre-registered rule (b) before its amendment: a same-day unnamed close on a re-hand is never placed."""
    st, jobs = _other_owner_world()
    a = st["F22-X"][-1]
    day = jobs["j"].submitted[:10]
    date_only_free = day > a.handed_on or (day == a.handed_on and a.number == 1)
    with pytest.raises(AssertionError):
        assert date_only_free, "A2's queued close must free it"


def test_h9_a_close_whose_session_held_no_fitting_hand_is_no_hands():
    st, jobs = _other_owner_world(close_session="prod-7a", close_t="2026-11-12T09:00:00Z")
    mine, unplaced = D.closes_of(st["F22-X"][-1], jobs, st["F22-X"])
    assert mine == [] and unplaced == []


# ------------------------------------------------------------------ H10 / H11 (CL-669, CL-670): the gates --waves prints
def _gated(batch_keys, waves, *, tiers, held=(), building=(), alone=(), finished=(), gates=True):
    kw = dict(tiers=tiers, alone=set(alone), building=set(building), gate={3: (1, 2)}) if gates else {}
    return D.pick_next(_batch(batch_keys), waves, blocked={}, finished=set(finished),
                       held={k: "S-X" for k in held}, known=set(tiers), **kw)


def test_h10_a_ready_tier_2_is_handed_before_any_tier_3_research():
    p = _gated(["T3-A", "T2-B"], [["T2-B"], ["T3-A"]], tiers={"T2-B": 2, "T3-A": 3})
    assert p.cluster == "T2-B" and not p.research_only


def _assert_nothing_built_beside_a_building_alone(pick):
    assert pick.cluster is None or pick.research_only, pick


def test_h11_plant_the_ungated_pick_hands_a_build_while_alone_is_building():
    p = _gated(["C-1"], [["AL-1"], ["C-1"]], tiers={"AL-1": 1, "C-1": 1}, held=["AL-1"], gates=False)
    with pytest.raises(AssertionError):
        _assert_nothing_built_beside_a_building_alone(p)


def test_h11_twin_while_alone_builds_nothing_else_is_handed_for_build():
    p = _gated(["C-1"], [["AL-1"], ["C-1"]], tiers={"AL-1": 1, "C-1": 1}, held=["AL-1"], building=["AL-1"],
               alone=["AL-1"])
    _assert_nothing_built_beside_a_building_alone(p)
    assert p.cluster == "C-1" and "ALONE and building" in p.why


def test_h11_alone_is_handed_at_its_turn_even_beside_builds_in_flight():
    """Its claim waits on them; the drain above means no new claimant arrives, so the wait is bounded."""
    tiers = {"AL-1": 1, "B-1": 1}
    p = _gated(["AL-1"], [["B-1"], ["AL-1"]], tiers=tiers, held=["B-1"], building=["B-1"], alone=["AL-1"])
    assert p.cluster == "AL-1" and not p.research_only


def test_h11_once_alone_is_handed_back_builds_resume():
    tiers = {"AL-1": 1, "C-1": 1}
    p = _gated(["C-1"], [["AL-1"], ["C-1"]], tiers=tiers, held=["AL-1"], alone=["AL-1"])   # AL-1's close queued
    assert p.cluster == "C-1" and not p.research_only


def test_h10_h11_building_is_read_per_hand():
    events = [{"event": "handed", "cluster": k, "session": s, "by": "t", "rows": [], "on": "2026-11-12"}
              for k, s in (("Q-1", "A1"), ("B-1", "A2"))]
    jobs = {"j": _job("Q1-J", "Q-1", "A1", CQ.QUEUED)}
    assert D.building(AS.fold(events), jobs) == {"B-1"}


def test_h10_h11_read_world_always_passes_the_gates(monkeypatch):
    import inspect
    src = inspect.getsource(D.read_world)
    call = src[src.index("pick = pick_next("):]
    call = call[:call.index("\n    out = ")]
    # F160 / CL-1046: `building` reads the same rows-now reader as the REOPENED readings
    for kw in ("tiers=", "alone=", "building=building(state, jobs, open_of=open_of)", "gate="):
        assert kw in call, kw


def test_both_hands_tell_a_cleared_session_to_start_with_the_build_method():
    """A cleared session waits for a prompt (amos-assistant, 2026-11-12): /clear alone starts nothing."""
    assert D.NEXT_STEP == "/clear, then /build-method"
    src = (REPO / "tools" / "dispatch.py").read_text(encoding="utf-8")
    assert "{D.NEXT_STEP}" in src and "/clear it;" not in src


def test_a_submit_hand_tells_the_session_to_bring_the_clear_to_the_assistant():
    """A9 waited about three hours on F138 because its /clear ask went only to its terminal (amos-assistant)."""
    assert "amos-assistant" in D.REPORT_HAND and "Hussain clears" in D.REPORT_HAND
    assert "do not ask for the clear at this terminal" in D.REPORT_HAND



# ------------------------------------------------------------------ the tier order is a PRIORITY, not a block
# Hussain 2026-11-12 (dated note under addendum 1169): "tier 3 doesnt have to wait for 1 and 2 to finish building
# but tier 1 and 2 should be delegated first". Supersedes the block of H10 and its two refinements of the same day.
TIERS = {"T2-A": 2, "T2-B": 2, "T3-A": 3}


def _priority_pick(batch, waves, held=(), building=()):
    return D.pick_next(_batch(batch), waves, blocked={}, finished=set(), held={k: "S-X" for k in held},
                       known=set(TIERS), tiers=TIERS, alone=set(), building=set(building), gate={3: (1, 2)})


def _blocking_pick(batch, waves, held=(), building=()):
    """The plant: the superseded gate, which held tier 3 while a tier-1/2 cluster was being built."""
    p = _priority_pick(batch, waves, held, building)
    if p.cluster and TIERS.get(p.cluster) == 3 and any(TIERS[k] < 3 for k in building):
        return D.Pick(p.cluster, research_only=True, why="tier gate: waits on a tier-1/2 build")
    return p


def _assert_tier_3_builds_while_tier_2_is_in_flight(pick_fn):
    p = pick_fn(["T3-A"], [["T2-A"], ["T3-A"]], held=["T2-A"], building=["T2-A"])
    assert p.cluster == "T3-A" and not p.research_only, p


def test_priority_plant_a_gate_that_blocks_tier_3_on_an_in_flight_tier_2_build():
    with pytest.raises(AssertionError):
        _assert_tier_3_builds_while_tier_2_is_in_flight(_blocking_pick)


def test_priority_twin_tier_3_is_handed_to_build_once_no_tier_2_is_free():
    _assert_tier_3_builds_while_tier_2_is_in_flight(_priority_pick)
    p = _priority_pick(["T3-A"], [["T2-A"], ["T3-A"]], held=["T2-A"], building=["T2-A"])
    assert "no tier-1/2 cluster is left to hand" in p.why


def test_priority_a_free_tier_2_is_handed_before_tier_3_whatever_the_order():
    p = _priority_pick(["T3-A", "T2-B"], [["T3-A"], ["T2-B"]])          # tier 3 earlier in wave AND batch
    assert p.cluster == "T2-B" and not p.research_only, p


def test_priority_alone_and_the_ruling_blocked_path_stay():
    p = D.pick_next(_batch(["T3-A"]), [["T2-A"], ["T3-A"]], blocked={}, finished=set(), held={"T2-A": "S"},
                    known=set(TIERS), tiers=TIERS, alone={"T2-A"}, building={"T2-A"}, gate={3: (1, 2)})
    assert p.research_only and "ALONE" in p.why
    p = D.pick_next(_batch(["T3-A"]), [], blocked={"T3-A": ["CL-1"]}, finished=set(), held={},
                    known=set(TIERS), tiers=TIERS, alone=set(), building=set(), gate={3: (1, 2)})
    assert p.research_only and "CL-1" in p.why


def test_priority_the_named_exemption_list_is_retired():
    assert not hasattr(D, "TIER_GATE_EXEMPT")


# ------------------------------------------------------------------ CL-681: an order hold is not a ruling hold
def _alone_hold():
    return D.pick_next(_batch(["T3-A"]), [["T2-A"], ["T3-A"]], blocked={}, finished=set(), held={"T2-A": "S"},
                       known=set(TIERS), tiers=TIERS, alone={"T2-A"}, building={"T2-A"}, gate={3: (1, 2)})


def _assert_order_hold_never_says_ruling(words):
    assert "ruling-blocked" not in words and "not by a ruling" in words, words


def test_cl681_plant_one_constant_for_both_holds_says_ruling_blocked():
    with pytest.raises(AssertionError):
        _assert_order_hold_never_says_ruling(f"no approved cluster may be built now; {D.RESEARCH_ONLY}")


def test_cl681_twin_an_alone_hold_is_worded_as_the_build_order_everywhere():
    p = _alone_hold()
    assert p.research_only and p.hold == "order"
    _assert_order_hold_never_says_ruling(p.why)
    _assert_order_hold_never_says_ruling(D.hand_why(_batch(["T3-A"]), p))
    rows = [{"event": "handed", "cluster": "T3-A", "session": "A1", "by": "t", "rows": [], "on": "2026-11-12",
             "why": D.hand_why(_batch(["T3-A"]), p)}]
    _assert_order_hold_never_says_ruling(D.start_lines(rows, "A1")[0])


def test_cl681_a_ruling_hold_keeps_its_words():
    p = D.pick_next(_batch(["T3-A"]), [], blocked={"T3-A": ["CL-1"]}, finished=set(), held={}, known=set(TIERS),
                    tiers=TIERS, alone=set(), building=set(), gate={3: (1, 2)})
    assert p.hold == "ruling" and D.RESEARCH_ONLY in D.hand_why(_batch(["T3-A"]), p)
