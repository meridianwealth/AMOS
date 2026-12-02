"""F171 / CL-691, R-CL691-1 (PROVISIONAL): the three mechanisms the four steps recommended
(research/R-CL691-1-session-routing-four-steps.md; gate scripts/mc_r_cl691_1_routing.py).

P1  the prompt hook serves nothing to a prompt nobody typed, by its first line.
L2  the instruction-load record is read per segment and kept without duplicates.
H1  a tree's hook settings or hook files differing from HEAD are named, and only those;
    the session-start hook prints one line for them.

Each RED plant is the fault as HEAD had it (a peer message running the full search; nothing that
reads or keeps the load record; no drift reader), each GREEN twin the same path, healthy.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "hooks"))

import prompt_pointers as pp  # noqa: E402
import session_start as ss  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import instruction_loads as IL  # noqa: E402
from adaptive_apex.governance import repo_watch as RW  # noqa: E402

POINTERS = (ROOT / "POINTERS.md").read_text(encoding="utf-8")
QUESTION = "Where is the vault, and which vault did a run read: the live working copy or a saved one?"


def _plants():
    """The gate's C2 plants: every form, bare and wrapped, LF and CRLF, with and without leading blanks."""
    out = []
    for form in pp.UNTYPED_FORMS:
        if form.startswith("<"):
            body = form + ' from="x">\n' + QUESTION
            wrapped = "Another Claude session sent a message:\n" + body
        else:
            body = form + ":\n" + QUESTION
            wrapped = "Another Claude session sent a message:\n<cross-session-message from=\"x\">\n" + QUESTION
        for text in (body, wrapped):
            for eol in ("\n", "\r\n"):
                for lead in ("", "\n\n  "):
                    out.append(lead + text.replace("\n", eol))
    return out


# ------------------------------------------------------------------ P1
def test_p1_red_a_peer_message_carrying_a_pointer_question_draws_no_row():
    plants = _plants()
    assert len(plants) == 32
    assert pp.text_for(QUESTION, POINTERS), "the typed question must draw a row, or this plant proves nothing"
    for p in plants:
        assert pp.untyped(p), p[:60]
        assert pp.text_for(p, POINTERS) == "", p[:60]


def test_p1_green_typed_prompts_quoting_a_form_later_are_still_served():
    twins = [QUESTION + "\n<cross-session-message from=\"x\"> was in the log",
             "Another question: " + QUESTION,
             QUESTION + " and why did the <task-notification> arrive twice"]
    for t in twins:
        assert not pp.untyped(t), t[:60]
        assert pp.text_for(t, POINTERS) != "", t[:60]


# ------------------------------------------------------------------ L2
def _att(session, uuid, files):
    return json.dumps({"type": "attachment", "sessionId": session, "uuid": uuid,
                       "cwd": "C:/dev/AdaptiveApex/wt-X", "timestamp": "2026-12-02T18:00:00Z",
                       "attachment": {"type": "instructions", "files": files}})


def _segs():
    F = lambda p, t, c: {"path": p, "type": t, "content": c}  # noqa: E731
    return [[F("C:/t/CLAUDE.md", "Project", "core one"), F("C:/m/MEMORY.md", "AutoMem", "mem one")],
            [F("C:/t/CLAUDE.md", "Project", "core two")],
            [F("C:/t/CLAUDE.md", "Project", "core three"), F("C:/m/MEMORY.md", "AutoMem", "mem three")]]


def test_l2_red_the_load_record_is_read_exactly_and_bad_lines_counted():
    segs = _segs()
    lines = [_att("s1", "u1", segs[0]), json.dumps({"type": "user"}), "{not json",
             _att("s1", "u2", segs[1]), _att("s1", "u3", segs[2])]
    rows, bad = IL.digest(lines, source="planted.jsonl")
    assert bad == [("planted.jsonl", 3)]
    got = [[(f["path"], f["type"], f["sha256"], f["chars"]) for f in r["files"]] for r in rows]
    want = [[(f["path"], f["type"], hashlib.sha256(f["content"].encode()).hexdigest(), len(f["content"]))
             for f in s] for s in segs]
    assert got == want
    assert [r["uuid"] for r in rows] == ["u1", "u2", "u3"]
    assert all("content" not in f for r in rows for f in r["files"]), "content is hashed, never kept"


def test_l2_green_keeping_twice_adds_nothing(tmp_path):
    rows, _ = IL.digest([_att("s1", "u1", _segs()[0]), _att("s1", "u2", _segs()[1])])
    assert IL.keep(tmp_path, rows) == 2
    assert IL.keep(tmp_path, rows) == 0
    kept = IL.read(tmp_path)
    assert len(kept) == 2 and IL.record_path(tmp_path).exists()
    s = IL.summary(kept)
    assert s["segments"] == 2
    assert {f["path"]: f["versions"] for f in s["files"]}["C:/t/CLAUDE.md"] == 2


def test_l2_the_store_is_out_of_git():
    r = subprocess.run(["git", "check-ignore", "-q", IL.RECORD_REL.replace(os.sep, "/")], cwd=ROOT,
                       env=git_env.scrubbed())
    assert r.returncode == 0


# ------------------------------------------------------------------ H1
def _repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".claude").mkdir(parents=True)
    (repo / "tools" / "hooks").mkdir(parents=True)
    env = git_env.scratch_env(repo)
    g = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=env)  # noqa: E731
    g("init", "-q")
    g("config", "core.autocrlf", "true")
    g("config", "user.email", "t@example.invalid")
    g("config", "user.name", "t")
    (repo / ".claude" / "settings.json").write_bytes(b'{"hooks": {}}\n')
    (repo / "tools" / "hooks" / "a.py").write_bytes(b"print('a')\n")
    (repo / "tools" / "hooks" / "b.py").write_bytes(b"print('b')\n")
    g("add", "-A")
    g("commit", "-q", "-m", "base")
    return repo, g


def test_h1_red_uncommitted_hook_settings_and_files_are_named(tmp_path):
    repo, _ = _repo(tmp_path)
    (repo / ".claude" / "settings.json").write_bytes(b'{"hooks": {"Stop": []}}\n')
    (repo / "tools" / "hooks" / "a.py").write_bytes(b"print('A')\n")
    (repo / "tools" / "hooks" / "new.py").write_bytes(b"print('new')\n")
    drift = RW.hook_drift(repo)
    assert {p for _, p in drift} == {".claude/settings.json", "tools/hooks/a.py", "tools/hooks/new.py"}
    line = ss.hook_drift_line(str(repo))
    assert line and line.startswith("HOOKS UNCOMMITTED IN THIS TREE") and "tools/hooks/new.py" in line


def test_h1_green_clean_and_line_ending_only_trees_are_silent(tmp_path):
    repo, g = _repo(tmp_path)
    assert RW.hook_drift(repo) == []
    assert ss.hook_drift_line(str(repo)) is None
    (repo / "tools" / "hooks" / "b.py").write_bytes(b"print('b')\r\n")
    g("update-index", "--refresh")
    assert RW.hook_drift(repo) == []
    assert ss.hook_drift_line(str(repo)) is None


def test_h1_a_tree_git_cannot_read_reports_none(tmp_path):
    assert RW.hook_drift(tmp_path / "not-a-repo-at-all") is None
    assert ss.hook_drift_line(str(tmp_path / "not-a-repo-at-all")) is None
