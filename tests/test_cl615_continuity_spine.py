"""F148 / CL-615: the continuity spine — a build's progress kept OUTSIDE a
session's context, in the fix loop's one builder log, opened by the board's
hand (research/R-CL615-continuity-spine.md)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from adaptive_apex.health import fix_loop as fl

C = "F900-PLANTED-SPINE"
S = "prod-planted"


def _handed(cluster=C, session=S, on="2026-11-10"):
    return {"event": "handed", "cluster": cluster, "session": session, "on": on,
            "by": "amos-assistant", "rows": ["CL-900"]}


def _closed(cluster=C, session=S, on="2026-11-11"):
    return {"event": "closed", "cluster": cluster, "session": session, "on": on,
            "by": "amos-assistant", "verdict": {"passed": True}}


def _agent_rows(health: Path):
    p = Path(fl.loop_paths(str(health))[1])
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if p.exists() else []


# ----------------------------------------------------------------- the record

def test_a_hand_can_record_its_progress(tmp_path):
    """The plant: before this fold no verb accepted a board hand, so the log
    was never written (measured 2026-11-10: the file did not exist)."""
    e = fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-10", step=8, next="write the graded source table")
    assert e["row"] == fl.hand_row(C) and e["inst"] == 1 and e["verb"] == "progressed"
    assert _agent_rows(tmp_path)[-1]["next"] == "write the graded source table"


def test_the_nightly_fold_never_sees_a_hand_row(tmp_path):
    """The twin: the health rows the checker opens read exactly as before."""
    fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                  on="2026-11-10", step=2, next="route the claim")
    assert fl.load(str(tmp_path)) == {}


def test_another_session_may_not_write_a_hand_it_does_not_hold(tmp_path):
    with pytest.raises(ValueError, match="holds"):
        fl.hand_event(str(tmp_path), [_handed()], cluster=C, session="prod-other",
                      verb="progressed", on="2026-11-10", step=3, next="x" * 10)
    assert _agent_rows(tmp_path) == []


def test_a_closed_or_unhanded_cluster_takes_no_progress(tmp_path):
    for board in ([], [_handed(), _closed()]):
        with pytest.raises(ValueError, match="OPEN"):
            fl.hand_event(str(tmp_path), board, cluster=C, session=S, verb="progressed",
                          on="2026-11-12", step=3, next="anything at all")
    assert _agent_rows(tmp_path) == []


@pytest.mark.parametrize("step,nxt", [(0, "a real next act"), (fl.DRILL_STEPS + 1, "a real next act"),
                                      (5, ""), (5, "  ")])
def test_progress_names_a_drill_step_and_the_next_act(tmp_path, step, nxt):
    with pytest.raises(ValueError):
        fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-10", step=step, next=nxt)


def test_the_drill_step_count_is_fix_drills_own_table():
    drill = (Path(__file__).resolve().parents[1] / "FIX_DRILL.md").read_text(encoding="utf-8")
    # a struck step (22's old wording, kept by strike) is still a step
    steps = {int(m) for m in re.findall(r"^\| (\d+) \| (?:~~)?\*\*", drill, re.M)}
    assert steps == set(range(1, fl.DRILL_STEPS + 1))


def test_the_drill_verbs_stay_refused_for_a_hand(tmp_path):
    """Out of scope, stated: diagnose/contract/prove keep the checker's rows."""
    with pytest.raises(ValueError, match="verbs"):
        fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="proved",
                      on="2026-11-10")


# ----------------------------------------------------------------- the reading

def test_a_rehand_starts_empty_and_names_where_the_last_hand_stopped(tmp_path):
    h = str(tmp_path)
    board = [_handed()]
    fl.hand_event(h, board, cluster=C, session=S, verb="progressed", on="2026-11-10",
                  step=12, next="run the plant on HEAD")
    board += [_closed(), _handed(session="prod-next", on="2026-11-12")]
    v = fl.hand_progress(fl._rows(fl.loop_paths(h)[1]), board, C)
    assert v["key"] == f"{C}#2" and v["session"] == "prod-next" and v["latest"] is None
    assert v["previous"]["step"] == 12 and v["previous"]["session"] == S


def test_the_latest_progress_of_the_current_hand_wins(tmp_path):
    h = str(tmp_path)
    for step, nxt in ((4, "differential"), (11, "write the contract")):
        fl.hand_event(h, [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-10", step=step, next=nxt)
    v = fl.hand_progress(fl._rows(fl.loop_paths(h)[1]), [_handed()], C)
    assert v["latest"]["step"] == 11 and v["count"] == 2


def test_the_block_says_so_when_nothing_was_recorded():
    text = fl.progress_block([{"key": f"{C}#1", "session": S, "latest": None,
                               "previous": None, "count": 0}])
    assert "NO PROGRESS RECORDED" in text and f"{C}#1" in text


def test_the_block_fits_its_budget_however_long_the_record():
    v = {"key": f"{C}#1", "session": S, "count": 1, "previous": None,
         "latest": {"step": 9, "next": "n" * 5000, "files": ["f" * 300] * 50,
                    "evidence": "e" * 9000, "on": "2026-11-10"}}
    assert len(fl.progress_block([v] * 4, budget=3000)) <= 3000


# ----------------------------------------------------------------- the hooks

def _board_at(monkeypatch, tmp_path, events):
    from adaptive_apex.governance import assignments as AS
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: tmp_path / "board.jsonl")
    monkeypatch.setattr(AS, "_rows", lambda p: list(events))


def _live_at(monkeypatch, tmp_path):
    from adaptive_apex.governance import live_root
    monkeypatch.setattr(live_root, "live_root", lambda root=None: tmp_path)


def test_precompact_carries_the_progress_and_asks_for_it_verbatim(monkeypatch, tmp_path):
    from tools.hooks import pre_compact as PC
    _board_at(monkeypatch, tmp_path, [_handed()])
    _live_at(monkeypatch, tmp_path)
    fl.hand_event(str(tmp_path / "data" / "health"), [_handed()], cluster=C, session=S,
                  verb="progressed", on="2026-11-10", step=13, next="run the gate's fresh seed")
    out = PC.compose({"cwd": str(tmp_path)}, project=str(tmp_path), env={"AMOS_SESSION": S},
                     sessions_dir=str(tmp_path / "none"))
    assert "VERBATIM" in out and "run the gate's fresh seed" in out and len(out) <= PC.CAP


def test_precompact_names_a_session_with_no_name(tmp_path):
    from tools.hooks import pre_compact as PC
    out = PC.compose({}, project=str(tmp_path), env={}, sessions_dir=str(tmp_path / "none"))
    assert "declares no name" in out


def test_the_start_hook_puts_progress_before_the_rules_and_writes_nothing(monkeypatch, tmp_path):
    from tools.hooks import session_start as SS
    _board_at(monkeypatch, tmp_path, [_handed()])
    _live_at(monkeypatch, tmp_path)
    health = tmp_path / "data" / "health"
    fl.hand_event(str(health), [_handed()], cluster=C, session=S, verb="progressed",
                  on="2026-11-10", step=6, next="classify against the interval")
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    text = SS.progress_lines(S, str(tmp_path))
    assert "classify against the interval" in text
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before   # addendum 940


def test_a_long_start_output_is_cut_after_the_progress_never_through_it():
    from tools.hooks import session_start as SS
    progress = fl.progress_block([{"key": f"{C}#1", "session": S, "count": 1, "previous": None,
                                   "latest": {"step": 9, "next": "KEEP-THIS-NEXT", "on": "d"}}])
    out = SS.fit("\n".join(["HEAD", progress, "rules " * 3000]) + "\n\n28.F x\n\n28.G y")
    assert "KEEP-THIS-NEXT" in out and len(out) <= SS.BUDGET + 200


def test_the_status_line_reads_the_cache_and_prints_unknowns_as_unknown():
    from tools.hooks import statusline as SL
    ev = {"session_name": S, "workspace": {"current_dir": "C:/x/wt-me"},
          "context_window": {"used_percentage": 55.4}}
    assert SL.line(ev, {"hand": f"{C}#1", "step": 12}) == f"{S} | wt-me | {C}#1 | step 12 | ctx 55%"
    assert SL.line({}, None) == "? | ? | no hand | no progress recorded | ctx ?"


def test_session_end_records_the_end_and_releases_nothing(tmp_path):
    from adaptive_apex.governance import build_progress as BP
    from tools.hooks import session_end as SE
    row = SE.record({"reason": "prompt_input_exit"}, live=tmp_path, at="2026-11-10 16:00:00Z",
                    env={"AMOS_SESSION": S}, sessions_dir=str(tmp_path / "none"))
    assert row["ended"] == "2026-11-10 16:00:00Z" and row["end_reason"] == "prompt_input_exit"
    assert BP.read_status(tmp_path, S)["ended"] == "2026-11-10 16:00:00Z"
    assert not (tmp_path / "data" / "governance" / "fold_claims").exists()


# ----------------------------------------------------------------- dead holders

def _registry(tmp_path, entries):
    d = tmp_path / "sessions"
    d.mkdir()
    for i, e in enumerate(entries):
        (d / f"{i}.json").write_text(json.dumps(e), encoding="utf-8")
    return str(d)


def test_a_holder_with_no_live_registry_entry_reads_dead(tmp_path):
    from adaptive_apex.governance import build_progress as BP
    reg = BP.registry_names(_registry(tmp_path, [{"pid": 1, "name": "alive"}]), lambda e: True)
    out = BP.dead_holders([{"session": "gone", "cluster": C, "units": ["a.py"]},
                           {"session": "alive", "cluster": C, "units": ["b.py"]}], reg)
    assert [(d["session"], d["state"]) for d in out] == [("gone", "DEAD")]


def test_a_restart_under_the_same_name_is_live(tmp_path):
    """The twin: an old dead entry beside a new live one is a live session."""
    from adaptive_apex.governance import build_progress as BP
    entries = [{"pid": 1, "name": S}, {"pid": 2, "name": S}]
    reg = BP.registry_names(_registry(tmp_path, entries), lambda e: e["pid"] == 2)
    assert BP.dead_holders([{"session": S, "cluster": C, "units": []}], reg) == []


def test_an_unreadable_liveness_reads_unread_never_dead(tmp_path):
    from adaptive_apex.governance import build_progress as BP
    reg = BP.registry_names(_registry(tmp_path, [{"pid": 1, "name": S}]), lambda e: None)
    assert BP.dead_holders([{"session": S, "cluster": C, "units": []}], reg)[0]["state"] == "UNREAD"
