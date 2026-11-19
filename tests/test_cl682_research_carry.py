"""F167 / CL-682: a hand's research is carried on the record, not in a session's
scratchpad (research/R-F167-research-carry.md).

The gap: a session's research lived in its private scratchpad. Nothing tied a
hand to a COMMITTED research note, nothing showed the next holder which notes
exist, and a hand could be released or withdrawn with its research nowhere a
successor could read. Measured on the board, 2026-11-13: of 109 re-hands from a
working session, 73 had no note committed during the outgoing hand that named
the cluster or its rows (name-matched, so an upper bound)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.health import fix_loop as fl

C = "F901-PLANTED-CARRY"
S = "prod-planted"
NOTE = "research/R-F901-planted-carry.md"


def _handed(cluster=C, session=S, on="2026-11-12", by="amos-assistant"):
    return {"event": "handed", "cluster": cluster, "session": session, "on": on,
            "by": by, "rows": ["CL-901"]}


def _withdrawn(cluster, to, session=S, on="2026-11-13"):
    return {"event": "withdrawn", "cluster": cluster, "session": session, "moved_to": to,
            "rows": ["CL-901"], "by": "amos-assistant", "on": on, "why": "re-keyed"}


def _agent(health: Path):
    p = Path(fl.loop_paths(str(health))[1])
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if p.exists() else []


def _yes(_path):
    return True


def _no(_path):
    return False


# ------------------------------------------------------------- the record

def test_plant_a_hand_records_its_committed_research_note(tmp_path):
    """RED on HEAD: `hand_event` took no note, so the record could not say
    where a hand's research is."""
    e = fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-12", step=8, next="graded sources written",
                      notes=[NOTE], committed=_yes)
    assert e["notes"] == [NOTE]
    assert _agent(tmp_path)[-1]["notes"] == [NOTE]


def test_an_uncommitted_note_is_refused_and_nothing_is_written(tmp_path):
    """A note only in a working copy or a scratchpad is the very loss CL-682
    names: the record refuses to call it carried (Urbach 2014: a tick nobody
    verifies changes nothing)."""
    with pytest.raises(ValueError, match="not committed"):
        fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-12", step=8, next="x" * 5, notes=[NOTE], committed=_no)
    assert _agent(tmp_path) == []


@pytest.mark.parametrize("bad", ["C:/Users/x/scratchpad/notes.md", "research/R-x.txt",
                                 "../research/R-x.md", "docs/R-x.md"])
def test_a_note_lives_under_research_as_markdown(tmp_path, bad):
    with pytest.raises(ValueError, match="research/"):
        fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-12", step=8, next="x" * 5, notes=[bad], committed=_yes)


def test_a_note_without_a_commit_check_is_refused(tmp_path):
    with pytest.raises(ValueError, match="committed"):
        fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-12", step=8, next="x" * 5, notes=[NOTE])


def test_twin_progress_without_a_note_reads_as_before(tmp_path):
    e = fl.hand_event(str(tmp_path), [_handed()], cluster=C, session=S, verb="progressed",
                      on="2026-11-12", step=2, next="route the claim")
    assert "notes" not in e


# ------------------------------------------------------------- the carry

def test_plant_research_carries_across_hands_and_withdrawn_keys(tmp_path):
    """RED on HEAD: the F165 -> F167 case. A note recorded on a key that was
    later withdrawn, and on an earlier instance, still reaches the successor."""
    old = "F900-OLD-KEY"
    board = [_handed(old, "A5"), ]
    fl.hand_event(str(tmp_path), board, cluster=old, session="A5", verb="progressed",
                  on="2026-11-12", step=8, next="sources", notes=[NOTE], committed=_yes)
    board += [_withdrawn(old, C, session="A5"), _handed(C, "A7", on="2026-11-13")]
    agent = _agent(tmp_path)
    got = fl.hand_research(agent, board, C)
    assert [r["note"] for r in got] == [NOTE]
    assert got[0]["cluster"] == old and got[0]["session"] == "A5"
    block = fl.progress_block([fl.hand_progress(agent, board, C)])
    assert NOTE in block and "research on record" in block


def test_twin_a_cluster_with_no_note_says_so_and_how_to_fix_it(tmp_path):
    board = [_handed()]
    block = fl.progress_block([fl.hand_progress([], board, C)])
    assert "NO RESEARCH NOTE ON RECORD" in block and "--note" in block


def test_a_note_recorded_twice_is_listed_once(tmp_path):
    board = [_handed()]
    for step in (8, 9):
        fl.hand_event(str(tmp_path), board, cluster=C, session=S, verb="progressed",
                      on="2026-11-12", step=step, next="more", notes=[NOTE], committed=_yes)
    assert len(fl.hand_research(_agent(tmp_path), board, C)) == 1


# ------------------------------------------------------------- the door

def test_plant_releasing_a_working_sessions_hand_with_no_note_is_refused(tmp_path):
    """RED on HEAD: release and withdraw ended a hand with its research
    nowhere on the record."""
    why = fl.carry_refusal([], [_handed(session="A6")], C)
    assert why and "CL-682" in why and "--no-note" in why


def test_twin_release_passes_once_a_note_is_on_record(tmp_path):
    board = [_handed(session="A6")]
    fl.hand_event(str(tmp_path), board, cluster=C, session="A6", verb="progressed",
                  on="2026-11-12", step=8, next="sources", notes=[NOTE], committed=_yes)
    assert fl.carry_refusal(_agent(tmp_path), board, C) is None


def test_an_assistant_placeholder_hold_carries_nothing_and_is_not_refused():
    """A hold the assistant keeps for Hussain's hand has no research to carry."""
    assert fl.carry_refusal([], [_handed(session="amos-assistant")], C) is None


def test_a_cluster_with_no_open_hand_is_not_refused():
    assert fl.carry_refusal([], [], C) is None


def test_the_release_tool_refuses_without_a_note_and_records_a_stated_reason(tmp_path, monkeypatch):
    """The door at the tool: `release` and `withdraw` read the carry; `--no-note
    WHY` lets a hand go with nothing to carry, and the WHY lands on the record."""
    import importlib
    import sys
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "tools"))
    try:
        tool = importlib.import_module("assignments")
    finally:
        sys.path.remove(str(root / "tools"))
    board = [_handed(session="A6")]
    seen = {}
    monkeypatch.setattr(tool, "_carry_reading", lambda cluster: ([], board))
    # F74 / CL-855, 2026-11-19 (session A6): CL-756 (3da5a55c) made `release` its own act, AS.release,
    # not AS.close. Patching only `close` let the tool reach the REAL AS.release, which reads and would
    # append to the LIVE assignments board; it was refused only because the planted cluster is not on it.
    # Both are patched, and a release must never call close (CL-756: a release is not a close).
    monkeypatch.setattr(tool.AS, "close", lambda cluster, **kw: seen.setdefault("close", kw))
    monkeypatch.setattr(tool.AS, "release", lambda cluster, **kw: seen.setdefault("release", kw))
    monkeypatch.setattr(tool.AS, "withdraw", lambda cluster, **kw: seen.setdefault("withdraw", kw) or {"rows": []})
    assert tool.main(["release", C, "--by", "amos-assistant", "--why", "re-hand"]) == 1
    assert "release" not in seen and "close" not in seen
    assert tool.main(["release", C, "--by", "amos-assistant", "--why", "re-hand",
                      "--no-note", "the session never started research"]) == 0
    assert "no research note (CL-682): the session never started research" in seen["release"]["why"]
    assert "close" not in seen
    assert tool.main(["withdraw", C, "--to", "F902-X", "--by", "amos-assistant", "--why", "key"]) == 1
    assert "withdraw" not in seen


def test_a_held_hands_start_line_says_where_research_goes():
    """The research-only hand is where research runs longest without a build
    to commit with; its own start line now carries the rule (CL-682)."""
    from adaptive_apex.governance import dispatcher as D
    for hold in (D.RESEARCH_ONLY, D.ORDER_HOLD):
        rows = [{"event": "handed", "cluster": C, "session": "A3", "on": "2026-11-13",
                 "by": "amos-assistant", "rows": ["CL-901"], "tree": "C:/dev/x",
                 "why": f"{D.DISPATCH_TAG} B-9, first in build order; {hold}"}]
        line = D.start_lines(rows, "A3")[0]
        assert hold in line and "research/" in line and "--note" in line


def test_twin_a_buildable_hands_start_line_is_unchanged():
    from adaptive_apex.governance import dispatcher as D
    rows = [{"event": "handed", "cluster": C, "session": "A3", "on": "2026-11-13",
             "by": "amos-assistant", "rows": ["CL-901"], "tree": "C:/dev/x",
             "why": f"{D.DISPATCH_TAG} B-9, first in build order"}]
    assert D.CARRY_WORDS not in D.start_lines(rows, "A3")[0]


def test_fix_drill_carries_the_research_carry_rule():
    drill = (Path(__file__).resolve().parents[1] / "FIX_DRILL.md").read_text(encoding="utf-8")
    assert "CL-682" in drill and "--note" in drill
