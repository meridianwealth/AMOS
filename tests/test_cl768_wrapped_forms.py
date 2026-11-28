"""F121 / CL-768: a forbidden form behind a WRAPPER that takes options or arguments (`timeout 60 git stash`,
`env -u GIT_DIR git worktree remove x`, `Start-Process -FilePath git -ArgumentList stash`) is judged as the
command the wrapper runs, by `judge` (R-LAW-2's refusal and its record) and by `write_forms` (CL-763's role
lane) alike, through ONE unwrapping; a wrapper that runs no command (`timeout /t 5`, `command -v git`) is
the program itself; and a wrapper that moves the folder (`env -C DIR`, `-WorkingDirectory DIR`) moves the
git target with it.

THE PLANTS fail on the code before CL-768 (`_program` skipped only argument-less wrappers, so the option or
the duration was read as the program and no rule matched); THE TWINS hold before and after. Every repository
is a scratch one, built and cleaned by test_shell_law's own helpers (never the plain worktree removal)."""
from __future__ import annotations

import datetime as _dt

import pytest

from adaptive_apex.governance import shell_law as SL
from tests.test_shell_law import FORBIDDEN, ORDINARY, _clean, _event, _make
from tools.hooks import pre_tool_use as HOOK


@pytest.fixture(scope="module")
def ro():
    e = _make()
    yield e
    _clean(e)


@pytest.fixture
def estate():
    e = _make()
    yield e
    _clean(e)


def _rules(cmd, cwd, live):
    return sorted(m.rule for m in SL.judge(cmd, cwd, live=live).matches)


#: Each wrapper as this estate types it (research/R-CL768-wrapped-forms.md section 4, the replay's forms) or as
#: its manual spells it (section 3). `{}` is the wrapped command.
WRAPS = [
    "timeout 60 {}", "timeout -k 5 60 {}", "timeout --signal=KILL 60s {}", "timeout --foreground 1h {}",
    "env -u GIT_DIR {}", "env -u GIT_DIR -u GIT_WORK_TREE GIT_SSH_COMMAND=x {}", "env -i PATH=x {}", "env -- {}",
    "nice -n 5 {}", "nice --adjustment=5 {}", "time -p {}", "time -f %e {}", "nohup {}", "sudo -u svc {}",
    "stdbuf -oL {}", "ionice -c 3 {}", "exec -a name {}", "command -p {}", "xargs -n 1 {}", "xargs -0 -P 4 {}",
    "timeout 60 env -u X nice -n 1 {}", "GIT_DIR=x timeout 5 {}",
]
#: One forbidden form per rule (the benchmark rule needs a hold record, so it is in its own test).
ONE_PER_RULE = sorted({rule: (rule, cmd) for rule, cmd in reversed(FORBIDDEN)}.values())


# ------------------------------------------------------------------ the plants
def test_plant_the_rows_four_judgements(ro):
    """The row's measurement (A1 at 1baca1e4), as it should read."""
    live = ro["live"]
    assert _rules("git stash", live, live) == ["git_stash"]
    assert _rules("timeout 60 git stash", live, live) == ["git_stash"]
    assert _rules("taskkill /IM python.exe", live, live) == ["kill_by_image"]
    assert _rules("timeout 60 taskkill /IM python.exe", live, live) == ["kill_by_image"]


@pytest.mark.parametrize("wrap", WRAPS)
@pytest.mark.parametrize("rule,cmd", ONE_PER_RULE)
def test_plant_every_rule_is_matched_behind_every_wrapper(ro, wrap, rule, cmd):
    assert rule in _rules(wrap.format(cmd), ro["live"], ro["live"])


@pytest.mark.parametrize("rule,cmd", FORBIDDEN)
def test_plant_every_forbidden_form_is_matched_behind_timeout(ro, rule, cmd):
    assert rule in _rules(f"timeout 60 {cmd}", ro["live"], ro["live"])


@pytest.mark.parametrize("cmd,rule", [
    ("Start-Process git -ArgumentList stash", "git_stash"),
    ("Start-Process -FilePath git -ArgumentList 'stash','-u'", "git_stash"),
    ("Start-Process -WindowStyle Hidden -FilePath cmd -ArgumentList '/c git stash'", "git_stash"),
    ("Start-Process -FilePath taskkill -ArgumentList '/F','/IM','python.exe' -Wait", "kill_by_image"),
    ("saps git -Args 'clean','-fdx'", "git_clean_ignored"),
    ("start -FilePath git -ArgumentList 'worktree','remove','x'", "worktree_remove"),
    ("Start-Process -FilePath timeout -ArgumentList '60','git','stash'", "git_stash"),
    ('env -S "git stash"', "git_stash"),
    ('timeout 60 bash -c "git stash"', "git_stash"),
])
def test_plant_a_wrapper_that_hands_on_a_command_line_is_judged_inside(ro, cmd, rule):
    assert rule in _rules(cmd, ro["live"], ro["live"])


def test_plant_the_folder_a_wrapper_moves_to_is_the_git_target(ro):
    """`env -C LIVE git checkout <rev>` run from a worktree rewinds the LIVE tree; the reverse is ordinary."""
    live, wt = ro["live"], ro["wt"]
    assert _rules(f'env -C "{live}" git checkout work~0', wt, live) == ["rewinding_checkout"]
    assert _rules(f'env --chdir="{live}" git reset --hard work~0', wt, live) == ["rewinding_checkout"]
    assert _rules(f'Start-Process -FilePath git -ArgumentList \'checkout\',\'work~0\' -WorkingDirectory "{live}"',
                  wt, live) == ["rewinding_checkout"]


def test_plant_the_role_lane_sees_a_write_behind_any_wrapper(ro):
    live = ro["live"]
    for cmd in ("env -u GIT_DIR git commit -m x", "nice -n 5 git commit -m x",
                "Start-Process -FilePath git -ArgumentList 'commit','-m','x'"):
        forms = SL.write_forms(cmd, live, live=live)
        assert [(f.form, f.what) for f in forms] == [("git", "commit")], cmd


def test_plant_the_hook_records_a_wrapped_form(estate, tmp_path):
    now = _dt.datetime.fromisoformat(SL.ENFORCE_FROM + "T12:00:00+00:00")
    code, err, rows = HOOK.decide(_event("timeout 60 taskkill /F /IM python.exe", estate["live"], "PowerShell"),
                                  now=now, project=estate["live"], estate=estate["live"], env={},
                                  sessions_dir=str(tmp_path))
    assert code == 2 and "kill_by_image" in err and [r["rule"] for r in rows] == ["kill_by_image"]
    assert SL.read_rows(estate["live"])[0]["id"] == rows[0]["id"]


# ------------------------------------------------------------------ the twins
@pytest.mark.parametrize("wrap", ["timeout 60 {}", "env -u GIT_DIR {}", "time -p {}", "nice -n 5 {}", "xargs {}"])
@pytest.mark.parametrize("cmd", ORDINARY)
def test_twin_no_ordinary_form_is_matched_behind_a_wrapper(ro, wrap, cmd):
    assert _rules(wrap.format(cmd), ro["live"], ro["live"]) == []


@pytest.mark.parametrize("cmd", [
    "timeout /t 5", "timeout /t 5 /nobreak > NUL", "timeout 5", "command -v git", "command -V git stash",
    "time py -3.14 -c 'print(1)'", "timeout 900 py -3.14 scripts/mc_x.py --run", "env", "env -u GIT_DIR",
    "nohup py -3.14 tools/suite_time.py select", "xargs grep -l 'git stash'", "xargs -I{} sed -n '{}p' f.md",
    "Start-Process -FilePath py -ArgumentList '-3.14','-m','pytest'",
    "Start-Process -WindowStyle Hidden -FilePath cmd -ArgumentList '/c C:/t/run.cmd'",
    "ionice -p 123", "sudo -l", "exec 3>&1",
])
def test_twin_a_wrapper_that_runs_no_forbidden_form_is_ordinary(ro, cmd):
    assert _rules(cmd, ro["live"], ro["live"]) == []


def test_twin_a_wrapper_moving_into_a_worktree_is_ordinary(ro):
    live, wt = ro["live"], ro["wt"]
    assert _rules(f'env -C "{wt}" git checkout work~0', live, live) == []
    assert _rules(f"cd \"{wt}\" && timeout 60 git checkout work~0", live, live) == []


def test_twin_a_brace_split_inner_shell_is_judged_before_and_after(ro):
    """Held on the code before CL-768 too, but by accident: `{` and `}` are separators, so the `sh -c` after
    `xargs -I{}` is a segment of its own. Pinned so the unwrapping does not lose it."""
    assert "git_clean_ignored" in _rules("xargs -I{} sh -c 'git clean -xfd {}'", ro["live"], ro["live"])


def test_plant_a_wrapper_that_runs_nothing_is_its_own_program():
    assert SL._program(["timeout", "/t", "5"])[0] == "timeout"
    assert SL._program(["command", "-v", "git"])[0] == "command"
    assert SL._program(["timeout", "60", "git", "stash"]) == ("git", ["stash"])
    assert SL._program(["env"]) == (None, [])
