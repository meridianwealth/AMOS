"""The shell law (R-LAW-2, ledger addendum 941; F121 / CL-447): every rule's
FORBIDDEN form is matched and its ORDINARY form is not (the ruling's plants),
the live tree is told apart from a worktree and another repository, the record
keeps no whole command, and the hook fails open. Every repository is a scratch
one; a scratch worktree is cleaned with rmtree and `git worktree prune`, never
the plain removal command (CL-167 as extended by §28.F(iv))."""
from __future__ import annotations

import datetime as _dt
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import shell_law as SL
from tools.hooks import pre_tool_use as HOOK


def _g(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _make():
    base = Path(tempfile.mkdtemp(prefix="shl_"))
    live = base / "live"
    live.mkdir()
    _g(live, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        _g(live, "config", k, v)
    (live / "a.txt").write_text("1\n", encoding="utf-8")
    _g(live, "add", ".")
    _g(live, "commit", "-q", "-m", "base")
    wt = base / "wt"
    _g(live, "worktree", "add", "-q", "--detach", str(wt))
    other = base / "other"
    other.mkdir()
    _g(other, "init", "-q")
    return {"base": base, "live": str(live), "wt": str(wt), "other": str(other)}


def _clean(e):
    base, live, wt = e["base"], e["live"], e["wt"]
    shutil.rmtree(wt, ignore_errors=True)
    subprocess.run(["git", "-C", str(live), "worktree", "prune"], capture_output=True,
                   env=git_env.scratch_env(live))
    shutil.rmtree(base, ignore_errors=True)


@pytest.fixture
def estate():
    """A fresh estate, for the tests that write a record or a hold."""
    e = _make()
    yield e
    _clean(e)


@pytest.fixture(scope="module")
def ro():
    """One estate shared by the read-only judgements."""
    e = _make()
    yield e
    _clean(e)


def _rules(cmd, cwd, live):
    return [m.rule for m in SL.judge(cmd, cwd, live=live).matches]


# ------------------------------------------------------------ the plants: forbidden vs ordinary
FORBIDDEN = [
    ("git_stash", "git stash"), ("git_stash", "git stash -u"), ("git_stash", "git stash push -- a.txt"),
    ("git_stash", "git stash pop"), ("git_stash", "git stash --all"),
    ("git_clean_ignored", "git clean -fdx"), ("git_clean_ignored", "git clean -X -f"),
    ("git_clean_ignored", "git clean -xdf"),
    ("worktree_remove", "git worktree remove --force x"), ("worktree_remove", 'git worktree remove "$W"'),
    ("rewinding_checkout", "git checkout work~0"), ("rewinding_checkout", "git checkout -q --detach abc123"),
    ("rewinding_checkout", "git switch work"), ("rewinding_checkout", "git reset --hard abc123"),
    ("rewinding_checkout", "git reset HEAD~1"), ("rewinding_checkout", "git restore --source=HEAD~2 ."),
    ("rewinding_checkout", "git checkout -"), ("rewinding_checkout", "git checkout -b x abc123"),
    ("kill_by_image", "taskkill /F /IM python.exe"), ("kill_by_image", "taskkill /im python.exe /f"),
    ("kill_by_image", "Stop-Process -Name python"), ("kill_by_image", "Get-Process python | Stop-Process"),
    ("protected_ref", "git branch -f live-ready HEAD"), ("protected_ref", "git update-ref refs/heads/live-ready abc"),
    ("protected_ref", "git update-ref -d refs/heads/live-ready"), ("protected_ref", "git tag -d live/r20261028-abc1234"),
    ("protected_ref", "git tag -f live/r20261028-abc1234 HEAD"),
]
ORDINARY = [
    "git stash list", "git stash show", "git clean -fd", "git clean -n", "git worktree list",
    "git worktree prune", "git worktree add ../x", "git checkout -- a.txt", "git checkout a.txt",
    "git checkout -b fresh", "git switch -c fresh", "git reset", "git reset -- a.txt", "git reset HEAD a.txt",
    "git reset -q 2>/dev/null", "git restore a.txt", "git restore --staged a.txt",
    "git restore --source=HEAD a.txt", "taskkill /PID 123 /F", "Stop-Process -Id 42",
    "git branch -D feature", "git branch live-ready-notes", "git tag v1", "git log --oneline | head",
    "git status --short", "echo 'git stash'", "grep -n 'taskkill /IM' notes.md",
    "py -3.14 tools/promote.py run --dry-run", "git show HEAD:a.txt > /tmp/x",
]


@pytest.mark.parametrize("rule,cmd", FORBIDDEN)
def test_every_forbidden_form_is_matched_in_the_live_tree(ro, rule, cmd):
    assert rule in _rules(cmd, ro["live"], ro["live"])


@pytest.mark.parametrize("cmd", ORDINARY)
def test_no_ordinary_form_is_matched(ro, cmd):
    assert _rules(cmd, ro["live"], ro["live"]) == []


def test_a_checkout_in_a_worktree_or_another_repo_is_ordinary(ro):
    for c in ("git checkout -q --detach HEAD~0", "git reset --hard HEAD~1", "git switch -"):
        assert _rules(c, ro["wt"], ro["live"]) == []
        assert _rules(c, ro["other"], ro["live"]) == []
        assert _rules(f'git -C "{ro["wt"]}" {c[4:]}', ro["live"], ro["live"]) == []


def test_a_stash_in_a_worktree_of_the_estate_is_forbidden_and_in_another_repo_is_not(ro):
    assert _rules("git stash", ro["wt"], ro["live"]) == ["git_stash"]
    assert _rules("git stash", ro["other"], ro["live"]) == []
    assert _rules(f'git -C "{ro["other"]}" worktree remove x', ro["live"], ro["live"]) == []


def test_a_folder_named_through_a_variable_is_never_the_live_tree(ro):
    assert _rules('git -C "$W" checkout -q --detach $H', ro["live"], ro["live"]) == []
    assert _rules("for w in a b; do cd $w && git checkout -q --detach $H; done",
                  ro["live"], ro["live"]) == []


def test_cd_is_followed_across_the_command(ro):
    assert _rules(f'cd "{ro["wt"]}" && git checkout -q --detach HEAD~0', ro["live"],
                  ro["live"]) == []
    assert _rules(f'cd "{ro["wt"]}" && cd "{ro["live"]}" && git switch work', ro["base"],
                  ro["live"]) == ["rewinding_checkout"]


def test_heredoc_and_here_string_bodies_are_data(ro):
    L = ro["live"]
    assert _rules("cat > x.py <<'EOF'\ngit stash\ntaskkill /IM python.exe\nEOF\necho done", L, L) == []
    assert _rules("$s = @'\ngit stash\n'@; $s", L, L) == []
    assert _rules("cat > x <<EOF\nhello\nEOF\ngit stash", L, L) == ["git_stash"]


def test_a_shell_handed_a_script_is_judged_inside(ro):
    L = ro["live"]
    assert _rules('bash -c "git stash -u"', L, L) == ["git_stash"]
    assert _rules('powershell -Command "taskkill /IM python.exe"', L, L) == ["kill_by_image"]
    assert _rules('cmd /c taskkill /IM python.exe', L, L) == ["kill_by_image"]


def test_chained_commands_are_each_judged(ro):
    L = ro["live"]
    got = _rules("git status && git stash; git clean -fdx || true", L, L)
    assert got == ["git_stash", "git_clean_ignored"]


def test_the_benchmark_is_matched_only_while_a_hold_record_says_held(estate):
    L = estate["live"]
    cmd = "py -3.14 scripts/run_health_benchmark.py --seed 1"
    assert _rules(cmd, L, L) == []
    hold = Path(L, SL.HOLD_REL)
    hold.parent.mkdir(parents=True)
    hold.write_text(json.dumps({"held": True}), encoding="utf-8")
    assert _rules(cmd, L, L) == ["benchmark_under_hold"]
    assert _rules("python scripts/fix_blast.py", L, L) == ["benchmark_under_hold"]
    hold.write_text(json.dumps({"held": False}), encoding="utf-8")
    assert _rules(cmd, L, L) == []


def test_an_unsplittable_command_is_read_whole_and_named(ro):
    j = SL.judge('git stash "unclosed', ro["live"], live=ro["live"])
    assert j.unread and [m.rule for m in j.matches] == ["git_stash"]


# ------------------------------------------------------------ the week, the record, the words
def test_the_ruled_week_reports_then_refuses():
    assert SL.ENFORCE_FROM == (_dt.date.fromisoformat(SL.LANDED_ON) + _dt.timedelta(days=7)).isoformat()
    assert SL.mode_on(SL.LANDED_ON) == SL.REPORT
    last = (_dt.date.fromisoformat(SL.ENFORCE_FROM) - _dt.timedelta(days=1)).isoformat()
    assert SL.mode_on(last) == SL.REPORT and SL.mode_on(SL.ENFORCE_FROM) == SL.REFUSE


def test_a_row_keeps_the_segment_and_a_digest_never_the_whole_command(estate):
    secret = "curl -H 'Authorization: Bearer s3cr3t-token' https://x && git stash"
    j = SL.judge(secret, estate["live"], live=estate["live"])
    rows = SL.rows_for(j, command=secret, mode=SL.REPORT, at="2026-10-28T10:00:00+00:00", session="S",
                       session_id="id", tree=estate["live"], cwd=estate["live"], tool="Bash")
    assert len(rows) == 1 and rows[0]["segment"] == "git stash"
    assert "s3cr3t" not in json.dumps(rows) and len(rows[0]["command_sha256"]) == 64
    SL.append_rows(estate["live"], rows)
    assert SL.read_rows(estate["live"])[0]["rule"] == "git_stash"


def test_the_refusal_names_the_rule_and_the_clause():
    j = SL.Judgement([SL.Match("git_stash", "git stash", None)])
    words = SL.refusal_text(j, SL.REFUSE)
    assert SL.CLAUSE in words and "git_stash" in words and "report-only" not in words
    assert "report-only until" in SL.refusal_text(j, SL.REPORT)


def test_the_declared_session_reads_title_then_registry_then_env(tmp_path):
    reg = tmp_path / "sessions"
    reg.mkdir()
    (reg / "1.json").write_text(json.dumps({"sessionId": "sid-1", "name": "prod-zz"}), encoding="utf-8")
    assert SL.declared_session({"session_title": "amos-assistant", "session_id": "sid-1"}, {}, str(reg)) \
        == ("amos-assistant", "session_title")
    assert SL.declared_session({"session_id": "sid-1"}, {"AMOS_SESSION": "e"}, str(reg)) \
        == ("prod-zz", "session_registry")
    assert SL.declared_session({"session_id": "sid-2"}, {"AMOS_SESSION": "e"}, str(reg)) == ("e", "AMOS_SESSION")
    assert SL.declared_session({}, {}, str(reg)) == (None, "none")


# ------------------------------------------------------------ the hook
def _event(cmd, cwd, tool="Bash"):
    return {"tool_name": tool, "tool_input": {"command": cmd}, "cwd": cwd, "session_id": "sid-1"}


def test_the_hook_records_in_the_week_and_lets_the_call_through(estate, tmp_path):
    now = _dt.datetime.fromisoformat(SL.LANDED_ON + "T12:00:00+00:00")
    code, err, rows = HOOK.decide(_event("git stash", estate["live"]), now=now, project=estate["live"], estate=estate["live"],
                                  env={"AMOS_SESSION": "S-A"}, sessions_dir=str(tmp_path))
    assert (code, err) == (0, "") and rows[0]["mode"] == SL.REPORT and rows[0]["session"] == "S-A"
    assert rows[0]["tree"] and SL.read_rows(estate["live"])[0]["id"] == rows[0]["id"]


def test_the_hook_refuses_from_the_enforcement_day_with_the_clause(estate, tmp_path):
    now = _dt.datetime.fromisoformat(SL.ENFORCE_FROM + "T12:00:00+00:00")
    code, err, rows = HOOK.decide(_event("taskkill /F /IM python.exe", estate["live"], "PowerShell"),
                                  now=now, project=estate["live"], estate=estate["live"], env={}, sessions_dir=str(tmp_path))
    assert code == 2 and "kill_by_image" in err and SL.CLAUSE in err and rows[0]["mode"] == SL.REFUSE


def test_the_hook_passes_an_ordinary_command_and_other_tools_untouched(estate, tmp_path):
    now = _dt.datetime.fromisoformat(SL.ENFORCE_FROM + "T12:00:00+00:00")
    assert HOOK.decide(_event("git status", estate["live"]), now=now, project=estate["live"], estate=estate["live"],
                       env={}, sessions_dir=str(tmp_path)) == (0, "", [])
    assert HOOK.decide({"tool_name": "Read", "tool_input": {"file_path": "x"}}, now=now,
                       project=estate["live"], estate=estate["live"], env={}, sessions_dir=str(tmp_path)) == (0, "", [])
    assert not Path(estate["live"], SL.RECORD_REL).exists()


def test_the_hook_does_nothing_in_another_project(estate, tmp_path):
    """R-LAW-3 moves the hooks into the machine-wide managed file: another
    project's forbidden form is not this estate's to judge or record."""
    now = _dt.datetime.fromisoformat(SL.ENFORCE_FROM + "T12:00:00+00:00")
    assert HOOK.decide(_event("git stash", estate["other"]), now=now, project=estate["other"],
                       estate=estate["live"], env={}, sessions_dir=str(tmp_path)) == (0, "", [])
    assert not Path(estate["other"], SL.RECORD_REL).exists() and not Path(estate["live"], SL.RECORD_REL).exists()
    assert HOOK.in_estate(estate["wt"], estate["live"]) and not HOOK.in_estate(estate["other"], estate["live"])


def test_the_hook_fails_open_on_input_it_cannot_read(monkeypatch, capsys):
    import io
    counted = []
    monkeypatch.setattr(HOOK, "count_error", lambda e, ev, now: counted.append(type(e).__name__))
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert HOOK.main() == 0 and capsys.readouterr().err == ""
    assert counted == ["JSONDecodeError"]               # CL-458: the unjudged call is counted


def test_a_failing_hook_counts_the_call_and_still_lets_it_through(monkeypatch, capsys):
    import io

    def boom(*a, **k):
        raise RuntimeError("judge broke")
    counted = []
    monkeypatch.setattr(HOOK, "decide", boom)
    monkeypatch.setattr(HOOK, "count_error", lambda e, ev, now: counted.append((type(e).__name__, ev)))
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(_event("git stash", "C:/x"))))
    assert HOOK.main() == 0 and capsys.readouterr().err == ""
    assert [c[0] for c in counted] == ["RuntimeError"] and counted[0][1]["tool_name"] == "Bash"


def test_the_absence_counter_writes_one_row_without_the_command(tmp_path):
    now = _dt.datetime(2026, 10, 29, 12, 0, tzinfo=_dt.timezone.utc)
    event = {"tool_name": "Bash", "tool_input": {"command": "git stash secret-token"}, "session_id": "s1"}
    HOOK.count_error(RuntimeError("git stash secret-token"), event, now, live=tmp_path)
    rows = SL.read_hook_errors(tmp_path)
    assert len(rows) == 1 and rows[0]["error"] == "RuntimeError" and rows[0]["on"] == "2026-10-29"
    assert rows[0]["tool"] == "Bash" and rows[0]["session_id"] == "s1"
    assert "secret-token" not in Path(tmp_path, SL.RECORD_REL).read_text(encoding="utf-8")
    assert SL.read_rows(tmp_path) == []                 # the ladder counts no error row


def test_twin_the_absence_counter_never_raises_when_it_cannot_write(tmp_path):
    blocker = tmp_path / "data"
    blocker.write_text("a file where the record's folder must be", encoding="utf-8")
    now = _dt.datetime(2026, 10, 29, tzinfo=_dt.timezone.utc)
    HOOK.count_error(ValueError("x"), None, now, live=tmp_path)   # swallowed, never raised
    assert SL.read_hook_errors(tmp_path) == []
