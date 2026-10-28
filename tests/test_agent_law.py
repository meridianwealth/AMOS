"""The agent law's first-week reader (R-LAW-1 and R-LAW-2, ledger addenda 940
and 941; F121 / CL-446, CL-447): what the session-start hook presented and
whether a session's first act cited a clause, read from planted transcripts in
the shape Claude Code writes; and the refusal record listed for adjudication."""
from __future__ import annotations

import json

from tools import agent_law as AL


def _hook(stdout, day="2026-10-29", name="SessionStart:startup"):
    return {"type": "attachment", "timestamp": day + "T09:00:00Z",
            "attachment": {"type": "hook_success", "hookEvent": "SessionStart", "hookName": name,
                           "stdout": stdout, "exitCode": "0"}}


def _assistant(text, day="2026-10-29", tool=None):
    content = [{"type": "text", "text": text}]
    if tool:
        content.append({"type": "tool_use", "name": "Bash", "input": {"command": tool}})
    return {"type": "assistant", "timestamp": day + "T09:01:00Z", "message": {"content": content}}


def _write(p, rows):
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_the_week_counts_presentations_and_first_acts_citing_a_clause(tmp_path):
    head = AL.PRESENT_HEAD + " (ledger addendum 940). ..."
    _write(tmp_path / "a.jsonl", [_hook(head), _assistant("Under 28.F I work in my own tree."),
                                  _assistant("later text naming nothing")])
    _write(tmp_path / "b.jsonl", [_hook(head + "\nCOULD NOT READ: the board"), _assistant("Hello.")])
    _write(tmp_path / "c.jsonl", [_hook("some other plugin's context"), _assistant("28.F")])
    _write(tmp_path / "d.jsonl", [_hook(head, day="2026-10-20"), _assistant("28.F", day="2026-10-20")])
    res = AL.week(str(tmp_path), since="2026-10-28")
    assert res["sessions_presented"] == 2 and res["with_unread"] == 1
    assert res["first_act_read"] == 2 and res["first_act_cites"] == 1
    assert res["by_session"]["a"]["first_act_cites"] is True
    assert res["by_session"]["b"]["first_act_cites"] is False


def test_a_tool_input_counts_as_the_first_act(tmp_path):
    _write(tmp_path / "a.jsonl", [_hook(AL.PRESENT_HEAD), _assistant("", tool="py -3.14 tools/worktree.py list  # 28.F")])
    assert AL.week(str(tmp_path), since="2026-10-28")["first_act_cites"] == 1


def test_the_refusal_listing_filters_and_counts():
    rows = [{"on": "2026-10-29", "rule": "git_stash", "mode": "REPORT", "session": "S-A"},
            {"on": "2026-10-29", "rule": "git_stash", "mode": "REPORT", "session": "S-A"},
            {"on": "2026-10-20", "rule": "kill_by_image", "mode": "REPORT", "session": "S-B"}]
    kept, by = AL.refusals(rows, since="2026-10-28")
    assert len(kept) == 2 and by[("git_stash", "REPORT", "S-A")] == 2
    assert AL.refusals(rows, session="S-B")[1][("kill_by_image", "REPORT", "S-B")] == 1


def test_the_transcript_folder_is_named_the_way_claude_code_names_it():
    assert AL.transcripts_dir(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod").endswith(
        "C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod")
