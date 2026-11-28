"""F151 / CL-633: the PreToolUse hook leaves a heartbeat, and a dead hook reads DEAD.

PLANT (red on 94fbd730, where the hook wrote a row only on a match or an
error): a session made shell calls the hook judged without a match - on that
code the record holds nothing, so the reader cannot tell the hour from a dead
hook. After: one heartbeat row per session, hour and tool class.

PLANT: transcripts show estate calls and the heartbeat record is empty - the
shape of a hook Claude Code never calls (CL-624's probe). It must read DEAD,
never a quiet day. TWINS: the same calls with their beats read LIVE; a call
at 23:59 whose beat lands at 00:00 is covered; a session with beats and no
calls reads QUIET; an hour the hook RAN and raised (CL-458's row) is covered.
Every repository and transcript is a scratch one."""
from __future__ import annotations

import datetime as _dt
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import hook_liveness as HL
from adaptive_apex.governance import shell_law as SL
from tools.hooks import pre_tool_use as HOOK

NOW = _dt.datetime(2026, 11, 11, 10, 15, tzinfo=_dt.timezone.utc)
DAY = "2026-11-11"


@pytest.fixture
def live():
    base = Path(tempfile.mkdtemp(prefix="beat_"))
    repo = base / "live"
    repo.mkdir()
    env = git_env.scratch_env(repo)
    for args in (["init", "-q", "-b", "work"], ["config", "user.name", "t"],
                 ["config", "user.email", "t@example.invalid"], ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)
    yield str(repo)
    shutil.rmtree(base, ignore_errors=True)


def _decide(live, tool, tool_input, *, now=NOW, sid="sid-a", markers):
    ev = {"tool_name": tool, "tool_input": tool_input, "cwd": live, "session_id": sid}
    return HOOK.decide(ev, now=now, project=live, estate=live, env={"AMOS_SESSION": "S-T"},
                       sessions_dir=str(Path(live) / "no-sessions"), marker_dir=str(markers))


def _rows(live):
    p = HL.record_path(live)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


# ------------------------------------------------------------------ the heartbeat
def test_plant_an_unmatched_shell_call_now_leaves_a_heartbeat(live, tmp_path):
    assert _decide(live, "Bash", {"command": "git status"}, markers=tmp_path) == (0, "", [])
    rows = _rows(live)
    assert len(rows) == 1
    assert rows[0]["kind"] == HL.KIND and rows[0]["hour"] == "2026-11-11T10"
    assert rows[0]["session_id"] == "sid-a" and rows[0]["class"] == "shell"
    assert not SL.read_rows(live)                                   # a beat is not a refusal row


def test_the_beat_is_once_per_session_hour_and_class(live, tmp_path):
    for _ in range(5):
        _decide(live, "Bash", {"command": "ls"}, markers=tmp_path)
    _decide(live, "PowerShell", {"command": "Get-Date"}, markers=tmp_path)    # same class
    _decide(live, "Write", {"file_path": "notes.md", "content": "x"}, markers=tmp_path)
    _decide(live, "Bash", {"command": "ls"}, sid="sid-b", markers=tmp_path)
    _decide(live, "Bash", {"command": "ls"}, now=NOW + _dt.timedelta(hours=1), markers=tmp_path)
    got = sorted((r["session_id"], r["hour"], r["class"]) for r in _rows(live))
    assert got == [("sid-a", "2026-11-11T10", "file"), ("sid-a", "2026-11-11T10", "shell"),
                   ("sid-a", "2026-11-11T11", "shell"), ("sid-b", "2026-11-11T10", "shell")]


def test_a_non_python_file_call_beats_although_it_is_never_judged(live, tmp_path):
    assert _decide(live, "Edit", {"file_path": "a.md", "old_string": "a", "new_string": "b"},
                   markers=tmp_path) == (0, "", [])
    assert [r["class"] for r in _rows(live)] == ["file"]


def test_twin_outside_the_estate_nothing_is_written(live, tmp_path):
    other = Path(tempfile.mkdtemp(prefix="other_"))
    try:
        ev = {"tool_name": "Bash", "tool_input": {"command": "ls"}, "cwd": str(other), "session_id": "x"}
        assert HOOK.decide(ev, now=NOW, project=str(other), estate=live, marker_dir=str(tmp_path)) == (0, "", [])
        assert not _rows(live)
    finally:
        shutil.rmtree(other, ignore_errors=True)


def test_a_failing_beat_never_stops_the_judgement(live, tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError("disk")
    monkeypatch.setattr(HL, "beat", boom)
    code, err, rows = _decide(live, "Bash", {"command": "git stash --all"}, markers=tmp_path)
    assert code == 2 and rows and rows[0]["rule"]                   # the refusal still stands


def test_a_lost_append_frees_the_marker_so_the_hour_beats_again(live, tmp_path, monkeypatch):
    from adaptive_apex.governance import locked_append
    real = locked_append.append_line

    def once(*a, **k):
        monkeypatch.setattr(locked_append, "append_line", real)
        raise OSError("locked")
    monkeypatch.setattr(locked_append, "append_line", once)
    with pytest.raises(OSError):
        HL.beat(live, tool="Bash", session_id="s", now=NOW, marker_dir=str(tmp_path))
    assert HL.beat(live, tool="Bash", session_id="s", now=NOW, marker_dir=str(tmp_path)) is not None


def test_old_markers_are_pruned(tmp_path):
    for name in ("2026-11-09T10.s.shell", "2026-11-11T09.s.shell"):
        (tmp_path / name).write_text("")
    assert HL.prune_markers(before_hour="2026-11-10T10", marker_dir=str(tmp_path)) == 1
    assert [p.name for p in tmp_path.iterdir()] == ["2026-11-11T09.s.shell"]


# ------------------------------------------------------------------ the reader
def _transcript(root: Path, sid: str, cwd: str, calls):
    d = root / "proj"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{sid}.jsonl", "a", encoding="utf-8") as fh:
        for ts, tool in calls:
            fh.write(json.dumps({"type": "assistant", "sessionId": sid, "cwd": cwd, "timestamp": ts,
                                 "message": {"content": [{"type": "tool_use", "name": tool, "input": {}}]}}) + "\n")


def _beat(live, sid, hour, cls="shell"):
    p = HL.record_path(live)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"kind": HL.KIND, "hour": hour, "session_id": sid, "class": cls}) + "\n")


def _read(live, root, errors=()):
    return HL.read_day(day=DAY, live=live, projects_root=str(root),
                       in_estate=lambda cwd: cwd == "EST", error_rows=errors, mtime_floor=0)


@pytest.fixture(autouse=True)
def _landed(monkeypatch):
    monkeypatch.setattr(HL, "HEARTBEAT_FROM", DAY)


def test_plant_estate_calls_with_no_heartbeat_read_DEAD(live, tmp_path):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T10:05:00Z", "Bash"), ("2026-11-11T12:00:00Z", "Edit")])
    r = _read(live, tmp_path)
    assert r.verdict == HL.DEAD
    assert r.sessions[0].silent == [("2026-11-11T10", "shell"), ("2026-11-11T12", "file")]


def test_twin_the_same_calls_with_their_beats_read_LIVE(live, tmp_path):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T10:05:00Z", "Bash"), ("2026-11-11T12:00:00Z", "Edit")])
    _beat(live, "s1", "2026-11-11T10")
    _beat(live, "s1", "2026-11-11T12", "file")
    assert _read(live, tmp_path).verdict == HL.LIVE


def test_a_dead_file_matcher_beside_a_live_shell_one_reads_PARTIAL(live, tmp_path):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T10:05:00Z", "Bash"), ("2026-11-11T10:06:00Z", "Write")])
    _beat(live, "s1", "2026-11-11T10")
    r = _read(live, tmp_path)
    assert r.verdict == HL.PARTIAL and r.sessions[0].silent == [("2026-11-11T10", "file")]


def test_a_beat_in_the_next_hour_covers_a_call_at_the_hours_end_but_never_the_previous(live, tmp_path):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T23:59:59Z", "Bash"), ("2026-11-11T05:30:00Z", "Bash")])
    _beat(live, "s1", "2026-11-12T00")
    _beat(live, "s1", "2026-11-11T04")
    r = _read(live, tmp_path)
    assert r.sessions[0].silent == [("2026-11-11T05", "shell")]


def test_an_hour_the_hook_ran_and_raised_is_covered(live, tmp_path):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T10:05:00Z", "Bash")])
    err = SL.hook_error_row(at="2026-11-11T10:05:01+00:00", error="ValueError", tool="Bash", session_id="s1")
    assert _read(live, tmp_path, errors=[err]).verdict == HL.LIVE


def test_calls_outside_the_estate_are_not_the_hooks(live, tmp_path):
    _transcript(tmp_path, "s1", "ELSEWHERE", [("2026-11-11T10:05:00Z", "Bash")])
    r = _read(live, tmp_path)
    assert r.verdict == HL.UNMEASURED and "no estate session" in r.reason


def test_a_session_with_beats_and_no_calls_reads_QUIET_and_no_transcript_reads_UNMEASURED(live, tmp_path):
    _beat(live, "s9", "2026-11-11T08")
    r = _read(live, tmp_path / "empty")
    assert r.verdict == HL.UNMEASURED and r.reason == "no transcript could be read"
    assert [(s.session_id, s.verdict) for s in r.sessions] == [("s9", HL.QUIET)]


def test_a_quiet_session_never_masks_a_dead_one(live, tmp_path):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T10:05:00Z", "Bash")])
    _beat(live, "s9", "2026-11-11T10")
    assert _read(live, tmp_path).verdict == HL.DEAD


def test_the_lines_name_each_silent_hour():
    r = HL.DayReading(DAY, HL.DEAD, 3, [HL.SessionReading("s1", HL.DEAD, 4, 2, 0,
                                                          [("2026-11-11T10", "shell"), ("2026-11-11T12", "file")])])
    text = "\n".join(HL.lines(r))
    assert "LIVENESS 2026-11-11: DEAD" in text and "silent 2026-11-11T12:00Z file" in text


def test_the_store_leaves_git_as_runtime():
    from adaptive_apex.governance import live_stores as LS
    assert LS.classify(HL.RECORD_REL.replace("\\", "/")) == LS.R


def test_a_day_before_the_heartbeat_existed_reads_UNMEASURED_never_DEAD(live, tmp_path, monkeypatch):
    _transcript(tmp_path, "s1", "EST", [("2026-11-11T10:05:00Z", "Bash")])
    monkeypatch.setattr(HL, "HEARTBEAT_FROM", "2026-11-12")
    r = _read(live, tmp_path)
    assert r.verdict == HL.UNMEASURED and "no heartbeat existed" in r.reason
