"""F69 / CL-211 — `adaptive_apex/runtime/process_identity.py`, the rule
without a process: which file the interpreter will execute, by its own
grammar, anchored to ROOT. The interpreter-judged version of these cases is
`scripts/mc_f69_ghost_identity.py`."""
import os
import sys

import pytest

from adaptive_apex.runtime import process_identity as PI

ROOT = os.path.abspath(os.path.join(os.sep, "estate", "root"))
OTHER = os.path.abspath(os.path.join(os.sep, "estate", "copy"))
LOOPS = {
    "tester": ["scripts/loop_tester.py", "--run-on", "LAUNCH_DATE", "--continuous"],
    "venue_fees": ["scripts/venue_fee_measure.py", "--continuous"],
    "regime": ["scripts/regime_loop.py"],
}
PY = sys.executable


def _id(argv, cwd=ROOT):
    return PI.loop_of([PY] + argv, cwd, ROOT, LOOPS)


# ── the grammar ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("argv,kind,value", [
    (["x.py", "-c", "y"], "script", "x.py"),
    (["-u", "-B", "x.py"], "script", "x.py"),
    (["-W", "ignore", "x.py"], "script", "x.py"),        # -W takes the next token
    (["-X", "utf8", "x.py"], "script", "x.py"),
    (["-Xutf8", "-Wignore", "x.py"], "script", "x.py"),  # attached forms
    (["-uB", "x.py"], "script", "x.py"),                 # clustered flags
    (["--check-hash-based-pycs", "never", "x.py"], "script", "x.py"),
    (["--", "x.py"], "script", "x.py"),
    (["-c", "import x", "x.py"], "command", "import x"),
    (["-cimport x"], "command", "import x"),
    (["-uc", "pass"], "command", "pass"),
    (["-m", "pkg.mod", "x.py"], "module", "pkg.mod"),
    (["-"], "stdin", None),
    ([], "interactive", None),
])
def test_the_interpreter_grammar(argv, kind, value):
    t = PI.interpreter_target([PY] + argv)
    assert (t.kind, t.value) == (kind, value)


def test_everything_after_the_script_is_data_never_identity():
    t = PI.interpreter_target([PY, "-u", "a.py", "-c", "b", "scripts/loop_tester.py"])
    assert t.value == "a.py" and t.args == ("-c", "b", "scripts/loop_tester.py")


# ── the identity ────────────────────────────────────────────────────────────

def test_the_rows_own_measured_case_is_not_a_loop():
    i = _id(["-c", "import time; time.sleep(60)", "tests/test_venue_fee_measure.py"])
    assert i.verdict == PI.NOT_LOOP


@pytest.mark.parametrize("argv", [
    ["-c", "x = 'loop_tester.py'"],
    ["-c", "pass", os.path.join(ROOT, "scripts", "loop_tester.py"), "--continuous"],
    ["-m", "pytest", "-k", "regime_loop.py"],
    ["tests/test_venue_fee_measure.py", "--continuous"],
    ["tests/loop_tester.py", "--continuous"],             # same basename, other file
])
def test_a_process_that_only_names_a_loop_file_is_not_a_loop(argv):
    assert _id(argv).verdict == PI.NOT_LOOP


@pytest.mark.parametrize("argv,cwd", [
    ([os.path.join(ROOT, "scripts", "loop_tester.py"), "--continuous"], OTHER),
    (["scripts/loop_tester.py", "--continuous"], ROOT),
    (["scripts\\loop_tester.py", "--run-on", "d", "--continuous"], ROOT),
    (["-u", "-W", "ignore", "./scripts/../scripts/loop_tester.py", "--continuous"], ROOT),
    (["-m", "scripts.loop_tester", "--continuous"], ROOT),
])
def test_a_process_running_this_roots_loop_script_is_that_loop(argv, cwd):
    i = _id(argv, cwd)
    assert (i.verdict, i.loop) == (PI.LOOP, "tester")


def test_a_loop_with_no_standing_flag_is_identified_by_its_script_alone():
    assert _id([os.path.join(ROOT, "scripts", "regime_loop.py")]).loop == "regime"


def test_a_one_shot_run_of_a_continuous_loops_script_is_not_a_standing_loop():
    i = _id(["scripts/venue_fee_measure.py", "--run-on", "2026-10-13"])
    assert i.verdict == PI.NOT_LOOP and "one-shot" in i.reason


def test_another_trees_loop_is_not_this_roots():
    assert _id([os.path.join(OTHER, "scripts", "loop_tester.py"), "--continuous"]).verdict == PI.NOT_LOOP
    assert _id(["scripts/loop_tester.py", "--continuous"], cwd=OTHER).verdict == PI.NOT_LOOP
    assert _id(["-m", "scripts.loop_tester", "--continuous"], cwd=OTHER).verdict == PI.NOT_LOOP


@pytest.mark.parametrize("flag", ["-P", "-I"])
def test_module_mode_without_the_working_directory_on_sys_path_is_not_a_loop(flag):
    assert _id([flag, "-m", "scripts.loop_tester", "--continuous"]).verdict == PI.NOT_LOOP


def test_an_unreadable_working_directory_is_unresolved_never_a_loop():
    i = _id(["scripts/loop_tester.py", "--continuous"], cwd=None)
    assert (i.verdict, i.loop) == (PI.UNRESOLVED, "tester")
    assert _id(["-m", "scripts.loop_tester"], cwd=None).verdict == PI.UNRESOLVED
    # an absolute path needs no working directory
    assert _id([os.path.join(ROOT, "scripts", "loop_tester.py"), "--continuous"],
               cwd=None).verdict == PI.LOOP


def test_an_unreadable_command_line_names_nothing_and_is_not_reported():
    i = PI.loop_of(None, None, ROOT, LOOPS)
    assert i.verdict == PI.UNRESOLVED and i.loop is None
    proc = PI.Proc(1, "python.exe", None, None, None)
    assert PI.classify([proc], ROOT, LOOPS) == []


# ── time of use ─────────────────────────────────────────────────────────────

def test_a_reused_pid_is_refused_at_the_moment_of_the_kill():
    a = PI.Proc(7, "python.exe", (PY, "scripts/loop_tester.py", "--continuous"), ROOT, 100.0)
    assert PI.same_process(a, PI.Proc(7, "python.exe", a.argv, ROOT, 100.0))[0]
    assert not PI.same_process(a, PI.Proc(7, "python.exe", a.argv, ROOT, 200.0))[0]
    assert not PI.same_process(a, PI.Proc(7, "python.exe", (PY, "-c", "x"), ROOT, 100.0))[0]
    assert not PI.same_process(a, None)[0]


def test_a_live_process_reads_back_as_itself():
    if not PI.available():
        pytest.skip("psutil not importable")
    me = PI.snapshot(os.getpid())
    assert me is not None and me.argv and PI.same_process(me, PI.snapshot(os.getpid()))[0]


@pytest.mark.skipif(os.name != "nt", reason="CommandLineToArgvW is Windows'")
def test_a_cim_command_line_splits_by_windows_own_rules():
    got = PI.split_windows_cmdline(r'"C:\Py 3\python.exe" -c "import x; y = \"a b\"" scripts\loop_tester.py')
    assert got == (r"C:\Py 3\python.exe", "-c", 'import x; y = "a b"', r"scripts\loop_tester.py")
