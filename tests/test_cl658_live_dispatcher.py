"""F160 / CL-658 — the live dispatcher (`adaptive_apex/governance/dispatcher.py`,
`tools/dispatch.py`; research `research/R-LIVE-DISPATCHER.md` and
`research/R-CL658-live-dispatcher.md`).

Each defect class has a RED plant (a dispatcher with the defect, run through
the same assertions) and a GREEN twin (the shipped code on the same path):

* P-batch (the research's C5): a dispatcher that ignores the approved batch
  hands out-of-batch clusters; the shipped pick never does, over 400 random
  worlds.
* P-double: a dispatcher that ignores the board hands a cluster OPEN to
  another session; the shipped pick never does.
* P-order: a ready-first or batch-order pick does not follow the build waves;
  the shipped pick takes the earliest wave, whatever the batch's own order.
* Authority (R-CL658-1, provisional): a batch written from any Claude Code
  session but amos-assistant is refused; Hussain's own terminal is not.
* Freedom: a session is free only when every open hand of it has a submitted
  close that has not come back red.
* The one act: tree added (or kept and synced) and the hand written with it,
  in a scratch git estate; refused when not free, and never outside the batch.
* The start hook (R-CL658-2, provisional): YOUR NEXT CLUSTER for a dispatched
  hand, with the batch's quoted word; nothing for a hand typed by the assistant.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D
from adaptive_apex.governance import fold_claims as FC
from adaptive_apex.governance import git_env


# ------------------------------------------------------------------ helpers
def _batch(keys, bid="B-1", quote="yes, those"):
    return D.Batch(bid, "2026-11-11", tuple(keys), quote, D.BATCH_WRITER)


def _world(rng):
    """A random board: keys in waves, some blocked, some done, some held."""
    keys = [f"F{i:03d}-X" for i in range(rng.randint(3, 25))]
    blocked = {k: ["CL-1"] for k in keys if rng.random() < 0.15}
    finished = {k for k in keys if rng.random() < 0.1}
    ready = [k for k in keys if k not in blocked and k not in finished]
    rng.shuffle(ready)
    waves, i = [], 0
    while i < len(ready):
        n = rng.randint(1, 5)
        waves.append(ready[i:i + n])
        i += n
    held = {k: "S-OTHER" for k in keys if rng.random() < 0.2}
    batch = _batch(rng.sample(keys, rng.randint(0, len(keys))))
    return dict(batch=batch, waves=waves, blocked=blocked, finished=finished, held=held,
                known=set(keys))


def _batch_ignoring(batch, waves, *, blocked, finished, held, known):
    """THE P-batch PLANT: the first ready cluster in wave order, batch or not."""
    for w in waves:
        for k in w:
            if k not in held and k not in finished:
                return D.Pick(k)
    return D.Pick(None)


def _board_ignoring(batch, waves, *, blocked, finished, held, known):
    """THE P-double PLANT: honours the batch, ignores who holds what."""
    return D.pick_next(batch, waves, blocked=blocked, finished=finished, held={}, known=known)


def _batch_order(batch, waves, *, blocked, finished, held, known):
    """THE P-order PLANT: the batch's own order, not the build waves'."""
    for k in batch.clusters:
        if k in known and k not in finished and k not in held and k not in blocked:
            return D.Pick(k)
    return D.Pick(None)


def _violations(picker, seeds=400):
    out = {"outside": 0, "double": 0, "order": 0, "picks": 0}
    for s in range(seeds):
        w = _world(random.Random(s))
        p = picker(w["batch"], w["waves"], blocked=w["blocked"], finished=w["finished"],
                   held=w["held"], known=w["known"])
        if not p.cluster:
            continue
        out["picks"] += 1
        out["outside"] += p.cluster not in w["batch"].clusters
        out["double"] += p.cluster in w["held"]
        if not p.research_only:
            rank = {k: n for n, ws in enumerate(w["waves"]) for k in ws}
            eligible = [rank[k] for k in w["batch"].clusters if k in rank
                        and k not in w["held"] and k not in w["finished"]]
            out["order"] += bool(eligible) and rank.get(p.cluster, 99) != min(eligible)
    return out


# ------------------------------------------------------------ the pick
def test_plant_a_batch_ignoring_dispatcher_hands_outside_the_batch():
    v = _violations(_batch_ignoring)
    assert v["outside"] > 0


def test_twin_the_shipped_pick_never_hands_outside_the_batch():
    v = _violations(D.pick_next)
    assert v["picks"] > 100 and v["outside"] == 0


def test_plant_a_board_ignoring_dispatcher_hands_a_held_cluster():
    assert _violations(_board_ignoring)["double"] > 0


def test_twin_the_shipped_pick_never_hands_a_held_cluster():
    assert _violations(D.pick_next)["double"] == 0


def test_plant_a_batch_order_pick_does_not_follow_the_build_waves():
    assert _violations(_batch_order)["order"] > 0


def test_twin_the_shipped_pick_takes_the_earliest_wave_whatever_the_batch_order():
    assert _violations(D.pick_next)["order"] == 0
    p = D.pick_next(_batch(["C", "B", "A"]), [["A"], ["B"], ["C"]], blocked={}, finished=set(),
                    held={}, known={"A", "B", "C"})
    assert (p.cluster, p.wave) == ("A", 1)


def test_no_batch_hands_nothing():
    p = D.pick_next(None, [["A"]], blocked={}, finished=set(), held={}, known={"A"})
    assert p.cluster is None and "no approved batch" in p.why


def test_a_blocked_cluster_is_offered_research_only_and_only_when_none_is_ready():
    kw = dict(blocked={"B": ["CL-9"]}, finished=set(), held={}, known={"A", "B"})
    assert D.pick_next(_batch(["B", "A"]), [["A"]], **kw).cluster == "A"
    p = D.pick_next(_batch(["B", "A"]), [["A"]], **{**kw, "held": {"A": "S"}})
    assert p.cluster == "B" and p.research_only and p.blocked_by == ["CL-9"]


def test_every_skip_is_named():
    p = D.pick_next(_batch(["Z", "A", "B", "C"]), [["C"]], blocked={}, finished={"A"},
                    held={"B": "S2"}, known={"A", "B", "C"})
    assert p.cluster == "C"
    assert dict(p.skipped) == {"Z": "not on the board", "A": "done", "B": "OPEN to S2"}


# ------------------------------------------------------------ the batch record
def _approve(path, **kw):
    args = dict(batch_id="B-1", on="2026-11-11", clusters=["A", "B"], quote="yes",
                by=D.BATCH_WRITER, actor=D.BATCH_WRITER, known={"A", "B"})
    args.update(kw)
    return D.write_batch(path, **args)


def test_plant_a_batch_from_an_engineering_session_is_refused(tmp_path):
    with pytest.raises(D.DispatchRefused, match="amos-assistant alone"):
        _approve(tmp_path / "b.jsonl", actor="A3")
    assert not (tmp_path / "b.jsonl").exists() or D.read_rows(tmp_path / "b.jsonl") == []


def test_twin_the_assistant_and_hussains_own_terminal_may_write_a_batch(tmp_path):
    p = tmp_path / "b.jsonl"
    _approve(p)
    _approve(p, batch_id="B-2", actor=None, by="Hussain")
    assert [r["batch_id"] for r in D.read_rows(p)] == ["B-1", "B-2"]


@pytest.mark.parametrize("kw, words", [
    (dict(quote="  "), "VERBATIM"),
    (dict(clusters=[]), "at least one"),
    (dict(clusters=["A", "A"]), "twice"),
    (dict(clusters=["A", "Q"]), "not on the board"),
])
def test_a_malformed_batch_is_refused_and_nothing_is_written(tmp_path, kw, words):
    p = tmp_path / "b.jsonl"
    with pytest.raises(D.DispatchRefused, match=words):
        _approve(p, **kw)
    assert D.read_rows(p) == []


def test_a_batch_is_never_rewritten_and_the_newest_standing_one_governs(tmp_path):
    p = tmp_path / "b.jsonl"
    _approve(p)
    with pytest.raises(D.DispatchRefused, match="never rewritten"):
        _approve(p, clusters=["B"])
    _approve(p, batch_id="B-2", clusters=["B"])
    assert D.current_batch(D.read_rows(p)).batch_id == "B-2"
    D.withdraw_batch(p, batch_id="B-2", on="2026-11-12", by=D.BATCH_WRITER, why="re-ranked",
                     actor=D.BATCH_WRITER)
    assert D.current_batch(D.read_rows(p)).batch_id == "B-1"
    with pytest.raises(D.DispatchRefused):
        D.withdraw_batch(p, batch_id="B-1", on="2026-11-12", by="A3", why="x", actor="A3")


def test_a_torn_batch_row_is_named_never_skipped(tmp_path):
    p = tmp_path / "b.jsonl"
    p.write_text('{"event": "approved"\n', encoding="utf-8")
    with pytest.raises(D.DispatchRefused, match="not JSON"):
        D.read_rows(p)


# ------------------------------------------------------------ freedom
def _state(*hands):
    rows = [{"event": "handed", "cluster": k, "session": s, "by": "t", "rows": [], "on": "2026-11-11"}
            for k, s in hands]
    return AS.fold(rows)


def _jobs(*specs):
    out = {}
    for i, (cluster, state, outcome) in enumerate(specs):
        out[f"j{i}"] = CQ.Job(f"j{i}", cluster, "A1", None, f"2026-11-11T0{i}:00", state=state,
                              outcome=outcome)
    return out


@pytest.mark.parametrize("jobs, free", [
    ((), False),
    ((("K", CQ.QUEUED, None),), True),
    ((("K", CQ.RUNNING, None),), True),
    ((("K", CQ.DONE, CQ.CLOSED),), True),
    ((("K", CQ.DONE, CQ.NOT_CLOSED),), False),
    ((("K", CQ.DONE, CQ.DIED),), False),
    ((("OTHER", CQ.QUEUED, None),), False),
])
def test_a_session_is_free_only_when_each_open_hand_has_a_submitted_close(jobs, free):
    ok, why = D.freedom("A1", _state(("K", "A1"), ("Z", "A2")), _jobs(*jobs))
    assert ok is free, why
    if not free:
        assert "K" in why


# ------------------------------------------------------------ the forecast
def _claims(*holds):
    rows = [{"verb": "claim", "session": s, "cluster": c, "units": list(u)} for s, c, u in holds]
    return FC.fold(rows)


def test_a_shared_basename_forecasts_a_wait_and_names_the_holder():
    st = _claims(("A7", "F98", ["adaptive_apex/governance/jsonl_rows.py"]))
    f = D.forecast(st, "A3", "F84", {"jsonl_rows.py", "quote.py"}, [])
    assert f.verb == "wait" and f.holders == ["A7/F98"]


def test_twin_disjoint_hub_functions_forecast_a_grant():
    st = _claims(("A7", "F98", ["scripts/loop_background.py::judge_survivor"]))
    f = D.forecast(st, "A3", "F84", {"loop_background.py::prepare_instrument"}, [])
    assert f.verb == "claim" and f.holders == []


def test_the_bookkeeping_holders_are_named_for_the_fold():
    st = _claims(("A6", "F153", ["adaptive_apex/governance/id_registry.py::module::CL_DISPOSITION"]),
                 ("A3", "F84", ["x.py"]))
    f = D.forecast(st, "A3", "F84", {"x.py"}, ["adaptive_apex/governance/id_registry.py"])
    assert f.bookkeeping == ["A6/F153 on id_registry.py::module::CL_DISPOSITION"]


# ------------------------------------------------------------ the start hook's lines
def _hand_rows(why):
    return [{"event": "handed", "cluster": "F84-Q", "session": "A3", "by": "amos-assistant",
             "rows": ["CL-287"], "on": "2026-11-11", "why": why, "tree": "C:/dev/wt-A3"}]


def test_a_dispatched_hand_is_announced_with_the_batch_word():
    rows = [{"event": "approved", "batch_id": "B-7", "on": "2026-11-11", "clusters": ["F84-Q"],
             "quote": "give those out", "by": D.BATCH_WRITER}]
    b = D.current_batch(rows)
    lines = D.start_lines(_hand_rows(D.hand_why(b, D.Pick("F84-Q", why="first in build order"))),
                          "A3", rows)
    assert len(lines) == 1
    assert lines[0].startswith("YOUR NEXT CLUSTER: F84-Q, rows CL-287")
    assert 'batch B-7 (Hussain, 2026-11-11: "give those out")' in lines[0]
    assert "/build-method" in lines[0] and "C:/dev/wt-A3" in lines[0]


def test_twin_a_hand_the_assistant_typed_is_not_announced_and_nor_is_a_peers():
    assert D.start_lines(_hand_rows("relayed by amos-assistant"), "A3") == []
    assert D.start_lines(_hand_rows(f"{D.DISPATCH_TAG} B-7, x"), "A4") == []
    assert D.start_lines(_hand_rows(f"{D.DISPATCH_TAG} B-7, x"), None) == []


def test_the_hook_carries_the_line_before_the_method_line(tmp_path, monkeypatch):
    from tools.hooks import session_start as H
    board = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(board) / AS.LEDGER_NAME)
    AS.hand("F84-Q", "A3", by="amos-assistant", on="2026-11-11", rows=["CL-287"], root=board,
            why=f"{D.DISPATCH_TAG} B-7, first", tree=str(tmp_path))
    monkeypatch.setattr(D, "batch_path", lambda root=None: tmp_path / "none.jsonl")
    (tmp_path / "CLAUDE.md").write_text("# x\n\n## Standing rules\n\n- **R.** x\n", encoding="utf-8")
    out = H.compose({"source": "startup", "cwd": str(tmp_path), "session_title": "A3"},
                    project=str(tmp_path), vault=tmp_path, env={"AMOS_SESSION": "A3"},
                    sessions_dir=str(tmp_path / "none"))
    assert "SESSION A3" in out
    assert "YOUR NEXT CLUSTER: F84-Q" in out
    assert out.index("YOUR NEXT CLUSTER") < out.index(H.BUILD_METHOD_LINE)


# ------------------------------------------------------------ the one act
def _g(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def estate(monkeypatch):
    base = Path(tempfile.mkdtemp(prefix="disp_test_"))
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    main = base / "main"
    main.mkdir()
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"),
                 ("commit.gpgsign", "false"), ("core.autocrlf", "false")):
        _g(main, "config", k, v)
    (main / "a.txt").write_text("1\n", encoding="utf-8", newline="\n")
    _g(main, "add", ".")
    _g(main, "commit", "-q", "-m", "base")
    board = base / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(board) / AS.LEDGER_NAME)
    yield {"base": base, "main": main, "board": board}
    for p in sorted(base.glob("wt-*")):
        shutil.rmtree(p, ignore_errors=True)
    subprocess.run(["git", "-C", str(main), "worktree", "prune"], capture_output=True,
                   env=git_env.scratch_env(main))
    shutil.rmtree(base, ignore_errors=True)


def _reading(free=True, pick="F84-Q", batch=("F84-Q",)):
    b = _batch(batch) if batch is not None else None
    return D.Reading("A3", free, "test", b, D.Pick(pick, wave=1, why="first in build order"),
                     rows=["CL-287"])


def test_the_one_act_adds_the_tree_and_hands_with_it(estate):
    out = D.dispatch("A3", by="amos-assistant", on="2026-11-11", main=estate["main"],
                     assign_root=estate["board"], reading=_reading())
    tree = Path(out["tree"])
    assert tree.is_dir() and tree.name == "wt-A3"
    rows = AS._rows(AS.ledger_path(estate["board"]))
    assert [r["event"] for r in rows] == ["bound", "handed"]
    hand = rows[-1]
    assert hand["cluster"] == "F84-Q" and hand["rows"] == ["CL-287"]
    assert os.path.normcase(hand["tree"]) == os.path.normcase(str(tree))
    assert hand["why"].startswith(f"{D.DISPATCH_TAG} B-1")
    assert D.start_lines(rows, "A3")[0].startswith("YOUR NEXT CLUSTER: F84-Q")


def test_twin_a_session_with_its_own_tree_keeps_it_and_is_synced(estate):
    first = D.dispatch("A3", by="amos-assistant", on="2026-11-11", main=estate["main"],
                       assign_root=estate["board"], reading=_reading())
    AS.close("F84-Q", by="t", on="2026-11-11", verdict={"passed": True}, root=estate["board"])
    (estate["main"] / "b.txt").write_text("2\n", encoding="utf-8", newline="\n")
    _g(estate["main"], "add", "b.txt")
    _g(estate["main"], "commit", "-q", "-m", "peer")
    out = D.dispatch("A3", by="amos-assistant", on="2026-11-12", main=estate["main"],
                     assign_root=estate["board"], reading=_reading(pick="F85-R", batch=("F85-R",)))
    assert out["tree"] == first["tree"] and "fast-forwarded" in out["done"][0]
    assert (Path(out["tree"]) / "b.txt").exists()


@pytest.mark.parametrize("reading, words", [
    (dict(free=False), "not free"),
    (dict(batch=None), "first in build order"),
    (dict(pick=None), "first in build order"),
    (dict(pick="F99-OUT", batch=("F84-Q",)), "not in batch"),
])
def test_the_one_act_refuses_and_writes_nothing(estate, reading, words):
    with pytest.raises(D.DispatchRefused, match=words):
        D.dispatch("A3", by="amos-assistant", on="2026-11-11", main=estate["main"],
                   assign_root=estate["board"], reading=_reading(**reading))
    assert AS._rows(AS.ledger_path(estate["board"])) == []
    assert not (estate["base"] / "wt-A3").exists()


def test_a_bound_tree_that_is_gone_is_refused_not_replaced(estate):
    AS.bind("A3", str(estate["base"] / "wt-gone"), by="t", on="2026-11-11", why="x",
            root=estate["board"])
    with pytest.raises(D.DispatchRefused, match="which is gone"):
        D.dispatch("A3", by="amos-assistant", on="2026-11-11", main=estate["main"],
                   assign_root=estate["board"], reading=_reading())


def test_the_render_names_the_batch_the_skips_and_the_forecast():
    r = _reading()
    r.pick.skipped = [("F10-X", "done")]
    r.forecast = D.Forecast("wait", ["A7/F98"], ["A6/F153 on id_registry.py"])
    text = "\n".join(D.render(r))
    assert 'Hussain: "yes, those"' in text and "skipped F10-X: done" in text
    assert "would WAIT on A7/F98" in text and "researches" in text and "FORECAST" in text


# ------------------------------------------------------------ the tool, on a scratch live root
@pytest.fixture
def tool(tmp_path, monkeypatch):
    from adaptive_apex.governance import live_root as LR
    from tools import dispatch as T
    monkeypatch.setattr(LR, "live_root", lambda *a, **k: tmp_path)
    monkeypatch.setattr(T, "_actor", lambda: (None, D.BATCH_WRITER))
    from adaptive_apex.governance import handoff_check as H
    monkeypatch.setattr(H, "cluster_table", lambda: {"F1-A": object(), "F2-B": object()})
    return T, tmp_path


def test_the_tool_approves_shows_and_withdraws_a_batch_under_the_live_root(tool, capsys):
    T, live = tool
    assert T.main(["batch", "approve", "--id", "B-1", "--on", "2026-11-11", "--by", D.BATCH_WRITER,
                   "--quote", "yes, those two", "F1-A", "F2-B"]) == 0
    assert D.current_batch(D.read_rows(D.batch_path(live))).clusters == ("F1-A", "F2-B")
    assert T.main(["batch", "show"]) == 0
    assert 'CURRENT B-1' in capsys.readouterr().out
    assert T.main(["batch", "withdraw", "--id", "B-1", "--by", D.BATCH_WRITER, "--why", "re-ranked",
                   "--on", "2026-11-12"]) == 0
    assert D.current_batch(D.read_rows(D.batch_path(live))) is None


def test_plant_the_tool_refuses_a_batch_from_an_engineering_session(tool, monkeypatch, capsys):
    T, live = tool
    monkeypatch.setattr(T, "_actor", lambda: (None, "A3"))
    assert T.main(["batch", "approve", "--id", "B-1", "--on", "2026-11-11", "--by", D.BATCH_WRITER,
                   "--quote", "x", "F1-A"]) == 1
    assert "REFUSED" in capsys.readouterr().out and D.read_rows(D.batch_path(live)) == []


def test_the_tool_refuses_an_undeclared_actor_before_any_hand(tool, monkeypatch, capsys):
    T, _live = tool
    monkeypatch.setattr(T, "_actor", lambda: ("REFUSED under 28.F(iii): no name", None))
    assert T.main(["hand", "--session", "A3", "--by", D.BATCH_WRITER]) == 1
    assert "no name" in capsys.readouterr().out


# ------------------------------------------------------------ the gate, through the shipped pick
def test_the_gate_runs_on_the_shipped_pick_and_its_plants_fire_on_a_small_world():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mc_live_dispatcher", Path(__file__).resolve().parents[1] / "scripts" / "mc_live_dispatcher.py")
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    P = {**M.BASE, "seeds": 6, "boot": 200}
    w = M.snapshot_world()
    base = M.invariants(M.run(w, P, list(range(6)), set()))
    assert all(base.values()), base
    assert M.simulate.__globals__["D"].pick_next is D.pick_next
    for plant, inv in (("ignore-batch", "I1_no_out_of_batch_hand"),
                       ("lifo", "I2_wave_order_starves_none"),
                       ("no-latency", "I3_latency_gain_ci_excludes_0"),
                       ("honour-system", "I4_no_overlapping_concurrent_build")):
        assert M.invariants(M.run(w, P, list(range(6)), {plant}))[inv] is False, plant


# ------------------------------------------------------------ /clear then /build-method (R-CL658-2)
def test_the_method_skill_announces_a_dispatched_hand_after_a_clear(tmp_path, monkeypatch):
    """The dispatched hand is also printed by the tool the /build-method skill
    runs, beside the start hook's line (R-CL658-2, ruled option (b))."""
    from tools import build_method as BM
    board = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(board) / AS.LEDGER_NAME)
    monkeypatch.setattr(D, "batch_path", lambda root=None: tmp_path / "none.jsonl")
    AS.hand("F84-Q", "A3", by="amos-assistant", on="2026-11-11", rows=["CL-287"], root=board,
            why=f"{D.DISPATCH_TAG} B-7, first", tree=str(tmp_path))
    text = BM.dispatch_block(session="A3")
    assert "=== YOUR NEXT CLUSTER" in text and "F84-Q" in text
    assert BM.dispatch_block(session="A4") == ""


def _session_start_matchers():
    cfg = json.loads((Path(__file__).resolve().parents[1] / ".claude" / "settings.json")
                     .read_text(encoding="utf-8"))
    return {m["hooks"][0]["args"][-1].rsplit("/", 1)[-1]: m["matcher"].split("|")
            for m in cfg["hooks"]["SessionStart"]}


def test_the_start_hook_runs_on_clear_so_a_cleared_session_reads_its_hand():
    """R-CL658-2, RULED by Hussain 2026-11-11, option (b), "yes to both" (ledger
    note under addendum 1151, 6d1c4bc1): the start hook's matchers gain `clear`,
    so after /clear the hook prints YOUR NEXT CLUSTER by itself."""
    m = _session_start_matchers()
    assert set(m["session_start.py"]) == {"startup", "resume", "compact", "clear"}


def test_twin_the_rearm_hook_keeps_r_law_1s_three_matchers():
    """The ruling moved the session-start hook only; the close-rearm hook keeps
    R-LAW-1's three, because the dispatch line does not need it."""
    m = _session_start_matchers()
    assert set(m["close_rearm.py"]) == {"startup", "resume", "compact"}


def test_a_dispatcher_it_cannot_read_is_named_and_the_method_still_prints(monkeypatch, capsys):
    from tools import build_method as BM

    def boom(*a, **k):
        raise RuntimeError("planted")
    monkeypatch.setattr(D, "start_lines", boom)
    assert "could not read the dispatcher (RuntimeError: planted)" in BM.dispatch_block(session="A3")
    monkeypatch.setenv("AMOS_SESSION", "A3")
    assert BM.main([]) == 0
    out = capsys.readouterr().out
    assert "THE BUILD METHOD" in out and "could not read the dispatcher" in out
